"""PR #4: negative receipts and positive controls, no new acceptance gates."""
import math
import unittest
from audit_b04d_reference import require_coverage, control_pairs, SELECTED, LIMITS
from inspect_b06_r10_candidate import check_certificate_modes, check_record_pressure, check_observations, passive
from inspect_affine_epoch import check_masks
from inspect_b07b_matched import require_arm_identity, SOLVERS
from test_inspect_b06_r10_candidate import sample
import test_inspect_b09_high_seed_detached as high_seed
from inspect_b08_r01_detached import terminal

class ReviewEvidence(unittest.TestCase):
    def skew(self):
        s=dict(packedY=[1.,-1.,math.nextafter(-1.,0.),1.],epochChangeMask=[1,0,0,0,0,0],
               updates=[[4,1,2]]+[[i,2,2] for i in (8,12,16,20,23)],finalEpoch=2,
               frames=[dict(sweep=i,epoch=1 if i<=4 else 2,residualGuard=True) for i in range(1,25)])
        check_masks(s);return s
    def test_skew_even_after_epoch(self):
        for i in (0,4,23):
            s=self.skew();check_certificate_modes(s,True);s['frames'][i].update(residualGuard=False,blockEnergyUpper=0.)
            with self.assertRaisesRegex(ValueError,'skew'):check_certificate_modes(s)
    def test_symmetric_first_window(self):
        s=self.skew();s['packedY'][2]=-1.;s['frames'][4]['residualGuard']=False
        check_certificate_modes(s,True);s['frames'][0]['residualGuard']=False
        with self.assertRaisesRegex(ValueError,'initial'):check_certificate_modes(s,True)
    def test_detached_skew_transition(self):
        s,t=high_seed.HighSeedDetached().raw_sample();terminal(s,t,True)
        for i in (0,4):
            s,t=high_seed.HighSeedDetached().raw_sample();t['frames'][i].update(residualGuard=False,blockEnergyUpper=0.)
            with self.assertRaisesRegex(ValueError,'skew'):terminal(s,t,True)
    def test_unselected_common_offset(self):
        s=sample();s.update(solve=2,paPerUnit=12.,pressureLimitPa=2000.,frames=[{'maxPa':12.}]);passive(s);check_record_pressure(s)
        s['recordedPressure']=[201.,200.];passive(s)
        with self.assertRaisesRegex(ValueError,'envelope'):check_record_pressure(s)
        s['recordedPressure']=[11.,10.];passive(s)
        with self.assertRaisesRegex(ValueError,'observed'):check_record_pressure(s)
    def test_observation_labels_and_finiteness(self):
        tr=[dict(minGaugePa=0,maxGaugePa=1,maxWindMps=1,minTempC=15,maxTempC=20)]
        flows=[dict(port='inside',x=78,z=10,standardVolumeFlow=0)]
        check_observations(tr,flows)
        flows[0]['port']='outside'
        with self.assertRaises(ValueError):check_observations(tr,flows)
        flows[0]['port']='inside';tr.append(dict(tr[0],maxWindMps=float('nan')))
        with self.assertRaises(ValueError):check_observations(tr,flows)
    def test_duplicate_arm_coverage(self):
        rows=[dict(scenario=a,solve=i) for a in LIMITS for i in SELECTED];require_coverage(rows)
        with self.assertRaises(ValueError):require_coverage(rows[:6]*4)
    def test_swapped_control_snapshots(self):
        rows=[dict(solve=i,stage=s) for i in SELECTED for s in ('setup','recorded')];control_pairs(rows)
        rows[1],rows[3]=rows[3],rows[1]
        with self.assertRaises(ValueError):control_pairs(rows)
    def test_matched_roles_and_mvid(self):
        seen=set();a={'MVID':'test'}
        for label,solver in SOLVERS.items():
            r=dict(solver=solver,assemblyMvid='test');require_arm_identity(label,label,seen,r,r,a)
        with self.assertRaises(ValueError):require_arm_identity('legacy','legacy',seen,r,r,a)
        with self.assertRaises(ValueError):require_arm_identity('legacy','fresh',seen,r,r,a)
        r=dict(solver='Legacy',assemblyMvid='test')
        with self.assertRaises(ValueError):require_arm_identity('legacy','fresh',seen,r,dict(r,assemblyMvid='wrong'),a)
