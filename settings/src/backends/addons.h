// SPDX-License-Identifier: GPL-3.0-or-later
// Add-ons: built-in desktop features included in every normal Raye Shade
// installation. Each is an on/off switch in riftshellrc [Addons], which the
// shell and the desktop follow live through KConfigWatcher:
//   DesktopIconOutline      neutral 3 x 3 rounded icon placement grid (default on)
//   DesktopEntryAnimations  wallpaper fade/zoom + taskbar reveal (default on)
//   AnimatedWallpaper       theme-matched animated wallpaper (default off)
//   Glassy                  Liquid Glass: clear glass that bends what is behind it (default off)
//   FloatingTaskbar         the taskbar floats off the screen edge (default off)
//   SystemMonitor           CPU, GPU and memory use on the taskbar (default on)
//   CursorMotionBlur        a soft streak behind the pointer; its switch is in Mouse (default off)
//   FrutigerAero            glossy theme wallpaper; no switch: seven clicks on
//                           the version in System > About (default off)
#pragma once

#include <KConfigWatcher>
#include <KSharedConfig>
#include <QObject>
#include <QtQml/qqmlregistration.h>

class AddonsSettings : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    Q_PROPERTY(bool desktopIconOutline READ desktopIconOutline WRITE setDesktopIconOutline NOTIFY changed)
    Q_PROPERTY(bool desktopEntryAnimations READ desktopEntryAnimations WRITE setDesktopEntryAnimations NOTIFY changed)
    Q_PROPERTY(bool animatedWallpaper READ animatedWallpaper WRITE setAnimatedWallpaper NOTIFY changed)
    Q_PROPERTY(bool glassy READ glassy WRITE setGlassy NOTIFY changed)
    Q_PROPERTY(bool floatingTaskbar READ floatingTaskbar WRITE setFloatingTaskbar NOTIFY changed)
    Q_PROPERTY(bool systemMonitor READ systemMonitor WRITE setSystemMonitor NOTIFY changed)
    Q_PROPERTY(bool cursorMotionBlur READ cursorMotionBlur WRITE setCursorMotionBlur NOTIFY changed)
    Q_PROPERTY(bool frutigerAero READ frutigerAero WRITE setFrutigerAero NOTIFY changed)

public:
    explicit AddonsSettings(QObject *parent = nullptr);
    // for the tests: another file than the user's riftshellrc
    explicit AddonsSettings(const QString &configFile, QObject *parent = nullptr);

    bool desktopIconOutline() const;
    void setDesktopIconOutline(bool on);
    bool desktopEntryAnimations() const;
    void setDesktopEntryAnimations(bool on);
    bool animatedWallpaper() const;
    void setAnimatedWallpaper(bool on);
    bool glassy() const;
    void setGlassy(bool on);
    bool floatingTaskbar() const;
    void setFloatingTaskbar(bool on);
    bool systemMonitor() const;
    void setSystemMonitor(bool on);
    bool cursorMotionBlur() const;
    void setCursorMotionBlur(bool on);
    bool frutigerAero() const;
    void setFrutigerAero(bool on);

    // the AnimatedWallpaper switch of the user's riftshellrc (default off),
    // read by the theme wallpaper when the desktop theme is applied
    static bool animatedWallpaperEnabled();
    // the same for the others that are off by default
    static bool glassyEnabled();
    static bool floatingTaskbarEnabled();
    static bool frutigerAeroEnabled();

    // how the shell reads a bool: true/1/yes/on, false/0/no/off, else fallback
    static bool boolValue(const QString &text, bool fallback = true);

Q_SIGNALS:
    void changed();

private:
    bool read(const char *key, bool fallback) const;
    bool write(const char *key, bool on, bool fallback);

    KSharedConfigPtr m_config;
    KConfigWatcher::Ptr m_watcher;
};
