import math
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

import inspect_b10_bounded_r14 as r14
from inspect_b10_immediate_vent import VENT_CELL
from inspect_b10_interior_vent import TRANSITION_SWEEPS


def candidate():
    ports = list(r14.PORTS.values())
    duct = [sorted(r14.REGIONS[key]) for key in ("ductRoom", "A", "B")]
    atmosphere = list(range(1001, 1164))
    coarse = [*duct, atmosphere, sorted(r14.REGIONS["bathroom"])]
    active = set(ports).union(*coarse)
    size = r14.MAP_SIZE**2
    zero = np.zeros(size)
    mask, diagonal, pn, rhs, terminal = (zero.copy() for _ in range(5))
    mask[sorted(active)] = 1
    diagonal[sorted(active)] = 3
    # A nonfixture outdoor cell above 5 Pa is permitted under the amended gate.
    pn[1001] = terminal[1001] = 13
    rhs[1001] = 39
    pn[ports[0]] = .25
    stiffness = .04450051382889678
    y = np.eye(4) * (3 * stiffness)
    raw_q = .25 * y[0, 0]
    initial_rms = (.25 + raw_q / 3) / math.sqrt(len(active))
    represented = dict(mask=mask.tolist(), x=zero.tolist(), z=zero.tolist(), alpha=zero.tolist(),
                       beta=diagonal.tolist(), pn=pn.tolist(), rhs=rhs.tolist(), omega=(zero + 1).tolist(),
                       paPerUnit=1, fPerQ=1, packedY=y.ravel().tolist(), f0=[0]*4)
    historical = (dict(runId="synthetic"), dict(**represented, coarseGroups=duct), [raw_q, 0, 0, 0],
                  dict(stiffness=stiffness))
    direct = dict(**represented, schema="ao.b10.direct-terminal.v1", solve=1, generation=1,
                  width=250, height=250, portCells=ports, components=[0]*4, open=[1]*4, order=list(range(4)),
                  counts=[4], starts=[0], offsets=[0], numericalSchedule=r14.BOUNDED_SCHEDULE, ductGroups=duct,
                  coarseGroups=coarse, pressure=terminal.tolist(), recordedFlow=[0]*4, exactFlow=[0]*4,
                  scheduleTransitions=[dict(sweep=s, before=1, after=1, change=0) for s in TRANSITION_SWEEPS])
    sample = dict(epoch=1, boundedRows=len(active), pressureLimitPa=16, scratchLimitQ=32, recordLimitQ=.05,
                  stiffDivisor=1, stiffness=stiffness, initialRmsPa=initial_rms, finalRmsPa=0, regionalPa=0,
                  rawPa=13, storedPa=13, frameMaxPa=13, rawQ=raw_q, storedQ=raw_q, frameMaxQ=raw_q)
    return direct, sample, historical, len(active)


class BoundedR14Tests(unittest.TestCase):
    def test_inherited_full_field_pressure_uses_16_pa_and_regions_use_5(self):
        direct, sample, historical, count = candidate()
        with patch.object(r14, "ACTIVE_ROWS", count):
            audited = r14.operator_evidence(direct, sample, historical, 1)
            self.assertEqual(audited["workingPeakPa"], 13)
            self.assertEqual(audited["final"]["residualRmsPa"], 0)
            self.assertEqual(audited["independentReference"]["pressureMaxErrorPa"], 0)
            with self.assertRaisesRegex(ValueError, "working full-field"):
                r14.operator_evidence(direct, {**sample, "frameMaxQ": 32.001}, historical, 1)
            direct["pressure"][next(iter(r14.REGIONS["bathroom"]))] = 5.125
            final_rms = 5.125 / math.sqrt(count)
            with self.assertRaisesRegex(ValueError, "final fixture"):
                r14.operator_evidence(direct, {**sample, "regionalPa": 5.125, "finalRmsPa": final_rms}, historical, 1)

    def test_omega_and_native_residual_receipts_are_verified(self):
        direct, sample, historical, count = candidate()
        direct["omega"] = direct["omega"].copy()
        direct["omega"][VENT_CELL] = 1.25
        with self.assertRaisesRegex(ValueError, "input mismatch: omega"):
            r14.operator_evidence(direct, sample, historical, 1)
        direct["omega"][VENT_CELL] = 1
        with patch.object(r14, "ACTIVE_ROWS", count), self.assertRaisesRegex(ValueError, "native initialRmsPa"):
            r14.operator_evidence(direct, {**sample, "initialRmsPa": 0}, historical, 1)

    def test_wrong_historical_root_cannot_prove_the_divisor(self):
        with self.assertRaisesRegex(ValueError, "pinned 244 historical run"):
            r14.historical_capture(Path(r14.CONTROLS[1][0]), 128)

    def test_queue_join_and_post_collection_wind(self):
        direct, sample, _, _ = candidate()
        sample.update(queueDt=.2, queueSubsteps=1, queuedQ=[0]*4,
                      ports=[dict(cell=cell, initialPa=direct["pn"][cell], terminalPa=direct["pressure"][cell],
                                  exactQ=0, recordedQ=0) for cell in r14.PORTS.values()])
        state = {f"flow.{port}.standardVolumeFlow": 0 for port in r14.PORTS}
        state.update({f"region.{region}.{name}": 0 for region in r14.REGIONS
                      for name in ("minGaugePa", "meanGaugePa", "maxGaugePa", "maxWindMps")})
        states = [state, state.copy()]
        self.assertEqual(r14.synchronized_evidence(sample, direct, states)["queueSubsteps"], 1)
        with self.assertRaisesRegex(ValueError, "Record, queue and sync flows"):
            r14.synchronized_evidence({**sample, "queuedQ": [0, .01, 0, 0]}, direct, states)
        for field in ("queueDt", "queueSubsteps", "queuedQ"):
            with self.subTest(missing=field), self.assertRaisesRegex(ValueError, "queue"):
                r14.synchronized_evidence({key: value for key, value in sample.items() if key != field}, direct, states)
        states[1]["region.bathroom.maxWindMps"] = .201
        with self.assertRaisesRegex(ValueError, "regional Pa/wind"):
            r14.synchronized_evidence(sample, direct, states)


if __name__ == "__main__":
    unittest.main()
