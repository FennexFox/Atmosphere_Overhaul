from pathlib import Path
import unittest
from audit_b10_frozen_cost import summarize


class FrozenCostTests(unittest.TestCase):
    def setUp(self):
        sample = dict(immediate=True, ms=100, bytes=1000, allocations=[1, 0, 0, 0, 100, 200, 400],
                      time=[10, 5, 5, 10, 5, 40, 40] + [1]*11)
        self.run_data = dict(seed=600, sha256='test', costs=[sample]*9,
                             direct=dict(failures=[]), preconditioned=dict(failures=[]))

    def test_nested_costs_not_double_counted(self):
        report = summarize(self.run_data)
        self.assertEqual(sum(report['stageMs'].values()), 100)
        self.assertEqual(report['optimisticMs'], 60)
        self.assertEqual(report['medianBytes']['outer'], 300)

    def test_inconsistent_or_failed_measurement(self):
        self.run_data['costs'][0]['time'][6] = 20
        with self.assertRaises(ValueError):
            summarize(self.run_data)
        self.run_data['costs'][0]['time'][6] = 40
        self.run_data['direct']['failures'].append('rejected')
        with self.assertRaises(ValueError):
            summarize(self.run_data)
