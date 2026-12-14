import copy
from dataclasses import replace
from io import StringIO
import unittest

from audit_b10_frame_clock import Cycle
from audit_b10_recovery_service import due_clock, fan_command, settlements, summarize, verify_end


def receipts(timing):
    cuts, work, clocks, fans = [], [], [], []
    for step, (launch, sync, observed, begin, finish) in enumerate(timing, 1):
        end = step * 6
        elapsed = launch - (work[-1]["launch"] if work else 0)
        speed = fan_command(step) / 100
        cuts.append(dict(end=end, launch=launch, sync=sync, observed=observed, waiting=(observed - end) // 6,
                         cells=3, rates=2, points=1, fan=speed, frequency=1000, captureCost=3, captureBytes=8,
                         oxygen=1, mist=2, mix=0, heat=0, water=1, fanAtCut=fan_command(step - 1) / 100))
        work.append(dict(step=step, launch=launch, sync=sync, elapsed=elapsed, represented=6,
                         pending=int(end < launch), frequency=1000, start=begin - 1, workerStart=begin + 1,
                         workerEnd=begin + 2, finish=finish - 1))
        clocks.append(Cycle(step, launch, sync, elapsed, 6, begin, finish, 0))
        fans.append(dict(cycle=step, gameTick=sync, commandPercent=fan_command(step), sampledSpeed=speed))
    return cuts, work, clocks, fans


RECOVERY = ((6, 19, 18, 100, 195), (19, 21, 18, 200, 220),
            (21, 24, 18, 230, 250), (24, 26, 24, 260, 280))
DUE = "tick,timestamp,local,patch,gas,veto\n12,130,1,0,0,0\n18,180,2,0,2,0\n24,240,2,0,2,0\n"


