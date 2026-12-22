// A small action button in a cybersecurity catalog row: Open, Install,
// Repair or Uninstall. Plain text label, restrained hover, no timer.
import QtQuick
import QtQuick.Templates as T
import org.rift.shell
import org.rift.ui

T.AbstractButton {
    id: button

    property string label: ""
    property bool primary: false

    implicitWidth: labelText.implicitWidth + 16
    implicitHeight: 24
    focusPolicy: Qt.TabFocus
    hoverEnabled: true
    Accessible.name: label

    background: Rectangle {
        radius: Tokens.radiusControl
        color: button.primary
             ? (button.down ? Qt.darker(ShellTokens.accent, 1.15)
                            : button.hovered ? Qt.lighter(ShellTokens.accent, 1.08) : ShellTokens.accent)
             : (button.down ? Tokens.fillControlPressed
                            : button.hovered ? Tokens.fillControlHover : Tokens.fillControl)
        border.width: 1
        border.color: button.primary ? ShellTokens.accent : Tokens.strokeControl
    }
    contentItem: Text {
        id: labelText
        text: button.label
        font: Tokens.caption
        color: button.primary ? ShellTokens.textOnAccent : ShellTokens.text
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideNone
        textFormat: Text.PlainText
    }
}
