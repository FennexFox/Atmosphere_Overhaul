import copy
import unittest
from inspect_special import inspect_jacobi


class JacobiTests(unittest.TestCase):
    def setUp(self):
        self.launch = dict(jacobiSweeps=23, measure=2, solver='CoupledCoarse', profile='Off', matrixTrace=True, assemblyMvid='a')
        self.run = dict(pressureIterations=23, jacobiConfigured=True)
        self.trace = dict(schema='ao.coarse-matrix-trace.v1', errors=0, assemblyMvid='a', solveEnds=[dict(solve=i, sweeps=23, path='CoupledCoarseJacobi') for i in (1, 2)],
                          corrections=[dict(solve=i, sweep=j, kind='coupled_coarse') for i in (1, 2) for j in (8, 16, 23)])
        self.evidence = dict(samples=[dict(localSolver='Jacobi', sweeps=23)])

    def check(self):
        return inspect_jacobi(self.run, self.launch, self.trace, self.evidence)

    def test_valid(self):
        self.assertEqual(self.check(), [])

    def test_wrong_path(self):
        self.trace['solveEnds'][0]['path'] = 'CoupledCoarseSor'
        self.assertTrue(self.check())

    def test_missing_final(self):
        self.trace['corrections'].pop()
        self.assertTrue(self.check())

    def test_duplicate_final(self):
        self.trace['corrections'].append(copy.copy(self.trace['corrections'][-1]))
        self.assertTrue(self.check())

    def test_wrong_budget(self):
        self.run['pressureIterations'] = 24
        self.assertTrue(self.check())

    def test_wrong_sample(self):
        self.evidence['samples'][0]['localSolver'] = 'SOR'
        self.assertTrue(self.check())

    def test_capacity(self):
        self.launch['measure'] = 41
        self.assertTrue(self.check())

    def test_multiple_of_eight(self):
        self.launch['jacobiSweeps'] = 24
        self.assertTrue(self.check())

    def test_legacy(self):
        self.launch['solver'] = 'Legacy'
        for s in self.trace['solveEnds']:
            s['path'] = 'Jacobi'
        self.trace['corrections'] = []
        self.evidence['samples'] = [dict(path='Jacobi', sweeps=23)]
        self.assertEqual(self.check(), [])

    def test_mvid(self):
        self.trace['assemblyMvid'] = 'b'
        self.assertTrue(self.check())


if __name__ == '__main__':
    unittest.main()
