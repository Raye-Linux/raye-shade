// CPU, GPU and memory use on the taskbar: a small graph of the last
// minute, the name and the percentage of each, in three muted colours. A
// click opens the Task Manager.
//
// Start and quick settings each hold one and show it with `here`: before
// the centred buttons in the Windows 11 look, next to the network and the
// sound when the buttons are on the left. Nothing is measured while hidden.
import QtQuick
import org.rift.shell

PanelButton {
    id: meter

    property bool here: false
    // cpu, gpu, ram (percent or NaN) and ramText
    property var readings: SystemReadings.now
    readonly property bool wanted: here && ShellSettings.systemMonitor && !ShellTokens.barVertical
    readonly property bool shown: wanted && !!readings && !isNaN(readings.cpu)

    readonly property bool dark: ShellTokens.taskbarDark
    readonly property var gauges: [
        { name: "CPU", key: "cpu", color: dark ? "#9ba0dc" : "#4f5596" },
        { name: "GPU", key: "gpu", color: dark ? "#c697cf" : "#87528f" },
        { name: "RAM", key: "ram", color: dark ? "#86bdb6" : "#35756f" }
    ]
    function percent(key) {
        return readings ? Math.max(0, Math.min(100, Math.round(readings[key]))) : NaN
    }
    function line(gauge) {
        const p = percent(gauge.key)
        const more = gauge.key === "ram" && readings.ramText !== "" ? " (" + readings.ramText + ")" : ""
        return isNaN(p) ? "" : gauge.name + "  " + p + " %" + more
    }

    visible: shown
    implicitWidth: row.implicitWidth + 2 * 8
    toolTipText: shown ? gauges.map(line).filter(l => l !== "").join("\n") : ""
    onClicked: Launcher.launch("org.rift.taskmanager.desktop") || Launcher.launch("org.kde.plasma-systemmonitor.desktop")

    property bool counted: false
    function count(on) {
        if (on !== counted) {
            counted = on
            SystemReadings.users += on ? 1 : -1
        }
    }
    onWantedChanged: count(wanted)
    Component.onCompleted: count(wanted)
    Component.onDestruction: count(false)

    signal sampled()
    Timer {
        interval: 2000
        running: meter.shown
        repeat: true
        triggeredOnStart: true
        onTriggered: meter.sampled()
    }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 12

        Repeater {
            model: meter.gauges
            delegate: Row {
                id: gauge
                required property var modelData
                readonly property real value: meter.percent(modelData.key)
                objectName: "gauge-" + modelData.key
                visible: !isNaN(value)
                spacing: 6

                Canvas {
                    id: graph
                    property var samples: []
                    readonly property color ink: gauge.modelData.color
                    readonly property int most: 30
                    anchors.verticalCenter: parent.verticalCenter
                    width: 34
                    height: 22
                    onInkChanged: requestPaint()
                    Connections {
                        target: meter
                        function onSampled() {
                            if (isNaN(gauge.value))
                                return
                            graph.samples = graph.samples.concat([gauge.value]).slice(-graph.most)
                            graph.requestPaint()
                        }
                    }
                    onPaint: {
                        const c = getContext("2d")
                        c.reset()
                        // the line stays inside, 0 and 100 % included
                        const base = height - 1
                        const y = v => base - v / 100 * (height - 3)
                        c.fillStyle = Qt.alpha(ink, 0.14)
                        c.fillRect(0, 0, width, height)
                        const s = samples
                        if (s.length === 0)
                            return
                        const step = width / (most - 1)
                        const from = width - (s.length - 1) * step
                        c.beginPath()
                        // the first value reaches back to the left edge
                        c.moveTo(0, y(s[0]))
                        for (let i = 0; i < s.length; ++i)
                            c.lineTo(from + i * step, y(s[i]))
                        c.strokeStyle = ink
                        c.lineWidth = 1.4
                        c.stroke()
                        c.lineTo(width, height)
                        c.lineTo(0, height)
                        c.closePath()
                        c.fillStyle = Qt.alpha(ink, 0.32)
                        c.fill()
                    }
                }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    Text {
                        text: gauge.modelData.name
                        color: Qt.alpha(ShellTokens.taskbarText, 0.65)
                        font.family: "Inter"
                        font.pixelSize: 9
                        font.weight: Font.DemiBold
                    }
                    Text {
                        // room for "100%": the taskbar never moves with the numbers
                        width: widest.advanceWidth
                        text: gauge.value + "%"
                        color: ShellTokens.taskbarText
                        font: widest.font
                    }
                }
            }
        }
    }
    TextMetrics {
        id: widest
        text: "100%"
        font.family: "Inter"
        font.pixelSize: 12
        font.features: { "tnum": 1 }
    }
}
