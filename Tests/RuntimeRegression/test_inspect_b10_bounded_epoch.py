"""Admission and artifact controls for the two bounded B06 modes."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from inspect_b10_bounded_epoch import PROTOCOL, SAVE, SCHEDULE, SCHEMA, identity, inspect, termination_receipts


def identity_receipts(root, *, transport):
    mid = '54f81f4b-b6cb-4ff5-b393-38aa4f4e1585'
    common = dict(assemblyMvid=mid, b06Projection=True, b10Schedule=SCHEDULE, solver='RhsOnly',
                  scenario='Default', profile='Off')
    launch = dict(common, schema='ao.regression-launch.v1', operation='run', fixture='C', warmup=0, measure=1,
                  repeatIndex=1, gameVersion='1.7.5028 rev893', baseSaveSha256=SAVE, assemblySha256='1'*64,
                  roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1, ductPressurePa=1,
                  lobePressureDifferencePa=1600, geometryVersion=1, loadMethod='ExplicitGameDataSaveLoader')
    run = dict(common, schema='ao.regression-window.v1', measurementCompleted=int(transport), warmupCompleted=0,
               measurementTarget=1, warmupTarget=0, pressureIterations=24, jacobiConfigured=False,
               status='completed' if transport else 'aborted', reason='target_reached' if transport else 'simulation_failed')
    evidence = dict(schema=f'{SCHEMA}.windows.v1', protocol=PROTOCOL, runId=root.name, assemblyMvid=mid,
                    solve=1, arm='Default', generation=1)
    record = dict(evidence, schema=f'{SCHEMA}.record.v1', ambientPa=2000, pressureLimitPa=2000,
                  flowLimitQ=.1, coarse=False, sweeps=24)
    if transport:
        launch['b10EpochTransport'] = run['b10EpochTransport'] = True
        stop = quarantine = None
    else:
        stop = dict(evidence, schema=f'{SCHEMA}.stop.v1', stage='afterAffineRecordBeforeGradient',
                    recorded=True, transportAuthorized=False, sweeps=24)
        quarantine = dict(schema='ao.b03b-live-quarantine.v1', runId=root.name, assemblyMvid=mid,
                          expectedStop=True, hadPrepared=True, hadRecorded=True, noPendingDuctGas=True,
                          clearedDucts=True, normalSynchronizationSkipped=True, completedCycle=False)
    return launch, run, record, evidence, stop, quarantine


class BoundedEpochTests(unittest.TestCase):
    def test_projection_and_transport_require_distinct_modes(self):
        root = Path('bounded-epoch')
        for transport in (False, True):
            receipts = identity_receipts(root, transport=transport)
            identity(root, *receipts, transport=transport)
            with self.subTest(transport=transport), self.assertRaisesRegex(ValueError, 'explicit inspection mode'):
                identity(root, *receipts, transport=not transport)

    def test_transport_cannot_reuse_b03b_authority_or_claim_a_failed_cycle(self):
        root = Path('bounded-epoch')
        for source, key, value, error in (
            (0, 'b10EpochTransport', False, 'launcher/run markers'),
            (1, 'b10EpochTransport', 1, 'launcher/run markers'),
            (0, 'b03bTransport', True, 'conflicting projection'),
            (1, 'b03bTransport', True, 'transport termination'),
            (1, 'measurementCompleted', True, 'transport termination'),
            (1, 'measurementCompleted', 0, 'transport termination'),
            (1, 'reason', 'simulation_failed', 'transport termination'),
            (2, 'generation', 2, 'Record scope'),
        ):
            with self.subTest(source=source, key=key), self.assertRaisesRegex(ValueError, error):
                receipts = identity_receipts(root, transport=True)
                receipts[source][key] = value
                identity(root, *receipts, transport=True)

    def test_transport_refuses_stopped_quarantined_or_failed_artifacts(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            result = root / 'result'
            result.mkdir()
            for name in ('b06-record-0001.json', 'b06-windows-0001.json', 'b06-choke-0001.bin'):
                (result / name).touch()
            self.assertEqual(termination_receipts(root, transport=True), (None, None))
            for name in ('result/b06-stop-0001.json', 'result/b03b-live-stop.json',
                         'result/b03b-live-quarantine.json', 'result/b03b-transport-sync-rejection.txt',
                         'result/failure.txt', 'bootstrap-error.txt'):
                path = root / name
                path.touch()
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'stop, quarantine or failure'):
                    termination_receipts(root, transport=True)
                path.unlink()

    def test_projection_still_requires_its_stop_and_refuses_a_queued_artifact(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            result = root / 'result'
            result.mkdir()
            for name in ('b06-record-0001.json', 'b06-windows-0001.json', 'b06-choke-0001.bin'):
                (result / name).touch()
            with self.assertRaisesRegex(ValueError, 'requires one stop'):
                termination_receipts(root, transport=False)
            for name, stage in (('b06-stop-0001.json', 'stop'), ('b03b-live-quarantine.json', 'quarantine')):
                (result / name).write_text(json.dumps(dict(stage=stage)), encoding='utf-8')
            self.assertEqual(termination_receipts(root, transport=False), (dict(stage='stop'), dict(stage='quarantine')))
            (result / 'b06-queued-0001.json').touch()
            with self.assertRaisesRegex(ValueError, 'no transport'):
                termination_receipts(root, transport=False)

    def test_transport_requires_compiled_choke_replay(self):
        with self.assertRaisesRegex(ValueError, 'compiled Choke oracle --engine required'):
            inspect(Path('unread'), Path('unread'), transport=True)


if __name__ == '__main__':
    unittest.main()
