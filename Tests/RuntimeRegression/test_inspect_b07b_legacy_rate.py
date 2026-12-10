import unittest
from inspect_b07b_legacy_rate import rate_law, schedule, inspect_rows


class LegacyRateWitnessTests(unittest.TestCase):
    def setUp(self):
        self.control=[dict(cycle='1',index='0',inlet='1',outlet='2',requestedRate='1',head='10',sweptPerPa='1',rate='0')]
        self.rows=[dict(cycle='1',stage=stage,sweep=str(sweep),path='Sor',index='0',inlet='1',outlet='2',
                        requested='1',head='10',sweptPerPa='1',ambientPa='100',paPerUnit='1',loadedInlet='0',loadedOutlet='5',rate='0')
                   for stage,sweep in schedule()]
    def test_head_and_density_caps(self):
        self.assertEqual(rate_law(1,10,1,100,1,0,20),0)
        self.assertEqual(rate_law(1,10,1,100,1,0,-20),1)
        self.assertAlmostEqual(rate_law(1,10,.001,100,1,0,0),.1)
    def test_defect_is_observation_not_failure(self):
        a=inspect_rows(self.rows,self.control,1,1)
        self.assertEqual(a['zeroWithPositiveLawCycles'],[1])
        self.assertAlmostEqual(a['cycles'][0]['stages'][-1]['maxRateDefect'],.5)
    def test_missing_row(self):
        with self.assertRaises(ValueError):inspect_rows(self.rows[:-1],self.control,1,1)
    def test_order(self):
        self.rows[1]['sweep']='2'
        with self.assertRaises(ValueError):inspect_rows(self.rows,self.control,1,1)
    def test_terminal_mismatch(self):
        self.rows[-1]['rate']='.1'
        with self.assertRaises(ValueError):inspect_rows(self.rows,self.control,1,1)
    def test_bad_numeric(self):
        self.rows[0]['loadedInlet']='nan'
        with self.assertRaises(ValueError):inspect_rows(self.rows,self.control,1,1)
    def test_coefficient_mismatch(self):
        self.rows[0]['head']='11'
        with self.assertRaises(ValueError):inspect_rows(self.rows,self.control,1,1)
