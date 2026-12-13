import unittest

from audit_b10_r01_transport import verify_write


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
