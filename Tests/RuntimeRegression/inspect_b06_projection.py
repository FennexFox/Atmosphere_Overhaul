"""Independent replay of one bounded B06 passive affine projection, never transport approval."""
import argparse
import json
import struct
from pathlib import Path
from audit_b06_projection import audit_projection
from inspect_affine_epoch import digest, need, read

ENDS = (4, 8, 12, 16, 20, 23, 24)
SAVE = '66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'


def identity(root, launch, run, record, windows, stop, quarantine):
    need(launch.get('b06Projection') is True and launch.get('scenario') == 'Default'
         and launch.get('solver') == 'RhsOnly' and launch.get('fixture') == 'C'
         and launch.get('warmup') == 0 and launch.get('measure') == 1
         and launch.get('ductPressurePa') == 1 and launch.get('lobePressureDifferencePa') == 1600
         and str(launch.get('baseSaveSha256','')).lower() == SAVE, 'B06 launch identity')
    need(not any(launch.get(k) for k in ('b03bLive','b03bCandidate','b05Affine','b04Affine')), 'conflicting launch')
    mid = launch['assemblyMvid'].lower()
    need(run.get('assemblyMvid','').lower() == mid and run.get('b06Projection') is True
         and run.get('status') == 'aborted' and run.get('reason') == 'simulation_failed'
         and run.get('measurementCompleted') == 0 and run.get('measurementTarget') == 1
         and run.get('warmupCompleted') == 0 and run.get('pressureIterations') == 24, 'expected projection termination')
    for d, schema in ((record,'ao.b06.record.v1'),(windows,'ao.b06.windows.v1'),(stop,'ao.b06.stop.v1'),(quarantine,'ao.b03b-live-quarantine.v1')):
        need(d.get('schema') == schema and d.get('runId') == root.name and d.get('assemblyMvid','').lower() == mid,'evidence identity '+schema)
    for d in (record, windows, stop):
        need(d.get('protocol') == 'b06-v1-projection' and d.get('solve') == 1,'projection protocol')
    need(stop.get('stage') == 'afterAffineRecordBeforeGradient' and stop.get('recorded') is True and stop.get('transportAuthorized') is False and stop.get('sweeps') == 24,'projection stop')
    need(all(quarantine.get(k) is True for k in ('expectedStop','hadPrepared','hadRecorded','noPendingDuctGas','clearedDucts','normalSynchronizationSkipped')) and quarantine.get('completedCycle') is False,'quarantine')
    need(windows.get('generation') == record.get('generation') == 1,'receipt generation')


def read_witness(path):
    from inspect_b03b_observation import CAP
    with path.open("rb") as stream:
        data=stream.read(CAP+5)
    need(len(data)<=CAP+4, "projection witness size")
    return data

def check_skip_ports(frame, post, header_ports):
    expected=[post[sorted(header_ports).index(c)] for c in header_ports]
    need(frame["coarsePorts"]==expected, "coarse skip changed port pressures")

def check_units(record, header):
    need(record["paPerUnit"]==header["pa"] and record["fPerQ"]==header["fq"], "binary/Record unit scales")

