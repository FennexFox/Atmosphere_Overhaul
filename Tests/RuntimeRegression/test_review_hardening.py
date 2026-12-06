"""Negative evidence cases from PR #2; independent of live game execution."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

from inspect_matrix_trace import inspect as inspect_matrix, validate_envelope
from inspect_temporal import inspect_temporal


def matrix_fixture():
    state = dict(portPressureUnits=[1., 0.], exactFlow=[2., -2.],
                 workingFlow=[2., -2.], recordedFlow=[2., -2.],
                 recordedPressureUnits=[1., 0.], recorded=True)
    correction = dict(kind='coupled_coarse', solve=1, sweep=8, paPerUnit=12.,
                      fPerQ=.1, ambientPa=101325., dt=.2,
                      ports=[dict(group=-1, portDiagonal=1.),
                             dict(group=-1, portDiagonal=1.)],
                      groups=[], Y=[[2., -2.], [-2., 2.]], F0=[0., 0.],
                      before=copy.deepcopy(state), after=copy.deepcopy(state))
    return dict(schema='ao.coarse-matrix-trace.v1', assemblyMvid='test', errors=0,
                mapId=7, startTick=101, exportTick=107, solvesStarted=1,
                maxSolves=40, maxCorrections=120,
                solveEnds=[dict(solve=1, sweeps=23, path='CoupledCoarseJacobi',
                                final=copy.deepcopy(state))],
                corrections=[dict(copy.deepcopy(correction), sweep=s) for s in (8, 16, 23)])


class MatrixReviewTests(unittest.TestCase):
    def test_full_partial_sweep_and_capture_cap(self):
        trace = matrix_fixture()
        self.assertEqual(len(inspect_matrix(trace, 'CoupledCoarse')), 3)
        trace['maxCorrections'] = 2
        trace['corrections'].pop()
        self.assertEqual(len(inspect_matrix(trace)), 2)

    def test_missing_correction(self):
        for missing in range(3):
            trace = matrix_fixture()
            del trace['corrections'][missing]
            with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, 'schedule'):
                inspect_matrix(trace)

    def test_measurement_window_and_identity(self):
        run = dict(assemblyMvid='test', mapId=7, startTick=101, endTick=107)
        validate_envelope(matrix_fixture(), run=run)
        for key in ('mapId', 'startTick', 'exportTick', 'assemblyMvid', 'schema', 'errors'):
            trace = matrix_fixture()
            trace[key] = 'different' if isinstance(trace[key], str) else trace[key] + 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_envelope(trace, run=run)


def temporal_fixture():
    run = dict(temporalProbe=True, intervalTicks=6, assemblyMvid='abc', mapId=0,
               measurementTarget=2)
    launch = dict(temporalProbe=True, scenario='R10', fixture='C', profile='Off',
                  solver='CoupledCoarse', warmup=0)
    fixture = dict(originX=10, originZ=20)
    observation = dict(schema='ao.simulation-observation.v1', assemblyMvid='abc',
                       mapId=0, width=100, height=100, targetCell=2517,
                       dropped=0, errors=0, capacity=4096, events=[])
    events = observation['events']

    def emit(stage, tick, elapsed=0, cycle=0):
        sampled = stage in ('fine_publish', 'rebase_completed', 'synchronized')
        events.append(dict(sequence=len(events)+1, stage=stage,
                           path='global' if stage in ('projection_completed', 'synchronized') else 'temporal',
                           physicalTick=tick, domainTick=tick, elapsedTicks=elapsed, cycle=cycle,
                           sweeps=24 if stage == 'fine_step_completed' else 0,
                           active=True, globalFallback=False, activeCells=35, targetRegion=3,
                           geometry='0123456789abcdef', nonfinite=0,
                           maxAbsPressureRaw=3. if sampled else None,
                           maxWindMps=.1 if sampled else None,
                           minTempC=20. if sampled else None, maxTempC=21. if sampled else None))

    for cycle, tick in ((1, 6), (2, 12)):
        emit('detection_completed', tick)
        if cycle == 2:
            emit('fine_step_completed', 9, elapsed=3)
            emit('fine_step_completed', 12, elapsed=3)
            emit('fine_publish', 12)
        for stage in ('merge_completed', 'projection_completed', 'rebase_completed', 'synchronized'):
            emit(stage, tick, cycle=cycle if stage == 'synchronized' else 0)
    return run, launch, observation, fixture


def resequence(events):
    for i, event in enumerate(events, 1):
        event['sequence'] = i


class TemporalReviewTests(unittest.TestCase):
    def test_two_steps_one_publication_and_first_cycle_exemption(self):
        self.assertEqual(inspect_temporal(*temporal_fixture()), [])

    def test_missing_publication(self):
        args = temporal_fixture()
        events = args[2]['events']
        events[:] = [e for e in events if e['stage'] != 'fine_publish']
        resequence(events)
        self.assertIn('missing fine batch publication', inspect_temporal(*args))

    def test_wrong_publication_clock(self):
        args = temporal_fixture()
        event = next(e for e in args[2]['events'] if e['stage'] == 'fine_publish')
        event['domainTick'] = 9
        self.assertIn('fine batch publication tick mismatch', inspect_temporal(*args))

    def test_merge_cannot_precede_completed_steps(self):
        args = temporal_fixture()
        events = args[2]['events']
        merge = next(e for e in events if e['stage'] == 'merge_completed' and e['domainTick'] == 12)
        events.remove(merge)
        first_fine = next(i for i, e in enumerate(events) if e['stage'] == 'fine_step_completed')
        events.insert(first_fine, merge)
        resequence(events)
        self.assertIn('merge precedes completed fine intervals', inspect_temporal(*args))


class ScenarioReviewTests(unittest.TestCase):
    def test_advanced_sweep_budget(self):
        from test_inspect_advanced import example
        from inspect_advanced import verify_trace
        args = example('R10')
        args[0]['solveEnds'][0]['sweeps'] = 9
        self.assertIn('advanced fixed sweep budget mismatch', verify_trace(*args))

    def test_advanced_empty_final_flow(self):
        from test_inspect_advanced import example
        from inspect_advanced import verify_trace
        args = example('R10')
        args[0]['solveEnds'][0]['final'].update(exactFlow=[], recordedFlow=[])
        self.assertIn('advanced final flow recording mismatch', verify_trace(*args))

    def test_jacobi_capture_schema_and_errors(self):
        from test_inspect_special import JacobiTests
        for key, value in [('errors', 1), ('schema', 'unknown')]:
            case = JacobiTests()
            case.setUp()
            case.trace[key] = value
            self.assertTrue(any('envelope' in e for e in case.check()))

    def test_stiffness_connected_and_b2_schedule(self):
        from test_inspect_stiffness import StiffnessTests
        case = StiffnessTests()
        case.setUp()
        case.launch.update(fixture='B2', ventSchedule=None, doorSchedule=None,
                           grilleSchedule=None, ductSchedule=None)
        self.assertEqual(case.check()[0], [])
        case.trace['corrections'][1]['ductComponents'] = 2
        self.assertIn('stiffness requires connected duct network', case.check()[0])
        case.trace['corrections'][1]['ductComponents'] = 1
        case.trace['corrections'][1]['ports'][0]['ductComponent'] = -1
        self.assertIn('stiffness requires connected duct network', case.check()[0])

    def test_performance_mean_above_maximum(self):
        from summarize_performance import summarize_event
        event = dict(invocations=10, timingMs=dict(inclusiveTotal=1000.,
                     exclusiveTotal=500., inclusiveMean=100., median=1.,
                     p95=1.5, p99=1.9, maximum=2., percentileSamples=10),
                     currentThreadAllocatedBytes=dict(inclusiveTotal=0, exclusiveTotal=0))
        with self.assertRaisesRegex(ValueError, 'mean exceeds maximum'):
            summarize_event(event, 10)
        event['timingMs'].update(inclusiveTotal=20.0000001, exclusiveTotal=10.,
                                 inclusiveMean=2.00000001)
        self.assertIsNotNone(summarize_event(event, 10))

    def test_offline_requested_trace_and_r09_fixture(self):
        import inspect_run as ir
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = dict(solver='CoupledCoarse', profile='Off', measurementCompleted=1,
                       assemblyMvid='test', status='completed', scenario='Default')
            (root / 'evidence.json').write_text('{}', encoding='utf-8')
            launch = dict(fixture='A', solver='CoupledCoarse', assemblyMvid='test', measure=1)
            request = root / 'launcher.json'

            def call(*options):
                (root / 'run.json').write_text(json.dumps(run), encoding='utf-8')
                request.write_text(json.dumps(launch), encoding='utf-8')
                with mock.patch.object(sys, 'argv', ['inspect_run.py', str(root), *options]), \
                     mock.patch.object(ir, 'inspect', return_value=([], [])), \
                     mock.patch.object(ir, 'inspect_request', return_value=[]), \
                     mock.patch.object(ir, 'inspect_fixture', return_value=[]), \
                     contextlib.redirect_stdout(io.StringIO()):
                    return ir.main()

            launch['matrixTrace'] = True
            self.assertEqual(call('--expect-launcher', str(request)), 1)
            launch['matrixTrace'] = False
            self.assertEqual(call('--expect-launcher', str(request)), 0)
            run['scenario'] = 'R09'
            self.assertEqual(call(), 1)
            self.assertEqual(call('--expect-fixture', 'C'), 0)


class ExportReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.run = self.base / '20261206_120000_000_00000000000000000000000000000001'
        result = self.run / 'result'
        result.mkdir(parents=True)
        (result / 'run.json').write_text('{}', encoding='utf-8')
        (result / 'trajectory.csv').write_text('cycle,value\n0,1\n', encoding='utf-8')
        self.output = self.base / 'evidence.zip'
        self.selected = [dict(directory=self.run, launch=dict(solver='Legacy',
                              revision='abc', assemblyMvid='test'), run={}, status='completed')]

    def test_actual_log_directory_once(self):
        import export_regression as er
        (self.run / 'Logs').mkdir()
        (self.run / 'Logs' / 'Player.log').write_text('log', encoding='utf-8')
        manifest = er.export(self.selected, self.output, [], include_player_log=True)
        paths = [f['path'] for f in manifest['runs'][0]['files']]
        self.assertEqual(sum(p.casefold() == 'logs/player.log' for p in paths), 1)
        self.assertTrue({'result/run.json', 'result/trajectory.csv'} <= set(paths))
        with zipfile.ZipFile(self.output) as z:
            self.assertIsNone(z.testzip())

    def test_casefold_collision_rejected(self):
        import export_regression as er
        (self.run / 'Logs').mkdir()
        (self.run / 'logs').mkdir(exist_ok=True)
        if os.path.samefile(self.run / 'Logs', self.run / 'logs'):
            self.skipTest('filesystem aliases casing (covered by one-directory test)')
        (self.run / 'Logs' / 'Player.log').write_text('one', encoding='utf-8')
        (self.run / 'logs' / 'player.log').write_text('two', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'collision'):
            er.export(self.selected, self.output, [], include_player_log=True)
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.base.glob('.ao-export-*.tmp')))

    def test_publication_sees_complete_archive_and_preserves_racing_writer(self):
        import export_regression as er
        real_link = os.link

        def racing_link(src, dest):
            self.assertFalse(Path(dest).exists())
            with zipfile.ZipFile(src) as z:
                self.assertIsNone(z.testzip())
                self.assertIn('manifest.json', z.namelist())
            Path(dest).write_bytes(b'other writer')
            real_link(src, dest)

        with mock.patch.object(er.os, 'link', side_effect=racing_link):
            with self.assertRaises(FileExistsError):
                er.export(self.selected, self.output, [])
        self.assertEqual(self.output.read_bytes(), b'other writer')
        self.assertFalse(list(self.base.glob('.ao-export-*.tmp')))

    def test_unsupported_publication_fails_closed(self):
        import export_regression as er
        with mock.patch.object(er.os, 'link', side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):
                er.export(self.selected, self.output, [])
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.base.glob('.ao-export-*.tmp')))


if __name__ == '__main__':
    unittest.main()
