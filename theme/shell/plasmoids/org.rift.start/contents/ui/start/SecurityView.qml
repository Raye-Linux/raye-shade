// The cybersecurity tools of Raye Shade, in the Start menu: eight families
// (Scanning, Web, Network...) and the tools that are ready to use. A family
// opens on its own tools, the ready ones first; the search looks through
// everything. Tool names and descriptions are shown verbatim from the catalog.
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
    // a family of the catalog, "" on the first page, and one category of it
    property string group: ""
    property string category: ""
    readonly property bool searching: query.trim() !== ""
    readonly property bool home: !searching && group === ""
    readonly property string title: searching || group === ""
        ? i18nd("rift_shell_start", "Cybersecurity")
        : i18nd("rift_shell_start", "Cybersecurity") + "  ›  " + names.group(group)
    // the search goes through every family, whichever is open
    readonly property var found: {
        if (searching)
            return Catalog.filter(query, category)
        const members = group === "" ? null : Catalog.groupById(group).categories
        return Catalog.tools.filter(t => (members === null || members.indexOf(t.category) >= 0)
                                         && (category === "" || t.category === category))
    }
    readonly property var readyTools: found.filter(t => view.isReady(t))
    readonly property int readyCount: readyTools.length
    readonly property var filtered: home ? readyTools
        : readyTools.concat(found.filter(t => view.isWaiting(t)),
                            found.filter(t => !view.isReady(t) && !view.isWaiting(t)))
    readonly property int resultCount: filtered.length
    readonly property var categoryChoices: searching || group === "" ? []
        : [""].concat(Catalog.groupById(group).categories)
    readonly property var counts: {
        const out = {}
        for (const g of Catalog.groups)
            out[g.id] = { ready: 0, total: 0 }
        for (const t of Catalog.tools) {
            const c = out[Catalog.groupOf(t.category).id]
            ++c.total
            if (view.isReady(t))
                ++c.ready
        }
        return out
    }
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

    // it opens and works
    function isReady(tool) {
        const record = view.recordFor(tool.id)
        return record === null ? tool.available === true : record.state === "installed"
    }
    // on this PC, but it needs a repair or a device
    function isWaiting(tool) {
        const record = view.recordFor(tool.id)
        return record !== null && ["installed", "absent", "unsupported"].indexOf(record.state) < 0
    }
    function reset() {
        query = ""
        category = ""
        group = ""
        list.positionViewAtBeginning()
    }
    function openGroup(name) {
        reset()
        group = name
        focusSearch()
    }
    // one step back inside the page; false when there is none
    function back() {
        if (home)
            return false
        openGroup(searching ? group : "")
        return true
    }
    function focusSearch() {
        field.forceActiveFocus()
        field.cursorPosition = field.text.length
    }
    function focusItems() {
        const cards = view.home && list.headerItem ? list.headerItem.cards.buttons() : []
        return [field].concat(cards, [list])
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
        category = ""
        if (field.text !== query)
            field.text = query
        list.currentIndex = filtered.length > 0 ? 0 : -1
    }
    onCategoryChanged: list.currentIndex = filtered.length > 0 ? 0 : -1
    onFilteredChanged: list.currentIndex = filtered.length > 0 ? 0 : -1
    Component.onCompleted: view.refreshLive()
    onVisibleChanged: if (visible) view.refreshLive()

    SecurityNames { id: names }

    // Search through every tool
    Rectangle {
        id: fieldBox
        anchors { left: parent.left; right: parent.right; top: parent.top }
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
            onTextEdited: view.query = text

            Text {
                anchors.fill: parent
                verticalAlignment: Text.AlignVCenter
                visible: field.text === ""
                text: i18nd("rift_shell_start", "Search tools")
                font: Tokens.body
                color: ShellTokens.textSecondary
                elide: Text.ElideRight
                textFormat: Text.PlainText
            }
        }
    }

    // Authorized-use notice, always above the list
    Row {
        id: notice
        objectName: "securityNotice"
        anchors { left: parent.left; right: parent.right; top: fieldBox.bottom; leftMargin: 4; topMargin: 8 }
        spacing: 6

        Kirigami.Icon {
            id: noticeIcon
            width: 16
            height: 16
            source: "security-medium"
            color: ShellTokens.textSecondary
            isMask: true
        }
        Text {
            id: noticeTitle
            objectName: "securityNoticeTitle"
            text: i18nd("rift_shell_start", "Authorized use only")
            font: Tokens.caption
            color: ShellTokens.text
            textFormat: Text.PlainText
        }
        Text {
            objectName: "securityNoticeText"
            width: notice.width - noticeIcon.width - noticeTitle.width - 2 * notice.spacing
            text: i18nd("rift_shell_start", "Use these tools only on systems and networks you own or have explicit permission to assess.")
            font: Tokens.caption
            color: ShellTokens.textSecondary
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
        }
    }

    // Result of the last install/repair/uninstall action, from the helper.
    Text {
        id: actionMessage
        objectName: "securityActionMessage"
        anchors { left: parent.left; right: parent.right; top: notice.bottom; topMargin: 6 }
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

    // The families or the categories of one, then the tools
    ListView {
        id: list
        objectName: "securityToolList"
        anchors { left: parent.left; right: parent.right; top: actionMessage.visible ? actionMessage.bottom : notice.bottom; topMargin: 8; bottom: parent.bottom }
        clip: true
        model: view.filtered
        boundsBehavior: Flickable.StopAtBounds
        reuseItems: true
        cacheBuffer: 600
        currentIndex: view.filtered.length > 0 ? 0 : -1
        highlightFollowsCurrentItem: false
        QQC.ScrollBar.vertical: QQC.ScrollBar { policy: QQC.ScrollBar.AsNeeded }

        header: Item {
            readonly property alias cards: cards
            width: list.width - 12
            height: view.home ? cards.height + 4 : view.categoryChoices.length > 2 ? chips.height + 4 : 0
            // it grows upwards, out of sight, when a family opens
            onHeightChanged: Qt.callLater(list.positionViewAtBeginning)

            SecurityGroups {
                id: cards
                objectName: "securityCards"
                visible: view.home
                width: parent.width
                counts: view.counts
                onPicked: group => view.openGroup(group)
            }
            Flow {
                id: chips
                objectName: "securityCategoryChips"
                visible: view.categoryChoices.length > 2
                width: parent.width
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
                        text: chip.modelData === "" ? i18nd("rift_shell_start", "All categories") : names.category(chip.modelData)
                        Accessible.name: chip.text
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
                            text: chip.text
                            font: Tokens.caption
                            color: chip.selected ? ShellTokens.textOnAccent : ShellTokens.text
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            textFormat: Text.PlainText
                        }
                        onClicked: view.selectCategory(chip.modelData)
                    }
                }
            }
        }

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

        delegate: Item {
            id: entry
            required property int index
            required property var modelData
            readonly property string heading: index === 0 && view.readyCount > 0 ? i18nd("rift_shell_start", "Ready to use")
                                            : index === view.readyCount ? i18nd("rift_shell_start", "More tools") : ""
            width: ListView.view.width - 12
            height: row.height + (heading !== "" ? 34 : 0)

            HoverHandler { id: hover }
            Text {
                objectName: "securityHeading"
                visible: entry.heading !== ""
                anchors { left: parent.left; leftMargin: 4; bottom: row.top; bottomMargin: 6 }
                text: entry.heading
                font: Tokens.bodyStrong
                color: ShellTokens.text
                textFormat: Text.PlainText
            }

            T.AbstractButton {
                id: row
                readonly property var modelData: entry.modelData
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
                readonly property bool actionable: row.openable || row.canInstall || row.canRepair || row.canUninstall
                // the heading and the button say it for a tool that is simply here or not
                readonly property bool plain: row.liveState === "installed" || row.liveState === "absent"
                readonly property string statusText: view.statusFor(row)
                readonly property string detailText: view.detailFor(row)
                objectName: "securityToolRow"
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                height: 52
                // A row is reachable only when it has a truthful action; an
                // unsupported tool in the fallback or live catalog is inert.
                enabled: row.actionable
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
                        shown: list.activeFocus && list.currentIndex === entry.index
                    }
                }

                contentItem: Item {
                    Kirigami.Icon {
                        id: toolIcon
                        anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
                        width: 20
                        height: 20
                        source: Catalog.groupOf(row.modelData.category).icon
                        color: ShellTokens.text
                        isMask: true
                        opacity: row.actionable ? 1 : 0.5
                    }
                    Column {
                        anchors { left: toolIcon.right; leftMargin: 12; right: actions.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
                        spacing: 1
                        Row {
                            width: parent.width
                            spacing: 8
                            Text {
                                id: toolName
                                objectName: "securityToolName"
                                width: Math.min(implicitWidth, parent.width)
                                text: row.modelData.name
                                font: Tokens.bodyStrong
                                color: ShellTokens.text
                                elide: Text.ElideRight
                                textFormat: Text.PlainText
                            }
                            Text {
                                objectName: "securityToolCategory"
                                anchors.baseline: toolName.baseline
                                visible: view.category === ""
                                width: Math.max(0, parent.width - toolName.width - parent.spacing)
                                text: names.category(row.modelData.category)
                                font: Tokens.caption
                                color: ShellTokens.textSecondary
                                elide: Text.ElideRight
                                textFormat: Text.PlainText
                            }
                        }
                        Text {
                            objectName: "securityToolDescription"
                            width: parent.width
                            text: row.modelData.description
                            font: Tokens.caption
                            color: ShellTokens.textSecondary
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                        }
                    }
                    Row {
                        id: actions
                        anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                        spacing: 4
                        Text {
                            objectName: "securityToolStatus"
                            anchors.verticalCenter: parent.verticalCenter
                            visible: !row.plain
                            width: Math.min(implicitWidth, 260)
                            rightPadding: 6
                            text: row.statusText
                            font: Tokens.caption
                            color: ShellTokens.textSecondary
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                        }
                        SecurityActionButton {
                            objectName: "securityUninstallAction"
                            visible: row.canUninstall && (hover.hovered || list.activeFocus && list.currentIndex === entry.index)
                            label: i18nd("rift_shell_start", "Uninstall")
                            onClicked: view.perform("uninstall", row.modelData.id)
                        }
                        SecurityActionButton {
                            objectName: "securityRepairAction"
                            visible: row.canRepair
                            label: i18nd("rift_shell_start", "Repair")
                            onClicked: view.perform("repair", row.modelData.id)
                        }
                        SecurityActionButton {
                            objectName: "securityInstallAction"
                            visible: row.canInstall
                            label: i18nd("rift_shell_start", "Install")
                            onClicked: view.perform("install", row.modelData.id)
                        }
                        SecurityActionButton {
                            objectName: "securityOpenAction"
                            visible: row.openable
                            label: i18nd("rift_shell_start", "Open")
                            primary: true
                            onClicked: view.launch(row.modelData)
                        }
                    }
                }

                RiftTooltip {
                    text: row.detailText
                    visible: row.hovered && row.detailText !== ""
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
