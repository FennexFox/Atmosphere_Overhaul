import unittest, math, copy, base64
from inspect_b09_tracer_control import validate
from inspect_b07b_pacing import validate_ticks

def example(q=10.):
    dt=.2;p=101325.;vol=q*dt;demand=100*vol/5;take=min(math.floor(demand),100);conc=take/(vol+1e-6);offer=conc*vol;give=math.floor(offer)
    rows=[]
    def row(stage,i,cell,*v):
        rows.append(dict(cycle='1',launchTick='6',stage=stage,index=str(i),cell=str(cell),**dict(zip('abcdefgh',map(str,v+(0,)*(8-len(v)))))))
    row('seed',0,2578,0,100,100,255,1)
    row('port',0,2578,0,q,dt,p,100,0,0,255);row('port',1,2585,0,-q,dt,p,0,0,0,255)
    row('key',0,-1,0)
    for i in range(8):
        row('amount',i,-1,0,0,1);row('nodeBefore',i,-1,0,1,0,-1);row('nodeAfter',i,-1,conc,1,0,-1)
    row('take',0,2578,100,demand,0,take,min(1,demand-take),100-take,vol,take/vol)
    row('give',1,2585,0,offer,0,255,give,offer-give,give,offer)
    row('finalPort',0,2578,100-take,min(1,demand-take),0,take/vol,0);row('finalPort',1,2585,give,0,offer-give,0,offer)
    queue=[dict(stage='enqueue',port=str(i),standardFlow=str(f),dt=str(dt),portAbsPa=str(p)) for i,f in enumerate((q,-q))]
    species=base64.b64encode(b'AO_BlindSmoke').decode()
    gas=[dict(stage=s,port=str(i),cell=str(c),species64=species,requested=str(req),before=str(b),after=str(a)) for s,i,c,req,b,a in [('take',0,2578,take,100,100-take),('give',1,2585,give,0,give)]]
    return rows,queue,gas,dict(portCells=[2578,2585],recordedFlow=[q,-q],fPerQ=1),dict(nodeAmount=[1]*8,chainQ=[],skyQ=[],grilleQ=[q,-q]),6
class TracerTests(unittest.TestCase):
    def test_valid(self): self.assertEqual(validate(*example())['taken'],40)
    def test_high_seed_saturation(self):
        a=example(30.)
        r=validate(*a,high_seed_tracer=True)
        self.assertEqual((r['taken'],r['takeCarry'],r['donorAfter']),(100,1,0))
        self.assertRaises(ValueError,validate,*a)
        self.assertRaises(ValueError,validate,*example(),high_seed_tracer=True)
        for field,value in [('d','120'),('e','20'),('f','1')]:
            a=example(30.);next(r for r in a[0] if r['stage']=='take')[field]=value
            with self.subTest(field=field): self.assertRaises(ValueError,validate,*a,high_seed_tracer=True)
    def test_receipt_faults(self):
        for stage,field,value in [('take','b','50'),('take','f','61'),('give','f','0'),('nodeAfter','a','0'),('seed','c','0'),('port','d','1000')]:
            a=example();next(r for r in a[0] if r['stage']==stage)[field]=value
            with self.subTest(stage=stage,field=field): self.assertRaises(ValueError,validate,*a)
    def test_missing_duplicate(self):
        a=example();a[0].pop();self.assertRaises(ValueError,validate,*a)
        a=example();a[0].append(a[0][0]);self.assertRaises(ValueError,validate,*a)
    def test_write_mismatch(self):
        a=example();a[2][0]['after']='99';self.assertRaises(ValueError,validate,*a)
    def test_tracer_environment_is_exported_and_restored(self):
        from pathlib import Path
        import re
        script = Path(__file__).with_name('RunRegression.ps1').read_text(encoding='utf-8-sig')
        key_lines = re.findall(r"^\$keys\s*(?:\+?=)\s*@\(([^\n]*)\)", script, re.M)
        keys = [key for line in key_lines for key in re.findall(r"'([^']+)'", line)]
        self.assertEqual(keys.count('B09_TRACER'), 1)
        self.assertIn("$vals['B09_TRACER'] = $(if ($B09TracerControl) { '1' } else { '0' })", script)
        self.assertIn("$old[$k] = [Environment]::GetEnvironmentVariable('AO_REGRESSION_' + $k,'Process')", script)
        self.assertIn("[Environment]::SetEnvironmentVariable('AO_REGRESSION_' + $k,[string]$vals[$k],'Process')", script)
        self.assertIn("[Environment]::SetEnvironmentVariable('AO_REGRESSION_' + $k,$old[$k],'Process')", script)
    def test_old_pacing_not_relaxed(self):
        self.assertRaises(ValueError,validate_ticks,[],[],0,0,1)
        self.assertRaises(ValueError,validate_ticks,[],[],0,0,40,tracer_control=True)

