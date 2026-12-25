#include "panes.h"

#include <QTest>
#include <cmath>

// as theme/shell/lib/src/blurbehind.cpp makes them
static QList<QRect> rounded(const QRect &r, int radius)
{
    QList<QRect> out{r.adjusted(0, radius, 0, -radius)};
    for (int i = 0; i < radius; ++i) {
        const double dy = radius - (i + 0.5);
        const int inset = int(std::round(radius - std::sqrt(radius * radius - dy * dy)));
        out << QRect(r.left() + inset, r.top() + i, r.width() - 2 * inset, 1)
            << QRect(r.left() + inset, r.bottom() - i, r.width() - 2 * inset, 1);
    }
    return out;
}

class TestPanes : public QObject
{
    Q_OBJECT
private Q_SLOTS:
    void none()
    {
        QVERIFY(panesOf({}).isEmpty());
    }
    void square()
    {
        const auto p = panesOf({QRect(0, 0, 1920, 48)});
        QCOMPARE(p.size(), 1);
        QCOMPARE(p[0].box, QRect(0, 0, 1920, 48));
        QCOMPARE(p[0].radius, QVector4D());
    }
    void corners_data()
    {
        QTest::addColumn<int>("radius");
        for (int r : {4, 8, 12, 14, 20}) {
            QTest::addRow("%d", r) << r;
        }
    }
    void corners()
    {
        QFETCH(int, radius);
        const auto p = panesOf(rounded(QRect(10, 20, 400, 300), radius));
        QCOMPARE(p.size(), 1);
        QCOMPARE(p[0].box, QRect(10, 20, 400, 300));
        for (int i = 0; i < 4; ++i) {
            QVERIFY2(std::abs(p[0].radius[i] - radius) <= 1.5, qPrintable(QString::number(p[0].radius[i])));
        }
    }
    void twoCards()
    {
        const auto p = panesOf(rounded(QRect(0, 0, 360, 500), 12) + rounded(QRect(0, 512, 360, 300), 12));
        QCOMPARE(p.size(), 2);
        QCOMPARE(p[1].box, QRect(0, 512, 360, 300));
    }
    void aFrameIsNoPane()
    {
        QVERIFY(panesOf({QRect(0, 0, 800, 32), QRect(0, 32, 4, 600), QRect(796, 32, 4, 600), QRect(0, 632, 800, 4)}).isEmpty());
    }
};

QTEST_GUILESS_MAIN(TestPanes)
#include "test_panes.moc"
