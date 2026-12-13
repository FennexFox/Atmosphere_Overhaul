"""Keep skipped slots, first deadlines and modeled task stamps distinct."""

import unittest

from audit_b10_frame_clock import Cycle, Due
from audit_b10_service_margin import attempt_rows, counterfactuals, margin_summary


class ServiceMarginTests(unittest.TestCase):
    def test_two_skipped_slots_are_one_late_deadline(self):
        cycles = [Cycle(1, 6, 23, 6, 6, 99, 321, 0), Cycle(2, 24, 31, 18, 6, 329, 450, 0)]
        due = {12: [Due(12, 150, 1, 0, 0, 0)], 18: [Due(18, 250, 1, 0, 0, 0)],
               24: [Due(24, 325, 0, 0, 0, 0)], 30: [Due(30, 400, 1, 0, 0, 0)]}
        samples = [
            {"micTiming": dict(frequency=1000, launch=100, taskQueued=105, taskStart=110,
                               solveStart=120, solveEnd=280, taskEnd=300, sync=320)},
            {"micTiming": dict(frequency=1000, taskEnd=420, sync=449)},
        ]
        stages = [{"ms": {"observe": 60, "guard": 10, "outsideSolve": 30}}]
        attempts, terminal = attempt_rows(cycles, due, samples, stages)
        deadlines = [row for row in attempts if row["firstDueForCycle"]]
        self.assertEqual(margin_summary(attempts)["skipped"], 2)
        self.assertEqual(margin_summary(deadlines)["skipped"], 1)
        self.assertEqual([row["dueTick"] for row in terminal], [30])

        simulated = counterfactuals(deadlines)
        self.assertEqual(simulated["omitAffineObservationAndGuard"]["modeledBodyLate"], 1)
        self.assertEqual(simulated["omitPressureSolve"]["modeledBodyLate"], 0)
        self.assertEqual(simulated["omitPressureSolve"]["modeledSyncStampLate"], 1)


if __name__ == "__main__":
    unittest.main()
