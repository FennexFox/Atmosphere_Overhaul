"""Source-layout contract, not a numerical or native acceptance test."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from run_b03b_baseline import EXPECTED, blob

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / '1.6/Source/AtmosphereOverhaul'


class Phase35LayoutTests(unittest.TestCase):
    def test_relocated_partials_have_one_owner(self):
        for phase, names in [('PhaseA', ['FrozenPressure', 'FrozenCoupled',
                                        'RestrictedAtmosphericCorrection']),
                             ('PhaseC', ['GuardedPortBlock'])]:
            for name in names:
                filename = 'LocalAtmosphereEngine.' + name + '.cs'
                self.assertEqual(list(SOURCE.rglob(filename)),
                                 [SOURCE / 'Regression' / phase / filename])

    def test_shared_core_remains_source_linked(self):
        for name in ['FrozenPressureRows', 'RestrictedAtmosphericSupport',
                     'RestrictedAtmosphericCorrection', 'GuardedPortBlock']:
            self.assertTrue((SOURCE / 'Simulation' / (name + '.cs')).is_file())
        for project in (ROOT / 'Tests').glob('*/*.csproj'):
            for item in ET.parse(project).iter('Compile'):
                path = item.attrib.get('Include', '')
                if path.startswith('../../1.6/Source/') and '*' not in path:
                    self.assertTrue((project.parent / path).is_file(), path)

    def test_b03b_pin_follows_c_adapter(self):
        path = '1.6/Source/AtmosphereOverhaul/Regression/PhaseC/LocalAtmosphereEngine.GuardedPortBlock.cs'
        self.assertNotIn(path.replace('Regression/PhaseC/', 'Simulation/'), EXPECTED)
        self.assertEqual(blob((ROOT / path).read_bytes()), EXPECTED[path])


if __name__ == '__main__':
    unittest.main()
