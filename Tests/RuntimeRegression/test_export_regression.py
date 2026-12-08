import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from export_regression import discover, export, select, main


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'runs'
        self.root.mkdir()

    def run_root(self, number, *, solver='Legacy', scenario='R10', status='completed',
                 mvid='test-mvid', measure=40, operation='run', **settings):
        directory = self.root / f'20261206_1200{number:02d}_000_{number:032x}'
        directory.mkdir()
        (directory / 'ao-regression.marker').write_text('ao-regression-v1')
        launch = dict(schema='ao.regression-launch.v1', operation=operation, solver=solver,
                      scenario=scenario, revision='abc', assemblyMvid=mvid, fixture='C',
                      profile='Off', measure=measure, warmup=0, **settings)
        (directory / 'launcher.json').write_text(json.dumps(launch), encoding='utf-8-sig')
        result = directory / 'result'
        result.mkdir()
        (result / 'trajectory.csv').write_bytes(b'cycle,pressure\r\n1,2\r\n')
        if status == 'bootstrap_failed':
            (directory / 'bootstrap-error.txt').write_text('failed')
        elif status != 'incomplete':
            run = dict(schema='ao.regression-window.v1', assemblyMvid=mvid, status=status,
                       reason='target_reached' if status == 'completed' else 'guard',
                       measurementCompleted=measure if status == 'completed' else 5,
                       warmupCompleted=0)
            (result / 'run.json').write_text(json.dumps(run))
        (directory / 'Saves').mkdir()
        (directory / 'Saves' / 'baseline.rws').write_text('excluded')
        (directory / 'ShaderCache').mkdir()
        (directory / 'ShaderCache' / 'cache').write_text('excluded')
        (directory / 'Player.log').write_text('log')
        (directory / 'tracked-diff.txt').write_text('diff')
        return directory

    def test_latest_and_solver(self):
        self.run_root(1)
        latest = self.run_root(2)
        self.run_root(3, solver='CoupledCoarse')
        runs, _ = discover(self.root)
        selected, _ = select(runs, solver='Legacy')
        self.assertEqual([x['directory'] for x in selected], [latest])

    def test_default_settings_not_collapsed(self):
        self.run_root(1, scenario='Default', fanSchedule='0:0')
        self.run_root(2, scenario='Default', fanSchedule='0:100')
        selected, _ = select(discover(self.root)[0])
        self.assertEqual(len(selected), 2)

    def test_stiffness_levels_not_collapsed(self):
        self.run_root(1, scenario='Default', jacobiSweeps=23, stiffnessDivisor=1)
        self.run_root(2, scenario='Default', jacobiSweeps=23, stiffnessDivisor=64)
        latest = self.run_root(3, scenario='Default', jacobiSweeps=23, stiffnessDivisor=64)
        selected, _ = select(discover(self.root)[0])
        self.assertEqual(len(selected), 2)
        self.assertEqual(selected[-1]['directory'], latest)

    def test_b03b_and_c_base_settings_not_collapsed(self):
        # Change one launcher field at a time, while retaining latest-repeat
        # selection for identical settings (including older absent flags).
        fields = ('cBaseSweep', 'b03bObserve', 'b03bManufactured',
                  'b03bLive', 'b03bTransport', 'b03bWeightedJacobi',
                  'dynamicPort', 'dynamicPortCoarse', 'dynamicPortFault')
        for i, field in enumerate(fields):
            with self.subTest(field=field):
                scenario = 'Default-' + field
                a, b = ('None', 'Update') if field == 'dynamicPortFault' else (False, True)
                first = self.run_root(3*i+1, scenario=scenario, **{field: a})
                self.run_root(3*i+2, scenario=scenario, **{field: b})
                latest = self.run_root(3*i+3, scenario=scenario, **{field: b})
                chosen, _ = select(discover(self.root)[0], scenarios=[scenario])
                self.assertEqual([x['directory'] for x in chosen], [first, latest])

    def test_historical_manufactured_flag_not_collapsed(self):
        old = self.run_root(1, scenario='Default')
        manufactured = self.run_root(2, scenario='Default', b03bManufactured=True)
        chosen, _ = select(discover(self.root)[0])
        self.assertEqual([x['directory'] for x in chosen], [old, manufactured])

    def test_all_runs_preserves_old_failures(self):
        self.run_root(1, status='aborted')
        self.run_root(2)
        chosen, _ = select(discover(self.root)[0], all_runs=True)
        self.assertEqual([x['status'] for x in chosen], ['aborted', 'completed'])

    def test_latest_failure_not_suppressed(self):
        self.run_root(1)
        self.run_root(2, status='aborted')
        chosen, _ = select(discover(self.root)[0])
        self.assertEqual(chosen[0]['status'], 'aborted')

    def test_incomplete_opt_in_and_prepare_exclusion(self):
        partial = self.run_root(1, status='incomplete')
        self.run_root(2, operation='prepare')
        runs, _ = discover(self.root)
        self.assertEqual(len(runs), 1)
        with self.assertRaises(ValueError):
            select(runs)
        selected, _ = select(runs, run_ids=[partial.name], include_incomplete=True)
        self.assertEqual(selected[0]['status'], 'incomplete')

    def test_build_filter_and_warning(self):
        self.run_root(1, mvid='old')
        self.run_root(2, mvid='new', scenario='R11Sky')
        runs, _ = discover(self.root)
        selected, warnings = select(runs)
        self.assertEqual(len(selected), 2)
        self.assertTrue(any('Mixed assemblyMvid' in x for x in warnings))
        chosen, warnings = select(runs, mvid='NEW', scenarios=['R10','R11Sky'])
        self.assertEqual(len(chosen), 1)
        self.assertTrue(any('Missing requested scenario: R10' in x for x in warnings))

    def test_exact_run_id_and_since(self):
        old = self.run_root(1)
        new = self.run_root(2)
        runs, _ = discover(self.root)
        chosen, _ = select(runs, run_ids=[old.name])
        self.assertEqual(chosen[0]['directory'], old)
        chosen, _ = select(runs, since='20261206_120002')
        self.assertEqual(chosen[0]['directory'], new)
        with self.assertRaises(ValueError):
            select(runs, run_ids=['missing'])

    def test_zip_original_bytes_and_hashes(self):
        source = self.run_root(1)
        chosen, warnings = select(discover(self.root)[0])
        output = self.base / 'evidence.zip'
        manifest = export(chosen, output, warnings)
        with zipfile.ZipFile(output) as z:
            self.assertIsNone(z.testzip())
            names = z.namelist()
            self.assertFalse(any('Saves/' in n or 'ShaderCache/' in n or 'Player.log' in n
                                 or 'tracked-diff.txt' in n for n in names))
            self.assertEqual(json.loads(z.read('manifest.json')), manifest)
            paths = {f['path'] for f in manifest['runs'][0]['files']}
            for required in ('result/trajectory.csv', 'result/run.json'):
                self.assertIn(required, paths)
                self.assertIn(source.name + '/' + required, names)
            for f in manifest['runs'][0]['files']:
                data = z.read(source.name + '/' + f['path'])
                self.assertEqual(data, (source / f['path']).read_bytes())
                self.assertEqual(hashlib.sha256(data).hexdigest(), f['sha256'])
            self.assertEqual(manifest['runs'][0]['validatorStatus'], 'not_recorded')
        with self.assertRaises(FileExistsError):
            export(chosen, output, warnings)

    def test_failed_and_optional_files(self):
        failed = self.run_root(1, status='bootstrap_failed')
        chosen, warnings = select(discover(self.root)[0])
        output = self.base / 'failure.zip'
        export(chosen, output, warnings, include_tracked_diff=True)
        with zipfile.ZipFile(output) as z:
            for name in ('Player.log', 'bootstrap-error.txt', 'tracked-diff.txt'):
                self.assertIn(f'{failed.name}/{name}', z.namelist())

    def test_cli_refuses_output_in_source_tree(self):
        self.run_root(1)
        self.assertEqual(main(['--root', str(self.root), '--output', str(self.root / 'bad.zip')]), 1)
        self.assertFalse((self.root / 'bad.zip').exists())

    def test_symlink_not_exported(self):
        source = self.run_root(1)
        secret = self.base / 'outside.txt'
        secret.write_text('outside')
        try:
            (source / 'result' / 'link.txt').symlink_to(secret)
        except OSError:
            self.skipTest('symlink unavailable')
        chosen, warnings = select(discover(self.root)[0])
        output = self.base / 'safe.zip'
        export(chosen, output, warnings)
        with zipfile.ZipFile(output) as z:
            self.assertFalse(any('link.txt' in n for n in z.namelist()))


if __name__ == '__main__':
    unittest.main()
