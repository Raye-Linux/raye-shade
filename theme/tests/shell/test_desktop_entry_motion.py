"""Desktop entry motion: the background reveal and the taskbar appearance.

The desktop (Hyprland shell) fades its wallpaper in from a slight zoom once,
then reveals the taskbar with opacity and a thickness-axis scale anchored to
the screen edge. The taskbar's window geometry, layer-shell anchors, bar y,
size and layout stay untouched so its bottom edge never leaves the screen
edge (no floating dock, no upward slide, no gap underneath). Every timing and
easing comes from the shared ShellTokens / Motion tokens and collapses to an
instant final state with reduced motion.
"""
import os
import re
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HYPR = ("hyprland", "shell", "qml")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def test_wallpaper_reveals_subtly_and_keeps_its_layer_geometry():
    text = read(*(HYPR + ("Wallpaper.qml",)))
    assert "import org.rift.shell" in text
    # per-screen layer-shell placement is unchanged
    assert "    x: screen ? screen.virtualX : 0" in text
    assert "    y: screen ? screen.virtualY : 0" in text
    assert "LayerShell.Window.screen:" not in text
    assert "LayerShell.Window.layer: LayerShell.Window.LayerBackground" in text
    assert "LayerShell.Window.exclusionZone: -1" in text
    image = text[text.index("    Image {"):text.index("    Component.onCompleted")]
    assert 'objectName: "wallpaperPicture"' in image
    assert "fillMode: Image.PreserveAspectCrop" in image
    assert "sourceSize: wall.pixels" in image
    assert "readonly property bool reduced: !wall.motionEnabled" in image
    assert "scale: wall.revealed ? 1 : 1.06" in image
    assert "opacity: wall.revealed ? 1 : 0" in image
    assert image.count("duration: ShellTokens.durationSlow; easing: Motion.entrance") == 2
    assert image.count("enabled: !picture.reduced") == 2
    assert "readonly property bool motionEnabled: ShellSettings.desktopEntryAnimations" in text
    assert "&& ShellTokens.durationSlow > 0" in text
    assert "property bool revealed: !motionEnabled" in text
    assert "onMotionEnabledChanged: if (!motionEnabled) revealed = true" in text
    assert image.count("width:") == 0 and "width: screen ? screen.width" in text
    # reveal starts only once the picture is actually decodable
    assert "picture.status === Image.Ready" in text
    assert "Component.onCompleted: revealWhenReady()" in text
    # a colour wallpaper gets the same fade-in
    assert "color: wall.picked.color !== undefined ? wall.picked.color : \"transparent\"" in text


def test_taskbar_appears_with_opacity_and_bottom_anchored_reveal():
    text = read(*(HYPR + ("Panel.qml",)))
    assert "    x: screen ? screen.virtualX : 0" in text
    assert "    y: screen ? screen.virtualY : 0" in text
    assert "LayerShell.Window.screen:" not in text
    # motion properties are declared on the panel window
    assert "readonly property bool motionEnabled: ShellSettings.desktopEntryAnimations" in text
    assert "&& ShellTokens.durationNormal > 0 && ShellTokens.durationFast > 0 && ShellTokens.durationSlow > 0" in text
    assert "property real appear: motionEnabled ? 0 : 1" in text
    assert "onMotionEnabledChanged: {" in text
    assert "appearTimer.stop()" in text and "appearAnimation.stop()" in text
    assert "readonly property int appearDelay: ShellTokens.durationSlow + ShellTokens.durationFaster" in text
    assert "Component.onCompleted: if (panel.motionEnabled) appearTimer.restart()" in text
    # window geometry and layer-shell anchors are preserved; only thickness varies for auto-hide
    assert "    width: vertical ? thickness : (screen ? screen.width : 1280)" in text
    assert "    height: vertical ? (screen ? screen.height : 800) : thickness" in text
    assert "LayerShell.Window.exclusionZone: Logic.exclusiveZone(ShellTokens.taskbarHeight, ShellSettings.autoHide)" in text
    bar = text[text.index('        objectName: "panelBar"'):text.index("        // the acrylic:")]
    # the bar keeps its size and edge placement: bottom y is fixed to the window bottom
    assert "width: panel.vertical ? ShellTokens.taskbarHeight : parent.width" in bar
    assert "height: panel.vertical ? parent.height : ShellTokens.taskbarHeight" in bar
    assert "x: panel.edge === \"right\" ? parent.width - width : 0" in bar
    assert "y: panel.edge === \"bottom\" ? parent.height - height : 0" in bar
    # no upward slide or offset: only opacity and an edge-anchored thickness scale
    assert "Translate" not in bar
    assert "opacity: (panel.hidden ? 0.01 : 1) * panel.appear" in bar
    assert "enabled: panel.appear >= 1" in bar
    assert "origin.x: panel.edge === \"right\" ? bar.width : 0" in bar
    assert "origin.y: panel.edge === \"bottom\" ? bar.height : 0" in bar
    assert "xScale: panel.vertical ? 0.92 + 0.08 * panel.appear : 1" in bar
    assert "yScale: panel.vertical ? 1 : 0.92 + 0.08 * panel.appear" in bar
    # the reveal animation uses the shared normal duration and entrance curve
    anim = text[text.index("    NumberAnimation {"):text.index("    Component.onCompleted")]
    assert 'target: panel' in anim and 'property: "appear"' in anim
    assert "to: 1" in anim
    assert "duration: panel.motionEnabled ? ShellTokens.durationNormal : 0" in anim
    assert "easing: Motion.entrance" in anim
    assert "interval: panel.motionEnabled ? panel.appearDelay : 0" in text


