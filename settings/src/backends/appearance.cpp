// SPDX-License-Identifier: GPL-3.0-or-later
#include "appearance.h"

#include "addons.h"
#include "performance.h"
#include "wallpaper.h"

#include <KConfigGroup>
#include <KSharedConfig>
#include <QCollator>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCall>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLocale>
#include <QProcess>
#include <QStandardPaths>
#include <QUrl>

#include <algorithm>

namespace {

const QString night = QStringLiteral("org.rift.night.desktop");
const QString day = QStringLiteral("org.rift.day.desktop");
const QColor riftGray(0x6b, 0x6b, 0x6b);

KSharedConfigPtr globals()
{
    return KSharedConfig::openConfig(QStringLiteral("kdeglobals"));
}

QString localized(const QJsonObject &plugin, const QString &key)
{
    const QString language = QLocale().name().section(QLatin1Char('_'), 0, 0);
    const QString translated = plugin.value(QStringLiteral("%1[%2]").arg(key, language)).toString();
    return translated.isEmpty() ? plugin.value(key).toString() : translated;
}

int rank(const QString &id)
{
    if (id == night)
        return 0;
    if (id == day)
        return 1;
    return id.startsWith(QLatin1String("org.rift.")) ? 2 : 3;
}

} // namespace

AppearanceSettings::AppearanceSettings(QObject *parent)
    : QObject(parent)
{
    reload();
}

QStringList AppearanceSettings::swatchColors()
{
    // six by four, every one readable under white text (contrast 4:1 or more)
    return {QStringLiteral("#6b6b6b"), QStringLiteral("#777777"), QStringLiteral("#757575"), QStringLiteral("#6f6f6f"),
            QStringLiteral("#d6336c"), QStringLiteral("#d63c3c"), QStringLiteral("#c75a1a"), QStringLiteral("#b06a0a"),
            QStringLiteral("#8f7a0e"), QStringLiteral("#3f8f3a"), QStringLiteral("#16866b"), QStringLiteral("#0f7f93"),
            QStringLiteral("#2672d9"), QStringLiteral("#3d55e6"), QStringLiteral("#606060"), QStringLiteral("#6d6d6d"),
            QStringLiteral("#6e6e6e"), QStringLiteral("#a94a7f"), QStringLiteral("#5f6b7d"), QStringLiteral("#786353"),
            QStringLiteral("#3d7a52"), QStringLiteral("#2e6f99"), QStringLiteral("#8a5530"), QStringLiteral("#5d5d5d")};
}

QVariantList AppearanceSettings::swatches() const
{
    QVariantList list;
    for (const QString &c : swatchColors())
        list << QColor(c);
    return list;
}

int AppearanceSettings::swatchIndex(const QColor &color) const
{
    const QStringList colors = swatchColors();
    for (int i = 0; i < colors.size(); ++i) {
        const QColor s(colors.at(i));
        if (qAbs(s.red() - color.red()) + qAbs(s.green() - color.green()) + qAbs(s.blue() - color.blue()) <= 6)
            return i;
    }
    return -1;
}

QVariantList AppearanceSettings::scanThemes(const QStringList &folders, const QString &current)
{
    struct Theme {
        QString id, name, description, preview;
    };
    QList<Theme> themes;
    QStringList seen;
    for (const QString &folder : folders) {
        const QDir dir(folder);
        for (const QString &entry : dir.entryList(QDir::Dirs | QDir::NoDotAndDotDot, QDir::Name)) {
            QFile f(dir.filePath(entry + QLatin1String("/metadata.json")));
            if (!f.open(QIODevice::ReadOnly))
                continue;
            const QJsonObject plugin = QJsonDocument::fromJson(f.readAll()).object().value(QStringLiteral("KPlugin")).toObject();
            if (plugin.isEmpty())
                continue;
            const QString id = plugin.value(QStringLiteral("Id")).toString(entry);
            if (id.isEmpty() || seen.contains(id))
                continue;
            seen << id;
            const QString preview = dir.filePath(entry + QLatin1String("/contents/previews/preview.png"));
            themes << Theme{id, localized(plugin, QStringLiteral("Name")), localized(plugin, QStringLiteral("Description")),
                            QFileInfo::exists(preview) ? preview : QString()};
        }
    }
    QCollator collator;
    collator.setCaseSensitivity(Qt::CaseInsensitive);
    std::sort(themes.begin(), themes.end(), [&collator](const Theme &a, const Theme &b) {
        if (rank(a.id) != rank(b.id))
            return rank(a.id) < rank(b.id);
        return collator.compare(a.name, b.name) < 0;
    });
    QVariantList list;
    for (const Theme &t : std::as_const(themes)) {
        list << QVariantMap{{QStringLiteral("id"), t.id},
                            {QStringLiteral("name"), t.name.isEmpty() ? t.id : t.name},
                            {QStringLiteral("description"), t.description},
                            {QStringLiteral("preview"), t.preview.isEmpty() ? QUrl() : QUrl::fromLocalFile(t.preview)},
                            {QStringLiteral("current"), t.id == current},
                            {QStringLiteral("rift"), rank(t.id) < 3}};
    }
    return list;
}

