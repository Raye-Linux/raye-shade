// Backdrop.ready: the screens that wait for their picture (the greeter's
// preload cover, the login splash) need to know when the picture and the
// software-path pre-blurred copy have settled, so they never show a
// half-painted screen and never wait forever on a missing file.
import QtQuick
import QtTest
import org.rift.signin
import "Setup.js" as Setup

TestCase {
    id: test
    name: "BackdropReady"
    width: 640
    height: 360
    when: windowShown
    visible: true

    Component {
        id: backdropComponent
        Backdrop {
            width: 640
            height: 360
        }
    }

    function initTestCase() {
        Setup.assets(RiftPalette)
    }

    function test_default_picture_settles() {
        var b = createTemporaryObject(backdropComponent, test)
        verify(b)
        tryVerify(function () { return b.ready }, 3000)
        verify(b.pictureSettled)
        // the software path also needs its pre-blurred copy
        b.blurred = true
        tryVerify(function () { return b.ready }, 3000)
        if (b.software)
            verify(b.preblurredSettled)
    }

    function test_loading_picture_is_not_ready_and_error_settles() {
        var b = createTemporaryObject(backdropComponent, test)
        verify(b)
        b.source = "file:///nonexistent/rift-missing-wallpaper.png"
        verify(!b.ready, "a picture still loading is not ready")
        tryVerify(function () { return b.ready }, 3000,
                  "a picture that failed still settles")
        verify(b.pictureSettled)
    }

    function test_empty_source_has_nothing_to_wait_for() {
        var b = createTemporaryObject(backdropComponent, test)
        verify(b)
        b.source = ""
        verify(b.ready)
    }
}
