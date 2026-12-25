#pragma once

#include <QList>
#include <QPointF>
#include <QRectF>
#include <chrono>

// where the pointer has just been
class Trail
{
public:
    using Time = std::chrono::steady_clock::time_point;

    // one faint print of the pointer; many of them, close together, are the blur
    struct Stamp
    {
        QPointF pos;
        float weight; // 0 at the old end, 1 at the pointer
    };

    void move(const QPointF &from, const QPointF &to, Time now);
    // forgets what is too old to show
    void prune(Time now);
    void clear();
    bool isEmpty() const;
    // around the places themselves; the pointer's picture comes on top
    QRectF bounds() const;
    // from the oldest to the newest, evenly spaced; spacing is their distance
    QList<Stamp> stamps(Time now, double *spacing) const;

private:
    struct Point
    {
        QPointF pos;
        Time time;
    };
    QList<Point> m_points;
};
