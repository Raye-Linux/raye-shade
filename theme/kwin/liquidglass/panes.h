#pragma once

#include <QList>
#include <QRect>
#include <QVector4D>

// One piece of glass: a rounded rectangle.
struct Pane
{
    QRect box;
    // top left, top right, bottom right, bottom left
    QVector4D radius;
};

// The panes a blur region is made of. A client sends its rounded shapes as
// strips, and a window can hold several (the notification centre has two
// cards): strips that touch are one pane, and its corners are read back from
// how far its first and last strips stand in. A shape that is no rounded
// rectangle gives no pane.
QList<Pane> panesOf(const QList<QRect> &rects);
