import unittest

from inspect_b10_speed import compare, rates


class SpeedTest(unittest.TestCase):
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
