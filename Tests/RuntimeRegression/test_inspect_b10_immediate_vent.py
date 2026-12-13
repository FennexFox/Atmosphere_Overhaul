"""Negative controls for the Immediate VentCycle evidence reader."""
import unittest

from inspect_b10_immediate_vent import VENT_CELL, validate_transitions, vent_faces, vent_is_open


class VentCycleTests(unittest.TestCase):
    def test_open_interval_uses_completed_cycle_commands(self):
        self.assertEqual([i for i in range(1, 41) if vent_is_open(i)], list(range(11, 31)))

    def test_reclosure_rejects_stale_face_even_with_inactive_row(self):
        record = {"mask": {VENT_CELL: 1}, "x": {VENT_CELL - 1: 0.01, VENT_CELL: 0.01}}
        vent_faces(record, 11)
        record["mask"][VENT_CELL] = 0
        record["x"][VENT_CELL] = 0
        with self.assertRaises(ValueError):
            vent_faces(record, 31)
        record["x"][VENT_CELL - 1] = 0
        vent_faces(record, 31)

    def test_epoch_must_follow_the_represented_change(self):
        rows = [dict(sweep=i, before=1 if i <= 3 else 2, after=1 if i < 3 else 2,
                     change=1 if i == 3 else 0) for i in range(1, 7)]
        record = dict(numericalSchedule="ImmediateGmres", scheduleTransitions=rows)
        validate_transitions(record, 2)
        for mutation in (dict(change=0), dict(change=8), dict(before=2), dict(after=1), dict(sweep=4)):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                changed = rows.copy()
                changed[2] = {**rows[2], **mutation}
                validate_transitions({**record, "scheduleTransitions": changed}, 2)
        with self.assertRaises(ValueError):
            validate_transitions(record, 1)
