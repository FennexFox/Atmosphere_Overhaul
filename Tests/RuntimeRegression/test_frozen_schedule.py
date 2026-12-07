import copy
import unittest
from frozen_schedule import bind_request, correction_schedule, snapshot_schedule, post_smooth
import test_inspect_frozen_coupled as fixture_module


class ScheduleTests(unittest.TestCase):
    def test_default_unchanged(self):
        for n in range(1,65):
            self.assertEqual(correction_schedule(n), list(range(8,n,8))+[n])
    def test_post_budget(self):
        self.assertEqual(correction_schedule(24, True), [4,12,20])
        self.assertEqual(snapshot_schedule(24, True)[-2:], [('postSmooth',24),('final',24)])
        for n in (0,23,25,64):
            with self.assertRaises(ValueError): correction_schedule(n,True)
    def test_strict_flag(self):
        for flag in (1, 'true', None):
            with self.assertRaises(ValueError): post_smooth({'frozenPostSmooth':flag})
    def test_binding(self):
        data=dict(frozenPostSmooth=True,path='CoupledCoarseSor',sweeps=24)
        launch=dict(frozenPostSmooth=True,frozenPressure=True,frozenCoupled=True,atmosphericCorrection=True,solver='CoupledCoarse')
        self.assertTrue(bind_request(data,launch))
        for key in ('frozenPostSmooth','frozenPressure','frozenCoupled','atmosphericCorrection','solver'):
            with self.assertRaises(ValueError): bind_request(data,{**launch,key:False})
        with self.assertRaises(ValueError): bind_request({**data,'path':'PackedSor'},launch)
    def fixture(self):
        f=fixture_module.FrozenCoupledTests(); f.setUp()
        f.launch.update(frozenPostSmooth=True,atmosphericCorrection=True)
        f.iso['frozenPostSmooth']=f.data['frozenPostSmooth']=True
        for s,k in zip(f.data['snapshots'][1:-1],[4,4,12,12,20,20]): s['sweep']=k
        pre=copy.deepcopy(f.data['snapshots'][-2]);pre.update(stage='postSmooth',sweep=24)
        for key in ('status','reason','residualBefore','residualAfter','relaxation','maxShiftPa'): pre.pop(key)
        f.data['snapshots'].insert(-1,pre)
        return f
    def test_post_snapshot(self):
        self.assertEqual(self.fixture().check()['snapshots'],9)
    def test_missing_post_snapshot(self):
        f=self.fixture(); del f.data['snapshots'][-2]
        with self.assertRaises(ValueError): f.check()
    def test_wrong_correction_schedule(self):
        f=self.fixture(); f.data['snapshots'][1]['sweep']=8
        with self.assertRaises(ValueError): f.check()
    def test_unrequested_post(self):
        f=self.fixture(); del f.launch['frozenPostSmooth']
        with self.assertRaises(ValueError): f.check()
    def test_final_refresh_pressure_change(self):
        f=self.fixture();f.data['snapshots'][-2]['isolated'][0][7]=1
        with self.assertRaises(ValueError): f.check()
