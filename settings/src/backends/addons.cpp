// SPDX-License-Identifier: GPL-3.0-or-later
#include "addons.h"

#include "appearance.h"

#include <KConfigGroup>

namespace {
const QString addonsGroup = QStringLiteral("Addons");
const char *iconOutlineKey = "DesktopIconOutline";
const char *entryAnimationsKey = "DesktopEntryAnimations";
const char *animatedWallpaperKey = "AnimatedWallpaper";
const char *glassyKey = "Glassy";
const char *floatingTaskbarKey = "FloatingTaskbar";
const char *systemMonitorKey = "SystemMonitor";
const char *cursorMotionBlurKey = "CursorMotionBlur";
const char *frutigerAeroKey = "FrutigerAero";

// a default-off switch of the user's riftshellrc, read fresh
bool enabledNow(const char *key)
{
    KSharedConfigPtr config = KSharedConfig::openConfig(QStringLiteral("riftshellrc"));
    config->reparseConfiguration();
    return AddonsSettings::boolValue(config->group(addonsGroup).readEntry(QString::fromLatin1(key), QStringLiteral("false")), false);
}
}

AddonsSettings::AddonsSettings(QObject *parent)
    : AddonsSettings(QString(), parent)
{
}

AddonsSettings::AddonsSettings(const QString &configFile, QObject *parent)
    : QObject(parent)
{
    m_config = configFile.isEmpty()
        ? KSharedConfig::openConfig(QStringLiteral("riftshellrc"))
        : KSharedConfig::openConfig(configFile, KConfig::SimpleConfig);
    if (configFile.isEmpty()) {
        m_watcher = KConfigWatcher::create(m_config);
        connect(m_watcher.data(), &KConfigWatcher::configChanged, this, [this](const KConfigGroup &group) {
            if (group.name() == addonsGroup)
                Q_EMIT changed();
        });
    }
}

bool AddonsSettings::boolValue(const QString &text, bool fallback)
{
    const QString v = text.trimmed().toLower();
    if (v == QLatin1String("true") || v == QLatin1String("1") || v == QLatin1String("yes") || v == QLatin1String("on"))
        return true;
    if (v == QLatin1String("false") || v == QLatin1String("0") || v == QLatin1String("no") || v == QLatin1String("off"))
        return false;
    return fallback;
}

bool AddonsSettings::read(const char *key, bool fallback) const
{
    const QString raw = m_config->group(addonsGroup).readEntry(QString::fromLatin1(key),
                                                               fallback ? QStringLiteral("true") : QStringLiteral("false"));
    return boolValue(raw, fallback);
}

bool AddonsSettings::write(const char *key, bool on, bool fallback)
{
    KConfigGroup group = m_config->group(addonsGroup);
    const QString name = QString::fromLatin1(key);
    if (on == read(key, fallback) && group.hasKey(name))
        return false;
    group.writeEntry(name, on, KConfig::Notify);
    m_config->sync();
    Q_EMIT changed();
    return true;
}

bool AddonsSettings::desktopIconOutline() const
{
    return read(iconOutlineKey, true);
}

void AddonsSettings::setDesktopIconOutline(bool on)
{
    write(iconOutlineKey, on, true);
}

bool AddonsSettings::desktopEntryAnimations() const
{
    return read(entryAnimationsKey, true);
}

void AddonsSettings::setDesktopEntryAnimations(bool on)
{
    write(entryAnimationsKey, on, true);
}

bool AddonsSettings::animatedWallpaper() const
{
    return read(animatedWallpaperKey, false);
}

bool AddonsSettings::animatedWallpaperEnabled()
{
    return enabledNow(animatedWallpaperKey);
}

void AddonsSettings::setAnimatedWallpaper(bool on)
{
    const bool changed = write(animatedWallpaperKey, on, false);
    // the switch turns the desktop wallpaper itself: apply the matching
    // animation or picture at once. A test's own file never touches the shell.
    if (changed && m_watcher)
        AppearanceSettings::reapplyThemeWallpaper();
}

bool AddonsSettings::glassy() const
{
    return read(glassyKey, false);
}

bool AddonsSettings::glassyEnabled()
{
    return enabledNow(glassyKey);
}

void AddonsSettings::setGlassy(bool on)
{
    const bool changed = write(glassyKey, on, false);
    // the shell's own surfaces and the lens at their edges (the KWin effect
    // rift_liquidglass) follow the key; Plasma's, the menus of the
    // applications and the blur have settings of their own
    if (changed && m_watcher) {
        AppearanceSettings::applyPlasmaStyle(on);
        AppearanceSettings::applyMenuGlass(on);
        AppearanceSettings::applyGlassBlur(on);
    }
}

bool AddonsSettings::floatingTaskbar() const
{
    return read(floatingTaskbarKey, false);
}

bool AddonsSettings::floatingTaskbarEnabled()
{
    return enabledNow(floatingTaskbarKey);
}

void AddonsSettings::setFloatingTaskbar(bool on)
{
    if (write(floatingTaskbarKey, on, false) && m_watcher)
        AppearanceSettings::applyFloating(on);
}

bool AddonsSettings::systemMonitor() const
{
    return read(systemMonitorKey, true);
}

void AddonsSettings::setSystemMonitor(bool on)
{
    write(systemMonitorKey, on, true);
}

bool AddonsSettings::cursorMotionBlur() const
{
    return read(cursorMotionBlurKey, false);
}

void AddonsSettings::setCursorMotionBlur(bool on)
{
    // the KWin effect rift_cursorblur follows the key
    write(cursorMotionBlurKey, on, false);
}

bool AddonsSettings::frutigerAero() const
{
    return read(frutigerAeroKey, false);
}

bool AddonsSettings::frutigerAeroEnabled()
{
    return enabledNow(frutigerAeroKey);
}

void AddonsSettings::setFrutigerAero(bool on)
{
    if (write(frutigerAeroKey, on, false) && m_watcher)
        AppearanceSettings::reapplyThemeWallpaper();
}
