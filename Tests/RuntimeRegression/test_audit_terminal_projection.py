from fractions import Fraction as F
import unittest
from audit_terminal_projection import constant_targets


class TerminalProjectionTests(unittest.TestCase):
    def test_direct_rounding_may_change_relative_pressure(self):
        p=[F(1),F(2)]
        q=constant_targets(p,F(1,2**23),False)
        self.assertNotEqual(q[0]-p[0],q[1]-p[1])

    def test_uniform_shift_preserves_relative_pressure(self):
        p=[F(1),F(2),F(-1,2)]
        q=constant_targets(p,F(3,2**23),True)
        self.assertEqual(len({a-b for a,b in zip(q,p)}),1)
        self.assertEqual(q[0]-p[0],F(1,2**21))

    def test_tiny_uniform_shift_can_round_to_zero(self):
        p=[F(1),F(2)]
        self.assertEqual(constant_targets(p,F(1,2**25),True),p)
