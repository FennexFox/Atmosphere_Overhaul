"""B04-B06 evidence partial ownership, not runtime or numerical approval."""
from pathlib import Path
import re
import unittest

SOURCE = Path(__file__).resolve().parents[2] / '1.6/Source/AtmosphereOverhaul'


class Phase35BEvidenceLayoutTests(unittest.TestCase):
    def test_evidence_has_one_owner(self):
        filename = 'LocalAtmosphereEngine.AffineEvidence.cs'
        target = SOURCE / 'Regression/PhaseB' / filename
        self.assertEqual(list(SOURCE.rglob(filename)), [target])
        original = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        evidence = target.read_text(encoding='utf-8-sig')
        for name in ('B04Path', 'B04Header', 'B04Vector', 'B04FieldArray', 'B04DoubleArray', 'B04IntArray', 'B04Number', 'B04Selected', 'B04WriteEnvelopeSnapshot', 'B05EpochDigest', 'B05EpochField', 'B05EpochAudit', 'B04WriteRecord', 'B04CaptureQueuedTransport'):
            declaration = r'^\s*(?:private|internal)\s+(?:static\s+)?[\w<>]+\s+' + name + r'\s*\('
            self.assertEqual(len(re.findall(declaration, evidence, re.M)), 1, name)
            self.assertFalse(re.search(declaration, original, re.M), name)
        self.assertIn('SolveAffineNativeCore(', original)
        self.assertNotIn('SolveAffineNativeCore(', evidence)

    def test_affine_request_policy_has_one_owner(self):
        filename = 'LocalAtmosphereEngine.AffineAdmission.cs'
        target = SOURCE / 'Regression/PhaseB' / filename
        self.assertEqual(list(SOURCE.rglob(filename)), [target])
        policy = target.read_text(encoding='utf-8-sig')
        adapters = [(SOURCE / 'Simulation' / name).read_text(encoding='utf-8-sig')
                    for name in ('LocalAtmosphereEngine.B04Affine.cs',
                                 'LocalAtmosphereEngine.B05Affine.cs')]
        for name in ('B04Validate', 'B06ValidateVentRequest', 'B05Validate',
                     'B04Root', 'B04Field'):
            declaration = r'^\s*private\s+(?:static\s+)?[\w<>]+\s+' + name + r'\s*\('
            self.assertEqual(len(re.findall(declaration, policy, re.M)), 1, name)
            self.assertFalse(any(re.search(declaration, a, re.M) for a in adapters), name)
        for name in ('B04Requested', 'B05Requested', 'B08R01Trial',
                     'B08R01TransportTrial'):
            declaration = r'^\s*private\s+(?:static\s+|const\s+)?[\w<>]+\s+' + name + r'\s*(?:=>|=)'
            self.assertEqual(len(re.findall(declaration, policy, re.M)), 1, name)
            self.assertFalse(any(re.search(declaration, a, re.M) for a in adapters), name)
        self.assertNotIn('SolveAffineNativeCore(', policy)
        self.assertNotIn('private DuctNetwork b04PendingNetwork', policy)
        self.assertIn('private DuctNetwork b04PendingNetwork', adapters[0])

    def test_b05_policy_precedes_publication(self):
        adapter = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        policy = (SOURCE / 'Regression/PhaseB/AffineRegressionSolvePolicy.cs').read_text(encoding='utf-8-sig')
        self.assertEqual(adapter.count('AffineRegressionSolvePolicy.ForValidatedScope('), 1)
        self.assertLess(adapter.index('B05Validate(iterations,settings,mode)'), adapter.index('AffineRegressionSolvePolicy.ForValidatedScope('))
        self.assertLess(adapter.index('"fault ordinal"'), adapter.index('AffineRegressionSolvePolicy.ForValidatedScope('))
        self.assertLess(adapter.index('B08WriteInitialAdmission('), adapter.index('input.FlowLimitQ=solvePolicy.ScratchLimitQ;'))
        self.assertLess(adapter.index('solvePolicy.CanRecord'), adapter.index('recordStarted=true;'))
        self.assertIn('CanRecord => StopStage==AffineRegressionStopStage.ConditionalRecord', policy)
        self.assertNotIn('GuardedPortRequest(', policy)

    def test_b05_policy_receipts_use_same_value(self):
        adapter = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        evidence = (SOURCE / 'Regression/PhaseB/LocalAtmosphereEngine.AffineEvidence.cs').read_text(encoding='utf-8-sig')
        admission = (SOURCE / 'Regression/PhaseB/LocalAtmosphereEngine.AffineAdmission.cs').read_text(encoding='utf-8-sig')
        for name in ('B05ActiveRecordLimitQ', 'B08DetachedFlowLimitQ'):
            self.assertNotIn(name, adapter + evidence + admission)
        self.assertNotIn('B05 validated policy mismatch', adapter)
        self.assertIn('B08WriteInitialAdmission(run.Ordinal,serial,net,response,input,initialFlow,solvePolicy,dt)', adapter)
        self.assertIn('B08WriteDetachedTerminal(run.Ordinal,serial,net,response,result,exact,solvePolicy,dt)', adapter)
        self.assertIn('jetRates,epochAudit,solvePolicy); published=true;', adapter)
        self.assertEqual(evidence.count('B04Number(b,"recordLimitQ",solvePolicy.RecordLimitQ)'), 3)
        self.assertIn('f.FlowLimitQ==solvePolicy.ScratchLimitQ', evidence)
        self.assertIn('if(solvePolicy.CanRecord)', evidence)
        self.assertIn('if(solvePolicy.CheckInitialCoarse)', evidence)
        self.assertIn('if(solvePolicy.HighSeedTracer)', evidence)

    def test_reusable_cores_stay_in_simulation(self):
        for filename in ('AffineDynamicSolve', 'AffinePortLayout', 'GuardedPortBlock',
                         'DynamicOperatorEpoch', 'DynamicStateCheckpoint', 'DuctPreparationIdentity'):
            self.assertTrue((SOURCE / 'Simulation' / (filename + '.cs')).is_file(), filename)


if __name__ == '__main__':
    unittest.main()
