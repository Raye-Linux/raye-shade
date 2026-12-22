// SecurityTools: reading the raye-security-tools inventory and running its
// optional install/repair/uninstall actions through the privilege command.
//
// SPDX-License-Identifier: GPL-3.0-or-later

#include "securitytools.h"

#include <QFile>
#include <QSignalSpy>
#include <QTemporaryDir>
#include <QTest>

using namespace Qt::StringLiterals;

static QByteArray inventoryJson(const QString &socatState, const QString &nmapState)
{
    QByteArray json = QByteArrayLiteral("{\"schema\":1,\"os_target\":\"Raye Shade\",\"summary\":{\"total\":2},\"tools\":[");
    json += QByteArrayLiteral("{\"id\":\"socat\",\"name\":\"Socat\",\"state\":\"");
    json += socatState.toUtf8();
    json += QByteArrayLiteral("\",\"can_uninstall\":true},");
    json += QByteArrayLiteral("{\"id\":\"nmap\",\"name\":\"Nmap\",\"state\":\"");
    json += nmapState.toUtf8();
    json += QByteArrayLiteral("\",\"can_install\":true}]}");
    return json;
}

class TestSecurityTools : public QObject
{
    Q_OBJECT

private:
    QTemporaryDir m_dir;

    QString writeScript(const QString &name, const QByteArray &body)
    {
        const QString path = m_dir.filePath(name);
        QFile f(path);
        if (!f.open(QIODevice::WriteOnly))
            qFatal("cannot write test script");
        f.write(body);
        f.close();
        f.setPermissions(QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner);
        return path;
    }

    QString inventoryHelper(const QByteArray &json)
    {
        QByteArray body = QByteArrayLiteral("#!/bin/sh\nif [ \"$1\" = \"inventory\" ]; then\nprintf '%s\\n' '");
        body += json;
        body += QByteArrayLiteral("'\nexit 0\nfi\nexit 2\n");
        return writeScript(u"raye-security-tools"_s, body);
    }

    QStringList readLines(const QString &path)
    {
        QFile f(path);
        if (!f.open(QIODevice::ReadOnly))
            return {};
        return QString::fromUtf8(f.readAll()).split(u'\n', Qt::SkipEmptyParts);
    }

private Q_SLOTS:
    void initTestCase()
    {
        QVERIFY(m_dir.isValid());
    }

    void parseInventoryRejectsBadInput()
    {
        bool ok = true;
        QVERIFY(SecurityTools::parseInventory("{not json", &ok).isEmpty());
        QVERIFY(!ok);
        QVERIFY(SecurityTools::parseInventory("{}", &ok).isEmpty());
        QVERIFY(!ok);
        QVERIFY(SecurityTools::parseInventory("{\"tools\":[]}", &ok).isEmpty());
        QVERIFY(!ok);
        QVERIFY(SecurityTools::parseInventory("{\"tools\":[{\"name\":\"no id\"}]}", &ok).isEmpty());
        QVERIFY(!ok);
        const QVariantMap parsed = SecurityTools::parseInventory(inventoryJson(u"installed"_s, u"absent"_s), &ok);
        QVERIFY(ok);
        QCOMPARE(parsed.value(u"available"_s).toBool(), true);
        const QVariantMap tools = parsed.value(u"tools"_s).toMap();
        QCOMPARE(tools.size(), 2);
        QCOMPARE(tools.value(u"socat"_s).toMap().value(u"state"_s).toString(), u"installed"_s);
        QCOMPARE(tools.value(u"nmap"_s).toMap().value(u"can_install"_s).toBool(), true);
    }

    void readsLiveInventoryAndRefreshes()
    {
        SecurityTools tools;
        tools.setToolPath(inventoryHelper(inventoryJson(u"installed"_s, u"absent"_s)));
        QSignalSpy changed(&tools, &SecurityTools::changed);
        tools.refresh();
        QVERIFY(changed.count() >= 1);
        QVERIFY(tools.available());
        QCOMPARE(tools.tools().size(), 2);
        QCOMPARE(tools.tools().value(u"socat"_s).toMap().value(u"state"_s).toString(), u"installed"_s);
        QCOMPARE(tools.summary().value(u"total"_s).toInt(), 2);

        // A helper whose inventory changes is picked up on the next refresh.
        inventoryHelper(inventoryJson(u"installed-but-failing"_s, u"installed"_s));
        tools.refresh();
        QVERIFY(tools.available());
        QCOMPARE(tools.tools().value(u"socat"_s).toMap().value(u"state"_s).toString(),
                 u"installed-but-failing"_s);
        QCOMPARE(tools.tools().value(u"nmap"_s).toMap().value(u"state"_s).toString(), u"installed"_s);
    }

