// The live state of the 42-tool cybersecurity catalog in the Start menu.
// The catalog's packages.json knows which tools have a verified Ubuntu
// 26.04 archive package; this bridge asks the raye-security-tools add-on
// helper what is really installed on this machine, and runs its optional
// repair/install/uninstall actions through pkexec.
//
// SPDX-License-Identifier: GPL-3.0-or-later

#pragma once

#include <QObject>
#include <QPointer>
#include <QProcess>
#include <QString>
#include <QVariantMap>
#include <qqmlregistration.h>

class SecurityTools : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    // false when raye-security-tools is absent or its inventory failed:
    // the catalog page then falls back to its static ISO status and offers
    // no install or repair action.
    Q_PROPERTY(bool available READ available NOTIFY changed)
    // catalog tool id -> state record from `raye-security-tools inventory --json`
    Q_PROPERTY(QVariantMap tools READ tools NOTIFY changed)
    Q_PROPERTY(QVariantMap summary READ summary NOTIFY changed)
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    Q_PROPERTY(QString lastMessage READ lastMessage NOTIFY messageChanged)

public:
    explicit SecurityTools(QObject *parent = nullptr);
    ~SecurityTools() override;

    bool available() const { return m_available; }
    QVariantMap tools() const { return m_tools; }
    QVariantMap summary() const { return m_summary; }
    bool busy() const { return m_busy; }
    QString lastMessage() const { return m_lastMessage; }

    // Read the helper's inventory again. Read-only and safe to call often.
    Q_INVOKABLE void refresh();
    // Optional, privileged actions of raye-security-tools; each asks pkexec
    // and reports through actionFinished(). They never run a scan or start
    // a tool.
    Q_INVOKABLE void install(const QString &toolId);
    Q_INVOKABLE void repair(const QString &toolId);
    Q_INVOKABLE void uninstall(const QString &toolId);

    // C++ only, for the tests and tools: override the helper and the
    // privilege command instead of looking them up on PATH.
    void setToolPath(const QString &path);
    void setPrivilegeCommand(const QString &path);

    // Parse `inventory --json` into {"available": true, "tools": {id: {...}},
    // "summary": {...}}; malformed output returns an empty map and sets *ok
    // to false.
    static QVariantMap parseInventory(const QByteArray &json, bool *ok = nullptr);

Q_SIGNALS:
    void changed();
    void busyChanged();
    void messageChanged();
    void actionFinished(bool ok, const QString &message);

private:
    void readInventory();
    void runAction(const QString &action, const QString &toolId);
    void finishAction(bool ok, const QString &message);
    QString resolveTool() const;
    QString resolvePrivilegeCommand() const;
    void setBusy(bool busy);
    void setMessage(const QString &message);

    QString m_toolPath;
    QString m_privilegeCommand;
    QVariantMap m_tools;
    QVariantMap m_summary;
    QString m_lastMessage;
    bool m_available = false;
    bool m_busy = false;
    QPointer<QProcess> m_process;
};