def test_motion_tokens_go_to_zero_with_animations_off():
    tokens = read("qml", "org", "rift", "ui", "Tokens.qml")
    assert "readonly property bool animationsOff: Kirigami.Units.longDuration <= 1" in tokens
    for name in ("durationFaster", "durationFast", "durationNormal", "durationSlow"):
        assert re.search(r"readonly property int %s: animationsOff \? 0 :" % name, tokens), name
    shell = read("shell", "lib", "qml", "ShellTokens.qml")
    for name in ("durationFaster", "durationFast", "durationNormal", "durationSlow"):
        assert re.search(r"readonly property int %s: Tokens\.%s" % (name, name), shell), name


def test_addons_switches_default_on_and_gate_both_features():
    rc = read("shell", "lib", "riftshellrc")
    assert "[Addons]" in rc
    assert "DesktopIconOutline=true" in rc
    assert "DesktopEntryAnimations=true" in rc
    # the moving wallpaper is opt-in, safe and predictable
    assert "AnimatedWallpaper=false" in rc
    header = read("shell", "lib", "src", "shellsettings.h")
    assert "Q_PROPERTY(bool desktopIconOutline READ desktopIconOutline NOTIFY addonsChanged)" in header
    assert "Q_PROPERTY(bool desktopEntryAnimations READ desktopEntryAnimations NOTIFY addonsChanged)" in header
    assert "Q_PROPERTY(bool animatedWallpaper READ animatedWallpaper NOTIFY addonsChanged)" in header
    cpp = read("shell", "lib", "src", "shellsettings.cpp")
    assert '{"Addons", "DesktopIconOutline", Kind::Bool, "true"}' in cpp
    assert '{"Addons", "DesktopEntryAnimations", Kind::Bool, "true"}' in cpp
    assert '{"Addons", "AnimatedWallpaper", Kind::Bool, "false"}' in cpp
    assert "Q_EMIT addonsChanged();" in cpp
    patch = (Path(ROOT).parent / "desktop" / "patches" / "plasma-desktop"
             / "0007-desktop-icon-placement-outline-follows-the-grid.patch").read_text(encoding="utf-8")
    assert "import org.rift.shell" in patch
    assert "ShellSettings.desktopIconOutline" in patch
    # the placement guide is a neutral 9 x 9 grid, not a blue filled square
    assert "desktopIconPlacementGrid" in patch
    assert "const columns = 9;" in patch
    assert "const rows = 9;" in patch
    assert "destination-in" in patch
    assert "Kirigami.Theme.textColor" in patch
    assert "Qt.rgba(0.10, 0.48, 0.98" not in patch
    assert "placementIndicator" not in patch
