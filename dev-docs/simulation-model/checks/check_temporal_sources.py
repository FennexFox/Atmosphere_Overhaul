"""Manufactured identities/counterexamples for the documented model.

Standard library only. No native AO source linking, game simulation, or
claim that the source implementation has been independently executed.
"""
import math
import unittest


def mixing_fraction(v):
    return -math.expm1(-max(0.0, v))


def mix(x, donor, v):
    return x + (donor - x) * mixing_fraction(v)


def exchange(values, a, b, fraction):
    delta = (values[a] - values[b]) * fraction
    values[a] -= delta
    values[b] += delta


def limited_volumes(request, demand_in, demand_out):
    demand = max(demand_in, demand_out)
    return request * min(1.0, 0.5 / demand) if demand > 0 else 0.0


def rate(k, ratio):
    return 1 - (1 - k) ** ratio


def schedule(elapsed, nominal):
    if elapsed <= 0:
        return []
    if nominal not in (3, 6, 12):
        raise ValueError("unsupported cadence")
    n, tail = divmod(elapsed, nominal)
    return [nominal] * n + ([tail] if tail else [])


def reflux_scalar(cells, remaining):
    """Exact-arithmetic analogue of the three-pass, clipped distribution."""
    cells = list(cells)
    for _ in range(3):
        if abs(remaining) <= 1e-6:
            break
        eligible = [i for i, x in enumerate(cells)
                    if remaining > 0 or x > 0]
        if not eligible:
            break
        share = remaining / len(eligible)
        applied = 0.0
        for i in eligible:
            before = cells[i]
            cells[i] = max(0.0, before + share)
            applied += cells[i] - before
        remaining -= applied
    return cells, remaining


class TemporalSourceModel(unittest.TestCase):
    def test_fixed_donor_mix_composes(self):
        x, donor = 11.0, 25.0
        self.assertAlmostEqual(mix(mix(x, donor, .13), donor, .27),
                               mix(x, donor, .4))

    def test_shared_port_demand_bound(self):
        # Directed commands: each endpoint counts incident request.
        requests = [(0, 1, 1.0), (0, 2, 3.0), (2, 1, .7)]
        demand = [0.0] * 3
        actual = [0.0] * 3
        for a, b, v in requests:
            demand[a] += v
            demand[b] += v
        for a, b, v in requests:
            accepted = limited_volumes(v, demand[a], demand[b])
            actual[a] += accepted
            actual[b] += accepted
        self.assertTrue(all(v <= .5 + 1e-12 for v in actual))

    def test_masked_source_pair_and_sealed_pattern(self):
        masks = [.5, 1.0, .75, 1.0]
        rate = .7
        ext = [-rate / masks[0], rate / masks[1], 0, 0]
        self.assertAlmostEqual(sum(m * x for m, x in zip(masks, ext)), 0)
        ext = [-rate / len(masks) / m for m in masks]
        ext[0] += rate / masks[0]
        self.assertAlmostEqual(sum(m * x for m, x in zip(masks, ext)), 0)

    def test_single_pair_exchange_accumulation(self):
        values = [2., 8.]
        e1, e2 = .2, .35
        exchange(values, 0, 1, e1)
        exchange(values, 0, 1, e2)
        combined = [2., 8.]
        e = .5 * (1 - (1 - 2 * e1) * (1 - 2 * e2))
        exchange(combined, 0, 1, e)
        self.assertAlmostEqual(sum(values), 10.)
        for x, y in zip(values, combined):
            self.assertAlmostEqual(x, y)

    def test_overlapping_exchanges_do_not_commute(self):
        a, b = [1., 0., 0.], [1., 0., 0.]
        exchange(a, 0, 1, .5)
        exchange(a, 1, 2, .5)
        exchange(b, 1, 2, .5)
        exchange(b, 0, 1, .5)
        self.assertAlmostEqual(sum(a), sum(b))
        self.assertNotEqual(a, b)

    def test_shaft_ambient_relaxation(self):
        # Fixed passive reservoir; isolated stored-pressure relaxation.
        p = 400.
        p_split = p * .5 ** (6 / 30) * .5 ** (9 / 30)
        self.assertAlmostEqual(p_split, p * .5 ** (15 / 30))
        self.assertNotAlmostEqual(p_split, p)

    def test_exact_tail_schedule(self):
        for nominal in (3, 6, 12):
            for elapsed in range(1, 101):
                steps = schedule(elapsed, nominal)
                self.assertEqual(sum(steps), elapsed)
                self.assertTrue(all(0 < t <= nominal for t in steps))
                self.assertTrue(all(t == nominal for t in steps[:-1]))
        self.assertEqual(schedule(8, 3), [3, 3, 2])

    def test_relaxation_scaling(self):
        k = .17
        r1, r2 = .3, .7
        self.assertAlmostEqual((1 - rate(k, r1)) * (1 - rate(k, r2)),
                               1 - rate(k, r1 + r2))
        # Euler rate normalized by r: isolated dt=1 base case.
        self.assertAlmostEqual((rate(k, r1) / r1) * r1, rate(k, r1))

    def test_pressure_operator_storage_difference(self):
        # Two connected interior cells, no boundary or sky coupling.
        # Constant mode: Laplacian alone vanishes; storage term does not.
        p = [3., 3.]
        alpha = .02
        lap = [p[0] - p[1], p[1] - p[0]]
        compressible = [l + alpha * x for l, x in zip(lap, p)]
        self.assertEqual(lap, [0., 0.])
        self.assertGreater(sum(compressible), 0.)

    def test_reflux_identity_with_blend(self):
        initial, coarse, fine = 10., 9., 13.
        sources, sinks = 2., .5
        blend = .75
        fine_flux = fine - initial - sources + sinks
        coarse_flux = coarse - initial
        correction = coarse_flux - fine_flux
        actual_change = fine - coarse + blend + correction
        self.assertAlmostEqual(actual_change, blend + sources - sinks)
        self.assertNotAlmostEqual(actual_change, sources - sinks)

    def test_noncore_source_scope_counterexample(self):
        # No core change, no true core source, but an active noncore
        # source enters the ledger used for the core-only flux inference.
        initial = fine = 10.
        ledger_sources = 2.
        inferred_core_flux = fine - initial - ledger_sources
        self.assertEqual(inferred_core_flux, -2.)
        self.assertNotEqual(inferred_core_flux, 0.)

    def test_reflux_negative_capacity(self):
        cells, unapplied = reflux_scalar([.1, .2], -.5)
        self.assertEqual(cells, [0., 0.])
        self.assertAlmostEqual(unapplied, -.2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
