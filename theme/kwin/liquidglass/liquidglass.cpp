#include "liquidglass.h"

#include <core/pixelgrid.h>
#include <core/rendertarget.h>
#include <core/renderviewport.h>
#include <effect/effecthandler.h>
#include <effect/effectwindow.h>
#include <opengl/eglcontext.h>
#include <opengl/glutils.h>
#include <scene/backgroundeffectitem.h>
#include <scene/windowitem.h>
#include <wayland/blur.h>
#include <wayland/surface.h>

#include <KConfigGroup>
#include <KSharedConfig>
#include <QColor>
#include <QMatrix4x4>

namespace KWin
{

// how wide the bent edge is and how far it looks inside, in logical pixels
static constexpr float s_edge = 30;
static constexpr float s_bend = 72;

// texcoord0 is the place in the window's glass, in device pixels, from the top left
static const char s_fragment[] = R"(
uniform sampler2D sampler;
uniform vec2 size;       // of the whole glass
uniform vec4 box;        // centre and half size of this pane
uniform vec4 radius;     // top left, top right, bottom right, bottom left
uniform float edge;
uniform float bend;
uniform float pixel;     // one logical pixel
uniform float dark;
uniform float opacity;

IN vec2 texcoord0;

float cornerAt(vec2 p)
{
    return p.y < 0.0 ? (p.x < 0.0 ? radius.x : radius.y) : (p.x < 0.0 ? radius.w : radius.z);
}

float outside(vec2 p)
{
    float r = cornerAt(p);
    vec2 q = abs(p) - box.zw + r;
    return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r;
}

vec3 behind(vec2 p)
{
    vec2 uv = clamp(p / size, vec2(0.001), vec2(0.999));
    return TEXTURE(sampler, vec2(uv.x, 1.0 - uv.y)).rgb;
}

void main()
{
    vec2 p = texcoord0 - box.xy;
    float d = outside(p);
    float cover = clamp(0.5 - d, 0.0, 1.0);

    // which way is out: rounder than the shape itself, so that the bend
    // turns gently at the corners
    float round_ = max(cornerAt(p), edge);
    round_ = min(round_, min(box.z, box.w));
    vec2 q = abs(p) - box.zw + round_;
    vec2 n = max(q, 0.0) + vec2(0.0001);
    n = normalize(n) * vec2(p.x < 0.0 ? -1.0 : 1.0, p.y < 0.0 ? -1.0 : 1.0);

    // a rounded rim: flat inside, steeper and steeper towards the edge
    float t = clamp(1.0 + d / edge, 0.0, 1.0);
    float slope = 1.0 - sqrt(max(1.0 - t * t, 0.0));
    vec2 shift = n * bend * slope;
    vec3 c;
    c.r = behind(texcoord0 - shift * 0.92).r;
    c.g = behind(texcoord0 - shift).g;
    c.b = behind(texcoord0 - shift * 1.08).b;

    // hold back what is too bright (or too dark) for the text on the glass
    float light = dot(c, vec3(0.2126, 0.7152, 0.0722));
    vec3 night = c / (1.0 + 0.75 * light);
    vec3 day = 1.0 - (1.0 - c) / (1.0 + 1.3 * (1.0 - light));
    c = mix(day, night, dark);

    // the light: a bright line where the rim faces it, top left, and where
    // it leaves, bottom right, and a soft glow inside
    float facing = abs(dot(n, normalize(vec2(-0.55, -1.0))));
    float line = smoothstep(-2.2 * pixel, -0.6 * pixel, d);
    float glow = t * t * t;
    c += line * (0.10 + 0.75 * facing * facing * facing) + glow * 0.07;

    fragColor = vec4(clamp(c, 0.0, 1.0), 1.0) * cover * opacity;
}
)";

static std::unique_ptr<GLShader> makeShader()
{
    const auto context = EglContext::currentContext();
    const bool core = context->glslVersion() >= (context->isOpenGLES() ? Version(3, 0) : Version(1, 40));
    const QByteArray head = core ? QByteArrayLiteral("#version 140\n#define IN in\n#define TEXTURE texture\nout vec4 fragColor;\n")
                                 : QByteArrayLiteral("#define IN varying\n#define TEXTURE texture2D\n#define fragColor gl_FragColor\n");
    return ShaderManager::instance()->generateCustomShader(ShaderTrait::MapTexture, QByteArray(), head + s_fragment);
}

