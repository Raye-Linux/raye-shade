// SPDX-License-Identifier: GPL-3.0-or-later
// The Glassy add-on: the wallpaper behind frosted glass, with a clear pane
// in the middle so the logo stays sharp. The frost is drawn at a quarter of
// the size: it is blurred anyway, and a moving 4K wallpaper stays cheap.
import QtQuick
import QtQuick.Effects

Item {
    id: glass

    property Item picture: null
    readonly property real paneWidth: Math.round(Math.min(width, height * 1.6) * 0.46)
    readonly property real paneHeight: Math.round(paneWidth * 0.62)
    readonly property real paneRadius: Math.round(paneHeight * 0.12)

    Item {
        id: small
        width: glass.width / 4
        height: glass.height / 4
        scale: 4
        transformOrigin: Item.TopLeft

        ShaderEffectSource {
            id: copy
            anchors.fill: parent
            sourceItem: glass.picture
            // smoothed on the way down, or thin bright lines leave steps
            textureSize: Qt.size(glass.width / 2, glass.height / 2)
            mipmap: true
            visible: false
        }
        Item {
            id: hole
            anchors.fill: parent
            visible: false
            layer.enabled: true
            layer.smooth: true
            layer.textureSize: Qt.size(glass.width, glass.height)
            Rectangle {
                anchors.centerIn: parent
                // the edge is soft: keep it under the pane's rim
                width: glass.paneWidth / 4 - 1
                height: glass.paneHeight / 4 - 1
                radius: glass.paneRadius / 4
            }
        }
        MultiEffect {
            objectName: "frost"
            anchors.fill: parent
            source: copy
            autoPaddingEnabled: false
            blurEnabled: true
            blur: 1
            blurMax: 32
            saturation: 0.15
            colorization: 0.1
            colorizationColor: "white"
            maskEnabled: true
            maskInverted: true
            maskSource: hole
            maskThresholdMin: 0.5
            maskSpreadAtMin: 0.5
        }
    }

    // the pane: a light rim, brighter where the light comes from, and a sheen
    Rectangle {
        objectName: "pane"
        anchors.centerIn: parent
        width: glass.paneWidth
        height: glass.paneHeight
        radius: glass.paneRadius
        border.width: 1
        border.color: "#73ffffff"
        gradient: Gradient {
            GradientStop { position: 0; color: "#2effffff" }
            GradientStop { position: 0.45; color: "#0affffff" }
            GradientStop { position: 1; color: "#14ffffff" }
        }
        // a dark hairline outside it: the rim shows on a light wallpaper too
        Rectangle {
            anchors.fill: parent
            anchors.margins: -1
            radius: parent.radius + 1
            color: "transparent"
            border.width: 1
            border.color: "#24000000"
        }
    }
}
