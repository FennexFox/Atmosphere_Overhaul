"""Manufactured reader/rollback negative controls; not Native evidence."""
import struct
import unittest
from inspect_b03b_rollback import SLOTS, GRID, snapshot, check_restoration, sized, rollback_weighted, WEIGHTED_FAULTS
from inspect_b03b_observation import Reader


def make_snapshot(fault=None, *, corrupt=None, wrong_ref=None, wrong_scalar=None, tail=b'', weighted=False):
    b=bytearray(struct.pack('<i',len(SLOTS)))
    for name,kind in SLOTS:
        if name=='omega' and weighted:
            b.extend(bytes([len(name)])+name.encode()+bytes([name!=wrong_ref,0])+struct.pack('<i',-1));continue
        n=62500 if name in GRID else 2 if name in ('Fs','FRecorded','PortEvalUnits','F0','ductPort','ductEval','ductShift') else 0
        if name=='faces' and fault:n=1
        if name=='holes' and fault:n=1
        raw=bytearray(n*{1:4,2:8,3:4,4:1}[kind])
        if fault and name in ('X','mx'):raw[:4]=struct.pack('<f',.25)
        if fault=='Record' and name in ('pressureRead','Fs','FRecorded','PortEvalUnits','ductPort'):raw[0]=1
        if corrupt==name and raw:raw[3 if kind==1 else 0]^=128
        b.extend(bytes([len(name)])+name.encode()+bytes([name!=wrong_ref and not (fault and name in ('faces','holes')),kind])+struct.pack('<i',n)+raw)
    # stamp, any, active, recorded, coarse, sweeps, prepared, sameNet, dirty, stamps
    b.extend(struct.pack('<i????i???ii',1 if fault else -2147483648,bool(fault),True,fault=='Record',False,(23 if weighted else 24) if fault=='Record' else 0,True,True,wrong_scalar=='dirty',1,1))
    return bytes(b)+tail


class TestRollback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry=make_snapshot();cls.update=make_snapshot('Update');cls.record=make_snapshot('Record')
    def test_update(self):
        _,_,_,_,changed=check_restoration(self.entry,self.update,self.entry,'Update');self.assertIn('mx',changed)
    def test_scratch(self):
        check_restoration(self.entry,self.update,self.entry,'Scratch')
    def test_record(self):
        _,_,_,bad,changed=check_restoration(self.entry,self.record,self.entry,'Record');self.assertTrue(bad['recorded']);self.assertIn('FRecorded',changed)
    def test_signed_zero(self):
        with self.assertRaisesRegex(ValueError,'raw state'):check_restoration(self.entry,self.update,make_snapshot(corrupt='pressureRead'),'Update')
    def test_reference(self):
        with self.assertRaisesRegex(ValueError,'raw state'):check_restoration(self.entry,self.update,make_snapshot(wrong_ref='X'),'Update')
    def test_bad_reference(self):
        with self.assertRaisesRegex(ValueError,'reference replacement'):check_restoration(self.entry,make_snapshot('Update',wrong_ref='pressureWrite'),self.entry,'Update')
    def test_unowned_mutation(self):
        with self.assertRaisesRegex(ValueError,'unexpected failure mutation'):check_restoration(self.entry,make_snapshot('Update',corrupt='alpha'),self.entry,'Update')
    def test_scalar(self):
        with self.assertRaises(ValueError):check_restoration(self.entry,self.update,make_snapshot(wrong_scalar='dirty'),'Update')
    def test_unreached_fault(self):
        with self.assertRaisesRegex(ValueError,'actual coefficient mutation'):check_restoration(self.entry,self.entry,self.entry,'Update')
    def test_wrong_stage(self):
        with self.assertRaises(ValueError):check_restoration(self.entry,self.record,self.entry,'Scratch')
        with self.assertRaises(ValueError):check_restoration(self.entry,self.update,self.entry,'Record')
    def test_truncated(self):
        with self.assertRaises(ValueError):snapshot(self.entry[:-1])
    def test_extra(self):
        with self.assertRaises(ValueError):snapshot(self.entry+b'x')
    def test_weighted_null_omega(self):
        entry=make_snapshot(weighted=True)
        self.assertIsNone(snapshot(entry,True)[0]['omega'])
        for fault in WEIGHTED_FAULTS:
            check_restoration(entry,make_snapshot(fault,weighted=True),entry,fault,True)
    def test_weighted_wrong_omega(self):
        with self.assertRaisesRegex(ValueError,'weighted null omega'):snapshot(self.entry,True)
        with self.assertRaises(ValueError):snapshot(make_snapshot(weighted=True))
    def test_weighted_reference(self):
        entry=make_snapshot(weighted=True)
        with self.assertRaisesRegex(ValueError,'raw state'):check_restoration(entry,make_snapshot('Update',weighted=True),make_snapshot(weighted=True,wrong_ref='omega'),'Update',True)
    def test_weighted_sweeps(self):
        entry=make_snapshot(weighted=True);bad=bytearray(make_snapshot('Record',weighted=True));bad[-15:-11]=struct.pack('<i',24)
        with self.assertRaisesRegex(ValueError,'post-Record'):check_restoration(entry,bytes(bad),entry,'Record',True)
    def test_weighted_dispatch(self):
        self.assertTrue(rollback_weighted(dict(b03bWeightedJacobi=True,jacobiSweeps=23)))
        for bad in (dict(jacobiSweeps=23),dict(b03bWeightedJacobi=True),dict(b03bWeightedJacobi=True,jacobiSweeps=23,b03bTransport=True),dict(b03bWeightedJacobi=1,jacobiSweeps=23)):
            with self.assertRaises(ValueError):rollback_weighted(bad)
    def test_section_cap(self):
        with self.assertRaises(ValueError):sized(Reader(struct.pack('<i',100)),99)

if __name__=='__main__':unittest.main()