class RecoveryServiceTests(unittest.TestCase):
    def test_pending_launches_can_share_one_nominal_gap(self):
        cuts, work, clocks, fans = receipts(RECOVERY)
        self.assertEqual(due_clock(StringIO(DUE), clocks), 3)
        points = settlements(cuts, work, clocks, fans)
        self.assertEqual(points[1]["observedThroughTick"], 18)
        self.assertEqual(points[1]["launchTick"], 19)
        self.assertEqual(points[2]["unsealedDueAtSyncTicks"], 6)
        report = summarize(points)
        self.assertEqual(report["peakQueueDepth"], 3)
        self.assertEqual(report["peakOutstandingAtSyncTicks"], 12)
        self.assertEqual(report["clearances"]["queue"], [dict(step=3, syncTick=24)])
        self.assertEqual(report["clearances"]["wholeDue"], [dict(step=4, syncTick=26)])
        self.assertEqual(report["finalPartialTicks"], 2)
        self.assertEqual(report["captureMs"]["total"], 12)
        self.assertEqual(report["captureBytes"]["total"], 32)
        recurring = summarize(points[1:], points[0])
        self.assertEqual(recurring["incomingOutstandingAtSyncTicks"], 12)
        self.assertEqual(recurring["incomingLaunchElapsedTicks"], 13)

    def test_sync_on_nominal_tick_can_witness_current_or_previous_cut(self):
        timing = [*RECOVERY[:2], (21, 24, 24, 230, 250), RECOVERY[3]]
        points = settlements(*receipts(timing))
        self.assertEqual(points[2]["unsealedDueAtSyncTicks"], 0)
        self.assertEqual(points[2]["queuedAfterSync"], 1)
        self.assertEqual(summarize(points)["clearances"]["queue"], [dict(step=4, syncTick=26)])

    def test_fan_at_cut_may_differ_from_ordinal_command(self):
        timing = [(step * 6, step * 6 + 2, step * 6, step * 100, step * 100 + 10)
                  for step in range(1, 351)]
        cuts, work, clocks, fans = receipts(timing)
        points = settlements(cuts, work, clocks, fans)
        report = summarize(points[6:], points[5])
        self.assertEqual([change["step"] for change in report["fanAtCutDifferences"]], [51, 101, 151, 251])
        self.assertEqual(report["normalCadenceTail"]["firstStep"], 7)
        self.assertEqual(report["finalOutstandingAtSyncTicks"], 0)
        self.assertEqual(report["representedTicks"], 344 * 6)
        self.assertEqual(report["capturedInputCounts"]["oxygen"]["cutsWithNonzero"], 344)
        fans[50]["commandPercent"] = 0
        with self.assertRaisesRegex(ValueError, "applied ordinal fan command"):
            settlements(cuts, work, clocks, fans)

    def test_rejects_bad_ordinals_observed_queue_and_capture(self):
        good = receipts(RECOVERY)
        for row, change, label in (
            (1, {"end": 6}, "future cut"),
            (1, {"end": 24}, "future cut"),
            (1, {"observed": 12}, "observation"),
            (1, {"observed": 24}, "observation"),
            (1, {"waiting": 0}, "queue depth"),
            (1, {"mist": 4}, "input counts"),
            (1, {"captureBytes": -1}, "capture cost"),
            (1, {"fan": .1}, "ordinal fan command"),
            (1, {"fanAtCut": 2}, "ordinal fan command"),
        ):
            with self.subTest(change=change):
                data = copy.deepcopy(good)
                data[0][row].update(change)
                with self.assertRaisesRegex(ValueError, label):
                    settlements(*data)
        cuts, work, clocks, fans = good
        with self.assertRaisesRegex(ValueError, "settlement coverage"):
            settlements(cuts[:-1], work, clocks, fans)

    def test_rejects_false_pending_or_independent_clock_disagreement(self):
        cuts, work, clocks, fans = receipts(RECOVERY)
        clocks[1] = replace(clocks[1], source_ticks=12)
        with self.assertRaisesRegex(ValueError, "service clock join"):
            settlements(cuts, work, clocks, fans)
        cuts, work, clocks, fans = receipts(RECOVERY)
        work[1]["pending"] = 0
        with self.assertRaisesRegex(ValueError, "inconsistent work"):
            settlements(cuts, work, clocks, fans)
        work[1]["pending"] = 1
        work[1]["finish"] = clocks[1].sync + 1
        with self.assertRaisesRegex(ValueError, "inconsistent work"):
            settlements(cuts, work, clocks, fans)

    def test_rejects_a_skipped_free_dispatch(self):
        timing = [RECOVERY[0], (20, 21, 18, 200, 220), *RECOVERY[2:]]
        with self.assertRaisesRegex(ValueError, "skipped its first free launch"):
            settlements(*receipts(timing))

    def test_rejects_due_timestamp_in_wrong_nominal_gap_and_disallowed_states(self):
        _, _, clocks, _ = receipts(RECOVERY)
        for raw in (DUE.replace("180", "201"), DUE.replace("1,0,0,0", "1,1,0,0"),
                    DUE.replace("1,0,0,0", "1,0,0,1"), DUE + "24,241,1,0,0,0\n",
                    DUE.replace("18,180,2,0,2,0\n", "")):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(ValueError, "recovery (due|nominal due)"):
                    due_clock(StringIO(raw), clocks)

    def test_end_marker_must_match_final_settlement_and_may_leave_queue(self):
        cuts, *_ = receipts(RECOVERY)
        end = dict(tick=21, observed=18, committed=12, queued=1, active=0, completed=1)
        self.assertEqual(verify_end([end], cuts[1]), end)
        for markers in ([end, end], [dict(end, active=1)], [dict(end, completed=0)], [dict(end, queued=0)],
                        [dict(end, tick=22)], [dict(end, committed=18)], []):
            with self.subTest(markers=markers):
                with self.assertRaisesRegex(ValueError, "final settled receipt"):
                    verify_end(markers, cuts[1])


if __name__ == "__main__":
    unittest.main()
