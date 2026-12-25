#include "trail.h"

#include <QLineF>
#include <algorithm>
#include <cmath>

using namespace std::chrono_literals;

static constexpr auto s_life = 80ms;
// further than a hand goes between two events: the pointer was put there
static constexpr double s_jump = 600;
static constexpr int s_most = 256;

void Trail::move(const QPointF &from, const QPointF &to, Time now)
{
    if (from == to) {
        return;
    }
    if (QLineF(from, to).length() > s_jump) {
        clear();
        return;
    }
    // after a rest the streak starts from where the pointer rested
    if (m_points.isEmpty() || m_points.last().pos != from) {
        m_points = {Point{from, now - 8ms}};
    }
    m_points.append(Point{to, now});
}

void Trail::prune(Time now)
{
    qsizetype old = 0;
    while (old < m_points.size() && now - m_points[old].time >= s_life) {
        ++old;
    }
    if (old == m_points.size()) {
        clear();
    } else if (old > 1) {
        // the last old one stays: the streak ends between it and the next
        m_points.remove(0, old - 1);
    }
}

void Trail::clear()
{
    m_points.clear();
}

bool Trail::isEmpty() const
{
    return m_points.size() < 2;
}

QRectF Trail::bounds() const
{
    if (isEmpty()) {
        return QRectF();
    }
    QPointF low = m_points.first().pos, high = low;
    for (const Point &p : m_points) {
        low = QPointF(std::min(low.x(), p.pos.x()), std::min(low.y(), p.pos.y()));
        high = QPointF(std::max(high.x(), p.pos.x()), std::max(high.y(), p.pos.y()));
    }
    return QRectF(low, high);
}

QList<Trail::Stamp> Trail::stamps(Time now, double *spacing) const
{
    double length = 0;
    for (qsizetype i = 1; i < m_points.size(); ++i) {
        length += QLineF(m_points[i - 1].pos, m_points[i].pos).length();
    }
    *spacing = std::max(1.0, length / s_most);

    QList<Stamp> stamps;
    double next = 0; // distance to the next stamp
    for (qsizetype i = 1; i < m_points.size(); ++i) {
        const Point &a = m_points[i - 1];
        const Point &b = m_points[i];
        const double part = QLineF(a.pos, b.pos).length();
        for (; next < part; next += *spacing) {
            const double t = next / part;
            const std::chrono::duration<double> age = (now - a.time) - (b.time - a.time) * t;
            const double left = 1 - age / std::chrono::duration<double>(s_life);
            if (left > 0) {
                stamps.append(Stamp{a.pos + (b.pos - a.pos) * t, float(std::pow(std::min(left, 1.0), 1.5))});
            }
        }
        next -= part;
    }
    return stamps;
}
