"""Small independent manufactured controls for the transport auditor."""
import copy
import struct
import unittest
from fractions import Fraction as F
from inspect_b03b_transport import (canonical, before_advection, check_flow, check_advection,
    check_gas, check_grid, read_advect, scalar_valid, trailer, wire, region_metrics)
from inspect_b03b_transport import transport_configuration, WEIGHTED_REFERENCE, REFERENCE
from inspect_b03b_observation import f32
from inspect_b03b_baseline import sha

RID='run'; MID='00000000-0000-0000-0000-000000000001'
def string(s):
    v=s.encode('ascii');return bytes([len(v)])+v

def header(stage):return struct.pack('<iii',0x42303354,1,stage)+string(MID)+string(RID)
def ints(v):return struct.pack('<i'+'i'*len(v),len(v),*v)
def doubles(v):return struct.pack('<'+'d'*len(v),*v)

def sample():
    q=.0075;fq=.101325; f=q*fq; q=f/fq
    return dict(dt=f32(.2),steps=1,fq=fq,keys=2,nodes=8,chains=1,grilleKey=[0,1],chainStart=[0],chainEnd=[1],
                keyNode=[0,7],nodeKey=[0]+[-1]*6+[1],nodeChain=[-1]+[0]*6+[-1],
                grilleQ=[q,-q],chainQ=[q],recorded=[f,-f],recordedPorts=[.01,0.],nodePressure=[2000.]*8,amount=[.5]*8,portAbs=[2000.]*2,
                fields=[[20.]*8,[0.]*8,[0.]*8,[21.]*8],source=[[25.,0.],[1.,0.],[.25,0.],[20.,0.]])

def before_bytes(d):
    return (header(1)+struct.pack('<didiii',d['dt'],d['steps'],d['fq'],d['keys'],d['nodes'],d['chains'])
            +b''.join(ints(d[k]) for k in ('grilleKey','chainStart','chainEnd','keyNode','nodeKey','nodeChain'))
            +b''.join(doubles(d[k]) for k in ('grilleQ','chainQ','recorded','recordedPorts','nodePressure','amount','portAbs'))
            +b''.join(doubles(a)+doubles(b) for a,b in zip(d['fields'],d['source']))+b'\xff')

def advect_reference(d):
    # Two-key passive chain has analytic closed form, not the verifier's
    # elimination routine. Intermediate nodes take upstream concentration.
    v=d['grilleQ'][0]*d['dt'];nodes=[];out=[]
    for k in range(4):
        left=(v*d['source'][k][0]+1e-6*d['fields'][k][0])/(v+1e-6)
        right=(v*left+1e-6*d['fields'][k][7])/(v+1e-6)
        nodes.append([left]*7+[right]);out.append([0.,v*right])
    return nodes,out

def gas_bytes(d):
    return (header(4)+struct.pack('<idi',1,d['dt'],1)
            +b''.join(struct.pack('<i',len(d[k]))+doubles(d[k]) for k in ('chainQ','grilleQ','amount','portAbs'))+b'\xff')

