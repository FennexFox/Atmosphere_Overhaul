"""Focused controls for outstanding time, settlement lag and cadence recovery."""

import unittest

from audit_b10_normal_recovery import reconstruct


def receipts(launches_and_syncs, *, previous=0, trial=False):
    rows = []
    for ordinal, (launch, sync) in enumerate(launches_and_syncs, 1):
        elapsed = launch-previous
        row = dict(step=ordinal, launch=launch, sync=sync, elapsed=elapsed, represented=6, dt=.2)
        if trial:
            row["sourceTicks"] = elapsed-int(ordinal == 1)
        rows.append(row)
        previous = launch
    return rows


class NormalRecoveryTests(unittest.TestCase):
    def test_late_publication_can_recover_full_due_time(self):
        rows = receipts([(6, 13), (13, 14), (18, 20), (24, 27)])
        report = reconstruct([("ordinary", rows)])
        first, second = report["boundaries"][:2]
        self.assertEqual((first["dueThroughSyncTicks"], first["representedThroughSyncTicks"]), (12, 6))
        self.assertEqual(first["outstandingAtSyncTicks"], 6)
        self.assertEqual(second["servicedPreviouslyDueTicks"], 6)
        self.assertEqual(second["outstandingAtSyncTicks"], 0)
        self.assertEqual(report["clearedBacklogsAtSync"], [dict(phase="ordinary", step=2, syncTick=14)])
        self.assertEqual(report["all"]["peakOutstandingBeforeCollectionTicks"], 12)
        self.assertEqual(report["all"]["normalCadenceTail"]["firstLaunchTick"], 24)
        self.assertEqual(report["finalBoundary"]["incompleteNominalIntervalAtSyncTicks"], 3)
        self.assertEqual(report["timeRecoveryAtFinalSync"], "NO_OUTSTANDING_FULL_INTERVAL")
        self.assertEqual(report["inputEquivalence"], "UNVERIFIED_BY_TIMING")

    def test_nominal_slot_due_after_last_launch_is_separate(self):
        report = reconstruct([("ordinary", receipts([(6, 14)]))])
        last = report["finalBoundary"]
        self.assertEqual(last["outstandingThroughLaunchTicks"], 0)
        self.assertEqual(last["nominalDueAfterLaunchTicks"], 6)
        self.assertEqual(last["outstandingAtSyncTicks"], 6)
        self.assertEqual(last["incompleteNominalIntervalAtSyncTicks"], 2)
        self.assertIsNone(report["all"]["normalCadenceTail"])

    def test_regular_tail_preserves_startup_reload_and_incoming_debt(self):
        capture = receipts([(6, 8), (18, 19)])
        loaded = receipts([(24, 32), (36, 38), (42, 45), (48, 50), (54, 57), (60, 64), (66, 68)],
                          previous=18, trial=True)
        report = reconstruct([("capture", capture), ("resumed", loaded)])
        resumed = report["phases"]["resumed"]
        self.assertEqual(resumed["incoming"], dict(priorLaunchTick=18, priorSyncTick=19, representedTicks=12,
                                                   outstandingAtSyncTicks=6))
        self.assertEqual(resumed["all"]["trialSourceTicks"], 47)
        self.assertEqual(resumed["sevenOnward"]["elapsedTicks"], 6)
        self.assertEqual(resumed["sevenOnward"]["incomingOutstandingAtSyncTicks"], 12)
        self.assertEqual(resumed["sevenOnward"]["finalOutstandingThroughLaunchTicks"], 12)
        self.assertEqual(report["all"]["representedTicks"], 54)
        self.assertEqual(report["all"]["normalCadenceTail"]["firstLaunchTick"], 42)
        self.assertEqual(report["timeRecoveryAtFinalSync"], "OUTSTANDING_NOMINAL_TIME")

    def test_rejects_missing_steps_replay_and_malformed_work(self):
        for index, changes, message in (
            (0, {"represented": 12}, "unexpected recovery step"),
            (0, {"dt": float("nan")}, "unexpected recovery step"),
            (1, {"step": 3}, "duplicate or unexpected recovery step"),
            (1, {"launch": 6, "elapsed": 0}, "nonserial launch"),
            (1, {"launch": 7, "elapsed": 1}, "nonserial launch"),
            (1, {"elapsed": 7}, "nonserial launch"),
        ):
            with self.subTest(changes=changes):
                data = receipts([(6, 8), (12, 15)])
                data[index].update(changes)
                with self.assertRaisesRegex(ValueError, message):
                    reconstruct([("ordinary", data)])
        with self.assertRaisesRegex(ValueError, "more time represented"):
            reconstruct([("ordinary", receipts([(1, 2)]))])


if __name__ == "__main__":
    unittest.main()
