/*
 * SPDX-FileCopyrightText: 2014 Hugo Pereira Da Costa <hugo.pereira@free.fr>
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#include "riftstyleplugin.h"
#include "riftstyle.h"

#include <QApplication>

namespace Rift
{
//_________________________________________________
QStyle *StylePlugin::create(const QString &key)
{
    // keys() advertises "Raye Shade" (the name kdeglobals widgetStyle and
    // the Look-and-Feel defaults ask for); keep "rift" as an alias for old
    // configs and tests.  Returning nullptr for the advertised key made Qt
    // fall back to its high-contrast-inverse style and dark default palette
    // for every Qt Widgets app.
    if (key.compare(QLatin1String("Raye Shade"), Qt::CaseInsensitive) == 0
        || key.compare(QLatin1String("rift"), Qt::CaseInsensitive) == 0) {
        return new Style;
    }
    return nullptr;
}

//_________________________________________________
QStringList StylePlugin::keys() const
{
    return QStringList(QStringLiteral("Raye Shade"));
}

}