LiquidGlassEffect::LiquidGlassEffect()
    : m_shell(KConfigWatcher::create(KSharedConfig::openConfig(QStringLiteral("riftshellrc"))))
    , m_globals(KConfigWatcher::create(KSharedConfig::openConfig(QStringLiteral("kdeglobals"))))
    , m_shader(makeShader())
{
    connect(m_shell.data(), &KConfigWatcher::configChanged, this, &LiquidGlassEffect::readConfig);
    connect(m_globals.data(), &KConfigWatcher::configChanged, this, &LiquidGlassEffect::readConfig);
    connect(effects, &EffectsHandler::windowAdded, this, &LiquidGlassEffect::added);
    connect(effects, &EffectsHandler::windowDeleted, this, &LiquidGlassEffect::removed);
    connect(effects, &EffectsHandler::viewRemoved, this, [this](RenderView *view) {
        effects->makeOpenGLContextCurrent();
        for (auto &[window, glass] : m_windows) {
            glass.behind.erase(view);
        }
    });
    readConfig();
    const auto windows = effects->stackingOrder();
    for (EffectWindow *w : windows) {
        added(w);
    }
}

LiquidGlassEffect::~LiquidGlassEffect()
{
    effects->makeOpenGLContextCurrent();
    m_windows.clear();
    m_shader.reset();
}

bool LiquidGlassEffect::supported()
{
    return effects->isOpenGLCompositing();
}

bool LiquidGlassEffect::isActive() const
{
    return m_on && m_shader && m_shader->isValid() && !m_windows.empty() && !effects->isScreenLocked();
}

void LiquidGlassEffect::readConfig()
{
    m_on = m_shell->config()->group(QStringLiteral("Addons")).readEntry("Glassy", false);
    const QColor window = m_globals->config()->group(QStringLiteral("Colors:Window")).readEntry("BackgroundNormal", QColor(Qt::black));
    m_dark = window.lightness() < 128;
    const auto windows = effects->stackingOrder();
    for (EffectWindow *w : windows) {
        update(w);
    }
    effects->addRepaintFull();
}

void LiquidGlassEffect::added(EffectWindow *w)
{
    if (SurfaceInterface *surface = w->surface()) {
        m_blurChanged[w] = connect(surface, &SurfaceInterface::blurChanged, this, [this, w] {
            update(w);
        });
        update(w);
    }
}

void LiquidGlassEffect::removed(EffectWindow *w)
{
    // the window has let go of its surface by now
    disconnect(m_blurChanged.take(w));
    if (const auto it = m_windows.find(w); it != m_windows.end()) {
        effects->makeOpenGLContextCurrent();
        m_windows.erase(it);
    }
}

void LiquidGlassEffect::update(EffectWindow *w)
{
    SurfaceInterface *surface = w->surface();
    QList<QRect> rects;
    // a window with a title bar keeps its plain blur: the lens would cut it
    // in two under the title
    if (m_on && surface && surface->blur() && !w->isDesktop() && !w->decoration()) {
        const Region region = surface->blur()->region();
        const QRect contents = w->contentsRect().toRect();
        if (region.isEmpty()) {
            rects << contents;
        } else {
            const Region shape = region.translated(contents.topLeft()) & Rect(contents);
            for (const Rect &r : shape.rects()) {
                rects << QRect(r.x(), r.y(), r.width(), r.height());
            }
        }
    }
    const QList<Pane> panes = panesOf(rects);
    if (panes.isEmpty()) {
        if (const auto it = m_windows.find(w); it != m_windows.end()) {
            effects->makeOpenGLContextCurrent();
            m_windows.erase(it);
        }
        return;
    }
    Glass &glass = m_windows[w];
    glass.panes = panes;
    glass.bounds = QRect();
    for (const QRect &r : std::as_const(rects)) {
        glass.bounds |= r;
    }
    if (!glass.item) {
        glass.item = std::make_unique<BackgroundEffectItem>(w->windowItem());
        // what moves under the middle also shows, bent, at the edge
        glass.item->setPixelsToExpandRepaintsBelowOpaqueRegions(uint32_t(s_bend + s_edge));
    }
    glass.item->setEffectBoundingRect(RectF(QRectF(glass.bounds)));
}

void LiquidGlassEffect::prePaintScreen(ScreenPrePaintData &data, std::chrono::milliseconds presentTime)
{
    m_view = data.view;
    effects->prePaintScreen(data, presentTime);
}

void LiquidGlassEffect::drawWindow(const RenderTarget &renderTarget, const RenderViewport &viewport, EffectWindow *w, int mask,
                                   const Region &deviceRegion, WindowPaintData &data)
{
    drawGlass(renderTarget, viewport, w, mask, deviceRegion, data);
    effects->drawWindow(renderTarget, viewport, w, mask, deviceRegion, data);
}

