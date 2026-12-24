// What SystemMeter shows, from KDE's ksystemstats. A file of its own, made
// only while the meter is on: the service then stops with it, and a system
// without the module has no meter rather than a broken taskbar.
import QtQuick
import org.kde.ksysguard.sensors as Sensors

QtObject {
    // percent, or NaN when this PC does not say (many PCs have no GPU sensor)
    readonly property real cpu: read(cpuSensor)
    readonly property real gpu: read(gpuSensor)
    readonly property real ram: read(ramSensor)
    readonly property string ramText: usedSensor.formattedValue && totalSensor.formattedValue
                                      ? usedSensor.formattedValue + " / " + totalSensor.formattedValue : ""

    function read(sensor) {
        return sensor.status === Sensors.Sensor.Ready && sensor.value !== undefined ? Number(sensor.value) : NaN
    }

    readonly property Sensors.Sensor cpuSensor: Sensors.Sensor { sensorId: "cpu/all/usage"; updateRateLimit: 1000 }
    readonly property Sensors.Sensor gpuSensor: Sensors.Sensor { sensorId: "gpu/all/usage"; updateRateLimit: 1000 }
    readonly property Sensors.Sensor ramSensor: Sensors.Sensor { sensorId: "memory/physical/usedPercent"; updateRateLimit: 1000 }
    readonly property Sensors.Sensor usedSensor: Sensors.Sensor { sensorId: "memory/physical/used"; updateRateLimit: 1000 }
    readonly property Sensors.Sensor totalSensor: Sensors.Sensor { sensorId: "memory/physical/total" }
}
