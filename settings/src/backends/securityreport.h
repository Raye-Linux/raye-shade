// SPDX-License-Identifier: GPL-3.0-or-later

#pragma once

#include <QDateTime>
#include <QObject>
#include <QProcess>
#include <QVariantList>
#include <QtQml/qqmlregistration.h>

// The report of raye-security-audit, which only reads this PC's state: the
// security check of Device security. Nothing here changes a setting.
class SecurityReport : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    // {id, title, status, summary}; status is ok, attention, info or unknown
    Q_PROPERTY(QVariantList checks READ checks NOTIFY changed)
    // raye-security-audit is on this PC
    Q_PROPERTY(bool available READ available CONSTANT)
    Q_PROPERTY(bool running READ running NOTIFY changed)
    // the last check gave no report: the cards shown are older, or none
    Q_PROPERTY(bool failed READ failed NOTIFY changed)
    Q_PROPERTY(QDateTime checkedAt READ checkedAt NOTIFY changed)

public:
    explicit SecurityReport(QObject *parent = nullptr, const QString &program = QStringLiteral("raye-security-audit"));
    ~SecurityReport() override;

    // the checks of a JSON report, none when it is not one
    static QVariantList parse(const QByteArray &json);

    Q_INVOKABLE void refresh();
    // the whole report, in a terminal that stays open
    Q_INVOKABLE void openFullReport();

    bool available() const;
    QVariantList checks() const { return m_checks; }
    bool running() const { return m_process.state() != QProcess::NotRunning; }
    bool failed() const { return m_failed; }
    QDateTime checkedAt() const { return m_checkedAt; }

Q_SIGNALS:
    void changed();

private:
    void finish(bool normal);

    QProcess m_process;
    QString m_program;
    QVariantList m_checks;
    QDateTime m_checkedAt;
    bool m_failed = false;
};
