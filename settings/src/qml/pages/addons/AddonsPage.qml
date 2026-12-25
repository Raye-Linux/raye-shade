// SPDX-License-Identifier: GPL-3.0-or-later
// Add-ons: the built-in desktop add-ons included in every Raye Shade
// installation. Each switch writes riftshellrc [Addons], which the shell
// and the desktop follow live; turning one off leaves its files installed.
import QtQuick
import QtQuick.Layouts
import org.rift.settings

PageScaffold {
    id: page

    crumbs: Router.route === "addons/desktop"
        ? [{ text: i18nc("@title settings category", "Add-ons"), target: "addons" },
           { text: i18nc("@title settings page", "Desktop add-ons") }]
        : [{ text: i18nc("@title settings category", "Add-ons") }]

    AddonsSettings { id: addons }

    Text {
        Layout.fillWidth: true
        Layout.bottomMargin: Theme.s4
        text: i18nc("@info", "Built-in desktop add-ons included in every Raye Shade installation. Turning one off hides it without uninstalling anything.")
        font: Theme.body
        color: Theme.textSecondary
        wrapMode: Text.Wrap
    }

    SectionHeader {
        text: i18nc("@title:group", "Desktop add-ons")
        first: true
    }

    ToggleCard {
        objectName: "desktopIconOutlineToggle"
        searchId: "desktop-icon-outline"
        iconName: "org.rift.settings-addons"
        iconFallback: "preferences-desktop"
        title: i18nc("@title", "Desktop icon placement grid")
        description: i18nc("@info", "Show a subtle 3 × 3 rounded neutral placement grid around the desktop grid cell where a dragged icon will be placed")
        checked: addons.desktopIconOutline
        onToggled: addons.desktopIconOutline = checked
    }

    ToggleCard {
        objectName: "desktopEntryAnimationsToggle"
        searchId: "desktop-entry-animations"
        iconName: "org.rift.settings-addons"
        iconFallback: "preferences-desktop"
        title: i18nc("@title", "Desktop entry animations")
        description: i18nc("@info", "Fade and gently zoom in the wallpaper when the desktop appears, then reveal the taskbar from the bottom edge")
        checked: addons.desktopEntryAnimations
        onToggled: addons.desktopEntryAnimations = checked
    }

    ToggleCard {
        objectName: "animatedWallpaperToggle"
        searchId: "animated-wallpaper"
        iconName: "org.rift.settings-addons"
        iconFallback: "preferences-desktop"
        title: i18nc("@title", "Animated Wallpapers")
        description: i18nc("@info", "Use the animated 4K wallpaper that matches the light or dark theme instead of the static picture; it keeps playing when window animations are turned off")
        checked: addons.animatedWallpaper
        onToggled: addons.animatedWallpaper = checked
    }

    ToggleCard {
        objectName: "glassyToggle"
        searchId: "glassy"
        iconName: "org.rift.settings-addons"
        iconFallback: "preferences-desktop"
        title: i18nc("@title", "Liquid Glass")
        description: i18nc("@info", "Turn the taskbar, Start and the menus into clear liquid glass: their edges bend what is behind them and catch the light. Needs Transparency effects")
        checked: addons.glassy
        onToggled: addons.glassy = checked
    }

    ToggleCard {
        objectName: "floatingTaskbarToggle"
        searchId: "floating-taskbar"
        iconName: "org.rift.settings-addons"
        iconFallback: "preferences-desktop"
        title: i18nc("@title", "Floating taskbar")
        description: i18nc("@info", "Lift the taskbar off the screen edge and round its corners. It goes back to the edge while a window is maximized")
        checked: addons.floatingTaskbar
        onToggled: addons.floatingTaskbar = checked
    }

    ToggleCard {
        objectName: "systemMonitorToggle"
        searchId: "system-monitor"
        iconName: "org.rift.settings-addons"
        iconFallback: "preferences-desktop"
        title: i18n("System monitor")
        description: i18n("Processor, graphics and memory use on the taskbar")
        checked: addons.systemMonitor
        onToggled: addons.systemMonitor = checked
    }

    NavCard {
        objectName: "mouseSettingsCard"
        Layout.fillWidth: true
        iconName: "org.rift.settings-addons"
        iconFallback: "preferences-desktop"
        title: i18nc("@title", "Mouse settings")
        description: i18nc("@info", "Turn on the motion blur cursor and change the other mouse options")
        target: "devices/mouse#cursor-motion-blur"
    }

    Text {
        Layout.fillWidth: true
        text: i18nc("@info", "Desktop entry animations follow the reduced-motion setting and stay off when animation effects are disabled. Animated Wallpapers keeps playing because it is an explicit choice.")
        font: Theme.caption
        color: Theme.textSecondary
        wrapMode: Text.Wrap
    }
}