void LiquidGlassEffect::drawGlass(const RenderTarget &renderTarget, const RenderViewport &viewport, EffectWindow *w, int mask,
                                  const Region &deviceRegion, const WindowPaintData &data)
{
    const auto it = m_windows.find(w);
    // where KWin does not blur there is no glass either
    if (it == m_windows.end() || !effects->isEffectActive(QStringLiteral("blur"))) {
        return;
    }
    const bool forced = w->data(WindowForceBlurRole).toBool();
    if (effects->activeFullScreenEffect() && !forced) {
        return;
    }
    const bool moved = data.xTranslation() || data.yTranslation() || data.xScale() != 1 || data.yScale() != 1
        || (mask & PAINT_WINDOW_TRANSFORMED);
    if (moved && !forced) {
        return;
    }

    Glass &glass = it->second;
    // the blur scales about the corner of its shape, and so does the glass
    const QPointF corner = QPointF(glass.bounds.topLeft()) + w->pos();
    const auto place = [&](const QRect &r) {
        const QPointF offset(r.topLeft() - glass.bounds.topLeft());
        return QRectF(corner.x() + offset.x() * data.xScale() + data.xTranslation(),
                      corner.y() + offset.y() * data.yScale() + data.yTranslation(),
                      r.width() * data.xScale(), r.height() * data.yScale());
    };
    const QRect bounds = place(glass.bounds).toRect();
    if (bounds.isEmpty()) {
        return;
    }
    const Rect logical(bounds);
    const Region dirty = viewport.mapFromDeviceCoordinatesContained(deviceRegion) & logical;
    if (dirty.isEmpty()) {
        return;
    }

    const GLenum format = renderTarget.texture() ? renderTarget.texture()->internalFormat() : GL_RGBA8;
    Behind &behind = glass.behind[m_view];
    if (!behind.texture || behind.texture->size() != bounds.size() || behind.texture->internalFormat() != format) {
        behind.framebuffer.reset();
        behind.texture = GLTexture::allocate(format, bounds.size());
        if (!behind.texture) {
            return;
        }
        behind.texture->setFilter(GL_LINEAR);
        behind.texture->setWrapMode(GL_CLAMP_TO_EDGE);
        behind.framebuffer = std::make_unique<GLFramebuffer>(behind.texture.get());
        if (!behind.framebuffer->valid()) {
            behind = Behind();
            return;
        }
    }
    for (const Rect &r : dirty.rects()) {
        behind.framebuffer->blitFromRenderTarget(renderTarget, viewport, r, r.translated(-bounds.topLeft()));
    }

    const float scale = viewport.scale();
    const QRectF device = snapToPixelGridF(scaledRect(QRectF(bounds), viewport.scale()));
    const QRectF target = snapToPixelGridF(viewport.mapToDeviceCoordinates(RectF(QRectF(bounds))));

    QList<QRectF> clips;
    if (deviceRegion == Region::infinite()) {
        clips << QRectF(QPointF(), device.size());
    } else {
        for (const Rect &r : deviceRegion.rects()) {
            clips << QRectF(r.x(), r.y(), r.width(), r.height()).translated(-target.topLeft());
        }
    }

    ShaderBinder binder(m_shader.get());
    QMatrix4x4 matrix = viewport.projectionMatrix();
    matrix.translate(device.x(), device.y());
    m_shader->setUniform(GLShader::Mat4Uniform::ModelViewProjectionMatrix, matrix);
    m_shader->setUniform("size", QVector2D(device.width(), device.height()));
    m_shader->setUniform("pixel", scale);
    m_shader->setUniform("dark", m_dark ? 1.0f : 0.0f);
    const float opacity = w->opacity() * data.opacity();
    // as the blur fades
    m_shader->setUniform("opacity", opacity * opacity);

    behind.texture->bind();
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
    for (const Pane &pane : std::as_const(glass.panes)) {
        const QRectF r = place(pane.box);
        const QRectF box((r.x() - bounds.x()) * scale, (r.y() - bounds.y()) * scale, r.width() * scale, r.height() * scale);
        QList<QVector2D> points;
        for (const QRectF &clip : std::as_const(clips)) {
            const QRectF c = clip & box;
            if (c.isEmpty()) {
                continue;
            }
            const QVector2D a(c.topLeft()), b(c.topRight()), e(c.bottomRight()), f(c.bottomLeft());
            points << a << e << f << a << b << e;
        }
        if (points.isEmpty()) {
            continue;
        }
        const float half = std::min(box.width(), box.height()) / 2;
        const float edge = std::min(s_edge * scale, half);
        m_shader->setUniform("box", QVector4D(box.center().x(), box.center().y(), box.width() / 2, box.height() / 2));
        m_shader->setUniform("radius", pane.radius * scale * float(data.xScale()));
        m_shader->setUniform("edge", edge);
        // never past the far side of a thin pane
        m_shader->setUniform("bend", std::min(s_bend * scale, half * 1.8f));

        GLVertexBuffer *vbo = GLVertexBuffer::streamingBuffer();
        vbo->reset();
        vbo->setAttribLayout(std::span(GLVertexBuffer::GLVertex2DLayout), sizeof(GLVertex2D));
        if (const auto map = vbo->map<GLVertex2D>(points.size())) {
            for (int i = 0; i < points.size(); ++i) {
                (*map)[i] = GLVertex2D{.position = points[i], .texcoord = points[i]};
            }
            vbo->unmap();
            vbo->bindArrays();
            vbo->draw(GL_TRIANGLES, 0, points.size());
            vbo->unbindArrays();
        }
    }
    glDisable(GL_BLEND);
    behind.texture->unbind();
}

} // namespace KWin
