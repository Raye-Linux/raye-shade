// SPDX-License-Identifier: GPL-3.0-or-later
// Add-ons, as the Settings page itself: the built-in desktop add-ons are
// shown with their own switch (icon outline and entry animations on,
// Animated Wallpaper off by default), and flipping one writes only its own
// riftshellrc [Addons] key so the shell/desktop follow at once.
#include "layout.h"

#include <KConfig>
#include <KConfigGroup>
#include <KLocalizedContext>
#include <KLocalizedString>
#include <KSharedConfig>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QQmlContext>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickView>
#include <QTemporaryDir>
#include <QTest>

namespace {

const char *pageId = "addons/desktop";
const char *pageFile = "pages/addons/AddonsPage.qml";

QQuickItem *rowWithId(QQuickItem *item, const QString &anchor)
{
    if (!item)
        return nullptr;
    if (item->property("searchId").toString() == anchor)
        return item;
    const auto children = item->childItems();
    for (QQuickItem *child : children)
        if (QQuickItem *found = rowWithId(child, anchor))
            return found;
    return nullptr;
}

} // namespace

class TestAddonsPage : public QObject
{
    Q_OBJECT

    QTemporaryDir m_dir;
    QString m_home;

    KConfigGroup group() const
    {
        KSharedConfigPtr config = KSharedConfig::openConfig(QStringLiteral("riftshellrc"));
        config->reparseConfiguration();
        return config->group(QStringLiteral("Addons"));
    }

    bool load(QQuickView *view, const char *file = pageFile, int height = 760) const
    {
        view->setResizeMode(QQuickView::SizeRootObjectToView);
        view->resize(1120, height);
        view->setSource(QUrl(QStringLiteral("qrc:/qt/qml/org/rift/settings/") + QLatin1String(file)));
        if (view->status() != QQuickView::Ready)
            return false;
        view->show();
        if (!QTest::qWaitForWindowExposed(view))
            return false;
        QTest::qWait(150);
        return true;
    }

    void clickRow(QQuickView *view, QQuickItem *row)
    {
        QVERIFY(row);
        QVERIFY(row->isVisible());
        QVERIFY(row->width() > 0 && row->height() > 0);
        const QPoint centre = row->mapToScene(QPointF(row->width() / 2, row->height() / 2)).toPoint();
        QTest::mouseClick(view, Qt::LeftButton, Qt::NoModifier, centre);
        QTest::qWait(80);
    }

private Q_SLOTS:
    void initTestCase()
    {
        KLocalizedString::setApplicationDomain("rift-settings");
        QVERIFY(m_dir.isValid());
        m_home = m_dir.filePath(QStringLiteral("config"));
        qputenv("XDG_CONFIG_HOME", m_home.toUtf8());
        qputenv("XDG_CONFIG_DIRS", m_dir.filePath(QStringLiteral("xdg")).toUtf8());
        qputenv("HOME", m_dir.filePath(QStringLiteral("home")).toUtf8());
        qputenv("DBUS_SESSION_BUS_ADDRESS", "unix:path=/nonexistent");
    }

    void init()
    {
        QDir(m_home).removeRecursively();
        QDir().mkpath(m_home);
        KSharedConfig::openConfig(QStringLiteral("riftshellrc"))->reparseConfiguration();
    }

    void pageIsInTheLayout()
    {
        QFile file(QStringLiteral(LAYOUT_FILE));
        QVERIFY(file.open(QIODevice::ReadOnly));
        const Layout layout = parseLayout(file.readAll(), QStringLiteral("en"));
        const Category *category = layout.category(QStringLiteral("addons"));
        QVERIFY(category);
        QCOMPARE(category->name, QStringLiteral("Add-ons"));
        QCOMPARE(category->landing, QLatin1String(pageFile));
        const Page *page = layout.page(QString::fromLatin1(pageId));
        QVERIFY(page);
        QCOMPARE(page->component, QLatin1String(pageFile));
        QCOMPARE(page->kcm, QString());
    }

    void bothAddonsAreOnByDefault()
    {
        QQmlEngine engine;
        engine.rootContext()->setContextObject(new KLocalizedContext(&engine));
        QQuickView view(&engine, nullptr);
        QVERIFY(load(&view));

        QQuickItem *outline = rowWithId(view.rootObject(), QStringLiteral("desktop-icon-outline"));
        QQuickItem *animations = rowWithId(view.rootObject(), QStringLiteral("desktop-entry-animations"));
        QQuickItem *animated = rowWithId(view.rootObject(), QStringLiteral("animated-wallpaper"));
        QVERIFY2(outline, "the icon placement outline switch is not on the page");
        QVERIFY2(animations, "the desktop entry animations switch is not on the page");
        QVERIFY2(animated, "the Animated Wallpaper switch is not on the page");
        QVERIFY(outline->isVisible());
        QVERIFY(animations->isVisible());
        QVERIFY(animated->isVisible());
        QVERIFY(outline->property("checked").toBool());
        QVERIFY(animations->property("checked").toBool());
        // the moving wallpaper is opt-in, safe by default
        QVERIFY(!animated->property("checked").toBool());
        QVERIFY(!QFile::exists(m_home + QStringLiteral("/riftshellrc")));
    }

