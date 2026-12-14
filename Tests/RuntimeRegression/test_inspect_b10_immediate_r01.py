import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch

from inspect_b10_immediate_r01 import (
    BOUNDED_SCHEDULE, LIMITS, PORTS, REGIONS, bounded_timing, cell_history, decay, port_history,
    regional_history, seed_receipts, signed_queue, terminal, verify_r01_support,
)


def bounded_receipts(ordinal, seed):
    pa, raw_q, scratch, record = LIMITS[seed]
    expected_q = raw_q - 1 if ordinal == 1 else scratch - 1
    raw_pa = pa - 1 if ordinal == 1 else 20
    policy = ('HighInitialCoarse' if seed == 4000 else 'InitialCoarse') if ordinal == 1 else 'WorkingOnly'
    s = dict(cycle=ordinal, generation=ordinal, gameTick=6*ordinal + 2, numericalSchedule=BOUNDED_SCHEDULE,
             path='CoupledRhsSor', seedPolicy=policy, components=[0, 0], factorBuilds=1, epoch=1, gc0=0,
             rawPa=raw_pa, rawQ=expected_q, storedPa=200, storedQ=scratch, frameMaxPa=210, frameMaxQ=scratch,
             micRows=0, micSteps=0, micCapped=0, micReuses=0,
             sweeps=24, windows=7, callbacks=6, coarseCorrections=0, coarseSkips=0,
             boundedRows=496, boundedBuilds=1, boundedNonzeros=3200, boundedWork=18095, triangularVisits=2000,
             liftVisits=998, solveMs=30, solveToSyncMs=41,
             ports=[dict(cell=port, initialPa=seed if index == 0 and ordinal == 1 else 0, terminalPa=0,
                         exactQ=q, recordedQ=q) for index, (port, q) in enumerate(zip(PORTS, (record, -record)))])
    if ordinal == 1:
        s.update(seedFactorBuilds=1, seedKrylovSteps=6, seedFullProducts=8, seedGridSolves=7, seedProjectionProducts=7)
    flow = {(ordinal, p['cell']): (s['gameTick'], p['recordedQ']) for p in s['ports']}
    seed_row = dict(rawMaxPa=raw_pa, rawMaxQ=expected_q, firstWorkingMaxPa=200, firstWorkingMaxQ=scratch)
    clock = dict(cycle=str(ordinal), dt=.2, launchTick=6*ordinal, syncTick=s['gameTick'], elapsedTicks=6)
    return s, flow, seed_row, clock


