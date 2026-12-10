"""B08-0008: first-only scratch exception, actual isolated 600 Pa transport."""
import argparse,json
from pathlib import Path
from inspect_b06_r10_candidate import check as candidate, scratch_limit, PHYSICAL_LIMITS
from inspect_b07b_pacing import inspect as pacing
from inspect_affine_epoch import need,read


def cap_history(records):
    need(len(records)==40,'R01 cap coverage')
    out=[]
    for i,s in enumerate(records,1):
        limit=scratch_limit(i,True)
        need(s['solve']==i and s['flowLimitQ']==limit and s['recordLimitQ']==6 and s['pressureLimitPa']==2000,'R01 first-only policy')
        need(len(s['frames'])==24,'R01 sweep coverage')
        q=max(f['maxQ'] for f in s['frames'])
        need(0<=q<=limit,'R01 scratch envelope')
        out.append(dict(solve=i,scratchLimitQ=limit,observedMaxQ=q,terminalQ=max(abs(v)/s['fPerQ'] for v in s['recordedFlow'])))
        need(out[-1]['terminalQ']<=6,'R01 Record envelope')
    return out


def check(root):
    d=root/'result'
    c=candidate(root,reference=True,r01_transport=True)
    clocks=pacing(root)
    history=cap_history([read(d/f'b06-r10-record-{i:04d}.json') for i in range(1,41)])
    # Preserve original screen (including seed), and separately describe the same
    # limits over completed cycles only. Neither is production/physical approval.
    tr=[v for row in clocks['observations']['trajectory.csv'][1:] for v in row['values'].values()]
    fl=[v for row in clocks['observations']['flows.csv'][1:] for v in row['values'].values()]
    post=dict(maxGaugePa=max(max(abs(t['minGaugePa']),abs(t['maxGaugePa'])) for t in tr),maxWindMps=max(t['maxWindMps'] for t in tr),minTempC=min(t['minTempC'] for t in tr),maxTempC=max(t['maxTempC'] for t in tr),maxGrilleQ=max(abs(f['standardVolumeFlow']) for f in fl))
    postpass=all(post[k]>=v if k=='minTempC' else post[k]<=v for k,v in PHYSICAL_LIMITS.items())
    return dict(disposition='R01_TRANSPORT_COLLECTED_ADMISSION_OPEN',candidate=c,pacing=clocks,capHistory=history,postCyclePhysicalScreens=post,postCycleWithinOriginalR10Screen=postpass,referenceWithinScreen=c['referenceWithinGate'],regionalWithinScreen=c['regionalWithinGate'],physicalApproval=False,limitations=['first-only test exception, not production policy','historical high-pressure controls were not paced','R10 screens diagnostic; initial seed counted in original screen','full physical ledger not certified'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args();print(json.dumps(check(a.root),allow_nan=False))
