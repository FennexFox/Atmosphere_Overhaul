import copy
import unittest

from inspect_runtime_atmospheric import inspect

class RuntimeAtmosphericTests(unittest.TestCase):
    def fixture(self, count=1, sweeps=24, jacobi=False):
        launch = dict(atmosphericCorrection=True, solver='CoupledCoarse', profile='Off',
                      assemblyMvid='m', warmup=0, measure=count, fixture='C', scenario='Default')
        run = dict(atmosphericCorrection=True, solver='CoupledCoarse', profile='Off',
                   assemblyMvid='m', mapId=0, status='completed', warmupCompleted=0,
                   measurementCompleted=count, measurementTarget=count,
                   pressureIterations=sweeps, jacobiConfigured=jacobi)
        cs = [dict(sweep=k, coupledSkip=None, status='evaluated',
                   decisions=dict(eligible=1, grille=1), outsidePressureUnchanged=True,
                   regions=[dict(enclosure=3, cells=297, aggregates=11, status='Accepted',
                                 reason=None, energyChange=-.1, signedAfter=1e-9, maxShiftPa=10.)])
              for k in list(range(8,sweeps,8))+[sweeps]]
        data = dict(schema='ao.runtime-atmospheric.v1', runId='r', assemblyMvid='m',
                    mapId=0, enabled=False, error=None, unfinishedSolve=False,
                    solves=[dict(solve=i+1, sweeps=sweeps,
                                 path='CoupledCoarseJacobi' if jacobi else 'CoupledCoarseSor',
                                 corrections=copy.deepcopy(cs)) for i in range(count)])
        return data, launch, run
    def valid(self, fixture):
        return inspect(*fixture, 'r')
    def invalid(self, mutate):
        fixture = self.fixture()
        mutate(*fixture)
        with self.assertRaises(ValueError):
            self.valid(fixture)
    def test_nominal(self):
        self.assertEqual(self.valid(self.fixture())['accepted'], 3)
    def test_500_cycles(self):
        self.assertEqual(self.valid(self.fixture(count=500))['corrections'], 1500)
    def test_jacobi_tail(self):
        self.assertEqual(self.valid(self.fixture(sweeps=23, jacobi=True))['corrections'], 3)
    def test_short_tail(self):
        self.assertEqual(self.valid(self.fixture(sweeps=3))['corrections'], 1)
    def test_wrong_schedule(self):
        self.invalid(lambda d,l,r: d['solves'][0]['corrections'][2].update(sweep=23))
    def test_wrong_identity(self):
        self.invalid(lambda d,l,r: d.update(assemblyMvid='other'))
    def test_error(self):
        self.invalid(lambda d,l,r: d.update(error='fault'))
    def test_unfinished(self):
        self.invalid(lambda d,l,r: d.update(unfinishedSolve=True))
    def test_request(self):
        self.invalid(lambda d,l,r: l.update(atmosphericCorrection=False))
    def test_count(self):
        self.invalid(lambda d,l,r: d['solves'].clear())
    def test_omitted_region(self):
        self.invalid(lambda d,l,r: d['solves'][0]['corrections'][0]['regions'].clear())
    def test_outside_write(self):
        self.invalid(lambda d,l,r: d['solves'][0]['corrections'][0].update(outsidePressureUnchanged=False))
    def test_shift_cap(self):
        self.invalid(lambda d,l,r: d['solves'][0]['corrections'][0]['regions'][0].update(maxShiftPa=20001))
    def test_nonfinite(self):
        self.invalid(lambda d,l,r: d['solves'][0]['corrections'][0]['regions'][0].update(energyChange=float('nan')))
    def test_limit(self):
        self.invalid(lambda d,l,r: d['solves'][0]['corrections'][0].update(status='limit', regions=[]))
    def test_r09(self):
        d,l,r=self.fixture()
        l['scenario']='R09'
        d['solves'][0].update(path='PackedSor', corrections=[])
        self.assertEqual(self.valid((d,l,r))['fallbackSolves'],1)
    def test_bad_r09(self):
        self.invalid(lambda d,l,r: l.update(scenario='R09'))
    def test_null_basis(self):
        d,l,r=self.fixture()
        d['solves'][0]['corrections'][0]['coupledSkip']='no_eligible_closed_duct_component'
        self.assertEqual(self.valid((d,l,r))['accepted'],3)
    def test_no_eligible(self):
        d,l,r=self.fixture()
        l['scenario']='R11Open'
        for c in d['solves'][0]['corrections']:
            c.update(status='no_eligible', decisions={'grille':1}, regions=[])
        self.assertEqual(self.valid((d,l,r))['noEligible'],3)
    def test_rejected(self):
        d,l,r=self.fixture()
        region=d['solves'][0]['corrections'][0]['regions'][0]
        for key in ('energyChange','signedAfter','maxShiftPa'):
            del region[key]
        region.update(status='Rejected', reason='signed_residual')
        self.assertEqual(self.valid((d,l,r))['rejected'],1)

