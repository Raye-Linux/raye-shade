// SPDX-License-Identifier: GPL-3.0-or-later

#include "securitytools.h"

#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonParseError>
#include <QRegularExpression>
#include <QStandardPaths>

using namespace Qt::StringLiterals;

namespace
{
// An inventory is a small JSON document; refuse anything wildly bigger.
constexpr qint64 MaxInventoryBytes = 2 * 1024 * 1024;
constexpr int InventoryTimeoutMs = 5000;
}

SecurityTools::SecurityTools(QObject *parent)
    : QObject(parent)
{
    readInventory();
}

SecurityTools::~SecurityTools()
{
    if (m_process) {
        m_process->disconnect(this);
        m_process->kill();
        m_process->waitForFinished(1000);
    }
}

void SecurityTools::setToolPath(const QString &path)
{
    m_toolPath = path;
}

void SecurityTools::setPrivilegeCommand(const QString &path)
{
    m_privilegeCommand = path;
}

QString SecurityTools::resolveTool() const
{
    if (!m_toolPath.isEmpty())
        return QFileInfo(m_toolPath).isExecutable() ? m_toolPath : QString();
    const QString fromEnv = QString::fromLocal8Bit(qgetenv("RAYE_SECURITY_TOOLS_BIN"));
    // An explicit override, used by the tests, is authoritative even when
    // its target does not exist, so a build machine's installed helper
    // cannot change the UI tests.
    if (!fromEnv.isEmpty())
        return QFileInfo(fromEnv).isExecutable() ? fromEnv : QString();
    return QStandardPaths::findExecutable(u"raye-security-tools"_s);
}

QString SecurityTools::resolvePrivilegeCommand() const
{
    if (!m_privilegeCommand.isEmpty())
        return m_privilegeCommand;
    return QStandardPaths::findExecutable(u"pkexec"_s);
}

QVariantMap SecurityTools::parseInventory(const QByteArray &json, bool *ok)
{
    if (ok)
        *ok = false;
    if (json.isEmpty() || json.size() > MaxInventoryBytes)
        return {};
    QJsonParseError error;
    const QJsonDocument doc = QJsonDocument::fromJson(json, &error);
    if (error.error != QJsonParseError::NoError || !doc.isObject())
        return {};
    const QJsonObject root = doc.object();
    const QJsonValue toolsValue = root.value(u"tools"_s);
    if (!toolsValue.isArray())
        return {};
    QVariantMap tools;
    const QJsonArray array = toolsValue.toArray();
    for (const QJsonValue &value : array) {
        if (!value.isObject())
            return {};
        const QVariantMap record = value.toObject().toVariantMap();
        const QString id = record.value(u"id"_s).toString();
        if (id.isEmpty() || record.value(u"state"_s).typeId() != QMetaType::QString)
            return {};
        tools.insert(id, record);
    }
    if (tools.isEmpty())
        return {};
    QVariantMap out;
    out.insert(u"available"_s, true);
    out.insert(u"tools"_s, tools);
    out.insert(u"summary"_s, root.value(u"summary"_s).toObject().toVariantMap());
    if (ok)
        *ok = true;
    return out;
}

void SecurityTools::readInventory()
{
    if (m_busy)
        return;
    const QString exe = resolveTool();
    if (exe.isEmpty()) {
        const bool hadState = m_available || !m_tools.isEmpty();
        m_available = false;
        m_tools.clear();
        m_summary.clear();
        if (hadState)
            Q_EMIT changed();
        return;
    }

    QProcess process;
    process.setProgram(exe);
    process.setArguments({u"inventory"_s, u"--json"_s});
    process.start();
    if (!process.waitForStarted(1500) || !process.waitForFinished(InventoryTimeoutMs)) {
        process.kill();
        process.waitForFinished(500);
        const bool hadState = m_available || !m_tools.isEmpty();
        m_available = false;
        m_tools.clear();
        m_summary.clear();
        if (hadState)
            Q_EMIT changed();
        return;
    }
    bool ok = false;
    QVariantMap parsed;
    if (process.exitStatus() == QProcess::NormalExit && process.exitCode() == 0)
        parsed = parseInventory(process.readAllStandardOutput(), &ok);
    m_available = ok;
    m_tools = ok ? parsed.value(u"tools"_s).toMap() : QVariantMap();
    m_summary = ok ? parsed.value(u"summary"_s).toMap() : QVariantMap();
    Q_EMIT changed();
}

