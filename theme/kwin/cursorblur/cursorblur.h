#pragma once

#include "trail.h"

#include <effect/effect.h>

#include <KConfigWatcher>
#include <memory>

namespace KWin
{
class GLFramebuffer;
class GLShader;
class GLTexture;

class CursorBlurEffect : public Effect
{
    Q_OBJECT
public:
    CursorBlurEffect();
    ~CursorBlurEffect() override;

    void prePaintScreen(ScreenPrePaintData &data, std::chrono::milliseconds presentTime) override;
    void paintScreen(const RenderTarget &renderTarget, const RenderViewport &viewport, int mask, const Region &deviceRegion,
                     LogicalOutput *screen) override;
    void postPaintScreen() override;
    bool isActive() const override;

    static bool supported();

private:
    void readConfig();
    void moved(const QPointF &pos, const QPointF &oldpos);
    void repaint();
    void loadPointer();
    // room for the streak, in device pixels
    bool reserve(const QSize &size);

    KConfigWatcher::Ptr m_shell;
    std::unique_ptr<GLShader> m_shader;
    // the streak is put together here, finer than the screen's 8 bits
    std::unique_ptr<GLTexture> m_streak;
    std::unique_ptr<GLFramebuffer> m_streakBuffer;
    std::unique_ptr<GLTexture> m_pointer;
    QSizeF m_pointerSize;
    QPointF m_hotspot;
    QRectF m_painted;
    Trail m_trail;
    bool m_pointerChanged = true;
    bool m_on = false;
};

} // namespace KWin
