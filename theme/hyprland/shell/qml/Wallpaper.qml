// The picture behind the windows, one per screen, on the background layer.
import QtQuick
import QtQuick.Window
import org.kde.layershell as LayerShell
import org.rift.hypr
import org.rift.shell

Window {
    id: wall

    property int screenIndex: 0
    readonly property size pixels: Qt.size(width * Screen.devicePixelRatio, height * Screen.devicePixelRatio)
    // the picture or colour picked for the Plasma desktop, else Rift's own
    readonly property var picked: (Views.backgroundRevision, Views.background(screenIndex, pixels))

    // Desktop entry: the picture settles from a slight zoom while fading in
    // from the shell colour. Geometry, layer-shell anchors and screen mapping
    // stay fixed; reduced motion shows the desktop at rest at once.
    readonly property bool motionEnabled: ShellSettings.desktopEntryAnimations
        && ShellTokens.durationSlow > 0
    property bool revealed: !motionEnabled

    // turning the add-on off while the desktop is up settles it at once
    onMotionEnabledChanged: if (!motionEnabled) revealed = true

    function revealWhenReady() {
        if (!motionEnabled || revealed)
            return
        if (picked.color !== undefined || picture.status === Image.Ready || picture.status === Image.Error)
            revealed = true
    }

    width: screen ? screen.width : 1280
    height: screen ? screen.height : 800
    color: "#0c0c0c"
    flags: Qt.FramelessWindowHint
    visible: true

    LayerShell.Window.scope: "rift-wallpaper"
    // layer-shell-qt places the surface on the screen under the window's
    // position: `screen` alone (and LayerShell.Window.screen, which takes a
    // QScreen, not QML's screen info) left every taskbar on the first screen
    x: screen ? screen.virtualX : 0
    y: screen ? screen.virtualY : 0
    LayerShell.Window.layer: LayerShell.Window.LayerBackground
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                               | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    // under the taskbar too
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone

    // A colour wallpaper fades in from the shell colour too.
    Rectangle {
        anchors.fill: parent
        color: wall.picked.color !== undefined ? wall.picked.color : "transparent"
        visible: wall.picked.color !== undefined
        opacity: wall.revealed ? 1 : 0
        Behavior on opacity {
            enabled: wall.motionEnabled
            NumberAnimation { duration: ShellTokens.durationSlow; easing: Motion.entrance }
        }
    }

    Image {
        id: picture
        objectName: "wallpaperPicture"
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: false
        smooth: true
        visible: wall.picked.color === undefined
        sourceSize: wall.pixels
        source: wall.picked.source !== undefined ? wall.picked.source : Views.wallpaper(wall.pixels)

        // start a little closer in and fade from the background, settling to
        // the exact full-screen picture with no overshoot
        readonly property bool reduced: !wall.motionEnabled
        transformOrigin: Item.Center
        scale: wall.revealed ? 1 : 1.06
        opacity: wall.revealed ? 1 : 0
        Behavior on scale {
            enabled: !picture.reduced
            NumberAnimation { duration: ShellTokens.durationSlow; easing: Motion.entrance }
        }
        Behavior on opacity {
            enabled: !picture.reduced
            NumberAnimation { duration: ShellTokens.durationSlow; easing: Motion.entrance }
        }
        onStatusChanged: if (status === Image.Ready || status === Image.Error) wall.revealWhenReady()
    }

    Component.onCompleted: revealWhenReady()
}
