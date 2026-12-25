#include "panes.h"

#include <cmath>
#include <numeric>

// the first strip of a corner of radius r stands in by r - sqrt(r - 1/4)
static float radiusOf(int inset)
{
    return inset > 0 ? inset + 0.5f + std::sqrt(float(inset)) : 0.0f;
}

QList<Pane> panesOf(const QList<QRect> &rects)
{
    QList<int> group(rects.size());
    std::iota(group.begin(), group.end(), 0);
    const auto root = [&group](int i) {
        while (group[i] != i) {
            i = group[i];
        }
        return i;
    };
    for (int i = 0; i < rects.size(); ++i) {
        for (int j = i + 1; j < rects.size(); ++j) {
            // sharing an edge, not only a corner
            if (rects[i].adjusted(0, -1, 0, 1).intersects(rects[j]) || rects[i].adjusted(-1, 0, 1, 0).intersects(rects[j])) {
                group[root(j)] = root(i);
            }
        }
    }

    QList<Pane> panes;
    for (int i = 0; i < rects.size(); ++i) {
        if (root(i) != i) {
            continue;
        }
        QRect box;
        qint64 area = 0;
        for (int j = 0; j < rects.size(); ++j) {
            if (root(j) == i) {
                box |= rects[j];
                area += qint64(rects[j].width()) * rects[j].height();
            }
        }
        // the four round corners of a circle leave 78 % of its square
        if (area < 0.75 * box.width() * box.height()) {
            continue;
        }
        QRect top, bottom;
        for (int j = 0; j < rects.size(); ++j) {
            if (root(j) != i) {
                continue;
            }
            if (rects[j].top() == box.top()) {
                top |= rects[j];
            }
            if (rects[j].bottom() == box.bottom()) {
                bottom |= rects[j];
            }
        }
        const float most = std::min(box.width(), box.height()) / 2.0f;
        const auto corner = [most](int inset) {
            return std::min(radiusOf(inset), most);
        };
        panes << Pane{box, QVector4D(corner(top.left() - box.left()), corner(box.right() - top.right()),
                                     corner(box.right() - bottom.right()), corner(bottom.left() - box.left()))};
    }
    return panes;
}
