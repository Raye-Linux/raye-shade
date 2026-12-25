// The eight cybersecurity families as buttons: one row of icons on Start's
// first page (compact), cards with a sentence and a count in the catalog.
import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import org.rift.shell
import org.rift.ui

import "../securitycatalog.js" as Catalog

Grid {
    id: grid

    property bool compact: false
    // group id -> { ready, total }, for the cards
    property var counts: ({})
    readonly property real cellWidth: Math.floor((width - (columns - 1) * spacing) / columns)
    signal picked(string group)

    function buttons() {
        const out = []
        for (let i = 0; i < repeater.count; ++i)
            out.push(repeater.itemAt(i))
        return out
    }

    columns: compact ? 8 : 4
    spacing: compact ? 4 : 8

    SecurityNames { id: names }

    Repeater {
        id: repeater
        model: Catalog.groups
        delegate: T.AbstractButton {
            id: tile
            required property var modelData
            readonly property string groupId: modelData.id
            readonly property var count: grid.counts[groupId] || null
            objectName: "securityGroup"
            width: grid.cellWidth
            height: grid.compact ? 56 : 96
            hoverEnabled: true
            focusPolicy: Qt.TabFocus
            text: names.group(groupId)
            Accessible.name: text
            Accessible.description: names.hint(groupId)
            onClicked: grid.picked(groupId)
            Keys.onReturnPressed: clicked()
            Keys.onEnterPressed: clicked()

            background: Rectangle {
                radius: Tokens.radiusControl
                color: tile.down ? Tokens.fillControlPressed
                     : tile.hovered ? Tokens.fillControlHover : Tokens.fillControl
                border.width: 1
                border.color: Tokens.strokeControl
                FocusRing { radius: Tokens.radiusControl; target: tile }
            }
            contentItem: Item {
                Kirigami.Icon {
                    id: icon
                    x: grid.compact ? (parent.width - width) / 2 : 10
                    y: grid.compact ? 9 : 10
                    width: grid.compact ? 20 : 18
                    height: width
                    source: tile.modelData.icon
                    color: ShellTokens.text
                    isMask: true
                }
                Text {
                    objectName: "securityGroupName"
                    x: grid.compact ? 2 : icon.x + icon.width + 8
                    y: grid.compact ? 34 : 10
                    width: parent.width - x - 2
                    horizontalAlignment: grid.compact ? Text.AlignHCenter : Text.AlignLeft
                    text: tile.text
                    font: grid.compact ? Tokens.caption : Tokens.bodyStrong
                    // a long name shrinks to its button on a small screen
                    scale: grid.compact ? Math.min(1, width / Math.max(1, implicitWidth)) : 1
                    color: ShellTokens.text
                    elide: grid.compact ? Text.ElideNone : Text.ElideRight
                    textFormat: Text.PlainText
                }
                Text {
                    visible: !grid.compact
                    x: 10
                    y: 35
                    width: parent.width - 20
                    text: names.hint(tile.groupId)
                    font: Tokens.caption
                    color: ShellTokens.textSecondary
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                }
                Text {
                    visible: !grid.compact && tile.count !== null
                    x: 10
                    anchors { bottom: parent.bottom; bottomMargin: 7 }
                    width: parent.width - 20
                    text: tile.count === null ? ""
                        : i18nd("rift_shell_start", "Ready: %1 · %2 tools", tile.count.ready, tile.count.total)
                    font: Tokens.caption
                    color: ShellTokens.text
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                }
            }
        }
    }
}
