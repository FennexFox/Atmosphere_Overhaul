import unittest

from inspect_b10_speed import PORTS, compare, mist_report, mist_wait, port_floor, rates


class SpeedTest(unittest.TestCase):
    @staticmethod
    def check(tick, view_tick, eligible=4, active=2, overrides=1,
              coarse=3.5, effective=2.5):
        return {"tick": tick, "viewTick": view_tick, "eligible": eligible,
                "active": active, "overrides": overrides,
                "coarseMax": coarse, "effectiveMax": effective}

    def test_mist_report_preserves_older_runs_and_summarizes_c1(self):
        self.assertIsNone(mist_report([{"gameTick": 12}], {}, {"startTick": 6}, True))
        samples = [
            {"gameTick": 12, "mistCalls": 1, "mistWaitMs": 0,
             "mistChecks": [self.check(7, 6)]},
            {"gameTick": 18, "mistCalls": 1, "mistWaitMs": 0,
             "mistChecks": [self.check(13, 12, eligible=5, active=4, overrides=2,
                                       coarse=4.5, effective=3.5)]},
        ]
        report = mist_report(samples, {"completedMist": True}, {"startTick": 6}, True)
        self.assertEqual(report["mode"], "C1")
        self.assertEqual(report["calls"], 2)
        self.assertEqual(report["checks"], 2)
        self.assertEqual(report["ageTicks"], {"min": 1, "median": 1, "max": 1})
        self.assertEqual(report["effectInputs"]["coarseMax"], {"sum": 8.0, "max": 4.5})
        self.assertEqual(report["effectInputs"]["effectiveMax"], {"sum": 6.0, "max": 3.5})
        self.assertNotIn("ageTicks", samples[0]["mistChecks"][0])

    def test_locked_mist_report_has_no_age(self):
        samples = [{"gameTick": 12, "mistCalls": 1, "mistWaitMs": 1,
                    "mistChecks": [self.check(7, -1)]}]
        report = mist_report(samples, {}, {"startTick": 6}, False)
        self.assertEqual(report["mode"], "locked")
        self.assertIsNone(report["ageTicks"])

    def test_malformed_mist_samples_are_rejected(self):
        base = {"gameTick": 12, "mistCalls": 1, "mistWaitMs": 0,
                "mistChecks": [self.check(7, 6)]}
        bad = (
            ({"completedMist": True}, {"startTick": 6}, True,
             dict(base, mistWaitMs=0.1)),
            ({"completedMist": True}, {"startTick": 6}, True,
             dict(base, mistChecks=[self.check(12, 6)])),
            ({"completedMist": True}, {"startTick": 6}, True,
             dict(base, mistChecks=[self.check(7, 5)])),
            ({"completedMist": True}, {"startTick": 6}, True,
             dict(base, mistCalls=2)),
            ({"completedMist": True}, {"startTick": 6}, True,
             dict(base, mistChecks=[self.check(7, 6, eligible=1, active=2)])),
            ({"completedMist": True}, {"startTick": 6}, True,
             dict(base, mistChecks=[self.check(7, 6, coarse=float("nan"))])),
            ({"completedMist": True}, {"startTick": 6}, False, base),
        )
        for launch, run, immediate, sample in bad:
            with self.subTest(sample=sample, immediate=immediate):
                with self.assertRaises(ValueError):
                    mist_report([sample], launch, run, immediate)

    def test_mist_check_ticks_must_be_monotonic(self):
        sample = {"gameTick": 12, "mistCalls": 2, "mistWaitMs": 0,
                  "mistChecks": [self.check(8, 6), self.check(7, 6)]}
        with self.assertRaisesRegex(ValueError, "non-monotonic"):
            mist_report([sample], {"completedMist": True}, {"startTick": 6}, True)

    def test_wait_time_is_a_subset_of_elapsed_wall_time(self):
        self.assertIsNone(mist_wait([{"wallMs": 10}]))
        first = {"wallMs": 10, "mistWaitMs": 0, "mistCalls": 0}
        second = {"wallMs": 30, "mistWaitMs": 12, "mistCalls": 1}
        report = mist_wait([first, second])
        self.assertEqual(report["fractionOfWall"], .4)
        self.assertEqual(report["calls"], 1)
        for bad in ({"wallMs": 30}, dict(second, mistCalls=0), dict(second, mistWaitMs=21)):
            with self.assertRaises(ValueError):
                mist_wait([first, bad])

    def test_floor_receipts_require_matching_record_and_seven_windows(self):
        sample = dict(portFloorMask=65, components=[0]*4, generation=1, seedPolicy="WorkingOnly",
                      factorBuilds=1, krylovSteps=36, coarseSkips=0, rawPa=200, storedPa=10,
                      rawQ=2, storedQ=1, ports=[dict(cell=c, exactQ=1, recordedQ=1) for c in PORTS.values()])
        states = [{}, {f"flow.{p}.standardVolumeFlow": 1 for p in PORTS}]
        self.assertEqual(port_floor([sample], states), {1: [1, 7]})
        for bad in (dict(sample, portFloorMask=128), dict(sample, components=[0, 0, 1, 1])):
            with self.assertRaises(ValueError):
                port_floor([bad], states)
        sample["ports"][0]["recordedQ"] = 0
        with self.assertRaises(ValueError):
            port_floor([sample], states)

    def test_startup_and_steady_rates_use_different_windows(self):
        result = rates([16, 22, 28], [500, 600, 700], 6)
        self.assertAlmostEqual(result["observedTps"], 22 / .7)
        self.assertAlmostEqual(result["synchronizationHz"], 3 / .7)
        self.assertEqual(result["betweenFirstAndLastSyncTps"], 60)
        self.assertEqual(result["betweenFirstAndLastSyncHz"], 10)

    def test_hold_at_tick_and_separate_vent_clocks(self):
        states = [{"pressure": i, "vent.speed": i} for i in range(41)]
        report = compare((list(range(41)), states), (list(range(0, 82, 2)), states))
        same = report["sameElapsedGameTick"]
        sealed = same["beforeEitherOpenSync"]
        self.assertEqual(sealed["lastTick"], 10)
        self.assertEqual(sealed["fields"]["pressure"]["maxAbsoluteDelta"], 5)
        self.assertNotIn("vent.speed", sealed["fields"])
        self.assertEqual(same["bothOpen"]["ticks"], 9)
        self.assertEqual(same["differentVentPhase"]["ticks"], 10)
        self.assertIsNone(same["bothClosedAfterOpen"])
        opened = report["eventRelativeGameTick"]["sinceFirstOpenSyncWhileBothOpen"]
        self.assertEqual(opened["ticks"], 20)
        self.assertEqual(opened["fields"]["vent.speed"]["maxAbsoluteDelta"], 10)
