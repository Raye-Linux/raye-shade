# SPDX-License-Identifier: GPL-3.0-or-later
"""The Motion blur cursor add-on ships its effect, and only shows it when it is on."""
import json
from pathlib import Path

TOP = Path(__file__).resolve().parents[2]
EFFECT = TOP / "kwin/cursorblur"


def test_the_effect_is_built_and_shipped():
    rules = (TOP / "debian/rules").read_text()
    trees = next(l for l in rules.splitlines() if l.startswith("RIFT_TREES :="))
    assert "kwin/cursorblur" in trees.split()
    lines = (TOP / "debian/rift-shell.install").read_text().splitlines()
    assert "usr/lib/*/qt6/plugins/kwin/effects/plugins/rift_cursorblur.so" in lines


def test_the_addon_is_the_switch():
    meta = json.loads((EFFECT / "metadata.json").read_text())
    assert "Id" not in meta["KPlugin"]
    # always loaded, asleep until riftshellrc [Addons] CursorMotionBlur is on
    assert meta["KPlugin"]["EnabledByDefault"] is True
    code = (EFFECT / "cursorblur.cpp").read_text()
    assert 'readEntry("CursorMotionBlur", false)' in code
    assert "return m_on &&" in code
