"""Negative controls for the matched R10 comparison."""
import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from inspect_b10_matched_r10 import (candidate_clock, compare_inputs, compare_thermal, compare_trajectory,
                                     discarded_windows, physical)
from inspect_b10_immediate_r01 import bounded_matched_evidence, inspect as inspect_r01, terminal


class MatchedR10Tests(unittest.TestCase):
    def test_nominal_floor_masks(self):
        samples = [dict(cycle=i, portFloorMask=0) for i in range(1, 41)]
        self.assertEqual(discarded_windows(samples, 200), {})
        samples[2]['portFloorMask'] = 8
        samples[-1]['portFloorMask'] = 65
        self.assertEqual(discarded_windows(samples, 200), {3: [4], 40: [1, 7]})
        for value in (-1, 128, 1.0, True, '1', None):
            samples[-1]['portFloorMask'] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'floor mask'):
                discarded_windows(samples, 200)
        with self.assertRaisesRegex(ValueError, 'coverage'):
            discarded_windows(samples[:-1], 200)

    def test_high_seed_stays_strict(self):
        samples = [dict(cycle=i) for i in range(1, 41)]
        self.assertEqual(discarded_windows(samples, 4000), {})
        with self.assertRaisesRegex(ValueError, 'floor mask'):
            discarded_windows(samples, 200)
        samples[-1]['portFloorMask'] = 0
        with self.assertRaisesRegex(ValueError, 'unexpected high-seed'):
            discarded_windows(samples, 4000)

    def test_paired_thermal_reversals(self):
        rows = [dict(cycle=i, port=p, field=f, acceptedContent=0)
                for i in range(1,41) for p in ('0', '1') for f in ('temperature','moisture')]
        arm = copy.deepcopy(rows)
        arm[0]['acceptedContent'], arm[4]['acceptedContent'] = 1, -1
        summary = compare_thermal(dict(thermalContent=rows), dict(thermalContent=arm))
        self.assertEqual(summary['0/temperature'], dict(acceptedDelta=0, absoluteDelta=2, maxAbsDelta=1))

    def test_inputs(self):
        digests = {f'{c}/{stage}/{field}': 'a' for c in range(1, 41)
                   for stage in ('prepared', 'afterGround', 'afterForcing', 'appliedInput')
                   for field in ('temperature', 'moisture', 'divergence')}
        base = dict(useHistory=[dict(cycle='1', stage='projection', humidity='0.8')], sourceDigests=digests)
        arm = copy.deepcopy(base)
        arm['sourceDigests']['1/prepared/temperature'] = 'b'
        arm['sourceDigests']['2/appliedInput/moisture'] = 'c'
        arm['useHistory'][0]['humidity'] = '0'
        result = compare_inputs(base, arm)
        self.assertEqual(result['firstSourceDifferences'], ['1/prepared/temperature'])
        self.assertEqual(result['matchingSourceDigests'], 478)
        self.assertEqual(result['matchingAppliedDigests'], 119)
        self.assertEqual(result['useDifferences'], [('1', 'projection', 'humidity')])

    @patch('inspect_b10_matched_r10.observations', side_effect=lambda path, clock, n, s: clock)
    @patch('inspect_b10_matched_r10.obj', return_value=dict(intervalTicks=6, startTick=6, armTick=1, endTick=241))
    @patch('inspect_b10_matched_r10.rows')
    def test_clocks(self, rows, *_):
        ticks = [dict(beforeTick=i, localCompleted=str(int(i % 6 == 0)), gasCompleted='0',
                      pendingDuctGas='0', holdMs=0) for i in range(1,241)]
        cycles = [dict(cycle=i, launchTick=6*i, syncTick=6*i+1, elapsedTicks=6, dt=.2,
                       ambientTempC=7, ambientHumidity=.8, ambientWindX=3, ambientWindZ=2,
                       pendingDuctGasAfterSync='0') for i in range(1,41)]
        rows.side_effect = lambda p: ticks if p.name == 'b07b-ticks.csv' else cycles
        self.assertEqual(candidate_clock(Path())['producerTicks'], 240)
        for k in ('elapsedTicks', 'syncTick', 'launchTick'):
            with self.subTest(k=k), self.assertRaises(ValueError):
                cycles[-1][k] += 1
                candidate_clock(Path())
            cycles[-1][k] -= 1

    def test_late_pressure_and_trajectory(self):
        def observation(pressure, q):
            return dict(trajectory=dict(ductRoom=dict(minGaugePa=0, maxGaugePa=pressure, maxWindMps=1,
                                                   minTempC=20, maxTempC=21)),
                        flows=dict(inside=dict(standardVolumeFlow=q)), thermo=dict(ductRoom=dict(ambientPa=9e4)))
        data = [observation(4000, 0), observation(490, 1), observation(0, 0)]
        obs = {f'{k}.csv': [dict(values=r[k]) for r in data] for k in data[0]}
        ref = dict(armTick=1, endTick=13, launchTicks=[6,12], syncTicks=[7,13], producerTicks=12,
                   gasCompletedBeforeTicks=[], observations=obs)
        self.assertEqual(physical(ref)['afterStartFlags'], [])
        arm = copy.deepcopy(ref)
        arm['observations']['trajectory.csv'][1]['values']['ductRoom']['maxGaugePa'] = 501
        self.assertEqual(physical(arm)['afterStartFlags'], ['maxGaugePa'])
        row = compare_trajectory(ref, arm)['ductRoom/maxGaugePa']
        self.assertEqual((row['cycle'], row['delta'], row['finalDelta']), (1, 11, 0))
        arm['gasCompletedBeforeTicks'].append(6)
        with self.assertRaisesRegex(ValueError, 'schedule'):
            compare_trajectory(ref, arm)

    @patch('inspect_b10_immediate_r01.obj')
    def test_scopes(self, obj):
        for seed, flag, matched in [(200, False, False), (600, True, True),
                                    (4000, True, False), (4000, False, True)]:
            obj.side_effect = [dict(ductPressurePa=seed, b10MatchedR10=flag), dict(b10MatchedR10=flag), {}]
            with self.subTest(seed=seed, flag=flag), self.assertRaisesRegex(ValueError, 'R10 scope'):
                inspect_r01(Path(), matched=matched)

    def test_nominal_record_ceiling(self):
        sample = dict(cycle=1, gameTick=7, numericalSchedule='ImmediateGmres', sweeps=7,
                      factorBuilds=1, krylovSteps=36, fullProducts=50, gridSolves=43, projectionProducts=86,
                      epoch=1, coarseSkips=0, ports=[dict(cell=cell, initialPa=0, terminalPa=0, exactQ=q,
                                                         recordedQ=q) for cell, q in [(2578, 7), (2585, -7)]])
        with self.assertRaisesRegex(ValueError, 'port limits'):
            terminal(sample, {(1,2578):(7,7), (1,2585):(7,-7)}, {}, dict(dt=.2, elapsedTicks=6, launchTick=6), 200)

    @patch('inspect_b10_immediate_r01.obj')
    def test_bounded_requires_nominal_matched_identity(self, obj):
        for seed, matched, marker in ((4000, True, True), (20, True, True), (200, False, False), (200, True, False)):
            obj.side_effect = [dict(ductPressurePa=seed, b10MatchedR10=marker), dict(b10MatchedR10=marker), {}]
            with self.subTest(seed=seed, matched=matched, marker=marker), self.assertRaisesRegex(ValueError, 'R10 scope'):
                inspect_r01(Path(), matched=matched, bounded=True)

    def test_bounded_nominal_work_remains_strict(self):
        sample = dict(cycle=1, gameTick=7, path='CoupledRhsSor', numericalSchedule='BoundedInterior', sweeps=24,
                      generation=1, components=[0, 0], seedPolicy='WorkingOnly', windows=7, callbacks=6,
                      coarseCorrections=0, coarseSkips=0, epoch=1, gc0=0, factorBuilds=1,
                      micRows=0, micSteps=0, micReuses=0, micCapped=0, boundedRows=496, boundedBuilds=1,
                      boundedNonzeros=8000, boundedWork=70000, triangularVisits=300000, liftVisits=24000,
                      rawPa=200, storedPa=200, frameMaxPa=200, rawQ=20, storedQ=20, frameMaxQ=20,
                      solveMs=10, solveToSyncMs=20,
                      ports=[dict(cell=cell, initialPa=0, terminalPa=0, exactQ=q, recordedQ=q)
                             for cell, q in ((2578, 6), (2585, -6))])
        flows = {(1, 2578): (7, 6), (1, 2585): (7, -6)}
        clock = dict(dt=.2, elapsedTicks=6, launchTick=6)
        self.assertEqual(terminal(sample, flows, {}, clock, 200, bounded=True)['inside']['recordedQ'], 6)
        for key, value in (('portFloorMask', 0), ('discardPortStoreFloorTrial', False), ('sweeps', 7), ('callbacks', 5),
                           ('coarseCorrections', 3), ('frameMaxQ', 21), ('rawPa', 2001), ('boundedBuilds', 0)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                terminal(dict(sample, **{key: value}), flows, {}, clock, 200, bounded=True)
        sample['ports'][0].update(exactQ=7, recordedQ=7)
        flows[1, 2578] = (7, 7)
        with self.assertRaisesRegex(ValueError, 'Record and synchronized state'):
            terminal(sample, flows, {}, clock, 200, bounded=True)

    def test_bounded_rejects_failure_artifacts_and_missing_reference(self):
        for artifact in ('bootstrap-error.txt', 'result/failure.txt', 'result/b10-ordinary-fault.txt',
                         'result/b10-port-block-rejected-0003.csv'):
            with self.subTest(artifact=artifact), TemporaryDirectory() as directory:
                root = Path(directory)
                (root/'result').mkdir()
                with self.assertRaisesRegex(ValueError, 'terminal coverage'):
                    bounded_matched_evidence(root, {}, {}, {})
                (root/artifact).touch()
                with self.assertRaisesRegex(ValueError, 'failure or rejection'):
                    bounded_matched_evidence(root, {}, {}, {})
