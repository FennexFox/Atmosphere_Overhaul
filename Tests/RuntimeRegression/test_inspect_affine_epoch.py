import copy
import unittest
from inspect_affine_epoch import SCHEDULE, FIELDS, digest, check_masks, check_selected


def sample(changes):
    """Create six exact independently described transitions on a 3x3 grid."""
    a = {k: [0.0]*9 for k in FIELDS}
    a['x'][4] = 1.0
    masks, audits, updates, frames = [], [], [], []
    epoch = 1
    for sweep in range(1, 25):
        frames.append(dict(sweep=sweep, epoch=epoch))
        if sweep not in SCHEDULE:
            continue
        old = copy.deepcopy(a)
        for k, c, v in changes.get(sweep, []):
            a[k][c] = v
        audit = dict(sweep=sweep)
        for k in FIELDS:
            delta = [[i, x, y] for i, (x, y) in enumerate(zip(old[k], a[k])) if x != y]
            audit[k] = dict(beforeSha256=digest(old[k]), afterSha256=digest(a[k]), delta=delta)
        mask = int(any(audit[k]['delta'] for k in ('x', 'z', 'beta'))) | (2*int(bool(audit['rhs']['delta'])))
        masks.append(mask)
        updates.append([sweep, epoch, epoch+int(mask != 0)])
        epoch += int(mask != 0)
        audits.append(audit)
    return dict(width=3, height=3, arm='R12Inlet', **a, epochChangeMask=masks,
                updates=updates, frames=frames, finalEpoch=epoch, epochAudit=audits)


class AffineEpoch(unittest.TestCase):
    def test_rhs_only(self):
        r = sample({4: [('rhs', 4, .25)], 8: [('rhs', 4, .5)]})
        self.assertEqual([x['mask'] for x in check_selected(r)], [2, 2, 0, 0, 0, 0])

    def test_changing_coefficients_return_to_start(self):
        r = sample({4: [('x', 4, .5)], 8: [('x', 4, 1.)], 23: [('beta', 4, .25), ('rhs', 4, .5), ('baseRhs', 4, .5)]})
        self.assertEqual([x['mask'] for x in check_selected(r)], [1, 1, 0, 0, 0, 3])

    def test_nominal_noop(self):
        self.assertEqual([x['mask'] for x in check_selected(sample({}))], [0]*6)
        self.assertEqual(digest([-0.0, 1.]), digest([0.0, 1.]))

    def test_missing_mask_legacy(self):
        r = sample({}); del r['epochChangeMask']
        with self.assertRaises(ValueError): check_masks(r)

    def test_wrong_mask_same_epoch(self):
        r = sample({4: [('rhs', 4, .25)]}); r['epochChangeMask'][0] = 1
        with self.assertRaises(ValueError): check_selected(r)

    def test_omitted_delta(self):
        r = sample({4: [('x', 4, .5)]}); r['epochAudit'][0]['x']['delta'] = []
        with self.assertRaises(ValueError): check_selected(r)

    def test_stale_terminal(self):
        r = sample({4: [('beta', 4, .5)]}); r['beta'][4] = .25
        with self.assertRaises(ValueError): check_selected(r)

    def test_bad_boundary_hash(self):
        r = sample({4: [('x', 4, .5)]}); r['epochAudit'][1]['x']['beforeSha256'] = '0'*64
        with self.assertRaises(ValueError): check_selected(r)

    def test_duplicate_index(self):
        r = sample({4: [('x', 4, .5)]}); r['epochAudit'][0]['x']['delta'] *= 2
        with self.assertRaises(ValueError): check_selected(r)

    def test_bad_frame(self):
        r = sample({4: [('x', 4, .5)]}); r['frames'][4]['epoch'] = 1
        with self.assertRaises(ValueError): check_masks(r)

    def test_bad_terminal_epoch(self):
        r = sample({4: [('x', 4, .5)]}); r['finalEpoch'] = 1
        with self.assertRaises(ValueError): check_masks(r)

    def test_missing_base(self):
        r = sample({}); del r['baseRhs']
        with self.assertRaises(ValueError): check_selected(r)

    def test_nonfinite(self):
        r = sample({}); r['x'][4] = float('nan')
        with self.assertRaises(ValueError): check_selected(r)

    def test_base_rhs_omitted_change(self):
        r = sample({4: [('rhs', 4, .25), ('baseRhs', 4, .125)]}); r['epochAudit'][0]['baseRhs']['delta'] = []
        with self.assertRaises(ValueError): check_selected(r)


if __name__ == '__main__': unittest.main()