QString AppearanceSettings::modeOf(const QString &scheme, const QColor &window)
{
    if (scheme.contains(QLatin1String("Day")) || scheme.contains(QLatin1String("Light")))
        return QStringLiteral("light");
    if (scheme.contains(QLatin1String("Night")) || scheme.contains(QLatin1String("Dark")))
        return QStringLiteral("dark");
    return window.isValid() && window.lightnessF() > 0.5 ? QStringLiteral("light") : QStringLiteral("dark");
}

QString AppearanceSettings::themeForMode(const QString &mode)
{
    if (mode == QLatin1String("light"))
        return day;
    if (mode == QLatin1String("dark"))
        return night;
    return {};
}

void AppearanceSettings::reload()
{
    globals()->reparseConfiguration();
    QStringList folders;
    for (const QString &dir : QStandardPaths::standardLocations(QStandardPaths::GenericDataLocation))
        folders << dir + QLatin1String("/plasma/look-and-feel");
    m_themes = scanThemes(folders, currentTheme());
    Q_EMIT changed();
}

QString AppearanceSettings::currentTheme() const
{
    return globals()->group(QStringLiteral("KDE")).readEntry("LookAndFeelPackage", night);
}

QString AppearanceSettings::modeFromGlobals()
{
    const KSharedConfigPtr g = globals();
    return modeOf(g->group(QStringLiteral("General")).readEntry("ColorScheme", QStringLiteral("RiftNight")),
                  g->group(QStringLiteral("Colors:Window")).readEntry("BackgroundNormal", QColor()));
}

QString AppearanceSettings::mode() const
{
    return modeFromGlobals();
}

QUrl AppearanceSettings::themeImage(const QString &mode)
{
    if (mode == QLatin1String("light"))
        return QUrl(QStringLiteral("file:///usr/share/wallpapers/Rift-Lumen/"));
    if (mode == QLatin1String("dark"))
        return QUrl(QStringLiteral("file:///usr/share/wallpapers/Rift/"));
    return {};
}

QUrl AppearanceSettings::motionSource(const QString &mode)
{
    if (mode == QLatin1String("light"))
        return QUrl(QStringLiteral("file:///usr/share/rift/wallpapers/motion/clair_rapide_4K.mp4"));
    if (mode == QLatin1String("dark"))
        return QUrl(QStringLiteral("file:///usr/share/rift/wallpapers/motion/sombre_rapide_4K.mp4"));
    return {};
}

QUrl AppearanceSettings::motionStill(const QString &mode)
{
    if (mode == QLatin1String("light"))
        return QUrl(QStringLiteral("file:///usr/share/rift/wallpapers/motion/clair_rapide_4K.jpg"));
    if (mode == QLatin1String("dark"))
        return QUrl(QStringLiteral("file:///usr/share/rift/wallpapers/motion/sombre_rapide_4K.jpg"));
    return {};
}