void SecurityTools::refresh()
{
    if (m_busy)
        return;
    readInventory();
}

void SecurityTools::setBusy(bool busy)
{
    if (m_busy == busy)
        return;
    m_busy = busy;
    Q_EMIT busyChanged();
}

void SecurityTools::setMessage(const QString &message)
{
    if (m_lastMessage == message)
        return;
    m_lastMessage = message;
    Q_EMIT messageChanged();
}

void SecurityTools::install(const QString &toolId)
{
    runAction(u"install"_s, toolId);
}

void SecurityTools::repair(const QString &toolId)
{
    runAction(u"repair"_s, toolId);
}

void SecurityTools::uninstall(const QString &toolId)
{
    runAction(u"uninstall"_s, toolId);
}

void SecurityTools::runAction(const QString &action, const QString &toolId)
{
    static const QRegularExpression idPattern(u"^[a-z0-9-]+$"_s);
    if (m_busy) {
        const QString message = tr("Another action is still running.");
        setMessage(message);
        Q_EMIT actionFinished(false, message);
        return;
    }
    if (!idPattern.match(toolId).hasMatch()) {
        const QString message = tr("Unknown tool id.");
        setMessage(message);
        Q_EMIT actionFinished(false, message);
        return;
    }
    const QString tool = resolveTool();
    if (tool.isEmpty()) {
        const QString message = tr("raye-security-tools is not installed.");
        setMessage(message);
        Q_EMIT actionFinished(false, message);
        return;
    }
    const QString privilege = resolvePrivilegeCommand();
    if (privilege.isEmpty()) {
        const QString message = tr("pkexec is not available; run raye-security-tools %1 %2 --apply in a terminal.")
                                    .arg(action, toolId);
        setMessage(message);
        Q_EMIT actionFinished(false, message);
        return;
    }

    setBusy(true);
    setMessage(action == u"install"_s ? tr("Installing %1…").arg(toolId)
             : action == u"repair"_s ? tr("Repairing %1…").arg(toolId)
                                     : tr("Removing %1…").arg(toolId));

    auto *process = new QProcess(this);
    process->setProgram(privilege);
    process->setArguments({tool, action, toolId, u"--apply"_s, u"--json"_s});
    process->setProcessChannelMode(QProcess::MergedChannels);
    m_process = process;

    connect(process, &QProcess::finished, this, [this, process](int exitCode, QProcess::ExitStatus status) {
        if (m_process != process)
            return;
        const QByteArray output = process->readAllStandardOutput();
        bool ok = status == QProcess::NormalExit && exitCode == 0;
        QString message;
        const QJsonDocument doc = QJsonDocument::fromJson(output);
        if (doc.isObject() && doc.object().value(u"message"_s).isString())
            message = doc.object().value(u"message"_s).toString();
        if (message.isEmpty()) {
            const QString text = QString::fromUtf8(output).trimmed();
            message = text.isEmpty() ? (ok ? tr("Done.") : tr("The action failed.")) : text.right(300);
        }
        if (ok && doc.isObject() && doc.object().contains(u"ok"_s) && !doc.object().value(u"ok"_s).toBool())
            ok = false;
        finishAction(ok, message);
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (m_process != process || error != QProcess::FailedToStart)
            return;
        finishAction(false, tr("Could not start the privileged action: %1").arg(process->errorString()));
    });
    process->start();
}

void SecurityTools::finishAction(bool ok, const QString &message)
{
    if (m_process) {
        QProcess *process = m_process;
        m_process = nullptr;
        process->disconnect(this);
        process->deleteLater();
    }
    setBusy(false);
    setMessage(message);
    // Whatever happened, the helper's state is the truth again.
    readInventory();
    Q_EMIT actionFinished(ok, message);
}
