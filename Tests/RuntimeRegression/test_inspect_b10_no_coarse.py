import unittest
from inspect_b10_no_coarse import verify, SCENARIO, admitted_seed, join_record_flows


def fixture():
    scenario=[]; flows=[]; samples=[]
    for c in range(41):
        tick=c*12+1
        scenario.append(dict(cycle=c,gameTick=tick,scenario=SCENARIO,roomSealed=0,roomCells=1000,openGrilles=2,
            skyPorts=0,activeSkyPorts=0,skyStandardFlow=0,ductNodes=8,ductComponents=1,
            ductGroups=0 if c else -1,jointGroups=0 if c else -1,corrections=0 if c else -1,initialCoarse=0 if c else -1))
        flows.extend(dict(cycle=c,gameTick=tick,port=name,x=x,z=10,standardVolumeFlow=q if c else 0)
                     for name,x,q in [('inside',78,1),('outside',85,-1)])
        if c: samples.append(dict(cycle=c,gameTick=tick,path='CoupledRhsSor',sweeps=24))
    return scenario,flows,samples


class NoCoarseWitnessTests(unittest.TestCase):
    def test_exact_seed_pairs(self):
        self.assertTrue(admitted_seed(200, 200))
        self.assertTrue(admitted_seed(20, 20))
    def test_mixed_and_unlisted_seeds_reject(self):
        for a,b in ((200,20),(20,200),(1,1),(0,0),(40,40)):
            self.assertFalse(admitted_seed(a,b))
    def test_immediate_receipts(self):
        a,b,c=fixture()
        for s in c:
            s.update(numericalSchedule='ImmediateGmres',sweeps=7,factorBuilds=7,krylovSteps=36,
                     gridSolves=43,fullProducts=50,projectionProducts=0)
        verify(a,b,c,True)
        with self.assertRaises(ValueError): verify(a,b,c)
        for field,value in [('sweeps',24),('factorBuilds',0),('krylovSteps',37),
                            ('gridSolves',None),('projectionProducts',1),('portFloorMask',0),('numericalSchedule','ExistingMap')]:
            with self.assertRaises(ValueError): verify(a,b,[dict(c[0],**{field:value})]+c[1:],True)

    def test_record_join(self):
        _, by_cycle = verify(*fixture())
        records = [dict(cycle=c, cell=p, standardFlow=q)
                   for (c,p),(_,q) in by_cycle.items() if c]
        join_record_flows(records[::-1], by_cycle)
        for bad in (records[:-1], records + records[:1],
                    [dict(records[0], standardFlow=-1)] + records[1:]):
            with self.assertRaises(ValueError):
                join_record_flows(bad, by_cycle)

    def test_nominal(self):
        report,_=verify(*fixture());self.assertEqual(report['noJointCoarseCycles'],40)
    def test_retained_atmospheric_group_is_not_full_no_coarse(self):
        a,b,c=fixture();a[7].update(jointGroups=1,corrections=3)
        self.assertEqual(verify(a,b,c)[0]['noJointCoarseCycles'],39)
    def test_wrong_cadence_rejects(self):
        a,b,c=fixture();a[7]['corrections']=3
        with self.assertRaises(ValueError): verify(a,b,c)
    def test_duct_group_rejects(self):
        a,b,c=fixture();a[7]['ductGroups']=1
        with self.assertRaises(ValueError): verify(a,b,c)
    def test_initial_coarse_rejects(self):
        a,b,c=fixture();a[7]['initialCoarse']=1
        with self.assertRaises(ValueError): verify(a,b,c)
    def test_inactive_ports_reject(self):
        a,b,c=fixture();a[7]['openGrilles']=0
        with self.assertRaises(ValueError): verify(a,b,c)
    def test_no_flow_rejects(self):
        a,b,c=fixture()
        for r in b:r['standardVolumeFlow']=0
        with self.assertRaises(ValueError): verify(a,b,c)
    def test_wrong_flow_tick_rejects(self):
        a,b,c=fixture();b[7]['gameTick']+=1
        with self.assertRaises(ValueError): verify(a,b,c)
    def test_missing_flow_rejects(self):
        a,b,c=fixture();b.pop()
        with self.assertRaises(ValueError): verify(a,b,c)
    def test_wrong_dispatch_rejects(self):
        a,b,c=fixture();c[7]['path']='Sor'
        with self.assertRaises(ValueError): verify(a,b,c)