def replay(data, record, evidence, launch, run_id, *, capture=None, choke_inputs=None):
    from inspect_b03b_observation import Reader, read_header, read_state, state_equal, mismatch, residual, f32
    from inspect_b03b_candidate import read_event, verify_update_json, guard_field, scaled_residual, row, check_port_frame, check_coarse, affine, same
    from inspect_b03b_live import check_normalized_initial
    need(data[:4] == struct.pack('<I',0x42303631),'B06 binary magic')
    r=Reader(data[4:]); h=read_header(r,candidate=True); n=h['n']
    need(h['runId']==run_id and h['mvid'].lower()==launch['assemblyMvid'].lower() and h['sweeps']==24 and h['resetVersion']==2 and h['width']==h['height']==250,'binary identity')
    need((h['h'],h['dt'],h['toPa'],h['k'],h['ambient'],h['discharge'],h['pa'],h['fq'],h['ports'])==(1.,f32(.2),12.000000953674316,f32(.4),2000.,f32(.42),12.,.101325,[2578,2585]),'historical stimulus scales')
    check_units(record,h)
    need(list(h['F0'])==[0.,0.] and h['Y'][1]==h['Y'][2],'passive symmetric response')
    count=r.i32(); need(0<count<=16,'coarse group count'); groups=[list(r.ints(4096)) for _ in range(count)]
    expected=[g['cells'] for g in record['groups']]+[g['cells'] for g in record.get('atmosphericGroups',[])]
    need(groups==expected,'coarse support identity')
    need(sum(map(len,groups))<=4096 and all(groups),'coarse support bound')
    s=read_state(r,n); p=r.vec('f',n); flow=r.vec('d',2)
    check_normalized_initial(h,p,nominal=False); guard_field(h,p,flow); need(mismatch(h,s)==0,'initial representation')
    need(not s['faces'] and not s['holes'] and not s['any'] and s['stamp']==-2147483648,'initial cache state')
    windows=evidence['windows']; updates=evidence['updates']; need(len(windows)==7 and len(updates)==6,'window coverage')
    epoch=1; done=0; changes=[]; corrections=[]; skips=[]; ports=sorted(h['ports'])
    for i,(w,end) in enumerate(zip(windows,ENDS)):
        need((w['first'],w['last'],w['epoch'])==(done+1,end,epoch),'window epoch')
        rows=[row(h,s,c) for c in ports]; need(w['rows']==rows,'represented block rows')
        same(w['initialResidual'],scaled_residual(h,s,p,flow),'initial residual')
        post=[p[c] for c in ports]; last_values={}
        need(len(w['frames'])==end-done,'frame count')
        for sweep,frame in zip(range(done+1,end+1),w['frames']):
            need(frame['sweep']==sweep and not frame['residualGuard'],'passive block witness')
            post=check_port_frame(h,s,frame,post,rows)
            coarse=sweep in (8,16,24); need(('coarseRows' in frame)==coarse,'coarse cadence')
            if coarse:
                corrections.append(sweep)
                cr=frame['coarseRows']; need([(a[0],a[1]) for a in cr]==[(c,g) for g,cells in enumerate(groups) for c in cells],'coarse membership')
                need(all(a[2:11]==row(h,s,a[0])[1:] for a in cr),'current coarse rows')
                if frame['coarseSkipped']:
                    check_skip_ports(frame,post,h['ports'])
                    need(all(a[11]==a[12] for a in cr) and all(v==0 for v in frame['coarseShift']) and frame['coarseFlow']==frame['flow'],'coarse skip changed state'); skips.append(sweep)
                else:
                    # Use the existing exact-rational passive correction checker.
                    post,last_values=check_coarse(h,s,dict(rows=cr,shift=frame['coarseShift'],ports=frame['coarsePorts'],flow=frame['coarseFlow'],energyUpper=frame['coarseEnergyUpper']),groups,post)
        if choke_inputs is not None:
            position = r.f.tell()
            r.take(6 + 4*n)  # event kind, index, terminal flag and pressure
            choke_inputs.append((h, s, r.vec('f',n), r.vec('f',n), r.vec('f',n)))
            r.f.seek(position)
        q,t,m=read_event(r,h,s,end,end==24); f=affine(h,q); guard_field(h,q,f)
        need([q[c] for c in ports]==post,'boundary port continuity')
        need(all(q[c]==pair[1] for c,pair in last_values.items()),'coarse pressure store')
        same(w['finalResidual'],scaled_residual(h,s,q,f),'final residual')
        if capture is not None:
            capture.append(dict(first=done+1, last=end, epoch=epoch, pressureIn=p,
                                pressureOut=q, flowIn=flow, flowOut=f,
                                x=s['X'], z=s['Z'], beta=s['beta'], rhs=s['rhs']))
        if end!=24:
            verify_update_json(updates[i],s,t,m)
            a=record['epochAudit'][i]
            for key,wire in (('x','X'),('z','Z'),('beta','beta'),('rhs','rhs'),('baseRhs','rhs')):
                need(a[key]['beforeSha256']==digest(list(s[wire])) and a[key]['afterSha256']==digest(list(t[wire])),'binary/receipt cross-check '+key)
            mask=int(any(s[k]!=t[k] for k in ('X','Z','beta')))+2*int(s['rhs']!=t['rhs'])
            need(mask==record['epochChangeMask'][i],'actual replay mask'); epoch+=int(mask!=0); changes.append(mask); s=t; p=q; flow=f
        else:
            verify_update_json(evidence['terminalProbe'],s,t,m)
            restored=read_state(r,n); need(state_equal(s,restored),'terminal probe restoration')
            final=r.vec('f',n); exact=r.vec('d',2); working=r.vec('d',2); recorded=r.flag(); frec=r.vec('d',2); prec=r.vec('d',2)
            need(final.tobytes()==q.tobytes() and recorded and exact==working==frec and list(prec)==[final[c] for c in h['ports']],'terminal binary Record')
            same(exact,f,'terminal exact flow'); need(list(final)==record['pressure'] or digest(list(final))==digest(record['pressure']),'terminal pressure cross-check')
            need(list(frec)==record['recordedFlow'] and list(prec)==record['recordedPressure'] and epoch==record['finalEpoch'],'Record cross-check')
            for key,wire in (('x','X'),('z','Z'),('beta','beta'),('rhs','rhs')):
                need(digest(list(s[wire]))==digest(record[key]),'terminal coefficient cross-check')
            need(r.u8()==255 and r.f.read()==b'','binary trailer')
            rr=residual(h,s,final,exact); probe=m
        done=end
    need(any(m&1 for m in changes),'actual atmospheric change absent')
    if capture is not None:
        need(all(list(h[k])==record[k] for k in ('mask','alpha','pn')), 'fixed binary/Record fields')
    return dict(changes=changes,epoch=epoch,corrections=corrections,coarseSkips=skips,unscaledResidual=rr,terminalProbe=probe,comparisonPass=rr['rmsPa']<=.30 and rr['maxPa']<=5.5 and probe['reportedChange']<=.02 and not skips)


def inspect(root, *, capture=None, choke_inputs=None):
    result=root/'result'; launch=read(root/'launcher.json'); run=read(result/'run.json')
    record=read(result/'b06-record-0001.json'); windows=read(result/'b06-windows-0001.json'); stop=read(result/'b06-stop-0001.json'); quarantine=read(result/'b03b-live-quarantine.json')
    identity(root,launch,run,record,windows,stop,quarantine)
    need(not list(result.glob('b06-queued-*')) and not list(result.glob('b06-rejection-*')) and not (result/'b03b-live-rejection.txt').exists(),'unexpected transport or rejection')
    need(len(list(result.glob('b06-record-*')))==1,'one Record only')
    row_review=audit_projection(record)
    binary=replay(read_witness(result/'b06-choke-0001.bin'),record,windows,launch,root.name,capture=capture,choke_inputs=choke_inputs)
    return dict(disposition='B06_PROJECTION_REPLAYED_PENDING_REVIEW',rowWitness=row_review,binary=binary,completedCycles=0,transportAuthorized=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('root',type=Path); a=p.parse_args()
    print(json.dumps(inspect(a.root),allow_nan=False))