    void eachSwitchWritesItsOwnKey()
    {
        QQmlEngine engine;
        engine.rootContext()->setContextObject(new KLocalizedContext(&engine));
        QQuickView view(&engine, nullptr);
        QVERIFY(load(&view, pageFile, 1000));

        QQuickItem *outline = rowWithId(view.rootObject(), QStringLiteral("desktop-icon-outline"));
        QQuickItem *animations = rowWithId(view.rootObject(), QStringLiteral("desktop-entry-animations"));
        QQuickItem *animated = rowWithId(view.rootObject(), QStringLiteral("animated-wallpaper"));
        QVERIFY(outline && animations && animated);

        clickRow(&view, outline);
        QVERIFY(!outline->property("checked").toBool());
        QCOMPARE(group().readEntry("DesktopIconOutline", true), false);
        QVERIFY(!group().hasKey("DesktopEntryAnimations"));
        QVERIFY(!group().hasKey("AnimatedWallpaper"));
        QVERIFY(animations->property("checked").toBool());
        QVERIFY(!animated->property("checked").toBool());

        clickRow(&view, animations);
        QVERIFY(!animations->property("checked").toBool());
        QCOMPARE(group().readEntry("DesktopEntryAnimations", true), false);
        QCOMPARE(group().readEntry("DesktopIconOutline", true), false);
        QVERIFY(!group().hasKey("AnimatedWallpaper"));

        clickRow(&view, animated);
        QVERIFY(animated->property("checked").toBool());
        QCOMPARE(group().readEntry("AnimatedWallpaper", false), true);
        QCOMPARE(group().readEntry("DesktopEntryAnimations", true), false);
        QCOMPARE(group().readEntry("DesktopIconOutline", true), false);

        clickRow(&view, outline);
        QVERIFY(outline->property("checked").toBool());
        QCOMPARE(group().readEntry("DesktopIconOutline", true), true);
        QCOMPARE(group().readEntry("DesktopEntryAnimations", true), false);
        QCOMPARE(group().readEntry("AnimatedWallpaper", false), true);

        clickRow(&view, animated);
        QVERIFY(!animated->property("checked").toBool());
        QCOMPARE(group().readEntry("AnimatedWallpaper", false), false);

        QQuickItem *glassy = rowWithId(view.rootObject(), QStringLiteral("glassy"));
        QVERIFY2(glassy, "the Liquid Glass switch is not on the page");
        QVERIFY(!glassy->property("checked").toBool());
        QVERIFY(!group().hasKey("Glassy"));
        clickRow(&view, glassy);
        QVERIFY(glassy->property("checked").toBool());
        QCOMPARE(group().readEntry("Glassy", false), true);
        QCOMPARE(group().readEntry("AnimatedWallpaper", false), false);
        clickRow(&view, glassy);
        QCOMPARE(group().readEntry("Glassy", false), false);

        QQuickItem *floating = rowWithId(view.rootObject(), QStringLiteral("floating-taskbar"));
        QVERIFY2(floating, "the Floating taskbar switch is not on the page");
        clickRow(&view, floating);
        QCOMPARE(group().readEntry("FloatingTaskbar", false), true);
        QCOMPARE(group().readEntry("Glassy", false), false);

        QQuickItem *monitor = rowWithId(view.rootObject(), QStringLiteral("system-monitor"));
        QVERIFY2(monitor, "the System monitor switch is not on the page");
        QVERIFY(monitor->property("checked").toBool());
        clickRow(&view, monitor);
        QCOMPARE(group().readEntry("SystemMonitor", true), false);
        QCOMPARE(group().readEntry("FloatingTaskbar", false), true);

        // the motion blur cursor has its switch in Mouse; this card leads to it
        auto *mouse = view.rootObject()->findChild<QQuickItem *>(QStringLiteral("mouseSettingsCard"));
        QVERIFY(mouse);
        QVERIFY(mouse->isVisible());
        QQuickView mousePage(&engine, nullptr);
        QVERIFY(load(&mousePage, "pages/devices/MousePage.qml", 1600));
        QCOMPARE(mouse->property("target").toString(), QStringLiteral("devices/mouse#cursor-motion-blur"));
        QVERIFY(rowWithId(mousePage.rootObject(), QStringLiteral("cursor-motion-blur")));
    }

    // the Easter egg: seven clicks on the version in About, and no switch
    void frutigerAeroIsHiddenInAbout()
    {
        QQmlEngine engine;
        engine.rootContext()->setContextObject(new KLocalizedContext(&engine));
        QQuickView addons(&engine, nullptr);
        QVERIFY(load(&addons));
        QVERIFY(!rowWithId(addons.rootObject(), QStringLiteral("frutiger-aero")));

        QQuickView view(&engine, nullptr);
        QVERIFY(load(&view, "pages/system/AboutPage.qml", 1600));
        auto *version = view.rootObject()->findChild<QQuickItem *>(QStringLiteral("versionRow"));
        QVERIFY(version);
        QTRY_VERIFY(version->isVisible() && version->height() > 0);
        QTest::qWait(400);
        const auto clicks = [&](int count) {
            for (int i = 0; i < count; ++i)
                clickRow(&view, version);
        };
        clicks(6);
        QVERIFY(!group().hasKey("FrutigerAero"));
        clicks(1);
        QCOMPARE(group().readEntry("FrutigerAero", false), true);
        clicks(7);
        QCOMPARE(group().readEntry("FrutigerAero", true), false);
    }
};

QTEST_MAIN(TestAddonsPage)
#include "test_addons_page.moc"
