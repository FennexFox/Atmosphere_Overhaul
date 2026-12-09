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

    def test_reusable_cores_stay_in_simulation(self):
        for filename in ('AffineDynamicSolve', 'AffinePortLayout', 'GuardedPortBlock',
                         'DynamicOperatorEpoch', 'DynamicStateCheckpoint', 'DuctPreparationIdentity'):
            self.assertTrue((SOURCE / 'Simulation' / (filename + '.cs')).is_file(), filename)


if __name__ == '__main__':
    unittest.main()
