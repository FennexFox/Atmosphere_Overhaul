import copy
import unittest
from inspect_stiffness import inspect_stiffness


class StiffnessTests(unittest.TestCase):
    def setUp(self):
        self.launch = dict(fixture='B', scenario='Default', jacobiSweeps=23, measure=1,
                           warmup=0, ductPressurePa=1, lobePressureDifferencePa=1,
                           fanSchedule='0:0', ventSchedule='0:0', doorSchedule='0:0',
                           grilleSchedule='0:1', ductSchedule='0:1', profile='Off',
                           matrixTrace=True, solver='CoupledCoarse', assemblyMvid='a', stiffnessDivisor=512)
        self.trace = dict(errors=0, assemblyMvid='a', solveEnds=[dict(solve=1, path='CoupledCoarseJacobi', sweeps=23)],
                          corrections=[dict(solve=1, sweep=s, stiffnessDivisor=512,
                                            skyPorts=0, nozzleCount=0, fans=[dict(command=0, spin=0)],
                                            ductComponents=1, ports=[dict(open=True, floor=True, portDiagonal=2, ductComponent=0)], Y=[[20]])
                                       for s in (8, 16, 23)])

    def check(self):
        return inspect_stiffness(self.launch, self.trace)

    def test_stiff(self):
        self.assertEqual(self.check(), ([], 10))

    def test_calibration_not_failure(self):
        for r in self.trace['corrections']:
            r['Y'] = [[2]]
        self.assertEqual(self.check(), ([], 1))

    def test_divisor(self):
        self.trace['corrections'][1]['stiffnessDivisor'] = 1
        self.assertTrue(self.check()[0])

    def test_fan(self):
        self.trace['corrections'][0]['fans'][0]['spin'] = .01
        self.assertTrue(self.check()[0])

    def test_nonfinite(self):
        self.trace['corrections'][0]['Y'][0][0] = float('nan')
        self.assertTrue(self.check()[0])

    def test_missing(self):
        self.trace['corrections'].pop()
        self.assertTrue(self.check()[0])

    def test_invalid_diagonal(self):
        self.trace['corrections'][0]['ports'][0]['portDiagonal'] = 0
        self.assertTrue(self.check()[0])

    def test_settings(self):
        self.launch['ductPressurePa'] = 200
        self.assertTrue(self.check()[0])

    def test_legacy(self):
        self.launch['solver'] = 'Legacy'
        self.trace['solveEnds'][0]['path'] = 'Jacobi'
        self.assertEqual(self.check(), ([], 10))

    def test_no_ports(self):
        self.trace['corrections'][0]['ports'] = []
        self.trace['corrections'][0]['Y'] = []
        self.assertTrue(self.check()[0])
