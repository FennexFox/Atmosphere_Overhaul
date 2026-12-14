import unittest
from inspect_b10_no_coarse import (
    BOUNDED_SCHEDULE, PORTS, SCENARIO, admitted_seed, join_record_flows, verify, verify_bounded_terminal,
)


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


def bounded_fixture():
    scenario, flows, samples = fixture()
    for s in samples:
        s.update(numericalSchedule=BOUNDED_SCHEDULE, path='CoupledRhsSor', generation=s['cycle'],
                 components=[0, 0], seedPolicy='WorkingOnly', windows=7, callbacks=6,
                 factorBuilds=1, epoch=1, micRows=0, micSteps=0, micReuses=0, micCapped=0, boundedRows=240,
                 boundedBuilds=1, boundedNonzeros=2400, boundedWork=15500, triangularVisits=14500, liftVisits=6400,
                 coarseCorrections=0, coarseSkips=0, gc0=0, solveMs=25, solveToSyncMs=1,
                 rawPa=30, storedPa=30, frameMaxPa=30, rawQ=1, storedQ=1, frameMaxQ=1,
                 ports=[dict(cell=cell, initialPa=0, terminalPa=int(q > 0), exactQ=q, recordedQ=q)
                        for cell, q in zip(PORTS, (1, -1), strict=True)])
    return scenario, flows, samples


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

    def test_bounded_mode_requires_exact_direct_schedule_and_port_record(self):
        scenario, flows, samples = bounded_fixture()
        self.assertEqual(verify(scenario, flows, samples, bounded=True)[0]['noJointCoarseCycles'], 40)
        with self.assertRaisesRegex(ValueError, 'bounded sample identity'):
            verify(scenario, flows, samples)
        for field, value in (('generation', 2), ('components', [0, 1]), ('seedPolicy', 'InitialCoarse'),
                             ('frameMaxQ', 21), ('coarseSkips', 1), ('portFloorMask', 0),
                             ('discardPortStoreFloorTrial', False), ('boundedWork', 112_000_001), ('micRows', 40)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(scenario, flows, [{**samples[0], field: value}, *samples[1:]], bounded=True)
        samples[0]['ports'][0]['recordedQ'] = 0
        with self.assertRaisesRegex(ValueError, 'Record and synchronized state'):
            verify(scenario, flows, samples, bounded=True)

    def test_bounded_mode_rejects_retained_coarse_group(self):
        scenario, flows, samples = bounded_fixture()
        scenario[7].update(jointGroups=1, corrections=3)
        with self.assertRaisesRegex(ValueError, 'requires no coarse groups'):
            verify(scenario, flows, samples, bounded=True)

    def test_bounded_terminal_matches_nonzero_momentum_intercept(self):
        _, _, samples = bounded_fixture()
        sample = samples[0]
        pressure = [0.] * 250**2
        pressure[2578] = 1
        term = dict(generation=1, portCells=list(PORTS), counts=[2], starts=[0], offsets=[0], order=[0, 1],
                    f0=[0.5, -0.5], packedY=[0.5, -0.5, -0.5, 0.5], coarseGroups=[], paPerUnit=1.,
                    fPerQ=1., exactFlow=[1., -1.], pressure=pressure, pn=[0.] * len(pressure))
        verify_bounded_terminal(term, sample)
        for field, value in (('generation', 20), ('offsets', [1]), ('f0', [0, 0]), ('portFloorMask', 0),
                             ('f0', [float('nan'), 0]), ('nozzlePumps', []), ('numericalSchedule', 'ImmediateGmres')):
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_bounded_terminal({**term, field: value}, sample)
        pressure[2800] = 0.1
        with self.assertRaisesRegex(ValueError, 'pressure binary32 expansion'):
            verify_bounded_terminal(term, sample)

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
