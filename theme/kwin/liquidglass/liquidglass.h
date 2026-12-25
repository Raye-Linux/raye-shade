#pragma once

#include "panes.h"

#include <effect/effect.h>

#include <KConfigWatcher>
#include <QHash>
#include <memory>
#include <unordered_map>

namespace KWin
{
class BackgroundEffectItem;
class GLFramebuffer;
class GLShader;
class GLTexture;

class LiquidGlassEffect : public Effect
{
    Q_OBJECT
public:
    LiquidGlassEffect();
    ~LiquidGlassEffect() override;

    void prePaintScreen(ScreenPrePaintData &data, std::chrono::milliseconds presentTime) override;
    void drawWindow(const RenderTarget &renderTarget, const RenderViewport &viewport, EffectWindow *w, int mask,
                    const Region &deviceRegion, WindowPaintData &data) override;
    bool isActive() const override;
    // right after the blur (20): between it and the window
    int requestedEffectChainPosition() const override
    {
        return 21;
    }

    static bool supported();

private:
    // what is behind a window, blurred, kept per screen: a frame repaints
    // only a part of it, and the lens looks beyond that part
    struct Behind
    {
        std::unique_ptr<GLTexture> texture;
        std::unique_ptr<GLFramebuffer> framebuffer;
    };
    struct Glass
    {
        QRect bounds;
        QList<Pane> panes;
        std::unique_ptr<BackgroundEffectItem> item;
        std::unordered_map<RenderView *, Behind> behind;
    };

    void readConfig();
    void added(EffectWindow *w);
    void removed(EffectWindow *w);
    void update(EffectWindow *w);
    void drawGlass(const RenderTarget &renderTarget, const RenderViewport &viewport, EffectWindow *w, int mask,
                   const Region &deviceRegion, const WindowPaintData &data);

    KConfigWatcher::Ptr m_shell;
    KConfigWatcher::Ptr m_globals;
    std::unique_ptr<GLShader> m_shader;
    std::unordered_map<EffectWindow *, Glass> m_windows;
    QHash<EffectWindow *, QMetaObject::Connection> m_blurChanged;
    RenderView *m_view = nullptr;
    bool m_on = false;
    bool m_dark = true;
};

} // namespace KWin
