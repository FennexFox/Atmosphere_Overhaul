import unittest
from inspect_b10_wall_ledger import verify


class WallLedgerTests(unittest.TestCase):
    def fixture(self):
        clocks = [dict(cycle=str(c),launchTick=str(c*6),elapsedTicks='6') for c in (1,2)]
        data = []
        def add(c, kind, pair, cell, p=0, before=0, after=0, pending=0, denominator=0, mask=0):
            data.append(dict(cycle=str(c),launchTick=str(c*6),kind=kind,pair=str(pair),cell=str(cell),
                proposal=str(p),before=str(before),after=str(after),pending=str(pending),denominator=str(denominator),mask=str(mask)))
        add(1,'consumeEnd',0,-1)
        add(1,'heat',0,1,.125,20,20.125)
        add(1,'heat',0,2,-.125,21,20.875)
        add(1,'volume',0,1,-.25,0,-.25)
        add(1,'volume',0,2,.25,0,.25)
        add(1,'vapor',0,1,-.125,.5,.375)
        add(1,'vapor',0,2,.125,.25,.375)
        add(1,'produceEnd',6,-1,6)
        add(2,'consume',-1,1,-.5,.25,-.25,-.25,.5,1)
        add(2,'consume',-1,2,0,.25,.25,.25,.5,0)
        add(2,'consumeEnd',2,-1)
        add(2,'produceEnd',0,-1,6)
        return data, clocks

    def test_delayed_join_and_discard(self):
        result=verify(*self.fixture())
        self.assertEqual(result['cycleSummaries'][1]['quantities']['discardedVolume']['signed'],.25)
        self.assertEqual(result['lastPendingByCell'],{})

    def test_missing_marker(self):
        data, clocks=self.fixture(); data.pop()
        with self.assertRaisesRegex(ValueError,'boundary'): verify(data,clocks)

    def test_missing_row(self):
        data, clocks=self.fixture(); data.pop(2)
        with self.assertRaisesRegex(ValueError,'boundary/count'): verify(data,clocks)

    def test_delayed_amount_mismatch(self):
        data, clocks=self.fixture(); data[9]['pending']='.125'
        with self.assertRaisesRegex(ValueError,'delayed volume handoff'): verify(data,clocks)

    def test_bad_readback(self):
        data, clocks=self.fixture(); data[1]['after']='20'
        with self.assertRaisesRegex(ValueError,'stored write'): verify(data,clocks)

    def test_bad_divergence_conversion(self):
        data, clocks=self.fixture(); data[8]['proposal']='-.25'
        with self.assertRaisesRegex(ValueError,'divergence write'): verify(data,clocks)

    def test_unpaired_thermal_proposal(self):
        data, clocks=self.fixture(); data[2].update(proposal='-.25',after='20.75')
        with self.assertRaisesRegex(ValueError,'paired proposal'): verify(data,clocks)

    def test_empty_and_pending_final(self):
        data, clocks=self.fixture(); result=verify(data[:8],clocks[:1])
        self.assertEqual(result['lastPendingByCell'],{1:-.25,2:.25})
        result=verify([data[0],dict(data[7],pair='0')],clocks[:1])
        self.assertEqual(result['lastPendingByCell'],{})

    def test_order(self):
        data, clocks=self.fixture(); data[7],data[8]=data[8],data[7]
        with self.assertRaisesRegex(ValueError,'row order'): verify(data,clocks)

    def test_float32_roundoff_is_reported(self):
        data, clocks=self.fixture()
        # A nonzero divergence proposal can be lost to represented rounding.
        data[8].update(before='16777216',after='16777216')
        report=verify(data,clocks)
        self.assertEqual(report['totals']['divergenceRoundoffVolume']['signed'],-.25)
