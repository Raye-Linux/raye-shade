# SPDX-License-Identifier: GPL-3.0-or-later
"""The Liquid Glass add-on ships its lens, and only shows it when it is on."""
import json
from pathlib import Path

TOP = Path(__file__).resolve().parents[2]
EFFECT = TOP / "kwin/liquidglass"


def test_the_lens_is_built_and_shipped():
    rules = (TOP / "debian/rules").read_text()
    trees = next(l for l in rules.splitlines() if l.startswith("RIFT_TREES :="))
    assert "kwin/liquidglass" in trees.split()
    lines = (TOP / "debian/rift-shell.install").read_text().splitlines()
    assert "usr/lib/*/qt6/plugins/kwin/effects/plugins/rift_liquidglass.so" in lines


def test_the_addon_is_the_switch():
    meta = json.loads((EFFECT / "metadata.json").read_text())
    assert "Id" not in meta["KPlugin"]
    # always loaded, asleep until riftshellrc [Addons] Glassy is on
    assert meta["KPlugin"]["EnabledByDefault"] is True
    code = (EFFECT / "liquidglass.cpp").read_text()
    assert 'readEntry("Glassy", false)' in code
    assert "return m_on &&" in code


def test_it_draws_between_the_blur_and_the_window():
    # KWin's blur asks for place 20
    assert "return 21;" in (EFFECT / "liquidglass.h").read_text()
