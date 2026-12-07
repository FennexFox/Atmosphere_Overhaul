import copy
import unittest
from audit_native_terminal import verify_preterminal_history


class NativeTerminalHistoryTests(unittest.TestCase):
    def setUp(self):
        stages=[dict(sweep=k,stage=s,p=[0.0]) for k in range(1,25)
                for s in (('beforeSweep','afterSweep','afterCorrection') if k in (4,12,20) else ('beforeSweep','afterSweep'))]
        self.post=dict(roundoffHistory=dict(omega=[1.0],stages=stages))
        self.terminal=copy.deepcopy(self.post)
        self.terminal['roundoffHistory']['stages'].append(dict(sweep=24,stage='afterTerminal',p=[1.0]))

    def test_matching_history(self):
        verify_preterminal_history(self.post,self.terminal)

    def test_intermediate_stage_mismatch(self):
        self.terminal['roundoffHistory']['stages'][3]['p'][0]=0.5
        with self.assertRaises(ValueError):
            verify_preterminal_history(self.post,self.terminal)

    def test_missing_terminal_stage(self):
        self.terminal['roundoffHistory']['stages'].pop()
        with self.assertRaises(ValueError):
            verify_preterminal_history(self.post,self.terminal)

    def test_omega_mismatch(self):
        self.terminal['roundoffHistory']['omega'][0]=1.5
        with self.assertRaises(ValueError):
            verify_preterminal_history(self.post,self.terminal)
