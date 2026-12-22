// SPDX-License-Identifier: GPL-3.0-or-later
// Rift's animated wallpaper: a video (mp4, webm) or a GIF, silent and
// looping. It rests -- the last frame stays -- while a maximized or
// full-screen window covers this screen, on battery, and when the
// desktop is hidden. After 30 s of rest the file is let go and the still
// picture shown instead, so the decoder's memory goes back. Videos go through Qt Multimedia's FFmpeg backend, which
// decodes on the graphics card (VA-API) when the machine has a driver.
import QtQuick
import QtMultimedia
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as P5Support
import org.kde.taskmanager as TaskManager
import "rest.js" as Rest

WallpaperItem {
    id: root

    readonly property url source: root.configuration.Source
    readonly property bool gif: Rest.isGif(source)
    readonly property int maxFps: root.configuration.MaxFps
    readonly property int fill: root.configuration.FillMode
    readonly property bool hasStill: String(root.configuration.Still || "") !== ""

    // KDE's animation speed (Kirigami Units): with reduced motion nothing
    // moves and a video or GIF with a still picture is not even loaded.
    // The tests set reducedMotionOverride instead.
    readonly property QtObject systemMotion: createSystemMotion()
    property bool reducedMotionOverride: false
    readonly property bool reducedMotion: reducedMotionOverride || (systemMotion ? systemMotion.reduced : false)
    readonly property bool holdingStill: reducedMotion && hasStill

    // what the tests look at
    readonly property bool moving: gif ? stepper.running : player.playbackState === MediaPlayer.PlayingState
    readonly property int frameInterval: stepper.interval
    readonly property url playerSource: player.source
    readonly property url gifSource: gifView.source
    readonly property bool stillShown: still.visible
    // decoded video frames delivered to the VideoOutput: proves the picture is
    // actually moving, not only that the player is in PlayingState
    property int framesDecoded: 0
    readonly property int playerPosition: player.position
    readonly property int playerMediaStatus: player.mediaStatus
    readonly property int playerError: player.error
    readonly property int playerLoops: player.loops
    readonly property bool videoVisible: video.visible
    property bool reloading: false

    property int releaseAfter: 30000
    property bool released: false
    // a grab that answers after the desktop came back must not let go
    property int releaseTicket: 0
    // the tests answer it themselves, later
    property var grabFrame: done => video.grabToImage(r => done(r.url))

    property bool covered: false
    property bool fullScreen: false
    readonly property bool onBattery: power.data["Battery"] !== undefined
                                      && power.data["Battery"]["Has Battery"] === true
                                      && power.data["AC Adapter"] !== undefined
                                      && power.data["AC Adapter"]["Plugged in"] === false
    readonly property bool resting: Rest.shouldRest({
        visible: root.visible && Window.window !== null && Window.window.visible,
        fullScreen: root.fullScreen,
        covered: root.covered,
        pauseCovered: root.configuration.PauseCovered,
        onBattery: root.onBattery,
        pauseOnBattery: root.configuration.PauseOnBattery,
        reducedMotion: root.reducedMotion
    })

    function createSystemMotion() {
        try {
            return Qt.createQmlObject(
                "import QtQuick\nimport org.kde.kirigami as K\n"
                + "QtObject { readonly property bool reduced: K.Units.longDuration <= 1 }",
                root, "AnimatedMotion")
        } catch (e) {
            // no Kirigami here: motion stays on
            return null
        }
    }

    P5Support.DataSource {
        id: power
        engine: "powermanagement"
        connectedSources: root.configuration.PauseOnBattery ? ["Battery", "AC Adapter"] : []
    }

    TaskManager.VirtualDesktopInfo { id: desktops }
    TaskManager.ActivityInfo { id: activities }
    TaskManager.TasksModel {
        id: tasks
        groupMode: TaskManager.TasksModel.GroupDisabled
        filterByScreen: true
        // the attached Screen says the first screen on every screen here;
        // the containment the wallpaper sits in knows which one it is
        screenGeometry: root.parent && root.parent.screenGeometry !== undefined
                        ? root.parent.screenGeometry
                        : Qt.rect(Screen.virtualX, Screen.virtualY, Screen.width, Screen.height)
        filterByVirtualDesktop: true
        virtualDesktop: desktops.currentDesktop
        filterByActivity: true
        activity: activities.currentActivity
        onDataChanged: look.restart()
        onCountChanged: look.restart()
        onRowsInserted: look.restart()
        onRowsRemoved: look.restart()
    }
    // windows move and resize in bursts; look once the burst is over
    Timer {
        id: look
        interval: 150
        onTriggered: {
            const windows = []
            let full = false
            for (let i = 0; i < tasks.count; ++i) {
                const idx = tasks.index(i, 0)
                const w = {
                    maximized: tasks.data(idx, TaskManager.AbstractTasksModel.IsMaximized) === true,
                    fullScreen: tasks.data(idx, TaskManager.AbstractTasksModel.IsFullScreen) === true,
                    minimized: tasks.data(idx, TaskManager.AbstractTasksModel.IsMinimized) === true
                }
                windows.push(w)
                if (w.fullScreen && !w.minimized)
                    full = true
            }
            root.covered = Rest.covered(windows)
            root.fullScreen = full
        }
    }
    Component.onCompleted: look.start()

    Timer {
        id: letGo
        interval: root.releaseAfter
        running: root.resting && !root.released
        onTriggered: root.release()
    }

    // shown while the file opens, in its place when it can't be read, and
    // during a long rest (the last frame when there is no still picture)
    Image {
        id: still
        anchors.fill: parent
        source: root.configuration.Still
        fillMode: root.fill
        asynchronous: true
        sourceSize: Qt.size(root.width * Screen.devicePixelRatio, root.height * Screen.devicePixelRatio)
        visible: root.released || root.holdingStill
                 || (root.gif ? gifView.status !== AnimatedImage.Ready
                              : player.playbackState === MediaPlayer.StoppedState
                                && player.error === MediaPlayer.NoError)
    }
    Image {
        id: lastFrame
        anchors.fill: parent
        visible: root.released && still.status !== Image.Ready
        fillMode: Image.Stretch
    }

    // --- video ---
    MediaPlayer {
        id: player
        source: root.gif || root.released || root.holdingStill || root.reloading ? "" : root.source
        loops: MediaPlayer.Infinite
        autoPlay: !root.resting && !root.released && !root.holdingStill && !root.reloading
        videoOutput: video
        // no audioOutput: a wallpaper is silent
        onSourceChanged: {
            if (String(source) !== "" && !root.resting && !root.released && !root.holdingStill)
                root.apply()
        }
        onMediaStatusChanged: {
            if (mediaStatus === MediaPlayer.LoadedMedia
                    || mediaStatus === MediaPlayer.BufferedMedia
                    || mediaStatus === MediaPlayer.StalledMedia) {
                root.apply()
            } else if (mediaStatus === MediaPlayer.InvalidMedia) {
                root.scheduleReload("invalid media")
            } else if (mediaStatus === MediaPlayer.EndOfMedia && !root.resting) {
                // loops is Infinite; if a backend stops at the loop point,
                // restart instead of leaving a still frame on screen
                root.restartPlayback()
            }
        }
        onPlaybackStateChanged: {
            if (playbackState === MediaPlayer.StoppedState
                    && !root.gif && !root.resting && !root.released && !root.holdingStill
                    && !root.reloading && String(source) !== ""
                    && mediaStatus !== MediaPlayer.LoadingMedia
                    && mediaStatus !== MediaPlayer.InvalidMedia
                    && mediaStatus !== MediaPlayer.EndOfMedia) {
                startWatchdog.restart()
            }
        }
        onErrorOccurred: function(error, errorString) {
            if (error !== MediaPlayer.NoError) {
                console.warn("org.rift.animated: cannot play", String(root.source), errorString)
                root.scheduleReload(errorString)
            }
        }
    }
    VideoOutput {
        id: video
        anchors.fill: parent
        visible: !root.gif
        fillMode: root.fill === Image.PreserveAspectFit ? VideoOutput.PreserveAspectFit
                : root.fill === Image.Stretch ? VideoOutput.Stretch : VideoOutput.PreserveAspectCrop
    }
    Connections {
        target: video.videoSink
        function onVideoFrameChanged(frame) {
            root.framesDecoded++
        }
    }
    Timer {
        id: startWatchdog
        interval: 200
        repeat: false
        onTriggered: {
            if (!root.gif && !root.resting && !root.released && !root.holdingStill
                    && !root.reloading && String(player.source) !== ""
                    && player.playbackState !== MediaPlayer.PlayingState)
                root.restartPlayback()
        }
    }
    Timer {
        id: reloadTimer
        interval: 1500
        repeat: false
        onTriggered: root.reloading = false
    }

    // --- GIF: stepped by a timer, so a 60 fps GIF is drawn at the cap ---
    AnimatedImage {
        id: gifView
        anchors.fill: parent
        visible: root.gif && status === AnimatedImage.Ready
        source: root.gif && !root.released && !root.holdingStill ? root.source : ""
        fillMode: root.fill
        cache: false
        playing: false
        // the GIF's own pace, read from one turn of QMovie before we take over
        property real natural: 10
        property real carry: 0
        onStatusChanged: if (status === AnimatedImage.Ready) measure.begin()
    }
    QtObject {
        id: measure
        property double started: 0
        property int frames: 0
        function begin() {
            frames = 0
            started = Date.now()
            gifView.playing = true
        }
    }
    Connections {
        target: gifView
        enabled: gifView.playing
        function onCurrentFrameChanged() {
            if (++measure.frames < Math.min(12, gifView.frameCount))
                return
            const seconds = (Date.now() - measure.started) / 1000
            gifView.natural = seconds > 0 ? measure.frames / seconds : 10
            gifView.playing = false
            root.apply()
        }
    }
    Timer {
        id: stepper
        interval: Rest.interval(gifView.natural, root.maxFps)
        repeat: true
        onTriggered: {
            const n = Rest.nextFrame(gifView.currentFrame, gifView.frameCount, gifView.carry,
                                     gifView.natural, 1000 / interval)
            gifView.carry = n.carry
            gifView.currentFrame = n.frame
        }
    }

    function release() {
        const ticket = ++root.releaseTicket
        const drop = url => {
            if (ticket !== root.releaseTicket || !root.resting || root.released)
                return
            if (url)
                lastFrame.source = url
            root.released = true
            startWatchdog.stop()
            reloadTimer.stop()
            root.reloading = false
            player.stop()
        }
        if (!root.gif && String(root.configuration.Still) === "" && video.width > 0)
            root.grabFrame(drop)
        else
            drop("")
    }

    function scheduleReload(reason) {
        if (root.gif || root.resting || root.released || root.holdingStill || root.reloading)
            return
        console.warn("org.rift.animated: retrying", String(root.source), reason)
        root.reloading = true
        startWatchdog.stop()
        reloadTimer.restart()
    }

    function restartPlayback() {
        if (root.gif || root.resting || root.released || root.holdingStill)
            return
        if (String(root.source) === "")
            return
        if (player.mediaStatus === MediaPlayer.InvalidMedia) {
            scheduleReload("invalid media")
            return
        }
        if (player.playbackState !== MediaPlayer.PlayingState)
            player.play()
        startWatchdog.restart()
    }

    function apply() {
        if (root.gif) {
            stepper.running = !root.resting && gifView.status === AnimatedImage.Ready && !gifView.playing
        } else if (root.resting) {
            startWatchdog.stop()
            if (!root.released)
                player.pause()
        } else if (!root.reloading && String(root.source) !== "") {
            if (player.playbackState !== MediaPlayer.PlayingState)
                player.play()
            startWatchdog.restart()
        }
    }
    onRestingChanged: {
        if (!resting)
            ++releaseTicket
        else
            startWatchdog.stop()
        if (!resting && released) {
            released = false
            lastFrame.source = ""
        }
        apply()
    }
    onSourceChanged: {
        reloading = false
        reloadTimer.stop()
        startWatchdog.stop()
        apply()
    }
}
