import unittest
from copy import deepcopy
from inspect_b07b_jet_paced import compare


class JetPacedTests(unittest.TestCase):
    def arm(self):
        clock=dict(armTick=1,endTick=241,launchTicks=list(range(6,241,6)),syncTicks=list(range(7,242,6)),producerTicks=240,gasCompletedBeforeTicks=[],initialState={},observedLaunchSettings=[])
        return dict(clock=clock,history=[dict(cycle=i,elapsed=6,commands=[(1,2,1,6.,.1)],accepted=.05) for i in range(1,41)],physical={},physicalWithinScreen=False)

    def test_matched(self):
        a=self.arm();b=deepcopy(a);b['history'][1]['accepted']=.1
        r=compare(a,b);self.assertEqual(r['observedCommandHistoryMatchingCycles'],40);self.assertAlmostEqual(r['acceptedVolumeDifferenceByCycle'][1],.05);self.assertFalse(r['acceptedTransportLedgerComplete'])

    def test_command_difference_descriptive(self):
        a=self.arm();b=deepcopy(a);b['history'][1]['commands']=[];self.assertEqual(compare(a,b)['observedCommandHistoryMatchingCycles'],39)

    def test_bad_clock(self):
        a=self.arm();b=deepcopy(a);b['clock']['endTick']=242
        with self.assertRaises(ValueError):compare(a,b)

    def test_missing_cycle(self):
        a=self.arm();b=deepcopy(a);b['history'].pop()
        with self.assertRaises(ValueError):compare(a,b)

    def test_bad_elapsed(self):
        a=self.arm();b=deepcopy(a);b['history'][0]['elapsed']=12
        with self.assertRaises(ValueError):compare(a,b)
