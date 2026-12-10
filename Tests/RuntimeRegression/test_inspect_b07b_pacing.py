import copy
import unittest
from inspect_b07b_pacing import validate_ticks, compare


class PacingCases(unittest.TestCase):
    def fixture(self):
        launches=list(range(6,241,6))
        ticks=[dict(beforeTick=str(t),localCompleted=str(int(t in launches)),gasCompleted='0',pendingDuctGas='0',holdMs='0') for t in range(1,241)]
        cycles=[dict(cycle=str(i),launchTick=str(t),syncTick=str(t+1),elapsedTicks='6',dt='.2',ambientTempC='20',ambientHumidity='.5',ambientWindX='0',ambientWindZ='0',pendingDuctGasAfterSync='0') for i,t in enumerate(launches,1)]
        return ticks,cycles

    def test_valid(self):
        a,b=self.fixture(); out=validate_ticks(a,b,1,241)
        self.assertEqual(out['producerTicks'],240)
        self.assertTrue(compare([out,out,out])['clockMatched'])
        self.assertFalse(compare([out,out,out])['acceptedTransportLedgerComplete'])

    def test_missing_tick(self):
        a,b=self.fixture(); del a[5]
        with self.assertRaises(ValueError): validate_ticks(a,b,1,241)

    def test_missed_launch(self):
        a,b=self.fixture(); b[5]['launchTick']='37'
        with self.assertRaises(ValueError): validate_ticks(a,b,1,241)

    def test_wrong_sync(self):
        a,b=self.fixture(); b[2]['syncTick']='20'
        with self.assertRaises(ValueError): validate_ticks(a,b,1,241)

    def test_missing_handle(self):
        a,b=self.fixture(); a[5]['localCompleted']='0'
        with self.assertRaises(ValueError): validate_ticks(a,b,1,241)

    def test_pending_queue(self):
        a,b=self.fixture(); b[1]['pendingDuctGasAfterSync']='1'
        with self.assertRaises(ValueError): validate_ticks(a,b,1,241)

    def test_unmatched_gas(self):
        a,b=self.fixture(); out=validate_ticks(a,b,1,241); other=copy.deepcopy(out);other['gasCompletedBeforeTicks']=[3]
        with self.assertRaises(ValueError): compare([out,out,other])

    def test_initial_mismatch(self):
        a,b=self.fixture(); out=validate_ticks(a,b,1,241); other=copy.deepcopy(out);other['initialState']={'different':True}
        with self.assertRaises(ValueError): compare([out,out,other])

    def test_settings_mismatch_is_not_physical_pass(self):
        a,b=self.fixture(); out=validate_ticks(a,b,1,241); other=copy.deepcopy(out);other['observedLaunchSettings'][0][1]=21
        self.assertFalse(compare([out,out,other])['observedLaunchSettingsMatch'])

    def test_nonfinite(self):
        a,b=self.fixture(); b[2]['ambientWindX']='NaN'
        with self.assertRaises(ValueError): validate_ticks(a,b,1,241)

    def test_fanlong_count(self):
        a,b=self.fixture()
        for i in range(41,351):
            row=dict(b[-1],cycle=str(i),launchTick=str(6*i),syncTick=str(6*i+1)); b.append(row)
        for t in range(241,2101):
            a.append(dict(a[-1],beforeTick=str(t),localCompleted=str(int(t%6==0))))
        self.assertEqual(validate_ticks(a,b,1,2101,count=350)['producerTicks'],2100)
        with self.assertRaises(ValueError): validate_ticks(a,b,1,2101)
        with self.assertRaises(ValueError): validate_ticks(a,b[:-1],1,2101,count=350)
