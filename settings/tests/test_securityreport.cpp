// SPDX-License-Identifier: GPL-3.0-or-later

#include "securityreport.h"

#include <QFile>
#include <QTemporaryDir>
#include <QTest>

class TestSecurityReport : public QObject
{
    Q_OBJECT

    QTemporaryDir m_dir;
    QString program(const QByteArray &body)
    {
        QFile file(m_dir.filePath(QStringLiteral("audit")));
        if (!file.open(QIODevice::WriteOnly | QIODevice::Truncate))
            return {};
        file.write("#!/bin/sh\n" + body);
        file.setPermissions(QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner);
        return file.fileName();
    }

private Q_SLOTS:
    void aReportBecomesCards()
    {
        SecurityReport report(nullptr, program("echo '{\"checks\":[{\"id\":\"firewall\",\"status\":\"ok\",\"title\":\"T\",\"summary\":\"S\"}]}'\n"));
        report.refresh();
        QTRY_VERIFY(!report.checks().isEmpty());
        QCOMPARE(report.checks().first().toMap().value(QStringLiteral("status")).toString(), QStringLiteral("ok"));
        QVERIFY(!report.failed());
        QVERIFY(report.checkedAt().isValid());
        QVERIFY(report.available());
    }

    void aBrokenOrMissingAuditSaysSo()
    {
        SecurityReport broken(nullptr, program("echo nonsense\n"));
        broken.refresh();
        QTRY_VERIFY(broken.failed());
        SecurityReport refused(nullptr, program("echo '{\"checks\":[{\"id\":\"x\"}]}'; exit 1\n"));
        refused.refresh();
        QTRY_VERIFY(refused.failed());
        QVERIFY(refused.checks().isEmpty());
        SecurityReport missing(nullptr, QStringLiteral("/nonexistent/audit"));
        QVERIFY(!missing.available());
        missing.refresh();
        QTRY_VERIFY(missing.failed());
        QVERIFY(!missing.running());
    }
};

QTEST_GUILESS_MAIN(TestSecurityReport)
#include "test_securityreport.moc"
