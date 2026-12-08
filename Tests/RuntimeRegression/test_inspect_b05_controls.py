import copy
import unittest
from inspect_b05_controls import pair

def example(arm='R11Sky'):
    n=16; sky=arm.startswith('R11'); open_=[1,0] if sky else [1,1]
    a={'scenario':arm,'solve':1,'stage':'setup','airStamp':1,'paPerUnit':10.,'fPerQ':1.,'ambientPa':100000.,'dt':1.,'nozzlePaPerUnit':10.,'nozzleAmbientPa':100000.,'portIds':[1,2],'portCells':[5,6],'components':[0,0],'order':[0,1],'counts':[2],'starts':[0],'offsets':[0],'open':open_,'packedY':[.1,0.,0.,0. if sky else .1],'f0':[.01,0.],'workingFlow':[.01,0.],'exactFlow':[.01,0.],'airComponent':[1]*n,'enclosure':[1]*n,'skyTerminals':[{'id':2,'duct':6,'key':1,'grille':1,'active':True,'opening':1.,'windHeadPa':0.}] if sky else [],'nozzlePumps':[]}
    for k in ('pressure','mask','x','z','alpha','beta','pn','rhs','omega','roof'):a[k]=[0. if k in ('pressure','pn','rhs') else 1.]*n
    if not sky:a['nozzlePumps']=[{'inlet':5,'outlet':6,'pinInlet':False,'pinOutlet':False,'pinInletPressure':0.,'pinOutletPressure':0.,'requested':0. if arm=='R12Zero' else .02,'head':100.,'rate':0.,'sweptPerPa':0.,'footprint':[] if arm=='R12Outlet' else [5,9],'weights':[] if arm=='R12Outlet' else [.6,.4]}]
    b=copy.deepcopy(a);b.update(stage='recorded',recordedFlow=b['exactFlow'][:],recordedPressure=[0.,0.]);return a,b
class Cases(unittest.TestCase):
    def check(self,a,b,arm='R11Sky'):return pair(a,b,4,4,arm,1)
    def test_sky(self):self.check(*example())
    def test_nozzle(self):
        for arm in ('R12Inlet','R12Outlet','R12Zero'):self.check(*example(arm),arm)
    def test_wrong_sky(self):
        a,b=example();b['skyTerminals'][0]['active']=False
        with self.assertRaises(ValueError):self.check(a,b)
    def test_stale_operator(self):
        a,b=example();b['rhs'][5]=1.
        with self.assertRaises(ValueError):self.check(a,b)
    def test_wrong_record(self):
        a,b=example();b['recordedFlow'][0]=.03
        with self.assertRaises(ValueError):self.check(a,b)
    def test_wrong_affine(self):
        a,b=example();b['exactFlow'][0]=.03
        with self.assertRaises(ValueError):self.check(a,b)
    def test_weights(self):
        a,b=example('R12Inlet');b['nozzlePumps'][0]['weights']=[.6,.6]
        with self.assertRaises(ValueError):self.check(a,b,'R12Inlet')
    def test_zero_rate(self):
        a,b=example('R12Zero');b['nozzlePumps'][0]['rate']=.01
        with self.assertRaises(ValueError):self.check(a,b,'R12Zero')
if __name__=='__main__':unittest.main()
