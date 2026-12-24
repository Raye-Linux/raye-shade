// SPDX-License-Identifier: GPL-3.0-or-later

#include "securityreport.h"

#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QStandardPaths>

SecurityReport::SecurityReport(QObject *parent, const QString &program)
    : QObject(parent)
    , m_program(program)
{
    m_process.setProcessChannelMode(QProcess::ForwardedErrorChannel);
    connect(&m_process, &QProcess::stateChanged, this, &SecurityReport::changed);
    connect(&m_process, &QProcess::finished, this, [this](int code, QProcess::ExitStatus status) {
        finish(status == QProcess::NormalExit && code == 0);
    });
    connect(&m_process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
        // the other errors also end with finished()
        if (error == QProcess::FailedToStart)
            finish(false);
    });
}

SecurityReport::~SecurityReport()
{
    m_process.disconnect(this);
    m_process.kill();
    m_process.waitForFinished(1000);
}

QVariantList SecurityReport::parse(const QByteArray &json)
{
    QVariantList checks;
    const QJsonArray list = QJsonDocument::fromJson(json).object().value(QLatin1String("checks")).toArray();
    for (const QJsonValue &value : list) {
        const QJsonObject check = value.toObject();
        QVariantMap row;
        for (const char *key : {"id", "title", "status", "summary"})
            row.insert(QLatin1String(key), check.value(QLatin1String(key)).toString());
        checks.append(row);
    }
    return checks;
}

bool SecurityReport::available() const
{
    return !QStandardPaths::findExecutable(m_program).isEmpty();
}

void SecurityReport::refresh()
{
    if (running())
        return;
    // each command the audit asks gets 20 s, not the 10 min of a scan
    m_process.start(m_program, {QStringLiteral("--json"), QStringLiteral("--timeout"), QStringLiteral("20")},
                    QIODevice::ReadOnly);
}

void SecurityReport::finish(bool normal)
{
    const QVariantList checks = normal ? parse(m_process.readAllStandardOutput()) : QVariantList();
    m_failed = checks.isEmpty();
    if (!m_failed) {
        m_checks = checks;
        m_checkedAt = QDateTime::currentDateTime();
    }
    Q_EMIT changed();
}

void SecurityReport::openFullReport()
{
    QProcess::startDetached(QStringLiteral("konsole"), {QStringLiteral("--hold"), QStringLiteral("-e"), m_program});
}