class RuntimeCandidateTests(unittest.TestCase):
    # Reuse the fixture and validator helpers without rerunning the historical tests.
    fixture = RuntimeAtmosphericTests.fixture
    valid = RuntimeAtmosphericTests.valid
    def v2(self):
        d,l,r = self.fixture()
        d['schema'] = 'ao.runtime-atmospheric.v2'
        for c in d['solves'][0]['corrections']:
            v = c['regions'][0]
            v['candidate'] = dict(linear=.2,quadratic=.2,energy=-.1,
                                  energyTolerance=64*2.220446049250313e-16,
                                  signedAfter=1e-9,scaleSum=1.,maxShiftPa=10.)
        return d,l,r
    def first(self,f):
        return f[0]['solves'][0]['corrections'][0]['regions'][0]
    def rejected(self,f,reason):
        v=self.first(f)
        for k in ('energyChange','signedAfter','maxShiftPa'):
            del v[k]
        v.update(status='Rejected',reason=reason)
        return v['candidate']
    def bad(self,f):
        with self.assertRaises(ValueError):
            self.valid(f)
    def test_v2_nominal(self):
        t=self.valid(self.v2())
        self.assertTrue(t['candidateDiagnostics'])
        self.assertEqual(t['accepted'],3)
    def test_v2_energy_rejected(self):
        f=self.v2()
        self.rejected(f,'energy_increase').update(linear=0.,energy=.1)
        self.assertEqual(self.valid(f)['rejectionReasons'],{'energy_increase':1})
    def test_v2_nonfinite_rejected(self):
        f=self.v2()
        self.rejected(f,'nonfinite_candidate').update(energy=None)
        self.assertEqual(self.valid(f)['rejectionReasons'],{'nonfinite_candidate':1})
    def test_v2_nonfinite_wrong(self):
        f=self.v2()
        self.rejected(f,'nonfinite_candidate')
        self.bad(f)
    def test_v2_signed_rejected(self):
        f=self.v2()
        self.rejected(f,'signed_residual').update(signedAfter=1.)
        self.assertEqual(self.valid(f)['rejectionReasons'],{'signed_residual':1})
    def test_v2_signed_wrong(self):
        f=self.v2()
        self.rejected(f,'signed_residual')
        self.bad(f)
    def test_v2_early_rejection(self):
        f=self.v2()
        self.rejected(f,'aggregate_shift_cap')
        del self.first(f)['candidate']
        self.assertEqual(self.valid(f)['rejected'],1)
    def test_v2_early_rejection_bad_payload(self):
        f=self.v2()
        self.rejected(f,'aggregate_shift_cap')
        self.bad(f)
    def test_v2_missing_candidate(self):
        f=self.v2()
        del self.first(f)['candidate']
        self.bad(f)
    def test_v2_forged_energy(self):
        f=self.v2()
        self.first(f)['candidate']['energy']=-.2
        self.bad(f)
    def test_v2_forged_tolerance(self):
        f=self.v2()
        self.first(f)['candidate']['energyTolerance']=1.
        self.bad(f)
    def test_v2_summary_mismatch(self):
        f=self.v2()
        self.first(f)['maxShiftPa']=11.
        self.bad(f)
    def test_v2_combined_reason_not_allowed(self):
        f=self.v2()
        self.rejected(f,'energy_or_nonfinite')
        del self.first(f)['candidate']
        self.bad(f)
    def test_v2_accepted_ascent(self):
        f=self.v2()
        self.first(f)['candidate'].update(linear=0.,energy=.1)
        self.first(f)['energyChange']=.1
        self.bad(f)
    def test_v2_accepted_nonfinite(self):
        f=self.v2()
        self.first(f)['candidate']['scaleSum']=None
        self.bad(f)
    def test_v2_negative_quadratic(self):
        f=self.v2()
        self.first(f)['candidate']['quadratic']=-.2
        self.bad(f)

if __name__ == '__main__':
    unittest.main()
