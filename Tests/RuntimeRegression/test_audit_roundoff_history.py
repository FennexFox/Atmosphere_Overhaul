import copy
from fractions import Fraction as F
import struct
import unittest

from audit_roundoff_history import Model, audit, sqrt_upper


def round32(x):
    return struct.unpack('<f', struct.pack('<f', float(x)))[0]


def fixture():
    a,b=[0]*20,[0]*20
    a[0],b[0]=6,7
    a[3]=b[3]=.125
    a[6],b[6]=1.,-.5
    a[10]=b[9]=1.
    a[15],b[15]=1,2
    a[17]=b[17]=1
    return [a,b]


def history():
    rows=fixture(); model=Model(rows,5,[1.25,1.25]); p=[0.,0.]; stages=[]
    for k in range(1,25):
        stages.append(dict(stage='beforeSweep',sweep=k,p=p))
        p=[round32(x) for x in model.sweep(list(map(F,p)))]
        stages.append(dict(stage='afterSweep',sweep=k,p=p))
        if k%8==0:
            p=[round32(x) for x in model.correction(list(map(F,p)))]
            stages.append(dict(stage='afterCorrection',sweep=k,p=p))
    after=copy.deepcopy(rows)
    for row,v in zip(after,p): row[7]=v
    return dict(sweeps=24,path='PackedSor',width=5,before=rows,after=after,
                roundoffHistory=dict(schema='ao.frozen-roundoff-history.v1',error=None,omega=[1.25,1.25],stages=stages))


class HistoryTests(unittest.TestCase):
    def test_sqrt_upward(self):
        for x in (F(0),F(2),F(1,2**200),F(25,4)):
            y=sqrt_upper(x)
            self.assertGreaterEqual(y*y,x)
            self.assertLessEqual(y*y-x,2*y/F(2**80))

    def test_nonexpansive_maps(self):
        m=Model(fixture(),5,[1.25,1.75]); a=[F(1),F(2)]; b=[F(-3),F(4)]
        for op in (m.sweep,m.correction):
            u,v=op(a),op(b)
            self.assertLessEqual(m.norm2([x-y for x,y in zip(u,v)]),m.norm2([x-y for x,y in zip(a,b)]))

    def test_complete_history(self):
        m,p,totals,entries=audit(history())
        self.assertEqual(len(entries),27)
        self.assertGreater(sum(totals.values()),0)
        self.assertEqual(len(p),2)

    def test_missing_stage(self):
        d=history(); d['roundoffHistory']['stages'].pop(5)
        with self.assertRaisesRegex(ValueError,'incomplete'): audit(d)

    def test_unobserved_write(self):
        d=history(); d['roundoffHistory']['stages'][0]['p']=[1.,0.]
        with self.assertRaisesRegex(ValueError,'unobserved'): audit(d)

    def test_final_mismatch(self):
        d=history(); d['after'][0][7]=1.
        with self.assertRaisesRegex(ValueError,'final'): audit(d)

    def test_bad_omega(self):
        d=history(); d['roundoffHistory']['omega'][0]=2.
        with self.assertRaisesRegex(ValueError,'relaxation'): audit(d)

    def test_capture_error(self):
        d=history(); d['roundoffHistory']['error']='changed rhs'
        with self.assertRaisesRegex(ValueError,'capture error'): audit(d)

    def test_crossing_face(self):
        rows=fixture(); rows[0][9]=1.
        with self.assertRaisesRegex(ValueError,'crossing'): Model(rows,5,[1.,1.])

    def test_bound_covers_actual_rounding_history(self):
        d=history(); m,p,totals,_=audit(d); ideal=[F(0),F(0)]
        for k in range(1,25):
            ideal=m.sweep(ideal)
            if k%8==0: ideal=m.correction(ideal)
        self.assertLessEqual(m.norm2([x-y for x,y in zip(p,ideal)]),sum(totals.values())**2)


if __name__=='__main__': unittest.main()
