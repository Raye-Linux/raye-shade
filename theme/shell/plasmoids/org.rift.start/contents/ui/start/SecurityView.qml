// The cybersecurity tool catalog of Raye Shade, in the Start menu: the
// authorized-use notice, a search field and category chips over the 42
// tools of the pack and the Kali Linux tools. Catalog names, categories and descriptions are shown
// verbatim from tools.json (never translated).
//
// Status comes from the raye-security-tools helper when it is installed
// (org.rift.shell's SecurityTools): installed, absent, unsupported,
// requires-hardware-driver-service or installed-but-failing, with only the
// actions the helper can really perform. Without the helper the page falls
// back to the static ISO status (included / not included); it never offers
// an install for a tool without a verified Ubuntu or Kali package. Nothing here
// runs on its own, takes a target or starts a service: Open only opens the
// local launcher with no arguments, and Install/Repair/Uninstall call the
// helper's privileged action which shows its own pkexec prompt.
import QtQuick
import QtQuick.Controls as QQC
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import org.rift.ui
import org.rift.shell

import "../securitycatalog.js" as Catalog
import ".."

FocusScope {
    id: view

    property var backend: null
    // The live inventory bridge; tests may substitute a stand-in object
    // with available/tools/busy/lastMessage and install/repair/uninstall.
    property var liveTools: (typeof SecurityTools !== "undefined") ? SecurityTools : null
    property string query: ""
    property string category: ""
    readonly property var filtered: Catalog.filter(view.query, view.category)
    readonly property int resultCount: filtered.length
    readonly property var categoryChoices: [""].concat(Catalog.categories)
    readonly property bool liveAvailable: view.liveTools !== null
                                           && view.liveTools.available === true
                                           && view.liveTools.tools !== undefined
    // read once: every read of the C++ map converts all of its records
    readonly property var records: view.liveAvailable ? view.liveTools.tools : null
    readonly property string actionMessage: {
        if (!view.liveAvailable)
            return ""
        if (view.liveTools.busy === true)
            return i18nd("rift_shell_start", "Working…")
        return view.liveTools.lastMessage || ""
    }

    function reset() {
        query = ""
        category = ""
        list.positionViewAtBeginning()
    }
    function focusSearch() {
        field.forceActiveFocus()
        field.cursorPosition = field.text.length
    }
    function focusItems() {
        return [field, list]
    }
    function selectCategory(name) {
        category = name
        list.positionViewAtBeginning()
    }
    function refreshLive() {
        if (view.liveTools && typeof view.liveTools.refresh === "function")
            view.liveTools.refresh()
    }
    function recordFor(toolId) {
        return view.records ? view.records[toolId] || null : null
    }
    function launch(tool) {
        if (tool && tool.launcherId !== "" && view.backend) {
            const record = view.recordFor(tool.id)
            if (record === null ? tool.available === true : record.state === "installed")
                view.backend.launch(tool.launcherId)
        }
    }
    function perform(action, toolId) {
        if (!view.liveAvailable || view.liveTools.busy === true)
            return
        if (action === "install")
            view.liveTools.install(toolId)
        else if (action === "repair")
            view.liveTools.repair(toolId)
        else if (action === "uninstall")
            view.liveTools.uninstall(toolId)
    }
    function statusFor(row) {
        const record = view.recordFor(row.modelData.id)
        if (record !== null) {
            if (record.state === "installed")
                return i18nd("rift_shell_start", "Installed")
            if (record.state === "absent")
                return i18nd("rift_shell_start", "Not installed")
            if (record.state === "unsupported")
                return i18nd("rift_shell_start", "Unsupported")
            if (record.state === "requires-hardware-driver-service")
                return i18nd("rift_shell_start", "Requires hardware, driver or service")
            if (record.state === "installed-but-failing")
                return i18nd("rift_shell_start", "Installed but failing")
        }
        return row.modelData.available === true
               ? i18nd("rift_shell_start", "Included in this ISO")
               : i18nd("rift_shell_start", "Not included in this ISO")
    }
    function detailFor(row) {
        const record = view.recordFor(row.modelData.id)
        if (record !== null)
            return record.detail || ""
        if (row.modelData.available === true)
            return ""
        return row.modelData.installable === true
               ? (row.modelData.installSource === "kali"
                  ? i18nd("rift_shell_start", "Available from Kali Linux when the tools helper is installed.")
                  : i18nd("rift_shell_start", "Available from the Ubuntu archive when the tools helper is installed."))
               : (row.modelData.note || "")
    }
    onQueryChanged: {
        if (field.text !== query)
            field.text = query
        list.currentIndex = filtered.length > 0 ? 0 : -1
    }
    onCategoryChanged: list.currentIndex = filtered.length > 0 ? 0 : -1
    onFilteredChanged: list.currentIndex = filtered.length > 0 ? 0 : -1
    Component.onCompleted: view.refreshLive()
    onVisibleChanged: if (visible) view.refreshLive()

    // Authorized-use notice, always above the list
    Rectangle {
        id: notice
        objectName: "securityNotice"
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: noticeRow.implicitHeight + 20
        radius: Tokens.radiusControl
        color: Qt.alpha(ShellTokens.accent, 0.10)
        border.width: 1
        border.color: Qt.alpha(ShellTokens.accent, 0.35)

        Row {
            id: noticeRow
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
            spacing: 10

            Kirigami.Icon {
                width: 20
                height: 20
                source: "security-medium"
                color: ShellTokens.accent
                isMask: true
            }
            Column {
                width: noticeRow.width - 30
                spacing: 2
                Text {
                    objectName: "securityNoticeTitle"
                    width: parent.width
                    text: i18nd("rift_shell_start", "Authorized use only")
                    font: Tokens.bodyStrong
                    color: ShellTokens.text
                    wrapMode: Text.Wrap
                    textFormat: Text.PlainText
                }
                Text {
                    objectName: "securityNoticeText"
                    width: parent.width
                    text: i18nd("rift_shell_start", "Use these tools only on systems and networks you own or have explicit permission to assess.")
                    font: Tokens.caption
                    color: ShellTokens.textSecondary
                    wrapMode: Text.Wrap
                    textFormat: Text.PlainText
                }
            }
        }
    }

    // Search inside the catalog
    Rectangle {
        id: fieldBox
        anchors { left: parent.left; right: parent.right; top: notice.bottom; topMargin: 10 }
        height: 34
        radius: height / 2
        color: Tokens.fillInputActive
        border.width: 1
        border.color: field.activeFocus ? Qt.alpha(ShellTokens.accent, 0.8) : Tokens.strokeControl

        SearchGlyph {
            id: glass
            x: 12
            anchors.verticalCenter: parent.verticalCenter
            width: 16
            height: 16
            color: ShellTokens.textSecondary
        }
        T.TextField {
            id: field
            objectName: "securitySearchField"
            anchors { left: glass.right; leftMargin: 10; right: parent.right; rightMargin: 14; top: parent.top; bottom: parent.bottom }
            verticalAlignment: TextInput.AlignVCenter
            color: ShellTokens.text
            selectionColor: ShellTokens.accent
            selectedTextColor: ShellTokens.textOnAccent
            font: Tokens.body
            placeholderText: i18nd("rift_shell_start", "Search tools")
            placeholderTextColor: ShellTokens.textSecondary
            onTextEdited: view.query = text
        }
    }

    // Category filter; category names are verbatim catalog data
    Flow {
        id: chips
        objectName: "securityCategoryChips"
        anchors { left: parent.left; right: parent.right; top: fieldBox.bottom; topMargin: 8 }
        spacing: 6

        Repeater {
            model: view.categoryChoices
            delegate: T.AbstractButton {
                id: chip
                required property string modelData
                readonly property bool selected: view.category === chip.modelData
                readonly property string categoryName: modelData
                objectName: "securityCategoryChip"
                implicitWidth: chipLabel.implicitWidth + 20
                implicitHeight: 24
                hoverEnabled: true
                focusPolicy: Qt.NoFocus
                Accessible.name: chip.modelData === "" ? i18nd("rift_shell_start", "All categories") : chip.modelData
                Accessible.checkable: true
                Accessible.checked: chip.selected
                background: Rectangle {
                    radius: Tokens.radiusControl
                    color: chip.selected ? ShellTokens.accent
                         : chip.down ? Tokens.fillControlPressed
                         : chip.hovered ? Tokens.fillControlHover : Tokens.fillControl
                    border.width: 1
                    border.color: chip.selected ? ShellTokens.accent : Tokens.strokeControl
                }
                contentItem: Text {
                    id: chipLabel
                    text: chip.modelData === "" ? i18nd("rift_shell_start", "All categories") : chip.modelData
                    font: Tokens.caption
                    color: chip.selected ? ShellTokens.textOnAccent : ShellTokens.text
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideNone
                    textFormat: Text.PlainText
                }
                onClicked: view.selectCategory(chip.modelData)
            }
        }
    }

    // Result of the last install/repair/uninstall action, from the helper.
    Text {
        id: actionMessage
        objectName: "securityActionMessage"
        anchors { left: parent.left; right: parent.right; top: chips.bottom; topMargin: 6 }
        visible: view.actionMessage !== ""
        height: visible ? implicitHeight : 0
        text: view.actionMessage
        font: Tokens.caption
        color: ShellTokens.textSecondary
        wrapMode: Text.Wrap
        maximumLineCount: 2
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }

    // The tools, in catalog order
    ListView {
        id: list
        objectName: "securityToolList"
        anchors { left: parent.left; right: parent.right; top: actionMessage.visible ? actionMessage.bottom : chips.bottom; topMargin: 8; bottom: parent.bottom }
        clip: true
        model: view.filtered
        boundsBehavior: Flickable.StopAtBounds
        reuseItems: true
        cacheBuffer: 600
        currentIndex: view.filtered.length > 0 ? 0 : -1
        highlightFollowsCurrentItem: false
        QQC.ScrollBar.vertical: QQC.ScrollBar { policy: QQC.ScrollBar.AsNeeded }

        Keys.onPressed: event => {
            if (event.key === Qt.Key_Down) {
                if (list.currentIndex < list.count - 1) {
                    list.currentIndex += 1
                    list.positionViewAtIndex(list.currentIndex, ListView.Contain)
                }
                event.accepted = true
            } else if (event.key === Qt.Key_Up) {
                if (list.currentIndex > 0) {
                    list.currentIndex -= 1
                    list.positionViewAtIndex(list.currentIndex, ListView.Contain)
                }
                event.accepted = true
            } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                const tool = view.filtered[list.currentIndex]
                if (tool)
                    view.launch(tool)
                event.accepted = true
            }
        }

        delegate: T.AbstractButton {
            id: row
            required property int index
            required property var modelData
            readonly property var record: view.recordFor(row.modelData.id)
            readonly property bool live: row.record !== null
            readonly property string liveState: row.live ? row.record.state : ""
            readonly property bool openable: row.live
                                             ? (row.liveState === "installed" && row.modelData.launcherId !== "")
                                             : (row.modelData.available === true && row.modelData.launcherId !== "")
            readonly property bool canInstall: row.live && row.record.can_install === true
                                               && row.modelData.installable === true
            readonly property bool canRepair: row.live && row.record.can_repair === true
            readonly property bool canUninstall: row.live && row.record.can_uninstall === true
            readonly property string statusText: view.statusFor(row)
            readonly property string detailText: view.detailFor(row)
            objectName: "securityToolRow"
            width: ListView.view.width - 12
            height: 96
            // A row is reachable only when it has a truthful action; an
            // unsupported tool in the fallback or live catalog is inert.
            enabled: row.openable || row.canInstall || row.canRepair || row.canUninstall
            hoverEnabled: true
            focusPolicy: Qt.NoFocus
            Accessible.name: modelData.name
            Accessible.description: row.statusText + (row.detailText !== "" ? " — " + row.detailText : "")
            onClicked: if (row.openable) view.launch(row.modelData)

            background: Rectangle {
                anchors.fill: parent
                anchors.margins: 1
                radius: Tokens.radiusControl
                color: row.down && row.openable ? ShellTokens.pressFill
                     : row.hovered ? ShellTokens.hoverFill : "transparent"
                FocusRing {
                    radius: Tokens.radiusControl
                    shown: list.activeFocus && list.currentIndex === row.index
                }
            }

            contentItem: Item {
                Kirigami.Icon {
                    id: toolIcon
                    anchors { left: parent.left; leftMargin: 12; top: parent.top; topMargin: 12 }
                    width: 24
                    height: 24
                    source: row.modelData.icon || "applications-other"
                    color: ShellTokens.text
                    isMask: true
                    opacity: row.openable || row.canInstall || row.canRepair || row.canUninstall ? 1 : 0.5
                }
                Column {
                    anchors { left: toolIcon.right; leftMargin: 12; right: statusArea.left; rightMargin: 10; top: parent.top; topMargin: 8 }
                    spacing: 2
                    Text {
                        objectName: "securityToolName"
                        width: parent.width
                        text: row.modelData.name
                        font: Tokens.bodyStrong
                        color: ShellTokens.text
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                    Text {
                        objectName: "securityToolCategory"
                        width: parent.width
                        text: row.modelData.category
                        font: Tokens.caption
                        color: ShellTokens.textSecondary
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                    Text {
                        objectName: "securityToolDescription"
                        width: parent.width
                        text: row.modelData.description
                        font: Tokens.caption
                        color: ShellTokens.textSecondary
                        wrapMode: Text.Wrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                }
                Item {
                    id: statusArea
                    anchors { right: parent.right; rightMargin: 10; top: parent.top; topMargin: 8; bottom: parent.bottom; bottomMargin: 8 }
                    width: 176
                    Column {
                        anchors { left: parent.left; right: parent.right; top: parent.top }
                        spacing: 2
                        Text {
                            objectName: "securityToolStatus"
                            width: parent.width
                            horizontalAlignment: Text.AlignRight
                            wrapMode: Text.Wrap
                            text: row.statusText
                            font: Tokens.caption
                            color: ShellTokens.textSecondary
                            textFormat: Text.PlainText
                        }
                        Text {
                            objectName: "securityToolDetail"
                            visible: text !== ""
                            width: parent.width
                            horizontalAlignment: Text.AlignRight
                            text: row.detailText
                            font: Tokens.caption
                            color: ShellTokens.textSecondary
                            wrapMode: Text.Wrap
                            maximumLineCount: 2
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                            opacity: 0.85
                        }
                    }
                    Row {
                        anchors { right: parent.right; bottom: parent.bottom }
                        spacing: 4
                        SecurityActionButton {
                            objectName: "securityOpenAction"
                            visible: row.openable
                            label: i18nd("rift_shell_start", "Open")
                            primary: true
                            onClicked: view.launch(row.modelData)
                        }
                        SecurityActionButton {
                            objectName: "securityInstallAction"
                            visible: row.canInstall
                            label: i18nd("rift_shell_start", "Install")
                            primary: true
                            onClicked: view.perform("install", row.modelData.id)
                        }
                        SecurityActionButton {
                            objectName: "securityRepairAction"
                            visible: row.canRepair
                            label: i18nd("rift_shell_start", "Repair")
                            onClicked: view.perform("repair", row.modelData.id)
                        }
                        SecurityActionButton {
                            objectName: "securityUninstallAction"
                            visible: row.canUninstall
                            label: i18nd("rift_shell_start", "Uninstall")
                            onClicked: view.perform("uninstall", row.modelData.id)
                        }
                    }
                }
            }
        }
    }

    Text {
        objectName: "securityEmpty"
        anchors { left: parent.left; right: parent.right; top: list.top; topMargin: 24 }
        visible: list.count === 0
        horizontalAlignment: Text.AlignHCenter
        text: i18nd("rift_shell_start", "No tools match your search.")
        font: Tokens.body
        color: ShellTokens.textSecondary
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
    }
}
