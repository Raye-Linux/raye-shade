#include "cursorblur.h"

namespace KWin
{
KWIN_EFFECT_FACTORY_SUPPORTED(CursorBlurEffect, "metadata.json", return CursorBlurEffect::supported();)
}

#include "main.moc"
