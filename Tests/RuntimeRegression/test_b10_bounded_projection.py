import unittest
from fractions import Fraction

import numpy as np

from audit_b10_bounded_projection import audit_store, check_window_identity, partition_membership


class BoundedProjectionAudit(unittest.TestCase):
    def test_complete_refinement_keeps_original_membership(self):
        self.assertEqual(partition_membership([[0, 1], [2, 3]], [0, 1, 2, 3, 4],
                                              [[0], [1], [2, 3]]),
                         {0: 0, 1: 0, 2: 1, 3: 1})

    def test_invalid_partition_rejects(self):
        for original, coupled, refined, reason in (
            ([[0, 1], [1]], [0, 1], None, 'overlapping groups'),
            ([[0, 2]], [0, 1], None, 'outside coupled support'),
            ([[0, 1], [2]], [0, 1, 2], [[0], [2]], 'does not cover'),
            ([[0, 1], [2]], [0, 1, 2], [[0, 2], [1]], 'crosses original groups'),
            ([[0]], [0, 0], None, 'duplicate coupled row'),
        ):
            with self.subTest(refined=refined, reason=reason), self.assertRaisesRegex(ValueError, reason):
                partition_membership(original, coupled, refined)

    def test_window_rejects_stale_factor_or_record_epoch(self):
        window = dict(first=5, last=6, epoch=2, factorEpoch=2, method='direct',
                      frames=[dict(sweep=5), dict(sweep=6)])
        frames = [dict(sweep=5, epoch=2), dict(sweep=6, epoch=2)]
        check_window_identity(window, frames, 5, 6, 2)
        with self.assertRaisesRegex(ValueError, 'factor epoch mismatch'):
            check_window_identity(dict(window, factorEpoch=1), frames, 5, 6, 2)
        with self.assertRaisesRegex(ValueError, 'Record epoch mismatch'):
            check_window_identity(window, [dict(frames[0], epoch=1), frames[1]], 5, 6, 2)
        with self.assertRaisesRegex(ValueError, 'actual direct factor'):
            check_window_identity(dict(window, method='mic'), frames, 5, 6, 2)

    def test_exact_projection_uses_exterior_values_and_same_input_shift(self):
        equations = {
            0: (Fraction(2), {0: Fraction(4), 1: Fraction(-1), 2: Fraction(-1, 2)}),
            1: (Fraction(3, 4), {0: Fraction(-1), 1: Fraction(3)}),
        }
        before = np.array([0, 0, 1], dtype=np.float32)
        after = np.array([.75, .5, 1], dtype=np.float32)
        audited = audit_store(equations, [[0, 1]], before, after, -1)
        self.assertEqual(audited['projectedMatrix'], [[5]])
        self.assertEqual(audited['projectedBefore'], [3.25])
        self.assertEqual(audited['actual']['projectedAction'], [3.25])
        self.assertEqual(audited['actual']['projectedAfter'], [0])
        self.assertEqual(audited['actual']['exactStoredEnergy'], -1.125)
        self.assertEqual(audited['detachedShift']['values'], [.65])
        self.assertNotEqual(audited['detachedShift']['projectedAfter'], [0])

        leaked = after.copy()
        leaked[2] = 2
        with self.assertRaisesRegex(ValueError, 'write outside coupled support'):
            audit_store(equations, [[0, 1]], before, leaked, 0)
        with self.assertRaisesRegex(ValueError, 'actual stored energy enclosure'):
            audit_store(equations, [[0, 1]], before, after, -2)
        uphill = np.array([-.75, -.5, 1], dtype=np.float32)
        with self.assertRaisesRegex(ValueError, 'actual stored energy enclosure'):
            audit_store(equations, [[0, 1]], before, uphill, 0)

    def test_uphill_detached_shift_is_reported_separately(self):
        ulp = Fraction(1, 2**23)
        equations = {0: (Fraction(1), {0: Fraction(1)}),
                     1: (2 + Fraction(9, 8)*ulp, {1: Fraction(1)})}
        before = np.array([1, 2], dtype=np.float32)
        audited = audit_store(equations, [[0, 1]], before, before, 0)
        self.assertEqual(audited['actual']['exactStoredEnergy'], 0)
        self.assertGreater(audited['detachedShift']['exactStoredEnergy'], 0)
        self.assertFalse(audited['detachedShift']['exactEnergyNonpositive'])


if __name__ == '__main__':
    unittest.main()