QString AppearanceSettings::themeWallpaperScript(const QString &mode, bool animated, bool aero)
{
    if (mode != QLatin1String("light") && mode != QLatin1String("dark"))
        return {};
    if (animated) {
        // Cover every screen. The plugin still rests while the desktop is
        // hidden or a full-screen window covers it; the theme animation is not
        // paused for battery, a maximized window or system animation effects
        // (light mode turns those off on low-memory PCs), so an animated
        // wallpaper the person chose explicitly never looks static or frozen.
        return BackgroundSettings::animatedScript(motionSource(mode), motionStill(mode), false, false, aero);
    }
    if (aero) {
        // the theme's own picture, drawn by the plugin that has the gloss
        const QUrl picture(themeImage(mode).toString() + QLatin1String("contents/images/3840x2160.png"));
        return BackgroundSettings::animatedScript(QUrl(), picture, false, false, true);
    }
    return BackgroundSettings::pictureScript(themeImage(mode), BackgroundSettings::fillModeNumber(QStringLiteral("fill")));
}

static void runInPlasma(const QString &script)
{
    QDBusMessage call = QDBusMessage::createMethodCall(QStringLiteral("org.kde.plasmashell"),
                                                       QStringLiteral("/PlasmaShell"),
                                                       QStringLiteral("org.kde.PlasmaShell"),
                                                       QStringLiteral("evaluateScript"));
    call << script;
    QDBusConnection::sessionBus().asyncCall(call);
}

void AppearanceSettings::applyThemeWallpaper(const QString &mode)
{
    const QString script = themeWallpaperScript(mode, AddonsSettings::animatedWallpaperEnabled(), AddonsSettings::frutigerAeroEnabled());
    if (!script.isEmpty())
        runInPlasma(script);
}

QString AppearanceSettings::floatingScript(bool floating)
{
    // only the taskbars this made float are put back: one the person made
    // float by hand stays so. rift-taskbar-sync's copies follow the main one.
    return QStringLiteral(R"js(
var on = %1;
panels().forEach(function (p) {
    if (!["org.rift.taskbar", "org.kde.plasma.icontasks", "org.kde.plasma.taskmanager"].some(function (t) { return p.widgets(t).length > 0; }))
        return;
    p.currentConfigGroup = ["Raye Shade"];
    var ours = String(p.readConfig("AddonFloat", "")) == "true";
    if (on && !p.floating) {
        p.writeConfig("AddonFloat", true);
        p.floating = true;
    } else if (!on && (ours || String(p.readConfig("Role", "")) == "secondary")) {
        p.writeConfig("AddonFloat", false);
        p.floating = false;
    }
});
)js").arg(floating ? QStringLiteral("true") : QStringLiteral("false"));
}

void AppearanceSettings::applyFloating(bool floating)
{
    runInPlasma(floatingScript(floating));
}

void AppearanceSettings::reapplyThemeWallpaper()
{
    const QString mode = modeFromGlobals();
    if (!mode.isEmpty())
        applyThemeWallpaper(mode);
}

void AppearanceSettings::applyPlasmaStyle(bool glassy)
{
    const QString glass = QStringLiteral("rift-glass");
    KSharedConfigPtr plasmarc = KSharedConfig::openConfig(QStringLiteral("plasmarc"));
    plasmarc->reparseConfiguration();
    KConfigGroup theme = plasmarc->group(QStringLiteral("Theme"));
    const bool current = theme.readEntry("name", QString()) == glass;
    if (glassy == current)
        return;
    // Plasma follows the key live, as plasma-apply-desktoptheme writes it
    if (glassy)
        theme.writeEntry("name", glass, KConfig::Notify);
    else
        theme.revertToDefault("name", KConfig::Notify);
    plasmarc->sync();
}

void AppearanceSettings::applyMenuGlass(bool glassy)
{
    const int clear = 50;
    KSharedConfigPtr riftrc = KSharedConfig::openConfig(QStringLiteral("riftrc"));
    riftrc->reparseConfiguration();
    KConfigGroup style = riftrc->group(QStringLiteral("Style"));
    const KConfig user(QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QLatin1String("/riftrc"), KConfig::SimpleConfig);
    const int chosen = user.group(QStringLiteral("Style")).readEntry("MenuOpacity", -1);
    if (chosen != (glassy ? -1 : clear))
        return;
    if (glassy)
        style.writeEntry("MenuOpacity", clear);
    else
        style.revertToDefault("MenuOpacity");
    riftrc->sync();
    QDBusConnection::sessionBus().send(QDBusMessage::createSignal(QStringLiteral("/RiftStyle"), QStringLiteral("org.rift.Style"),
                                                                  QStringLiteral("reparseConfiguration")));
}

