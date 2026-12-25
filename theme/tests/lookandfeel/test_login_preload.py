# The preload service that warms the shared, non-sensitive visual pieces
# (sign-in screen, splash, shell QML, wallpapers, fonts) before SDDM shows
# the login screen. It has to ship, run before the display manager, stay
# unable to read account data, and be reached by the package build's tests.

import configparser
import os
import re
import stat
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UNIT = os.path.join(ROOT, "config", "systemd", "system", "rift-preload.service")
SCRIPT = os.path.join(ROOT, "session", "rift-preload")
INSTALL = os.path.join(ROOT, "debian", "rift-theme.install")
LINKS = os.path.join(ROOT, "debian", "rift-theme.links")
RULES = os.path.join(ROOT, "debian", "rules")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def unit():
    cp = configparser.ConfigParser(interpolation=None, strict=True)
    cp.read_string(read(UNIT))
    return cp


def test_unit_runs_before_the_sign_in_screen():
    cp = unit()
    assert cp["Unit"]["Before"].split() == ["display-manager.service"]
    assert "local-fs.target" in cp["Unit"]["After"].split()
    assert cp["Unit"]["ConditionPathExists"] == "/usr/libexec/rift-preload"
    assert cp["Service"]["Type"] == "oneshot"
    assert cp["Service"]["ExecStart"] == "/usr/libexec/rift-preload"
    assert "display-manager.service" in cp["Install"]["WantedBy"].split()


def test_unit_cannot_read_account_data():
    cp = unit()
    assert cp["Service"]["ProtectHome"] == "yes"
    assert cp["Service"]["ProtectSystem"] == "strict"
    assert cp["Service"]["NoNewPrivileges"] == "yes"
    assert cp["Service"]["PrivateTmp"] == "yes"


def test_unit_and_script_ship_in_rift_theme():
    out = subprocess.run(["sh", os.path.join("debian", "rift-theme.install")],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    lines = out.stdout.splitlines()
    assert "config/systemd/system/rift-preload.service usr/lib/systemd/system" in lines
    assert "session/rift-preload usr/libexec" in lines


def test_unit_is_enabled_for_the_display_manager():
    link = ("usr/lib/systemd/system/rift-preload.service "
            "usr/lib/systemd/system/display-manager.service.wants/rift-preload.service")
    assert link in read(LINKS).splitlines()


def test_script_is_executable_and_always_succeeds():
    assert os.stat(SCRIPT).st_mode & stat.S_IXUSR
    text = read(SCRIPT)
    assert text.rstrip().endswith("exit 0")
    # No account or host configuration paths in the code (comments may say
    # why they are not read).
    code = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    for word in ("HOME", "/home", "/root", "/etc", "/var", "XDG_"):
        assert word not in code, word


def test_script_names_the_shared_visual_components():
    text = read(SCRIPT)
    for piece in ("/usr/share/sddm/themes/rift",
                  "/qt6/qml/org/rift/signin",
                  "/plasma/look-and-feel",
                  "/usr/share/rift/signin",
                  "Rift/contents/images/3840x2160.png",
                  "Rift-Lumen/contents/images/3840x2160.png",
                  "/usr/share/plasma/wallpapers/org.rift.animated",
                  "/usr/share/rift/wallpapers/motion",
                  "*.mp4",
                  "rift-eye.png",
                  "opentype/inter",
                  "InterDisplay"):
        assert piece in text, piece
    # The paths name files that exist in this tree.
    for rel in ("sddm/rift/Main.qml",
                "signin/org/rift/signin/Backdrop.qml",
                "lookandfeel/org.rift.night.desktop/contents/splash/Splash.qml",
                "wallpaper/Rift/contents/images/3840x2160.png",
                "wallpaper/Rift-Lumen/contents/images/3840x2160.png",
                "wallpaper-animated/motion/sombre_rapide_4K.mp4",
                "wallpaper-animated/motion/clair_rapide_4K.mp4",
                "assets/logo/rift-eye.png"):
        assert os.path.isfile(os.path.join(ROOT, rel)), rel


def test_package_build_runs_the_preload_test():
    rules = read(RULES)
    block = rules[rules.index("override_dh_auto_test:"):rules.index("override_dh_auto_install:")]
    assert "\tsh session/tests/test-preload.sh" in block


def test_preload_test_exists():
    assert os.path.isfile(os.path.join(ROOT, "session", "tests", "test-preload.sh"))
