// SPDX-License-Identifier: GPL-3.0-or-later
// Add-ons: the built-in desktop add-ons live in riftshellrc [Addons].
// Icon outline and entry animations default to on, Animated Wallpaper to off
// (safe and predictable). Each toggles independently, writes with
// KConfig::Notify so the shell and desktop follow at once, and plain invalid
// values fall back to their default like ShellSettings reads them.
#include "addons.h"

#include <KConfig>
#include <KConfigGroup>
#include <QFile>
#include <QSignalSpy>
#include <QTemporaryDir>
#include <QTest>

class TestAddons : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void defaultsAreOn()
    {
        QTemporaryDir dir;
        QVERIFY(dir.isValid());
        const QString file = dir.filePath(QStringLiteral("riftshellrc"));
        AddonsSettings addons(file);
        QVERIFY(addons.desktopIconOutline());
        QVERIFY(addons.desktopEntryAnimations());
        QVERIFY(!addons.animatedWallpaper());
        QVERIFY(!addons.glassy());
        QVERIFY(!addons.floatingTaskbar());
        QVERIFY(!addons.frutigerAero());
        QVERIFY(addons.systemMonitor());
        // reading a default writes nothing
        QVERIFY(!QFile::exists(file));
    }

    void boolValuesMatchTheShell()
    {
        for (const char *yes : {"true", "1", "yes", "on", " TRUE "})
            QVERIFY2(AddonsSettings::boolValue(QString::fromLatin1(yes)), yes);
        for (const char *no : {"false", "0", "no", "off", " OFF "})
            QVERIFY2(!AddonsSettings::boolValue(QString::fromLatin1(no)), no);
        QVERIFY(AddonsSettings::boolValue(QStringLiteral("maybe")));
        QVERIFY(!AddonsSettings::boolValue(QStringLiteral("maybe"), false));
    }

    void invalidValuesFallBackToDefaults()
    {
        QTemporaryDir dir;
        QVERIFY(dir.isValid());
        const QString file = dir.filePath(QStringLiteral("riftshellrc"));
        {
            QFile f(file);
            QVERIFY(f.open(QIODevice::WriteOnly));
            f.write("[Addons]\nDesktopIconOutline=maybe\nDesktopEntryAnimations=\nAnimatedWallpaper=maybe\nGlassy=maybe\n");
        }
        AddonsSettings addons(file);
        QVERIFY(addons.desktopIconOutline());
        QVERIFY(addons.desktopEntryAnimations());
        QVERIFY(!addons.animatedWallpaper());
        QVERIFY(!addons.glassy());
        QVERIFY(!addons.floatingTaskbar());
        QVERIFY(!addons.frutigerAero());
        QVERIFY(addons.systemMonitor());
    }

    void eachToggleWritesAndPersists()
    {
        QTemporaryDir dir;
        QVERIFY(dir.isValid());
        const QString file = dir.filePath(QStringLiteral("riftshellrc"));
        {
            AddonsSettings addons(file);
            QSignalSpy changed(&addons, &AddonsSettings::changed);

            addons.setDesktopIconOutline(false);
            QCOMPARE(changed.count(), 1);
            QVERIFY(!addons.desktopIconOutline());
            QVERIFY(addons.desktopEntryAnimations());
            QCOMPARE(KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .readEntry("DesktopIconOutline", true), false);
            QVERIFY(!KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .hasKey("DesktopEntryAnimations"));

            // the same value again writes nothing and does not signal
            addons.setDesktopIconOutline(false);
            QCOMPARE(changed.count(), 1);

            addons.setDesktopEntryAnimations(false);
            QCOMPARE(changed.count(), 2);
            QVERIFY(!addons.desktopEntryAnimations());
            QCOMPARE(KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .readEntry("DesktopEntryAnimations", true), false);
            QVERIFY(!KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .hasKey("AnimatedWallpaper"));

            addons.setAnimatedWallpaper(true);
            QCOMPARE(changed.count(), 3);
            QVERIFY(addons.animatedWallpaper());
            QCOMPARE(KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .readEntry("AnimatedWallpaper", false), true);
            QCOMPARE(KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .readEntry("DesktopEntryAnimations", true), false);

            // the same value again writes nothing and does not signal
            addons.setAnimatedWallpaper(true);
            QCOMPARE(changed.count(), 3);
            addons.setGlassy(true);
            QCOMPARE(changed.count(), 4);
            QVERIFY(addons.glassy());
            // each is its own switch
            QVERIFY(!addons.floatingTaskbar());
            QVERIFY(!addons.frutigerAero());
            addons.setFloatingTaskbar(true);
            addons.setFrutigerAero(true);
            QCOMPARE(changed.count(), 6);
            addons.setSystemMonitor(false);
            QCOMPARE(changed.count(), 7);
            QVERIFY(!addons.systemMonitor());
            QVERIFY(!addons.cursorMotionBlur());
            addons.setCursorMotionBlur(true);
            QCOMPARE(changed.count(), 8);
            QVERIFY(addons.floatingTaskbar());
            QVERIFY(addons.animatedWallpaper());
            QCOMPARE(KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons")).readEntry("Glassy", false), true);
        }
        // a new Settings/session reads the persisted choices
        {
            AddonsSettings again(file);
            QVERIFY(!again.desktopIconOutline());
            QVERIFY(!again.desktopEntryAnimations());
            QVERIFY(again.animatedWallpaper());
            again.setDesktopIconOutline(true);
            QVERIFY(again.desktopIconOutline());
            QVERIFY(!again.desktopEntryAnimations());
            QVERIFY(again.animatedWallpaper());
            again.setDesktopEntryAnimations(true);
            QVERIFY(again.desktopEntryAnimations());
            QVERIFY(again.glassy());
            again.setAnimatedWallpaper(false);
            QVERIFY(again.glassy());
            again.setGlassy(false);
            QVERIFY(again.floatingTaskbar());
            QVERIFY(!again.systemMonitor());
            QVERIFY(again.frutigerAero());
            QVERIFY(again.cursorMotionBlur());
            QVERIFY(!again.glassy());
            QVERIFY(!again.animatedWallpaper());
            QCOMPARE(KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .readEntry("DesktopIconOutline", true), true);
            QCOMPARE(KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .readEntry("DesktopEntryAnimations", true), true);
            QCOMPARE(KConfig(file, KConfig::SimpleConfig).group(QStringLiteral("Addons"))
                         .readEntry("AnimatedWallpaper", false), false);
        }
    }
};

QTEST_GUILESS_MAIN(TestAddons)
#include "test_addons.moc"
