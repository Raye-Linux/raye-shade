#include "trail.h"

#include <QTest>

using namespace std::chrono_literals;

class TestTrail : public QObject
{
    Q_OBJECT
private:
    const Trail::Time t0 = Trail::Time(1h);

private Q_SLOTS:
    void startsEmpty()
    {
        Trail trail;
        double spacing = 0;
        QVERIFY(trail.isEmpty());
        QVERIFY(trail.bounds().isNull());
        QVERIFY(trail.stamps(t0, &spacing).isEmpty());
        trail.move({5, 5}, {5, 5}, t0);
        QVERIFY(trail.isEmpty());
    }

    void growsTowardsThePointer()
    {
        Trail trail;
        trail.move({0, 0}, {50, 0}, t0);
        trail.move({50, 0}, {100, 0}, t0 + 8ms);
        QCOMPARE(trail.bounds(), QRectF(0, 0, 100, 0));
        double spacing = 0;
        const auto stamps = trail.stamps(t0 + 8ms, &spacing);
        QCOMPARE(spacing, 1.0);
        QCOMPARE(stamps.size(), 100);
        for (int i = 1; i < stamps.size(); ++i) {
            QCOMPARE(stamps[i].pos.x() - stamps[i - 1].pos.x(), 1.0);
            QVERIFY(stamps[i].weight > stamps[i - 1].weight);
        }
        QVERIFY(stamps.last().weight <= 1);
    }

    void staysCheapHoweverLong()
    {
        Trail trail;
        for (int i = 0; i < 10; ++i) {
            trail.move({i * 500.0, 0}, {(i + 1) * 500.0, 0}, t0 + i * 1ms);
        }
        double spacing = 0;
        const auto stamps = trail.stamps(t0 + 9ms, &spacing);
        QVERIFY(spacing > 1);
        QVERIFY(stamps.size() <= 257);
    }

    void fadesOnceThePointerRests()
    {
        Trail trail;
        trail.move({0, 0}, {100, 0}, t0);
        double spacing = 0;
        const float fresh = trail.stamps(t0, &spacing).last().weight;
        trail.prune(t0 + 40ms);
        QVERIFY(trail.stamps(t0 + 40ms, &spacing).last().weight < fresh);
        trail.prune(t0 + 80ms);
        QVERIFY(trail.isEmpty());
    }

    void forgetsTheOldEnd()
    {
        Trail trail;
        for (int i = 0; i < 20; ++i) {
            trail.move({i * 10.0, 0}, {(i + 1) * 10.0, 0}, t0 + i * 10ms);
        }
        trail.prune(t0 + 190ms);
        QVERIFY(trail.bounds().left() >= 100);
        QCOMPARE(trail.bounds().right(), 200.0);
    }

    void aJumpLeavesNoStreak()
    {
        Trail trail;
        trail.move({0, 0}, {50, 0}, t0);
        trail.move({50, 0}, {1500, 900}, t0 + 1ms);
        QVERIFY(trail.isEmpty());
        // moved from elsewhere: a new streak, not a line across the screen
        trail.move({10, 10}, {20, 10}, t0 + 2ms);
        trail.move({300, 300}, {310, 300}, t0 + 3ms);
        QCOMPARE(trail.bounds(), QRectF(300, 300, 10, 0));
    }
};

QTEST_GUILESS_MAIN(TestTrail)
#include "test_trail.moc"