    void unavailableWhenHelperIsMissingOrBroken()
    {
        SecurityTools tools;
        tools.setToolPath(m_dir.filePath(u"does-not-exist"_s));
        tools.refresh();
        QVERIFY(!tools.available());
        QVERIFY(tools.tools().isEmpty());

        tools.setToolPath(writeScript(u"broken"_s, "#!/bin/sh\necho not-json\nexit 0\n"));
        tools.refresh();
        QVERIFY(!tools.available());
        QVERIFY(tools.tools().isEmpty());

        tools.setToolPath(writeScript(u"failing"_s, "#!/bin/sh\nexit 3\n"));
        tools.refresh();
        QVERIFY(!tools.available());
    }

    void installRunsTheHelperThroughThePrivilegeCommand()
    {
        SecurityTools tools;
        const QString helper = inventoryHelper(inventoryJson(u"installed"_s, u"absent"_s));
        const QString log = m_dir.filePath(u"action-args"_s);
        QByteArray privilegeBody = QByteArrayLiteral("#!/bin/sh\nprintf '%s\\n' \"$@\" > \"");
        privilegeBody += log.toUtf8();
        privilegeBody += QByteArrayLiteral("\"\nprintf '%s\\n' '{\"ok\":true,\"action\":\"install\",\"tool\":\"nmap\",\"applied\":true,\"message\":\"install nmap from the archive\"}'\nexit 0\n");
        const QString privilege = writeScript(u"pkexec-ok"_s, privilegeBody);
        tools.setToolPath(helper);
        tools.setPrivilegeCommand(privilege);
        tools.refresh();
        QVERIFY(tools.available());

        QSignalSpy finished(&tools, &SecurityTools::actionFinished);
        tools.install(u"nmap"_s);
        QTRY_COMPARE(finished.count(), 1);
        QCOMPARE(finished.at(0).at(0).toBool(), true);
        QVERIFY(finished.at(0).at(1).toString().contains(u"install nmap"_s));
        QVERIFY(!tools.busy());
        QCOMPARE(tools.lastMessage(), u"install nmap from the archive"_s);
        QCOMPARE(readLines(log), QStringList({helper, u"install"_s, u"nmap"_s, u"--apply"_s, u"--json"_s}));
        // after the action the state was read again
        QCOMPARE(tools.tools().value(u"nmap"_s).toMap().value(u"state"_s).toString(), u"absent"_s);
    }

    void failedActionReportsTheHelpersMessage()
    {
        SecurityTools tools;
        const QString helper = inventoryHelper(inventoryJson(u"installed-but-failing"_s, u"absent"_s));
        const QString privilege = writeScript(u"pkexec-deny"_s,
            "#!/bin/sh\n"
            "printf '%s\\n' '{\"ok\":false,\"message\":\"Not authorized\"}'\n"
            "exit 1\n");
        tools.setToolPath(helper);
        tools.setPrivilegeCommand(privilege);
        tools.refresh();
        QSignalSpy finished(&tools, &SecurityTools::actionFinished);
        tools.repair(u"wireshark"_s);
        QTRY_COMPARE(finished.count(), 1);
        QCOMPARE(finished.at(0).at(0).toBool(), false);
        QCOMPARE(finished.at(0).at(1).toString(), u"Not authorized"_s);
        QVERIFY(!tools.busy());
    }

    void rejectsBadIdsAndSecondActionWhileBusy()
    {
        SecurityTools tools;
        const QString helper = inventoryHelper(inventoryJson(u"installed"_s, u"absent"_s));
        const QString log = m_dir.filePath(u"slow-args"_s);
        QByteArray privilegeBody = QByteArrayLiteral("#!/bin/sh\nprintf '%s\\n' \"$@\" >> \"");
        privilegeBody += log.toUtf8();
        privilegeBody += QByteArrayLiteral("\"\nsleep 0.3\nprintf '%s\\n' '{\"ok\":true,\"message\":\"done\"}'\nexit 0\n");
        const QString privilege = writeScript(u"pkexec-slow"_s, privilegeBody);
        tools.setToolPath(helper);
        tools.setPrivilegeCommand(privilege);
        tools.refresh();

        QSignalSpy finished(&tools, &SecurityTools::actionFinished);
        tools.uninstall(u"nmap; rm -rf /"_s);
        QCOMPARE(finished.count(), 1);
        QCOMPARE(finished.at(0).at(0).toBool(), false);
        QVERIFY(!tools.busy());

        tools.repair(u"wireshark"_s);
        QVERIFY(tools.busy());
        tools.install(u"socat"_s);
        QCOMPARE(finished.count(), 2);
        QCOMPARE(finished.at(1).at(0).toBool(), false);
        QVERIFY(finished.at(1).at(1).toString().contains(u"still running"_s));
        QTRY_COMPARE_WITH_TIMEOUT(finished.count(), 3, 5000);
        QCOMPARE(finished.at(2).at(0).toBool(), true);
        QVERIFY(!tools.busy());
        const QStringList args = readLines(log);
        QCOMPARE(args, QStringList({helper, u"repair"_s, u"wireshark"_s, u"--apply"_s, u"--json"_s}));
    }
};

QTEST_GUILESS_MAIN(TestSecurityTools)
#include "tst_securitytools.moc"
