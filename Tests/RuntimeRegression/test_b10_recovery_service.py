import copy
from dataclasses import replace
from io import StringIO
import unittest

from audit_b10_elapsed_vent import parse_service
from audit_b10_frame_clock import Cycle, parse_due
from audit_b10_recovery_service import FAN_COMMAND, due_clock, terminal_balance_clear, settlements, summarize, verify_end, verify_environment, verify_edits, verify_map_changes


def receipts(timing, *, map_owner="StagedFan"):
    cuts, work, clocks, fans = [], [], [], []
    fan_command = FAN_COMMAND[map_owner]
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
    def test_reports_terminal_clearance_without_rejecting_older_runs(self):
        pending = [dict(queuedAfterSync=6, outstandingAtSyncTicks=36, unsealedDueAtSyncTicks=0)]
        self.assertFalse(terminal_balance_clear(pending))
        self.assertTrue(terminal_balance_clear([dict(queuedAfterSync=0, outstandingAtSyncTicks=0, unsealedDueAtSyncTicks=0)]))

    def test_live_map_change_keeps_the_original_receiver_and_cut(self):
        cuts = [dict(end=300, launch=300, sync=304, waiting=0), dict(end=306, launch=306, sync=308)]
        event = dict(notified=304, refresh=304, observed=300, collecting=1, changed=1, survivors=100)
        row = dict(tick=304, observed=300, committed=294, queued=1, cell=44, opening=1, mask=1,
                   activeSurvivors=100, inactiveMask=0, ambient=90000, oxygen=21)
        verify_map_changes([event], [row], cuts, {12})
        verify_map_changes([dict(event, notified=305, refresh=306, collecting=0, changed=0)], [], cuts, {12})
        for bad in (dict(cell=12), dict(queued=0), dict(committed=300), dict(mask=0)):
            with self.assertRaisesRegex(ValueError, "map receiver"):
                verify_map_changes([event], [dict(row, **bad)], cuts, {12})
        with self.assertRaisesRegex(ValueError, "coverage"):
            verify_map_changes([event], [], cuts, {12})
        with self.assertRaisesRegex(ValueError, "collection boundary"):
            verify_map_changes([event], [row], [dict(cuts[0], waiting=1)], {12})

    def test_vent_reset_identity_on_late_and_timely_dispatch(self):
        cuts, *_ = receipts(RECOVERY)
        edges = dict(open=dict(cycle=2, launchTick=19), close=dict(cycle=4, launchTick=24))
        row = dict(tick=19, opening=1, cell=7345, committed=6, observed=18, queued=2, activeSurvivors=200,
                   mask=1, inactiveMask=0, ambient=101325, pressure=0, temperature=18, vapor=1, mist=.2, oxygen=21)
        pair = [row, dict(row, tick=24, opening=0, committed=18, queued=0)]
        self.assertEqual([r["signedWeight"] for r in verify_edits(pair, edges, cuts)], [5, -5])
        for bad in (dict(cell=7344), dict(queued=0), dict(observed=24), dict(committed=12)):
            with self.assertRaisesRegex(ValueError, "vent reset ownership"):
                verify_edits([dict(row, **bad), pair[1]], edges, cuts)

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

    def test_existing_due_reader_keeps_historical_single_pending_policy(self):
        _, _, clocks, _ = receipts(RECOVERY)
        pending = {19, 21}
        groups = parse_due(StringIO(DUE), clocks, held=False, pending_launches=pending, recovery=True)
        self.assertEqual(list(groups), [12, 18, 24])
        with self.assertRaisesRegex(ValueError, "unused nominal slot"):
            parse_due(StringIO(DUE), clocks, held=False, pending_launches=pending)
        with self.assertRaisesRegex(ValueError, "preceding nominal slot"):
            parse_due(StringIO(DUE), clocks, held=False, pending_launches={19}, recovery=True)

    def test_recovery_due_reader_allows_pending_after_a_nominal_launch(self):
        timing = ((6, 18, 12, 100, 185), (18, 19, 18, 190, 195),
                  (19, 21, 18, 200, 220), (21, 24, 18, 230, 250))
        _, _, clocks, _ = receipts(timing)
        pending = {19, 21}
        groups = parse_due(StringIO(DUE), clocks, held=False, pending_launches=pending, recovery=True)
        self.assertEqual(list(groups), [12, 18, 24])
        with self.assertRaisesRegex(ValueError, "launch timestamp order"):
            parse_due(StringIO(DUE.replace("180", "203")), clocks, held=False, pending_launches=pending, recovery=True)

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
        with self.assertRaisesRegex(ValueError, "applied fan command"):
            settlements(cuts, work, clocks, fans)

    def test_endpoint_commands_and_stopped_fan_at_cut(self):
        timing = [(step * 6, step * 6 + 2, step * 6, step * 100, step * 100 + 10)
                  for step in range(1, 151)]
        points = settlements(*receipts(timing, map_owner="EndpointFan"), map_owner="EndpointFan")
        self.assertEqual([point["step"] for point in points if point["fanChangedSinceCut"]], [9, 41])
        test = receipts(timing, map_owner="EndpointFan")
        with self.assertRaisesRegex(ValueError, "fan changed after capture"):
            settlements(*test, map_owner="EndpointFan", device_clock=True)
        for cut in test[0]:
            cut["fanAtCut"] = cut["fan"]
        self.assertEqual(len(settlements(*test, map_owner="EndpointFan", device_clock=True)), 150)
        self.assertEqual(points[39]["fanCommandPercent"], 100)
        self.assertEqual(points[40]["fanCommandPercent"], 0)
        cuts, work, clocks, fans = receipts(timing[:40], map_owner="StoppedFan")
        points = settlements(cuts, work, clocks, fans, map_owner="StoppedFan")
        self.assertTrue(all(point["fanCommandPercent"] == 0 for point in points))
        cuts[10]["fanAtCut"] = .1
        with self.assertRaisesRegex(ValueError, "fan stopped at cut 11"):
            settlements(cuts, work, clocks, fans, map_owner="StoppedFan")

    def test_vent_edges_apply_at_the_first_actual_launch_on_or_after_deadline(self):
        timing = [(step * 6, step * 6 + 2, step * 6, step * 100, step * 100 + 10)
                  for step in range(1, 41)]
        for last_before_vent in (10, 30):
            launch, _, observed, start, end = timing[last_before_vent - 1]
            timing[last_before_vent - 1] = (launch, launch + 7, observed, start, end)
            launch, sync, observed, start, end = timing[last_before_vent]
            timing[last_before_vent] = (launch + 1, sync, observed, start, end)
        _, _, clocks, _ = receipts(timing, map_owner="StoppedFan")
        header = "requestedTick,launchTick,cycle,open\n"
        edges = parse_service(StringIO(header + "66,67,11,1\n186,187,31,0\n"), clocks)
        self.assertEqual([edge.launch_tick for edge in edges], [67, 187])
        with self.assertRaisesRegex(ValueError, "first safe launch"):
            parse_service(StringIO(header + "66,72,12,1\n186,187,31,0\n"), clocks)

    def test_queued_history_cannot_apply_a_vent_to_an_earlier_cut(self):
        timing = [(step * 6 + 12, step * 6 + 15, step * 6 + 12, step * 100, step * 100 + 10)
                  for step in range(1, 41)]
        _, _, clocks, _ = receipts(timing, map_owner="StoppedFan")
        ends = list(range(6, 241, 6))
        header = "requestedTick,launchTick,cycle,open\n"
        ordered = header + "66,78,11,1\n186,198,31,0\n"
        self.assertEqual(len(parse_service(StringIO(ordered), clocks, input_ends=ends)), 2)
        with self.assertRaisesRegex(ValueError, "first safe launch"):
            parse_service(StringIO(ordered), clocks)
        with self.assertRaisesRegex(ValueError, "first safe launch"):
            parse_service(StringIO(header + "66,66,9,1\n186,186,29,0\n"), clocks, input_ends=ends)
        with self.assertRaisesRegex(ValueError, "ordered input history"):
            parse_service(StringIO(ordered), clocks, input_ends=ends[1:])

    def test_environment_requires_one_receipt_and_counts_applied_cuts(self):
        for count, canopy in ((40, 1), (100, 1), (150, 2), (350, 4)):
            marker = dict(skin=count, canopy=canopy)
            self.assertEqual(verify_environment([marker], count), marker)
            self.assertEqual(verify_environment([dict(marker, skin=0)], count)["skin"], 0)
            for markers in ([], [marker, marker], [dict(marker, canopy=canopy + 1)], [dict(marker, skin=count + 1)],
                            [dict(marker, skin=-1)]):
                with self.subTest(count=count, markers=markers):
                    with self.assertRaisesRegex(ValueError, "recovery environment"):
                        verify_environment(markers, count)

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
            (1, {"fan": .1}, "applied fan command"),
            (1, {"fanAtCut": 2}, "applied fan command"),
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
