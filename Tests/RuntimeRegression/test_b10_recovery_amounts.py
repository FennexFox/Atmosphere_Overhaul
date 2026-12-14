import copy
import unittest

from audit_b10_recovery_amounts import _require_untimed, diagnose_partial, validate_rows


def sample():
    cuts = [
        dict(end=6, launch=6, cells=3, heat=1, water=0, oxygen=2, mist=1, mix=0, rates=1, points=1),
        dict(end=12, launch=19, cells=2, heat=0, water=1, oxygen=1, mist=0, mix=1, rates=2, points=0),
    ]
    receipts = [dict(cut, cells=cut["cells"] + cut["rates"], rateHeat=1, rateWater=0,
                     expected="0123456789abcdef", received="0123456789abcdef") for cut in cuts]
    return receipts, cuts


class RecoveryAmountTests(unittest.TestCase):
    def test_untimed_launcher_markers_require_profile_off_without_trace(self):
        valid = dict(profile="Off", matrixTrace=False, b10FrameClock=True, b10PoweredService=True)
        _require_untimed(valid, dict(valid))
        run_without_optional_marker = dict(valid)
        del run_without_optional_marker["matrixTrace"]
        _require_untimed(valid, run_without_optional_marker)
        with self.assertRaisesRegex(ValueError, "untimed run"):
            _require_untimed(dict(valid, profile="Detailed"), dict(valid, profile="Detailed"))
        with self.assertRaisesRegex(ValueError, "untimed run"):
            _require_untimed(dict(valid, matrixTrace=True), dict(valid, matrixTrace=True))

    def test_complete_receipts_join_every_cut_and_all_counts(self):
        receipts, cuts = sample()
        report = validate_rows(receipts, cuts)
        self.assertEqual(report["joinedRows"], 2)
        self.assertTrue(report["success"])

        changed = copy.deepcopy(receipts)
        changed[0]["water"] = 1
        with self.assertRaisesRegex(ValueError, "water differs from b10-recovery.csv"):
            validate_rows(changed, cuts)

    def test_amount_cells_may_include_rate_only_receivers_but_must_remain_a_union(self):
        receipts, cuts = sample()
        receipts[0]["cells"] = cuts[0]["cells"]
        self.assertTrue(validate_rows(receipts, cuts)["success"])
        receipts[0]["cells"] = cuts[0]["cells"] + cuts[0]["rates"] + 1
        with self.assertRaisesRegex(ValueError, "pulse/rate union range"):
            validate_rows(receipts, cuts)

    def test_rejects_missing_extra_or_duplicate_join_rows(self):
        receipts, cuts = sample()
        with self.assertRaisesRegex(ValueError, "complete row coverage"):
            validate_rows(receipts[:1], cuts)
        with self.assertRaisesRegex(ValueError, "exact end/launch join failed"):
            validate_rows([dict(receipts[0], launch=12), receipts[1]], cuts)
        with self.assertRaisesRegex(ValueError, "row order"):
            validate_rows(receipts[::-1], cuts)
        with self.assertRaisesRegex(ValueError, "duplicate end/launch"):
            validate_rows([receipts[0], receipts[0], receipts[1]], cuts)

    def test_rejects_bad_hashes_and_invalid_ranges(self):
        receipts, cuts = sample()
        for change, reason in (
            ({"received": "fedcba9876543210"}, "hash mismatch"),
            ({"expected": "xyz"}, "malformed expected/received hash"),
            ({"launch": 5}, "invalid launch tick"),
            ({"cells": 62501}, "cells outside map range"),
            ({"oxygen": 5}, "oxygen count exceeds cells"),
            ({"rates": -1}, "invalid rates range"),
            ({"rateHeat": 2}, "rateHeat count exceeds rates"),
        ):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, reason):
                validate_rows([dict(receipts[0], **change), receipts[1]], cuts)

    def test_partial_diagnostics_can_report_overlap_but_never_success(self):
        receipts, cuts = sample()
        report = diagnose_partial(receipts[:1], cuts)
        self.assertEqual(report["joinedRows"], 1)
        self.assertTrue(report["partial"])
        self.assertFalse(report["success"])
        self.assertTrue(any("partial coverage" in error for error in report["errors"]))

        complete_rows = diagnose_partial(receipts, cuts)
        self.assertFalse(complete_rows["success"])


if __name__ == "__main__":
    unittest.main()
