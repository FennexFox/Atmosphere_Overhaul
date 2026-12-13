"""Frozen R01 entry comparison. No live admission or transport authority."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

import numpy as np
from scipy.sparse.linalg import spsolve
from audit_b10_general_convergence import assemble, file_sha, need, R10_LIMITS

PINS = {
    600: ('0010','3a7858791d26b985c4912f88f7ccaf82c5bfce096eb15688b98c6fdf0094c3aa'),
    1600: ('0012','991e7bdfa96f8d44a9e45ccf97cefd24c2ae88f1244f4ffb7fb975e25d7ac82c'),
    4000: ('0020','70de692c6f52ef9492bb3833de1aab1e7604b099028fbaee44728b22a6246b36'),
}


def compare(folder, seed, *, dll=None):
    key, digest = PINS[seed]
    archive, = (p for p in folder.glob(f'AO-phase35-b09-{key}-*.zip') if file_sha(p) == digest)
    with ZipFile(archive) as z:
        name, = (n for n in z.namelist() if n.endswith('/b06-r10-record-0001.json'))
        a = json.loads(z.read(name))
    need(a['initialCoarseApplied'] and a['epochChangeMask'] == [0]*6 and a['finalEpoch'] == 1
         and a['open'] == [1,1] and a['exactFlow'] == a['recordedFlow'], 'frozen control')
    c, _, grid, op, b, ports, y, f = assemble(a)
    pa, fq = a['paPerUnit'], a['fPerQ']
    exact = spsolve(op,b)
    diag = grid.diagonal()
    need(np.max(abs((b-op@exact)*pa/diag)) < 1e-8, 'reference residual')
    def flow(p):
        return (f+y@p[ports])/fq
    data = {k:a[k] for k in ('width','height','mask','x','z','alpha','beta','pn','rhs','omega',
                             'paPerUnit','fPerQ','coarseGroups','flowLimitQ','components','recordedFlow',
                             'seedMaxPa','seedMaxQ','initialCoarseMaxQ')}
    data.update(ports=c[ports].tolist(), response=y.tolist(), offset=f.tolist(), start=a['pn'],
                terminal=a['pressure'], r01SeedPa=seed)
    dll = dll or Path(__file__).parents[1]/'B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll'
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp)/'input.json', Path(tmp)/'result.json'
        src.write_text(json.dumps(data,allow_nan=False))
        subprocess.run(['dotnet',str(dll),'--grid-replay',str(src),str(out)],check=True)
        result=json.loads(out.read_bytes())
    result.update(seed=seed, archive=archive.name, sha256=digest, scratch=a['flowLimitQ'], record=a['recordLimitQ'])
    for arm in ('direct','preconditioned'):
        r=result[arm]
        p=np.asarray(r.pop('pressure'),np.float32)[c].astype(float)
        need(np.allclose(flow(p),np.asarray(r['flow'])/fq,rtol=1e-11,atol=1e-11),'terminal flow')
        error=(p-exact)*pa
        row=(b-op@p)*pa/diag
        r['metrics']=dict(control_error_rms_pa=np.sqrt(np.mean(error**2)),control_error_max_pa=max(abs(error)),
                          control_res_rms_pa=np.sqrt(np.mean(row**2)),control_res_max_pa=max(abs(row)),
                          control_flow_error_q=max(abs(flow(p)-flow(exact))))
        r['maxQ']=max(abs(flow(p)))
        r['failures']=[k for k,v in R10_LIMITS.items() if r['metrics'][k]>v]
        if r['maxQ']>a['recordLimitQ']:
            r['failures'].append('record magnitude')
        r['skipped']=[i for i,w in enumerate(r['rows'],1) if w['CoarseSkippedEnergy']]
        need(len(r['rows']) == 7 and (r['steps'],r['products'],r['solves'],r['projections']) == (36,50,43,86),
             'fixed work')
        for w in r['rows']:
            need(max(w['check']['MaxFlowQ'],w['MaxFlowQ'],w['endQ']) <= result['scratch'] and
                 max(w['check']['MaxPressurePa'],w['MaxPressurePa']) <= 2000, 'working guard')
        print(seed,arm,'terminal Q',r['maxQ'],'coarse skips',r['skipped'],'failures',r['failures'])
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    results=[compare(args.folder,k) for k in PINS]
    args.output.write_text(json.dumps(results,indent=2,allow_nan=False))
    need(not any(row[arm]['failures'] for row in results for arm in ('direct','preconditioned')),
         'frozen accuracy or terminal magnitude')
