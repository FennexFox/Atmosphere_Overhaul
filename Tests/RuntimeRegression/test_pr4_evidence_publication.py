"""Regression-only publication wiring; actual filesystem behavior is source-linked Managed coverage."""
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / '1.6/Source/AtmosphereOverhaul'

class EvidencePublication(unittest.TestCase):
    def test_b06_owns_only_attempt_files(self):
        adapter = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8')
        writer = (SOURCE / 'Regression/B06/LocalAtmosphereEngine.B06Projection.cs').read_text(encoding='utf-8')
        self.assertNotIn('B06DeleteWitness', adapter + writer)
        self.assertIn('if(projection) b06Publication.Rollback(errors);', adapter)
        self.assertIn('b06Terminal,b06Publication,b06Initialization);', adapter)
        self.assertEqual(writer.count('publication.WriteNew('), 2)

    def test_jet_prefixes_use_staged_replacement(self):
        fixture = (SOURCE / 'RimWorld/AtmosphereMapComponent.RegressionFixture.cs').read_text(encoding='utf-8')
        for name in ('jet-sync-thermal.csv', 'jet-window.csv', 'jet-control.csv'):
            self.assertIn('RegressionEvidencePublication.ReplaceLines(Path.Combine(autoRegressionRoot,"result","' + name + '")', fixture)
            self.assertNotIn('File.WriteAllLines(Path.Combine(autoRegressionRoot,"result","' + name + '")', fixture)

if __name__ == '__main__':
    unittest.main()