class BoundedR01Tests(unittest.TestCase):
    def test_bounded_seed_receipts_are_distinct_from_immediate_and_apply_no_coarse(self):
        lines = ['1,BoundedDetached,0,3999,231,550,30,2000,40,40,0']
        lines += [f'{i},BoundedDetached,0,1980,39,1900,30,2000,40,40,0' for i in range(2, 41)]
        receipts = seed_receipts(lines, 4000, bounded=True)
        self.assertEqual(receipts[0], dict(rawMaxPa=3999, rawMaxQ=231, firstWorkingMaxPa=550, firstWorkingMaxQ=30))
        with self.assertRaisesRegex(ValueError, 'detached seed identity'):
            seed_receipts(lines, 4000)
        for line, old, bad in ((0, ',0,3999', ',1,3999'), (0, ',40,40,0', ',40,40,3'), (1, ',1980,', ',2100,')):
            altered = lines[:]
            altered[line] = altered[line].replace(old, bad)
            with self.subTest(line=line, bad=bad), self.assertRaises(ValueError):
                seed_receipts(altered, 4000, bounded=True)

    def test_distinct_seed_authority_and_record_envelope_on_each_arm(self):
        for seed in LIMITS:
            first = bounded_receipts(1, seed)
            later = bounded_receipts(2, seed)
            self.assertEqual(terminal(*first, seed, bounded=True)['inside']['recordedQ'], LIMITS[seed][3])
            terminal(*later, seed, bounded=True)
            with self.subTest(seed=seed), self.assertRaisesRegex(ValueError, 'repeated detached projection'):
                terminal({**later[0], 'seedKrylovSteps': 6}, *later[1:], seed, bounded=True)
        s, flow, r, clock = bounded_receipts(1, 4000)
        for field, bad in (('generation', 2), ('components', [0, 1]), ('seedPolicy', 'InitialCoarse'),
                           ('rawQ', s['rawQ'] - 1), ('storedPa', 2001), ('frameMaxQ', 41), ('seedKrylovSteps', 5),
                           ('coarseCorrections', 3), ('coarseSkips', 1), ('micRows', 40), ('boundedRows', 495),
                           ('portFloorMask', 0), ('discardPortStoreFloorTrial', False)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                terminal({**s, field: bad}, flow, r, clock, 4000, bounded=True)
        with self.assertRaisesRegex(ValueError, 'clock'):
            terminal(s, flow, r, {**clock, 'syncTick': 99}, 4000, bounded=True)

    def test_reference_keeps_exact_region_and_auxiliary_group_support(self):
        aux = list(range(10001, 10164))
        groups = [REGIONS['ductRoom'], aux, REGIONS['A'], REGIONS['B'], *([cell] for cell in REGIONS['corridor'])]
        mask = [1] * 250**2
        terminal = dict(coarseGroups=groups, ductGroups=[REGIONS['ductRoom']], mask=mask)
        digest = hashlib.sha256(','.join(map(str, aux)).encode()).hexdigest()
        with patch('inspect_b10_immediate_r01.AUX_SHA256', digest):
            verify_r01_support(terminal, dict(boundedRows=496))
            with self.assertRaisesRegex(ValueError, 'exact duct and auxiliary support'):
                verify_r01_support({**terminal, 'coarseGroups': [groups[0], aux[:-1] + [20001], *groups[2:]]},
                                   dict(boundedRows=496))
            with self.assertRaisesRegex(ValueError, 'exact duct and auxiliary support'):
                verify_r01_support(terminal, dict(boundedRows=495))

    def test_unmatched_clock_accepts_measured_gaps_without_weakening_matched(self):
        clocks = [{'cycle': '1', 'launchTick': '6', 'syncTick': '12', 'elapsedTicks': '6', 'dt': '.2'},
                  {'cycle': '2', 'launchTick': '18', 'syncTick': '22', 'elapsedTicks': '12', 'dt': '.2'}]
        measured = [dict(cycle=1, launchTick=6, syncTick=12, sourceElapsedTicks=6, solverDt=.2),
                    dict(cycle=2, launchTick=18, syncTick=22, sourceElapsedTicks=12, solverDt=.2)]
        with (patch('inspect_b10_immediate_r01.verify_bounded_admissions') as launches,
              patch('inspect_b10_immediate_r01.mic_timing_evidence',
                    return_value=dict(perCycle=measured, allSynchronized='joined'))):
            self.assertEqual(bounded_timing(Path(), {'samples': []}, {}, [6, 12], clocks, matched=False), 'joined')
            launches.assert_called_once_with(Path(), [6, 12])
            with self.assertRaisesRegex(ValueError, 'matched R10 represented time'):
                bounded_timing(Path(), {'samples': []}, {}, [6, 12], clocks, matched=True)
            with self.assertRaisesRegex(ValueError, 'accounting clock'):
                bounded_timing(Path(), {'samples': []}, {}, [6, 12],
                               [clocks[0], {**clocks[1], 'syncTick': 23}], matched=False)


class ImmediateR01Tests(unittest.TestCase):
    def test_port_reentry_after_float_storage(self):
        def step(c, inside):
            return dict(cycle=c, dt=.2, inside=dict(initialPa=inside, terminalPa=600),
                        outside=dict(initialPa=0, terminalPa=0))
        first = step(1, 599.9999542236328)
        port_history([first, step(2, 599.9999542236328)], 600)
        for bad in (0, 600):
            with self.assertRaisesRegex(ValueError, 'port re-entry'):
                port_history([first, step(2, bad)], 600)

    def test_local_reset_with_unchanged_totals(self):
        inputs = {i: {1: (600, 21, 2, 0), 2: (600, 21, 3, 0)} for i in range(1, 41)}
        outputs = dict(inputs)
        cell_history(inputs, outputs, 600)
        inputs[40] = {1: inputs[1][2], 2: inputs[1][1]}
        with self.assertRaisesRegex(ValueError, 'duct cell re-entry 39'):
            cell_history(inputs, outputs, 600)

    def test_regional_reentry(self):
        states = [dict(cycle=c, stage=stage, region=g, gaugePaSum=n*pa, tempCSum=n*21, moistureSum=1)
                  for g, n, pa in [('A',144,100), ('B',144,-100), ('corridor',9,0), ('ductRoom',35,600)]
                  for c in range(1,41) for stage in ('beforeSources', 'afterDuct')]
        regional_history([], states, 600)
        states[2]['moistureSum'] = 2
        with self.assertRaisesRegex(ValueError, 'regional re-entry'):
            regional_history([], states, 600)

    def test_detached_receipt_and_limits(self):
        for seed, (pa, q, scratch, record) in LIMITS.items():
            lines = [f'{i},ImmediateDetached,0,{pa if i == 1 else 2000},{q if i == 1 else scratch},2000,{scratch},2000,{scratch},{record},3'
                     for i in range(1, 41)]
            self.assertEqual(len(seed_receipts(lines, seed)), 40)
            for key, excess in ((3, 2001), (4, scratch+1)):
                repeated = lines[1].split(',')
                repeated[key] = str(excess)
                with self.assertRaises(ValueError):
                    seed_receipts([lines[0], ','.join(repeated), *lines[2:]], seed)
            for key, value in ((0, 2), (2, 1), (3, pa+1), (4, q+1), (5, 2001),
                               (6, scratch+1), (7, 4500), (9, record+1), (10, 2)):
                row = lines[0].split(',')
                row[key] = str(value)
                with self.assertRaises(ValueError):
                    seed_receipts([','.join(row), *lines[1:]], seed)

    def test_cell_identity_and_record(self):
        sample = dict(cycle=1, gameTick=12, numericalSchedule='ImmediateGmres', sweeps=7,
                      factorBuilds=1, krylovSteps=36, fullProducts=50, gridSolves=43,
                      projectionProducts=86, epoch=1, coarseSkips=1,
                      ports=[dict(cell=2585, initialPa=0, terminalPa=4, exactQ=-12, recordedQ=-12),
                             dict(cell=2578, initialPa=1600, terminalPa=1, exactQ=12, recordedQ=12)])
        flow = {(1, 2578): (12, 12), (1, 2585): (12, -12)}
        clock = dict(dt=.2, elapsedTicks=6, launchTick=6)
        out = terminal(sample, flow, {}, clock, 1600)
        self.assertEqual(out['deltaTimesInsideQ'], -36)
        with self.assertRaises(ValueError):
            terminal(sample, flow, {}, clock, 600)
        sample['ports'][0]['exactQ'] = 0
        with self.assertRaises(ValueError):
            terminal(sample, flow, {}, clock, 1600)

    def test_signed_decay_and_zero_denominators(self):
        series = [dict(initialDeltaPa=0, deltaPa=v) for v in (0, 3, -2, 0, -1, -2)]
        summary = decay(series)
        self.assertEqual(summary['signReversals'], 1)
        self.assertEqual(summary['negativeCount'], 3)
        self.assertEqual(summary['maxReboundPa'], 3)
        self.assertEqual(summary['tailOverFirst'], 'NOT_DEFINED')
        self.assertEqual(series[-1]['absOverInitial'], 'NOT_DEFINED')

    @patch('inspect_b10_immediate_r01.rows')
    def test_queue_direction_and_clock(self, rows):
        series = [dict(cycle=i, launchTick=i*6, deltaPa=1, inside=dict(recordedQ=(-1)**i))
                  for i in range(1, 41)]
        rows.return_value = [dict(cycle=i, launchTick=i*6, stage='enqueue', port='0',
                                  standardFlow=(-1)**i, dt=.25 if i % 2 else .5)
                             for i in range(1, 41)]
        q = signed_queue(Path(), series)
        self.assertEqual(q['opposingCycles'], list(range(1, 41, 2)))
        self.assertEqual((q['signedVolume'], q['absoluteVolume'], q['opposingAbsoluteVolume']), (5, 15, 5))
        rows.return_value[0]['launchTick'] += 1
        with self.assertRaises(ValueError):
            signed_queue(Path(), series)
