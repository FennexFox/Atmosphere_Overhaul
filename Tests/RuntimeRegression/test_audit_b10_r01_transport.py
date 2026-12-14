import unittest
from pathlib import Path
from unittest.mock import patch

from audit_b10_r01_transport import audit, verify_write


class R01Transport(unittest.TestCase):
    def setUp(self):
        self.queue = dict(standardFlow='2', dt='0.5', portAbsPa='101325')
        self.row = dict(port='0', field='temperature', eligible='1', sourceValue='10',
                        outContent='0', proposedContent='5', acceptedContent='5')
        self.before = {2578: dict(tempC=10., gaugePa=0.), 2579: dict(tempC=20., gaugePa=0.)}
        self.after = {2578: dict(tempC=11., gaugePa=0.), 2579: self.before[2579]}

    def check(self):
        return verify_write(self.row, self.queue, self.before, self.after, 101325.)

    def test_room_mean_and_readback(self):
        self.assertEqual(self.check(), (0., 0.))
        self.after[2579] = dict(tempC=20.5, gaugePa=0.)
        with self.assertRaisesRegex(ValueError, 'inside accepted'):
            self.check()

    def test_wrong_queued_interval(self):
        self.queue['dt'] = '0.2'
        with self.assertRaisesRegex(ValueError, 'proposal'):
            self.check()

    def test_exterior_partial_and_beyond_capacity(self):
        self.queue['standardFlow'] = '-2'
        self.row.update(port='1', field='moisture', outContent='15')
        self.assertEqual(self.check(), (0., 0.))
        self.row['acceptedContent'] = '4'
        with self.assertRaisesRegex(ValueError, 'exterior local'):
            self.check()
        self.queue['standardFlow'] = '-12'
        self.row.update(outContent='90', proposedContent='30', acceptedContent='29')
        self.assertEqual(self.check(), (0., 4.))

    def test_bounded_mode_checks_existing_numerical_screens_and_species_baseline(self):
        root = Path()
        report = dict(screens=dict(referenceWithinGate=True, regionalWithinGate=True),
                      selected=dict(gasSpecies=['AO_BlindSmoke', 'AO_RotStink'],
                                    gasWrites={'AO_BlindSmoke': {'writeCount': 0}}))
        with (patch('audit_b10_r01_transport.inspect', return_value=report) as inspect,
              patch('audit_b10_r01_transport.accepted_writes', return_value='joined') as accepted):
            self.assertEqual(audit(root, bounded=True), 'joined')
            inspect.assert_called_once_with(root, bounded=True)
            accepted.assert_called_once_with(root/'result', report)
            report['screens']['regionalWithinGate'] = False
            with self.assertRaisesRegex(ValueError, 'selected numerical screen'):
                audit(root, bounded=True)
            report['screens']['regionalWithinGate'] = True
            report['selected']['gasWrites']['AO_BlindSmoke']['writeCount'] = 1
            with self.assertRaisesRegex(ValueError, 'species baseline'):
                audit(root, bounded=True)
