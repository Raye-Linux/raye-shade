// The sign-in backdrop's opt-in wallpaper reveal (Backdrop.reveal): used by
// the login splash as the desktop comes up. It settles from 8 % closer in
// over Motion.slow * 2 with Motion.enter, and shows at rest at once when
// motion is reduced. The other sign-in and lock screens leave reveal false
// and never scale the picture.
import QtQuick
import QtTest
import org.rift.signin
import "Setup.js" as Setup

TestCase {
    id: test
    name: "BackdropReveal"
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

    function init() {
        Motion.reducedMotion = false
    }

    function cleanup() {
        Motion.reducedMotion = false
    }

    function test_without_reveal_never_scales() {
        var b = createTemporaryObject(backdropComponent, test)
        verify(b)
        compare(b.reveal, false)
        compare(b.scale, 1)
        b.reveal = true
        // opting in later starts at 8 % and settles to rest
        compare(b.scale, 1.08)
        tryCompare(b, "scale", 1, 2000)
    }

    function test_reveal_settles_to_rest() {
        var b = createTemporaryObject(backdropComponent, test, { reveal: true })
        verify(b)
        verify(b.scale > 1.0 && b.scale <= 1.08)
        // the animation lands exactly on 1 (no overshoot)
        tryCompare(b, "scale", 1, 2000)
        compare(b.scale, 1)
    }

    function test_reduced_motion_shows_at_once() {
        Motion.reducedMotion = true
        var b = createTemporaryObject(backdropComponent, test, { reveal: true })
        verify(b)
        compare(b.scale, 1)
        b.reveal = false
        b.reveal = true
        compare(b.scale, 1)
    }
}
