import unittest
from inspect_b07b_accounting import validate
import test_inspect_b07b_accounting as historical

class OrdinaryAccountingTests(unittest.TestCase):
    def test_actual_elapsed_not_paced(self):
        tables,clock=historical.AccountingTests().fixture()
        for row in tables["use"]: row["elapsedTicks"]="13"
        with self.assertRaises(ValueError): validate(tables,clock)
        self.assertEqual(validate(tables,clock,ordinary_elapsed=[13])["useRows"],3)
        with self.assertRaises(ValueError): validate(tables,clock,ordinary_elapsed=[12])

    def test_elapsed_shape_and_domain(self):
        tables,clock=historical.AccountingTests().fixture()
        for bad in ([],[0],[-1],[6.0],[True],[6,6]):
            with self.assertRaises(ValueError): validate(tables,clock,ordinary_elapsed=bad)

    def ordinary_fixture(self):
        from copy import deepcopy
        tables,_=historical.AccountingTests().fixture()
        data={k:[] for k in tables};clocks=[];records=[];samples=[]
        for i in range(1,41):
            tick=6+(i-1)*13
            for k,values in tables.items():
                for row in values:
                    row=dict(row,cycle=str(i),launchTick=str(tick))
                    if k=="use": row["elapsedTicks"]="6" if i==1 else "13"
                    data[k].append(row)
            clocks.append(dict(cycle=str(i),launchTick=str(tick),syncTick=str(tick+1),elapsedTicks="6" if i==1 else "13",dt=".2",ambientTempC="20",ambientHumidity=".5",ambientWindX="0",ambientWindZ="0",pendingDuctGasAfterSync="0"))
            for g,cell,q in ((0,2578,1),(1,2585,-1)):
                records.append(dict(cycle=str(i),launchTick=str(tick),port=str(g),cell=str(cell),recordedFlow=str(q*2),fPerQ="2",standardFlow=str(q)))
            samples.append(dict(cycle=i,gameTick=tick+1,path="CoupledRhsSor"))
        trajectory=[dict(region=r,cycle="0",cells="5") for r in historical.REGIONS]
        return data,clocks,records,trajectory,dict(samples=samples),dict(measurementCompleted=40,startTick=6,endTick=514)

    def test_record_queue_identity(self):
        from inspect_b10_accounting import verify
        args=self.ordinary_fixture()
        self.assertEqual(verify(*args)["recordPairs"],80)
        args[2][0]["recordedFlow"]="4";args[2][0]["standardFlow"]="2"
        with self.assertRaisesRegex(ValueError,"Record/queue"): verify(*args)

    def test_actual_clock_identity(self):
        from inspect_b10_accounting import verify
        args=self.ordinary_fixture();args[1][1]["elapsedTicks"]="6"
        with self.assertRaisesRegex(ValueError,"actual launch interval"): verify(*args)
