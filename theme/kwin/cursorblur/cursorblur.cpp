#include "cursorblur.h"

#include <core/colorspace.h>
#include <core/rendertarget.h>
#include <core/renderviewport.h>
#include <effect/effecthandler.h>
#include <opengl/eglcontext.h>
#include <opengl/glutils.h>

#include <KConfigGroup>
#include <KSharedConfig>
#include <QMatrix4x4>
#include <cmath>

namespace KWin
{

// how solid the streak is beside the pointer: 1 - exp(-s_strength)
static constexpr float s_strength = 2.4;

struct StampVertex
{
    QVector2D position;
    QVector3D texcoord; // and the weight
};
static constexpr std::array s_layout{
    GLVertexAttrib{.attributeIndex = VA_Position, .componentCount = 2, .type = GL_FLOAT, .relativeOffset = offsetof(StampVertex, position)},
    GLVertexAttrib{.attributeIndex = VA_TexCoord, .componentCount = 3, .type = GL_FLOAT, .relativeOffset = offsetof(StampVertex, texcoord)},
};

static const char s_vertex[] = R"(
uniform mat4 modelViewProjectionMatrix;
IN vec4 position;
IN vec4 texcoord;
OUT vec3 place;

void main()
{
    place = texcoord.xyz;
    gl_Position = modelViewProjectionMatrix * position;
}
)";

static const char s_fragment[] = R"(
uniform sampler2D sampler;
IN vec3 place;

void main()
{
    fragColor = TEXTURE(sampler, place.xy) * place.z;
}
)";

static std::unique_ptr<GLShader> makeShader()
{
    const auto context = EglContext::currentContext();
    const bool core = context->glslVersion() >= (context->isOpenGLES() ? Version(3, 0) : Version(1, 40));
    const QByteArray head = core ? QByteArrayLiteral("#version 140\n#define IN in\n#define TEXTURE texture\n") : QByteArrayLiteral("#define TEXTURE texture2D\n");
    return ShaderManager::instance()->generateCustomShader(
        ShaderTrait::MapTexture,
        head + (core ? "#define OUT out\n" : "#define IN attribute\n#define OUT varying\n") + s_vertex,
        head + (core ? "out vec4 fragColor;\n" : "#define IN varying\n#define fragColor gl_FragColor\n") + s_fragment);
}

template<typename Vertex, size_t N>
static void drawTriangles(const QList<Vertex> &vertices, const std::array<GLVertexAttrib, N> &layout)
{
    GLVertexBuffer *vbo = GLVertexBuffer::streamingBuffer();
    vbo->reset();
    vbo->setAttribLayout(std::span(layout), sizeof(Vertex));
    if (const auto map = vbo->map<Vertex>(vertices.size())) {
        std::copy(vertices.begin(), vertices.end(), map->begin());
        vbo->unmap();
        vbo->bindArrays();
        vbo->draw(GL_TRIANGLES, 0, vertices.size());
        vbo->unbindArrays();
    }
}

// shaken, the pointer is hidden too, but only to be drawn bigger
static bool pointerHidden()
{
    return effects->isCursorHidden() && !effects->isEffectActive(QStringLiteral("shakecursor"));
}

CursorBlurEffect::CursorBlurEffect()
    : m_shell(KConfigWatcher::create(KSharedConfig::openConfig(QStringLiteral("riftshellrc"))))
    , m_shader(makeShader())
{
    connect(m_shell.data(), &KConfigWatcher::configChanged, this, &CursorBlurEffect::readConfig);
    readConfig();
}

CursorBlurEffect::~CursorBlurEffect()
{
    effects->makeOpenGLContextCurrent();
    m_streakBuffer.reset();
    m_streak.reset();
    m_pointer.reset();
    m_shader.reset();
}

bool CursorBlurEffect::supported()
{
    return effects->isOpenGLCompositing();
}

bool CursorBlurEffect::isActive() const
{
    return m_on && !m_trail.isEmpty() && !effects->isScreenLocked();
}

void CursorBlurEffect::readConfig()
{
    const bool on = m_shell->config()->group(QStringLiteral("Addons")).readEntry("CursorMotionBlur", false)
        && m_shader && m_shader->isValid();
    if (on == m_on) {
        return;
    }
    m_on = on;
    // switched off, the pointer is not even followed
    if (on) {
        connect(effects, &EffectsHandler::mouseChanged, this, &CursorBlurEffect::moved);
        connect(effects, &EffectsHandler::cursorShapeChanged, this, [this] {
            m_pointerChanged = true;
        });
        m_pointerChanged = true;
    } else {
        disconnect(effects, nullptr, this, nullptr);
        m_trail.clear();
        repaint();
    }
}

void CursorBlurEffect::moved(const QPointF &pos, const QPointF &oldpos)
{
    if (effects->isScreenLocked() || pointerHidden()) {
        m_trail.clear();
        repaint();
        return;
    }
    m_trail.move(oldpos, pos, std::chrono::steady_clock::now());
    repaint();
}

void CursorBlurEffect::repaint()
{
    // where the streak was, and where it is now
    const QRectF before = m_painted;
    m_painted = QRectF();
    if (!m_trail.isEmpty()) {
        m_painted = m_trail.bounds().adjusted(-m_hotspot.x(), -m_hotspot.y(), m_pointerSize.width() - m_hotspot.x(),
                                              m_pointerSize.height() - m_hotspot.y())
                        .adjusted(-1, -1, 1, 1);
    }
    const QRectF both = before | m_painted;
    if (!both.isEmpty()) {
        effects->addRepaint(both);
    }
}

