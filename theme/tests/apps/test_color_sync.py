# SPDX-License-Identifier: GPL-3.0-or-later
# Tests for session/rift-color-sync: GTK 3/4 preferences and the icon theme
# follow the Light/Dark colour scheme; a user-picked GTK theme stays.
import configparser
import os
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "session", "rift-color-sync")


def run(tmp_path, scheme, files=None, system_scheme=None):
    cfg = tmp_path / "config"
    xdg = tmp_path / "xdg"
    cfg.mkdir(exist_ok=True)
    xdg.mkdir(exist_ok=True)
    for rel, text in (files or {}).items():
        p = cfg / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    if scheme is not None:
        (cfg / "kdeglobals").write_text("[General]\nColorScheme=%s\n" % scheme, encoding="utf-8")
    if system_scheme is not None:
        (xdg / "kdeglobals").write_text("[General]\nColorScheme=%s\n" % system_scheme, encoding="utf-8")
    env = {"HOME": str(tmp_path), "XDG_CONFIG_HOME": str(cfg), "XDG_CONFIG_DIRS": str(xdg),
           "PATH": "/usr/bin:/bin"}
    r = subprocess.run(["sh", SCRIPT], env=env, capture_output=True, text=True, check=True)
    assert r.stdout == "" and r.stderr == ""
    return cfg


def settings(path):
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.read(path, encoding="utf-8")
    return cp["Settings"]


@pytest.mark.parametrize("scheme, dark, icons", [
    ("RiftNight", "true", "Rift-Dark"),
    ("RiftDay", "false", "Rift"),
    ("RiftNightAccent", "true", "Rift-Dark"),
    ("RiftDayAccent", "false", "Rift"),
])
def test_gtk_follows_the_scheme(tmp_path, scheme, dark, icons):
    cfg = run(tmp_path, scheme)
    for v in ("3.0", "4.0"):
        s = settings(cfg / ("gtk-" + v) / "settings.ini")
        assert s["gtk-theme-name"] == "Breeze"
        assert s["gtk-application-prefer-dark-theme"] == dark
        assert s["gtk-icon-theme-name"] == icons


def test_existing_gtk_settings_are_updated_in_place(tmp_path):
    old = "[Settings]\ngtk-theme-name=Breeze\ngtk-application-prefer-dark-theme=true\ngtk-icon-theme-name=Raye Shade-Dark\ngtk-font-name=Inter 10\n"
    cfg = run(tmp_path, "RiftDay", {"gtk-3.0/settings.ini": old, "gtk-4.0/settings.ini": old})
    for v in ("3.0", "4.0"):
        text = (cfg / ("gtk-" + v) / "settings.ini").read_text()
        s = settings(cfg / ("gtk-" + v) / "settings.ini")
        assert s["gtk-font-name"] == "Inter 10"
        assert s["gtk-application-prefer-dark-theme"] == "false"
        assert s["gtk-icon-theme-name"] == "Rift"
        assert text.count("gtk-application-prefer-dark-theme=") == 1


def test_a_theme_the_user_picked_is_left_alone(tmp_path):
    adwaita = "[Settings]\ngtk-theme-name=Adwaita\ngtk-application-prefer-dark-theme=true\n"
    cfg = run(tmp_path, "RiftDay", {"gtk-3.0/settings.ini": adwaita, "gtk-4.0/settings.ini": adwaita})
    for v in ("3.0", "4.0"):
        assert (cfg / ("gtk-" + v) / "settings.ini").read_text() == adwaita


def test_user_scheme_wins_over_the_system_default(tmp_path):
    cfg = run(tmp_path, "RiftDay", system_scheme="RiftNight")
    assert settings(cfg / "gtk-3.0" / "settings.ini")["gtk-application-prefer-dark-theme"] == "false"


def test_system_default_is_used_without_a_user_scheme(tmp_path):
    cfg = run(tmp_path, None, system_scheme="RiftDay")
    s = settings(cfg / "gtk-4.0" / "settings.ini")
    assert s["gtk-application-prefer-dark-theme"] == "false"
    assert s["gtk-icon-theme-name"] == "Rift"


def test_look_and_feel_defaults_override_the_system_default(tmp_path):
    cfg = run(tmp_path, None, system_scheme="RiftNight",
              files={"kdedefaults/kdeglobals": "[General]\nColorScheme=RiftDay\n"})
    s = settings(cfg / "gtk-3.0" / "settings.ini")
    assert s["gtk-application-prefer-dark-theme"] == "false"
    assert s["gtk-icon-theme-name"] == "Rift"


def test_user_kdeglobals_scheme_wins_over_look_and_feel_defaults(tmp_path):
    cfg = run(tmp_path, "RiftNight", system_scheme="RiftDay",
              files={"kdedefaults/kdeglobals": "[General]\nColorScheme=RiftDay\n"})
    s = settings(cfg / "gtk-3.0" / "settings.ini")
    assert s["gtk-application-prefer-dark-theme"] == "true"
    assert s["gtk-icon-theme-name"] == "Rift-Dark"


def test_installed_and_wired_to_login_and_settings():
    install = open(os.path.join(ROOT, "debian", "rift-theme.install"), encoding="utf-8").read()
    assert "session/rift-color-sync usr/libexec" in install
    hook = open(os.path.join(ROOT, "config", "plasma-workspace", "env", "rift-apps-look.sh"), encoding="utf-8").read()
    assert "RIFT_COLOR_SYNC" in hook and "/usr/libexec/rift-color-sync" in hook
    app = open(os.path.join(ROOT, "..", "settings", "src", "backends", "appearance.cpp"), encoding="utf-8").read()
    assert "syncGtk" in app and "rift-color-sync" in app
