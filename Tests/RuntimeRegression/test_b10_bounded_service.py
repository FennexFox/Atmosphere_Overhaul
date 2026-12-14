import unittest

from inspect_b10_interior_vent import worker_stages


class WorkerStages(unittest.TestCase):
    def setUp(self):
        self.samples = [
            dict(cycle=i, cost=dict(gen0=0),
                 workerStages=dict(ticks=list(range(10, 150, 10)), allocated=list(range(14)),
                                   interior=[1]*6, heapBytes=200),
                 micTiming=dict(taskQueued=8, taskStart=11, solveStart=101, solveEnd=131,
                                taskEnd=141, frequency=1000))
            for i in range(1, 41)]

    def test_scope(self):
        report = worker_stages(self.samples)
        self.assertEqual(report["remaining"]["ms"]["outsideSolve"]["median"], 100)
        self.assertEqual(report["firstFive"]["ms"]["otherAffine"]["median"], 4)
        self.assertEqual(report["firstFive"]["workerBytes"]["median"], 13)

    def test_invalid_stage(self):
        for name, index, value in (("ticks", 1, 9), ("ticks", 10, 100), ("allocated", 8, 1),
                                   ("interior", 0, 6), ("interior", 0, 0)):
            with self.subTest(name=name, index=index, value=value):
                values = self.samples[30]["workerStages"][name]
                old, values[index] = values[index], value
                with self.assertRaises(ValueError):
                    worker_stages(self.samples)
                values[index] = old
