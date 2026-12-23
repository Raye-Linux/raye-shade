/*
    Unlocking: the lock screen ends on black (lockscreen/LockUi.qml). That
    black fades into the desktop, then the taskbar slides in from its edge.

    SPDX-License-Identifier: GPL-3.0-or-later
*/

"use strict";

const FADE_MS = 400;
const TASKBAR_DELAY_MS = 700;
const TASKBAR_MS = 300;

// how far out of the screen a taskbar starts, from the edge it sits on
function offscreen(dock, screen) {
    const g = dock.geometry;
    if (g.width >= g.height) {
        const top = g.y + g.height / 2 < screen.y + screen.height / 2;
        return { value1: 0, value2: top ? -g.height : g.height };
    }
    const left = g.x + g.width / 2 < screen.x + screen.width / 2;
    return { value1: left ? -g.width : g.width, value2: 0 };
}

effects.windowClosed.connect(window => {
    const duration = animationTime(FADE_MS);
    if (!window.lockScreen || duration < 2) {
        return;
    }
    animate({
        window: window,
        duration: duration,
        type: Effect.Opacity,
        curve: QEasingCurve.InOutSine,
        from: 1,
        to: 0
    });
});

effects.screenLockingChanged.connect(locked => {
    const duration = animationTime(TASKBAR_MS);
    if (locked || duration < 2) {
        return;
    }
    for (const window of effects.stackingOrder) {
        if (!window.dock || !window.visible) {
            continue;
        }
        // KWin drops the blur of a window it moves, unless told to keep it
        window.setData(Effect.WindowForceBlurRole, true);
        window.setData(Effect.WindowForceBackgroundContrastRole, true);
        animate({
            window: window,
            duration: duration,
            delay: animationTime(TASKBAR_DELAY_MS),
            type: Effect.Translation,
            curve: QEasingCurve.OutCubic,
            from: offscreen(window, window.screen.geometry),
            to: { value1: 0, value2: 0 }
        });
    }
});

effect.animationEnded.connect(window => {
    window.setData(Effect.WindowForceBlurRole, null);
    window.setData(Effect.WindowForceBackgroundContrastRole, null);
});
