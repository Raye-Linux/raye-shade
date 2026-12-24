// The one set of sensors every SystemMeter shares: two taskbars measure
// once, and a change of look keeps the numbers coming.
pragma Singleton

import QtQuick

QtObject {
    id: readings

    // how many meters are on
    property int users: 0
    // cpu, gpu, ram, ramText; null while no meter is on
    readonly property var now: loader.item

    // the change of look takes one meter away and brings the other
    readonly property Timer linger: Timer { interval: 3000 }
    onUsersChanged: if (users === 0) linger.restart()
    readonly property Loader loader: Loader {
        active: readings.users > 0 || readings.linger.running
        source: "SystemMeterSensors.qml"
    }
}
