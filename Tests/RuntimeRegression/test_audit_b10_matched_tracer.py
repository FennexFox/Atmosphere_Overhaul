import unittest

from audit_b10_matched_tracer import grouped, operands, transfers
from inspect_b09_tracer_control import validate
from test_inspect_b09_tracer_control import example


class MatchedTracerTests(unittest.TestCase):
    def setUp(self):
        self.tracer, self.queue, self.gas, _, _, _ = example(30.)
        for row in self.tracer:
            if row['stage'] == 'amount':
                row['c'] = '0.5'
            if row['stage'] in ('nodeBefore', 'nodeAfter'):
                row['b'] = '0.5'
        for q in self.queue:
            q['nodeAmountSum'] = '4'
        self.records = [dict(port=i, cell=cell, recordedFlow=flow, fPerQ=.1)
                        for i, (cell, flow) in enumerate(((2578, 3.), (2585, -3.)))]

    def first(self):
        record, queued = operands(self.records, self.queue, self.tracer)
        return validate(self.tracer, self.queue, self.gas, record, queued, 6, high_seed_tracer=True)

    def test_saturated_bridge_and_record_mismatch(self):
        r = self.first()
        self.assertEqual((r['taken'], r['given']), (100, 99))
        self.records[0]['recordedFlow'] = 2.9
        with self.assertRaisesRegex(ValueError, 'queue/record'):
            self.first()

    def test_individual_amount_and_aggregate(self):
        amount = next(r for r in self.tracer if r['stage'] == 'amount')
        amount['c'] = '.4'
        with self.assertRaisesRegex(ValueError, 'amount ref'):
            self.first()
        self.queue[1]['nodeAmountSum'] = '3.9'
        with self.assertRaisesRegex(ValueError, 'node total'):
            self.first()

    def test_bad_mapping(self):
        next(r for r in self.tracer if r['stage'] == 'nodeBefore')['d'] = '0'
        with self.assertRaisesRegex(ValueError, 'key mapping'):
            self.first()

    def test_no_reseed_or_unmatched_clock(self):
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            transfers(self.tracer * 2, [], [], [])
        with self.assertRaisesRegex(ValueError, 'clock'):
            grouped([dict(cycle=2, launchTick=54)])