void CursorBlurEffect::loadPointer()
{
    m_pointerChanged = false;
    const PlatformCursorImage cursor = effects->cursorImage();
    m_pointer.reset();
    if (cursor.isNull()) {
        return;
    }
    const QImage image = cursor.image();
    m_pointer = GLTexture::upload(image.convertToFormat(QImage::Format_ARGB32_Premultiplied));
    if (m_pointer) {
        m_pointer->setFilter(GL_LINEAR);
        m_pointer->setWrapMode(GL_CLAMP_TO_EDGE);
    }
    m_pointerSize = image.deviceIndependentSize();
    m_hotspot = cursor.hotSpot();
}

bool CursorBlurEffect::reserve(const QSize &size)
{
    if (m_streak && m_streak->width() >= size.width() && m_streak->height() >= size.height()) {
        return true;
    }
    // in steps: the streak changes size at every frame
    const QSize room((size.width() + 255) / 256 * 256, (size.height() + 255) / 256 * 256);
    for (const GLenum format : {GL_RGBA16F, GL_RGBA8}) {
        m_streakBuffer.reset();
        m_streak = GLTexture::allocate(format, room);
        if (!m_streak) {
            continue;
        }
        m_streak->setFilter(GL_NEAREST);
        m_streak->setWrapMode(GL_CLAMP_TO_EDGE);
        m_streakBuffer = std::make_unique<GLFramebuffer>(m_streak.get());
        if (m_streakBuffer->valid()) {
            return true;
        }
    }
    m_streakBuffer.reset();
    m_streak.reset();
    return false;
}

void CursorBlurEffect::prePaintScreen(ScreenPrePaintData &data, std::chrono::milliseconds presentTime)
{
    m_trail.prune(std::chrono::steady_clock::now());
    effects->prePaintScreen(data, presentTime);
}

void CursorBlurEffect::paintScreen(const RenderTarget &renderTarget, const RenderViewport &viewport, int mask,
                                   const Region &deviceRegion, LogicalOutput *screen)
{
    effects->paintScreen(renderTarget, viewport, mask, deviceRegion, screen);
    // the pointer itself is drawn later, sharp, over its streak
    if (m_trail.isEmpty() || pointerHidden()) {
        return;
    }
    if (m_pointerChanged) {
        loadPointer();
    }
    if (!m_pointer || m_pointerSize.isEmpty()) {
        return;
    }
    double spacing = 1;
    const QList<Trail::Stamp> stamps = m_trail.stamps(std::chrono::steady_clock::now(), &spacing);
    if (stamps.isEmpty()) {
        return;
    }

    const double scale = viewport.scale();
    const QRectF streak = m_trail.bounds().adjusted(-m_hotspot.x(), -m_hotspot.y(), m_pointerSize.width() - m_hotspot.x(),
                                                    m_pointerSize.height() - m_hotspot.y());
    const QRectF view = viewport.renderRect();
    const auto pixels = [scale](const QRectF &r) {
        return QRectF(r.topLeft() * scale, r.size() * scale).toAlignedRect();
    };
    const QRect box = pixels(streak) & pixels(view);
    if (box.isEmpty() || !reserve(box.size())) {
        return;
    }

    QList<StampVertex> vertices;
    vertices.reserve(stamps.size() * 6);
    const float share = s_strength * spacing / std::min(m_pointerSize.width(), m_pointerSize.height());
    const QSizeF size = m_pointerSize * scale;
    for (const Trail::Stamp &stamp : stamps) {
        const QPointF at = (stamp.pos - m_hotspot) * scale - QPointF(box.topLeft());
        const float l = at.x(), t = at.y(), r = l + size.width(), b = t + size.height();
        const float w = std::min(1.0f, share * stamp.weight);
        const StampVertex tl{{l, t}, {0, 0, w}}, tr{{r, t}, {1, 0, w}}, br{{r, b}, {1, 1, w}}, bl{{l, b}, {0, 1, w}};
        vertices << tl << bl << br << tl << tr << br;
    }

    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);

    GLFramebuffer::pushFramebuffer(m_streakBuffer.get());
    glClearColor(0, 0, 0, 0);
    glClear(GL_COLOR_BUFFER_BIT);
    {
        // row 0 of the texture is the top of the streak
        QMatrix4x4 matrix;
        matrix.ortho(0, m_streak->width(), 0, m_streak->height(), -1, 1);
        ShaderBinder binder(m_shader.get());
        m_shader->setUniform(GLShader::Mat4Uniform::ModelViewProjectionMatrix, matrix);
        m_pointer->bind();
        drawTriangles(vertices, s_layout);
        m_pointer->unbind();
    }
    GLFramebuffer::popFramebuffer();

    {
        ShaderBinder binder(ShaderTrait::MapTexture | ShaderTrait::TransformColorspace);
        binder.shader()->setUniform(GLShader::Mat4Uniform::ModelViewProjectionMatrix, viewport.projectionMatrix());
        binder.shader()->setColorspaceUniforms(ColorDescription::sRGB, renderTarget.colorDescription(), RenderingIntent::Perceptual);
        const float l = box.x(), t = box.y(), r = l + box.width(), b = t + box.height();
        const float u = float(box.width()) / m_streak->width(), v = float(box.height()) / m_streak->height();
        const GLVertex2D tl{{l, t}, {0, 0}}, tr{{r, t}, {u, 0}}, br{{r, b}, {u, v}}, bl{{l, b}, {0, v}};
        m_streak->bind();
        drawTriangles(QList<GLVertex2D>{tl, bl, br, tl, tr, br}, GLVertexBuffer::GLVertex2DLayout);
        m_streak->unbind();
    }
    glDisable(GL_BLEND);
}

void CursorBlurEffect::postPaintScreen()
{
    // until the streak has faded away
    repaint();
    if (m_trail.isEmpty()) {
        m_streakBuffer.reset();
        m_streak.reset();
    }
    effects->postPaintScreen();
}

} // namespace KWin