void AppearanceSettings::applyGlassBlur(bool glassy)
{
    const int light = 3;
    KSharedConfigPtr kwinrc = KSharedConfig::openConfig(QStringLiteral("kwinrc"));
    kwinrc->reparseConfiguration();
    KConfigGroup blur = kwinrc->group(QStringLiteral("Effect-blur"));
    const KConfig user(QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QLatin1String("/kwinrc"), KConfig::SimpleConfig);
    const int chosen = user.group(QStringLiteral("Effect-blur")).readEntry("BlurStrength", -1);
    if (chosen != (glassy ? -1 : light))
        return;
    if (glassy)
        blur.writeEntry("BlurStrength", light);
    else
        blur.revertToDefault("BlurStrength");
    kwinrc->sync();
    // the blur reads its group again when told by name
    QDBusMessage call = QDBusMessage::createMethodCall(QStringLiteral("org.kde.KWin"), QStringLiteral("/Effects"),
                                                       QStringLiteral("org.kde.kwin.Effects"), QStringLiteral("reconfigureEffect"));
    call << QStringLiteral("blur");
    QDBusConnection::sessionBus().send(call);
}

QColor AppearanceSettings::accentOf(const KConfigGroup &general, const KConfigGroup &selection)
{
    const QColor accent = general.readEntry("AccentColor", QColor());
    if (accent.isValid())
        return accent;
    return selection.readEntry("BackgroundNormal", riftGray);
}

QColor AppearanceSettings::accentColor() const
{
    const KSharedConfigPtr g = globals();
    return accentOf(g->group(QStringLiteral("General")), g->group(QStringLiteral("Colors:Selection")));
}

bool AppearanceSettings::accentFromWallpaper() const
{
    return globals()->group(QStringLiteral("General")).readEntry("accentColorFromWallpaper", false);
}

bool AppearanceSettings::transparency() const
{
    return globals()->group(QStringLiteral("Raye Shade")).readEntry("TransparencyEffects", true);
}

bool AppearanceSettings::accentOnBorders() const
{
    return KSharedConfig::openConfig(QStringLiteral("riftrc"))->group(QStringLiteral("Windeco")).readEntry("AccentBorder", false);
}

bool AppearanceSettings::riftBorders() const
{
    return KSharedConfig::openConfig(QStringLiteral("kwinrc"))
               ->group(QStringLiteral("org.kde.kdecoration2"))
               .readEntry("library", QStringLiteral("org.rift.decoration"))
        == QLatin1String("org.rift.decoration");
}

bool AppearanceSettings::applyTheme(const QString &id)
{
    bool known = false;
    for (const QVariant &t : std::as_const(m_themes))
        known = known || t.toMap().value(QStringLiteral("id")).toString() == id;
    const QString tool = QStandardPaths::findExecutable(QStringLiteral("plasma-apply-lookandfeel"));
    if (!known || m_applying || tool.isEmpty())
        return false;

    // a theme brings its own accent: keep the one the user chose
    const bool automatic = accentFromWallpaper();
    const QColor accent = accentColor();
    m_applying = true;
    Q_EMIT changed();
    auto *process = new QProcess(this);
    connect(process, &QProcess::finished, this, [this, process, automatic, accent, id] {
        process->deleteLater();
        globals()->reparseConfiguration();
        m_applying = false;
        // plasma-apply-lookandfeel writes the new colour groups into the
        // account's kdeglobals but keeps the ColorScheme key only in
        // kdedefaults.  Readers that look the scheme up by name (Qt platform
        // theming, portal colour-scheme, GTK sync) need the key in the
        // account's own file, as plasma-apply-colorscheme writes it.  Always
        // rewrite the full scheme for the new mode, keeping the accent.
        if (automatic) {
            setAccentFromWallpaper(true);
            applyAccent(accentColor());
        } else {
            applyAccent(accent);
        }
        // the theme names its own Plasma style: put the glass back
        applyPlasmaStyle(AddonsSettings::glassyEnabled());
        applyFloating(AddonsSettings::floatingTaskbarEnabled());
        applyWallpaper(id);
        syncGtk();
        reload();
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (error != QProcess::FailedToStart)
            return;
        process->deleteLater();
        m_applying = false;
        Q_EMIT changed();
    });
    process->start(tool, {QStringLiteral("-a"), id});
    return true;
}

