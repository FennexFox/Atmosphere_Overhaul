import unittest
from pathlib import Path
from unittest.mock import patch

from inspect_b10_immediate_r01 import LIMITS, cell_history, port_history, regional_history, decay, seed_receipts, signed_queue, terminal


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
