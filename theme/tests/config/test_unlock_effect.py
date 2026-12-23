# SPDX-License-Identifier: GPL-3.0-or-later
"""rift_unlock: the lock screen's black fades out, then taskbars slide in.

The effect runs in QML's JavaScript engine with a stand-in for KWin's
scripting API, as for rift_windows.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

TOP = Path(__file__).resolve().parents[2]
FX = TOP / "kwin/effects/rift_unlock"

HARNESS = r"""
import QtQuick
Item {
    Component.onCompleted: {
        const req = new XMLHttpRequest();
        req.open("GET", "file://%(js)s", false);
        req.send();
        let calls = [];
        const on = {};
        const signal = name => ({ connect: f => { on[name] = f; } });
        const win = (x, y, width, height, extra) => Object.assign({
            visible: true, dock: true, data: {}, geometry: { x, y, width, height },
            screen: { geometry: { x: 1920, y: 0, width: 1920, height: 1080 } },
            setData: function (role, v) { this.data[role] = v; } }, extra);
        const bottom = win(1920, 1032, 1920, 48);
        const effects = { windowClosed: signal("closed"), screenLockingChanged: signal("locking"),
            stackingOrder: [bottom, win(1920, 0, 1920, 48), win(1920, 0, 48, 1080), win(3792, 0, 48, 1080),
                            win(1920, 1032, 1920, 48, { visible: false }), win(2000, 90, 800, 600, { dock: false })] };
        new Function("effects", "effect", "Effect", "QEasingCurve", "animate", "animationTime", req.responseText)(
            effects, { animationEnded: signal("ended") },
            { Opacity: "opacity", Translation: "move", WindowForceBlurRole: 1, WindowForceBackgroundContrastRole: 2 },
            { InOutSine: 0, OutCubic: 1 },
            s => calls.push({ type: s.type, from: s.from, to: s.to, delay: s.delay, duration: s.duration }),
            ms => ms * %(factor)s);
        const out = {};
        on.closed(win(0, 0, 9, 9, { lockScreen: false }));
        out.other = calls; calls = [];
        on.closed(win(0, 0, 9, 9, { lockScreen: true }));
        out.lock = calls; calls = [];
        on.locking(true);
        out.locking = calls; calls = [];
        on.locking(false);
        out.docks = calls;
        out.blur = bottom.data[1] === true;
        on.ended(bottom);
        out.blurAfter = bottom.data[1];
        console.log("RESULT " + JSON.stringify(out));
        Qt.quit();
    }
}
"""


def run(tmp_path, factor=1):
    qml = shutil.which("qml6") or shutil.which("qml")
    if not qml:
        pytest.fail("qml6 is needed to run the effect")
    f = tmp_path / "fx.qml"
    f.write_text(HARNESS % {"js": FX / "contents/code/main.js", "factor": factor})
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QML_XHR_ALLOW_FILE_READ="1")
    p = subprocess.run([qml, str(f)], capture_output=True, text=True, env=env, timeout=60)
    m = re.search(r"RESULT (\{.*\})", p.stdout + p.stderr)
    assert m, p.stdout + p.stderr
    return json.loads(m.group(1))


def test_shipped_and_on():
    assert json.loads((FX / "metadata.json").read_text())["KPlugin"]["Id"] == "rift_unlock"
    assert "kwin/effects/rift_unlock usr/share" in (TOP / "debian/rift-theme.install").read_text()
    assert "rift_unlockEnabled=true" in (TOP / "config/kwinrc").read_text()


def test_black_fades_then_taskbars_slide_from_their_edge(tmp_path):
    r = run(tmp_path)
    assert r["other"] == [] and r["locking"] == []
    assert [(c["type"], c["from"], c["to"]) for c in r["lock"]] == [("opacity", 1, 0)]
    assert [(c["from"]["value1"], c["from"]["value2"]) for c in r["docks"]] == [(0, 48), (0, -48), (-48, 0), (48, 0)]
    assert all(c["type"] == "move" and c["delay"] >= r["lock"][0]["duration"] for c in r["docks"])
    assert r["blur"] and r["blurAfter"] is None


def test_animations_off(tmp_path):
    r = run(tmp_path, factor=0)
    assert r["lock"] == [] and r["docks"] == []