bool AppearanceSettings::setMode(const QString &mode)
{
    const QString theme = themeForMode(mode);
    if (theme.isEmpty() || theme == currentTheme())
        return false;
    return applyTheme(theme);
}

void AppearanceSettings::applyWallpaper(const QString &id)
{
    // The theme owns its wallpaper: Dark is Rift and Light is Rift-Lumen, on
    // every desktop; with the Animated Wallpaper add-on on it is the matching
    // Rift motion file instead. plasma-apply-lookandfeel writes
    // kdeglobals/kdedefaults but does not tell a running Plasma shell to switch
    // the desktop picture.
    if (id == day)
        applyThemeWallpaper(QStringLiteral("light"));
    else if (id == night)
        applyThemeWallpaper(QStringLiteral("dark"));
}

void AppearanceSettings::syncGtk()
{
    // plasma-apply-lookandfeel writes the KDE palette; make GTK 3/4 and
    // libadwaita follow the mode at once, not only when kded catches up.
    const QString tool = QStandardPaths::findExecutable(QStringLiteral("rift-color-sync"), {QStringLiteral("/usr/libexec")});
    if (!tool.isEmpty())
        QProcess::startDetached(tool, {});
}

void AppearanceSettings::applyAccent(const QColor &color)
{
    QStringList arguments{QStringLiteral("apply"), color.name(QColor::HexRgb)};
    QString tool = QStandardPaths::findExecutable(QStringLiteral("rift-accent"), {QStringLiteral("/usr/libexec")});
    if (tool.isEmpty()) {
        tool = QStandardPaths::findExecutable(QStringLiteral("plasma-apply-colorscheme"));
        arguments = {QStringLiteral("--accent-color"), color.name(QColor::HexRgb)};
    }
    if (tool.isEmpty()) {
        // no session tool (tests): the key alone
        KConfigGroup g = globals()->group(QStringLiteral("General"));
        g.writeEntry("AccentColor", color, KConfig::Notify);
        globals()->sync();
        Q_EMIT changed();
        return;
    }
    auto *process = new QProcess(this);
    connect(process, &QProcess::finished, this, [this, process] {
        process->deleteLater();
        globals()->reparseConfiguration();
        syncGtk();
        Q_EMIT changed();
    });
    connect(process, &QProcess::errorOccurred, process, [process](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart)
            process->deleteLater();
    });
    process->start(tool, arguments);
}

void AppearanceSettings::setAccentColor(const QColor &color)
{
    if (!color.isValid())
        return;
    KConfigGroup g = globals()->group(QStringLiteral("General"));
    g.writeEntry("accentColorFromWallpaper", false, KConfig::Notify);
    globals()->sync();
    applyAccent(color);
    Q_EMIT changed();
}

void AppearanceSettings::setAccentFromWallpaper(bool automatic)
{
    KConfigGroup g = globals()->group(QStringLiteral("General"));
    g.writeEntry("accentColorFromWallpaper", automatic, KConfig::Notify);
    globals()->sync();
    // back to manual: the colour shown now stays
    if (!automatic)
        applyAccent(accentColor());
    Q_EMIT changed();
}

void AppearanceSettings::setTransparency(bool on)
{
    PerformanceSettings::writeTransparency(on);
    reconfigureCompositor();
    Q_EMIT changed();
}

void AppearanceSettings::setAccentOnBorders(bool on)
{
    KSharedConfigPtr riftrc = KSharedConfig::openConfig(QStringLiteral("riftrc"));
    KConfigGroup g = riftrc->group(QStringLiteral("Windeco"));
    g.writeEntry("AccentBorder", on, KConfig::Notify);
    riftrc->sync();
    // the window borders read their file again on this signal
    QDBusConnection::sessionBus().send(
        QDBusMessage::createSignal(QStringLiteral("/KWin"), QStringLiteral("org.kde.KWin"), QStringLiteral("reloadConfig")));
    Q_EMIT changed();
}

void AppearanceSettings::reconfigureCompositor()
{
    QDBusConnection::sessionBus().asyncCall(QDBusMessage::createMethodCall(
        QStringLiteral("org.kde.KWin"), QStringLiteral("/KWin"), QStringLiteral("org.kde.KWin"), QStringLiteral("reconfigure")));
}