class TestTransport(unittest.TestCase):
    def test_canonical_identity(self):
        prefix=struct.pack('<ii',0x42303344,2);suffix=b'actual represented payload'
        a=prefix+string(MID)+string(RID)+suffix
        self.assertEqual(canonical(a,RID,MID,True),sha(prefix+suffix))
        with self.assertRaises(ValueError):canonical(a,'other',MID,True)
    def test_canonical_only_identity_omitted(self):
        prefix=struct.pack('<ii',0x42303342,2)
        a=prefix+string(MID)+string(RID)+b'payload';b=prefix+string(MID)+string(RID)+b'Payload'
        self.assertNotEqual(canonical(a,RID,MID,False),canonical(b,RID,MID,False))
    def test_before_roundtrip(self):
        d=sample();self.assertEqual(before_advection(before_bytes(d),RID,MID),d)
    def test_truncated_before(self):
        with self.assertRaises(ValueError):before_advection(before_bytes(sample())[:-1],RID,MID)
    def test_flow_and_advection(self):
        d=sample();cert,fr=check_flow(d,d['recorded'],d['recordedPorts']);self.assertLess(max(fr),.1)
        n,o=advect_reference(d);self.assertLess(check_advection(d,cert,n,o),1e-10)
        b=header(2)+b''.join(doubles(a)+doubles(c) for a,c in zip(n,o))+b'\xff'
        self.assertEqual(read_advect(b,d,RID,MID),(n,o))
    def test_actual_passive_single_key(self):
        d=sample();d.update(keys=1,chains=0,grilleKey=[0,0],chainStart=[],chainEnd=[],chainQ=[],keyNode=[0],nodeKey=[0]*8,nodeChain=[-1]*8)
        cert,_=check_flow(d,d['recorded'],d['recordedPorts']);v=d['grilleQ'][0]*d['dt']
        solution=[(v*d['source'][k][0]+1e-6*d['fields'][k][0])/(v+1e-6) for k in range(4)]
        n=[[x]*8 for x in solution];o=[[0.,v*x] for x in solution]
        self.assertLess(check_advection(d,cert,n,o),1e-10)
    def test_wrong_record(self):
        d=sample();d['recordedPorts'][0]+=1
        with self.assertRaises(ValueError):check_flow(d,d['recorded'],[.01,0.])
    def test_wrong_chain_balance(self):
        d=sample();d['chainQ'][0]*=.5
        with self.assertRaises(ValueError):check_flow(d,d['recorded'],d['recordedPorts'])
    def test_exchange_guard(self):
        d=sample();q=.09;d['recorded']=[q*d['fq'],-q*d['fq']];q=d['recorded'][0]/d['fq'];d['grilleQ']=[q,-q];d['chainQ']=[q];d['portAbs']=[1000.,1000.]
        with self.assertRaises(ValueError):check_flow(d,d['recorded'],d['recordedPorts'])
    def test_wrong_advect(self):
        d=sample();cert,_=check_flow(d,d['recorded'],d['recordedPorts']);n,o=advect_reference(d);n[0][1]+=1
        with self.assertRaises(ValueError):check_advection(d,cert,n,o)
    def test_wrong_outlet(self):
        d=sample();cert,_=check_flow(d,d['recorded'],d['recordedPorts']);n,o=advect_reference(d);o[2][1]+=1
        with self.assertRaises(ValueError):check_advection(d,cert,n,o)
    def test_pending_gas(self):
        d=sample();check_gas(gas_bytes(d),d,RID,MID)
        bad=copy.deepcopy(d);bad['amount'][0]=1.
        with self.assertRaises(ValueError):check_gas(gas_bytes(bad),d,RID,MID)
    def test_final_grid(self):
        x=check_grid([0.,-500.],[1.,1.],[1.,0.],[0.,1.],[20.,21.],[0.,.1],[0.,0.],bytes([21,20]),120.,-100.)
        self.assertEqual(x['minAbsPa'],1500.)
    def test_final_wind(self):
        with self.assertRaises(ValueError):check_grid([0.],[1.],[121.],[0.],[20.],[0.],[0.],bytes([21]),120.,-100.)
    def test_final_pressure(self):
        with self.assertRaises(ValueError):check_grid([-1001.],[1.],[0.],[0.],[20.],[0.],[0.],bytes([21]),120.,-100.)
    def test_regional_legacy_wind_exceedance_reported(self):
        row=dict(minGaugePa=-520,maxGaugePa=503,meanGaugePa=249,minTempC=20,maxTempC=22,maxWindMps=81.16523742675781)
        out=region_metrics(row,dict(maxWindMps=81.16523742675781,windCapMps=120))
        self.assertTrue(out['legacyWindGuardExceeded'])
        row['maxWindMps']=50
        self.assertFalse(region_metrics(row,dict(maxWindMps=81.16523742675781,windCapMps=120))['legacyWindGuardExceeded'])
    def test_regional_wind_rejects_inconsistent_evidence(self):
        row=dict(minGaugePa=0,maxGaugePa=0,meanGaugePa=0,minTempC=20,maxTempC=20,maxWindMps=81)
        with self.assertRaises(ValueError):region_metrics(row,dict(maxWindMps=40,windCapMps=120))
        with self.assertRaises(ValueError):region_metrics(row,dict(maxWindMps=100,windCapMps=50))
    def test_weighted_transport_wire(self):
        v=struct.pack('<ii',0x42303344,3)+string(MID)+string(RID)+b'\xff'
        self.assertEqual(canonical(v,RID,MID,True,True),sha(v[:8]+b'\xff'))
        for candidate,weighted in ((True,False),(False,True)):
            with self.assertRaises(ValueError):canonical(v,RID,MID,candidate,weighted)
    def test_weighted_transport_configuration(self):
        l=dict(solver='RhsOnly',b03bLive=True,b03bTransport=True,b03bWeightedJacobi=True,jacobiSweeps=23,dynamicPortCoarse=True)
        self.assertEqual(transport_configuration(l),(23,True,WEIGHTED_REFERENCE))
        for bad in (dict(l,solver='Legacy'),dict(l,dynamicPortCoarse=False),dict(l,jacobiSweeps=0),dict(l,b03bWeightedJacobi=False),dict(l,dynamicPortFault='Update'),dict(l,b03bWeightedJacobi=1)):
            with self.assertRaises(ValueError):transport_configuration(bad)
        self.assertEqual(transport_configuration(dict(solver='Legacy',b03bLive=True,b03bTransport=True)),(24,False,REFERENCE['Legacy']))
    def test_raw_scalar(self):
        self.assertFalse(scalar_valid(3,101.));self.assertFalse(scalar_valid(1,-1.));self.assertFalse(scalar_valid(0,float('nan')))
