import unittest
from audit_b10_vent_clocks import launch_intervals


class LaunchClockTest(unittest.TestCase):
    def test_intervals_exclude_uncollected_launch(self):
        rows = [[str(t), stage, "AffineCandidate", "FanCandidate"]
                for t in (6, 48, 78) for stage in ("registry", "graph")]
        self.assertEqual(launch_intervals(rows, [46, 75], True), [6, 42])
        with self.assertRaisesRegex(ValueError, "coverage"):
            launch_intervals(rows, [46, 75], False)
        with self.assertRaisesRegex(ValueError, "order"):
            launch_intervals(rows, [49, 75], True)
        rows[1][0] = "7"
        with self.assertRaisesRegex(ValueError, "pair"):
            launch_intervals(rows, [46, 75], True)