class RepeatTracerTests(unittest.TestCase):
    def test_later_active(self):
        from inspect_b09_tracer_control import validate_followup
        a=example(); a[0].remove(next(r for r in a[0] if r['stage']=='seed'))
        for r in a[0]:r['cycle']='2';r['launchTick']='12'
        r=validate_followup(*a[:5],2,12)
        self.assertEqual(r['taken'],[40,0]);self.assertEqual(r['writeCount'],2)
        bad=copy.deepcopy(a);next(r for r in bad[0] if r['stage']=='finalPort')['b']='0.5'
        self.assertRaises(ValueError,validate_followup,*bad[:5],2,12)
        bad=copy.deepcopy(a);bad[0].append(dict(example()[0][0],cycle='2',launchTick='12'))
        self.assertRaises(ValueError,validate_followup,*bad[:5],2,12)
    def test_later_reversed(self):
        from inspect_b09_tracer_control import validate_followup
        a=example();a[0].remove(next(r for r in a[0] if r['stage']=='seed'))
        for r in a[0]:
            r['cycle']='2';r['launchTick']='12'
            if r['stage'] in ('port','take','give','finalPort'):
                i=1-int(r['index']);r['index']=str(i);r['cell']=str((2578,2585)[i])
        for r in a[1]:r['port']=str(1-int(r['port']))
        for r in a[2]:
            i=1-int(r['port']);r['port']=str(i);r['cell']=str((2578,2585)[i])
        a[3]['recordedFlow'].reverse();a[4]['grilleQ'].reverse()
        r=validate_followup(*a[:5],2,12)
        self.assertEqual(r['taken'],[0,40]);self.assertEqual(r['writeCount'],2)
    def test_later_idle(self):
        from inspect_b09_tracer_control import validate_followup
        a=example();t=a[0];t[:]=[r for r in t if r['stage'] not in ('seed','take','give')]
        for r in t:
            r['cycle']='2';r['launchTick']='12'
            if r['stage']=='port':r['e']='0';r['f']='0.8';r['g']='0.6'
            if r['stage']=='nodeAfter':r['a']='0'
            if r['stage']=='finalPort':r.update(a='0',b='0.8',c='0.6',d='0',e='0')
        t.append(dict(cycle='2',launchTick='12',stage='idle',index='0',cell='-1',**{k:'0' for k in 'abcdefgh'}));a[2].clear()
        r=validate_followup(*a[:5],2,12);self.assertFalse(r['mixingActive']);self.assertEqual(r['writeCount'],0)
    def test_later_fractional_zero_take(self):
        from inspect_b09_tracer_control import validate_followup
        a=example();t=a[0];t[:]=[r for r in t if r['stage']!='seed'];out=(1e-6/(2+1e-6))*2
        for r in t:
            r['cycle']='2';r['launchTick']='12'
            stage=r['stage'];i=int(r['index'])
            if stage=='port' and i==0:r['e']='1'
            if stage=='nodeBefore':r['a']='1'
            if stage=='nodeAfter':r['a']=str(out/2)
            if stage=='take':r.update(a='1',b='0.4',c='0',d='0',e='0.4',f='1',g='2',h='0')
            if stage=='give':r.update(a='0',b=str(out),c='0',d='255',e='0',f=str(out),g='0',h=str(out))
            if stage=='finalPort':
                if i==0:r.update(a='1',b='0.4',c='0',d='0',e='0')
                else:r.update(a='0',b='0',c=str(out),d='0',e=str(out))
        a[2].clear();r=validate_followup(*a[:5],2,12);self.assertTrue(r['mixingActive']);self.assertEqual(r['taken'],[0,0]);self.assertEqual(r['writeCount'],0)
    def test_repeat_environment(self):
        from pathlib import Path
        import re
        s=Path(__file__).with_name('RunRegression.ps1').read_text()
        keys=[k for line in re.findall(r'^\$keys\s*(?:\+?=)\s*@\(([^\n]*)\)',s,re.M) for k in re.findall(r"'([^']+)'",line)]
        self.assertEqual(keys.count('B09_TRACER_REPEAT'),1)
        self.assertIn("$vals['B09_TRACER_REPEAT'] = $(if ($B09TracerRepeat) { '1' } else { '0' })",s)
        self.assertIn("$launch['b09TracerRepeat'] = $true",s)
    def test_repeat_pacing_requires_explicit_scope(self):
        self.assertRaises(ValueError,validate_ticks,[],[],0,0,40,tracer_repeat=True)
        self.assertRaises(ValueError,validate_ticks,[],[],0,0,1,tracer_control=True,tracer_repeat=True)

if __name__=='__main__':unittest.main()
