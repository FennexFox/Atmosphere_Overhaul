"""Read-only pretransport screen of accepted normalized B03b projection evidence.

No native FinishStep/Advect calls and no authorization to resume a quarantined
map. Report scalar pre-damping gradient and raw jet targets separately from
post-Finalize winds, which are not in the projection archive.
"""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import zipfile

from inspect_b03b_baseline import ARMS, need, jread, check_files
from inspect_b03b_live import inspect_live_bundle, check_normalized_initial, validate_request, validate_markers, pressure_initialization
from inspect_b03b_observation import Reader, read_header, read_state, read_sample, state_equal, f32, mismatch

PSTD = 101325.0
TSTD = 293.15
CELL_VOLUME = 5.0
NODE_VOLUME = 0.5
AREA = 0.5
MIN_ABS = 1000.0
MAX_STANDARD_Q = 0.1
HOLD = 1e-6
# Conservative one-shot pilot proposal, not a production limit or a
# retrospective pass criterion for the already accepted projections.
PROPOSED_PORT_FRACTION = 0.1
ACCEPTED_ARCHIVE = "1ce2abdc0464ccf15e49cb1c69fbda0e3859b0ae66293293397e0981d5e976b7"


def finite(*values):
    need(all(math.isfinite(v) for v in values), 'nonfinite pretransport input')


def port_demand(q, dt, pressure_abs, temperature_c):
    """Gas-removal demand (positive Q only) vs two-way volume proxy.

    Pressure and temperature are terminal projection inputs, NOT the actual
    values after StoreCompressiblePressure/WallLeakage. The model's amount
    formula omits the temperature ratio; the ideal-gas volume proxy does not.
    """
    finite(q, dt, pressure_abs, temperature_c)
    need(dt > 0 and pressure_abs >= MIN_ABS and temperature_c + 273.15 >= 20,
         'port pressure/temperature/time guard')
    volume = abs(q) * dt
    fraction = volume / CELL_VOLUME * PSTD / pressure_abs
    rho = pressure_abs / (287.05 * (temperature_c + 273.15))
    actual = abs(q) * (PSTD / (287.05 * TSTD)) / rho
    finite(volume, fraction, rho, actual, actual*dt)
    return dict(standardQ=q, pressureAbsPa=pressure_abs, temperatureC=temperature_c,
                standardStepVolume=volume, actualQIdealGas=actual,
                actualStepVolumeIdealGas=actual * dt,
                superficialSpeedIdealGas=actual / AREA,
                modelCellExchangeFraction=fraction,
                donorRemovalFraction=max(0.0, q) * dt / CELL_VOLUME * PSTD / pressure_abs,
                standardStepOverNominalNodeVolume=volume / NODE_VOLUME)


def scalar_gradient(h, s, p, vx, vz):
    """Scalar reference to Project's weighted one-sided gradient, before
    CancelWallNormalOneSidedGradient, damping, boundaries, clamp and jets."""
    w, height = h['width'], h['height']
    need(h['h'] > f32(.001), 'acceleration cannot be inferred from clamped h')
    acceleration = f32(2 * h['h'])
    peak = (0.0, None, 0.0, 0.0)
    for z in range(1, height - 1):
        for x in range(1, w - 1):
            i = z * w + x
            mask = h['mask'][i]
            if mask <= 0:
                continue
            out = []
            for face, step, vel in ((s['X'], 1, vx), (s['Z'], w, vz)):
                a, b = face[i], face[i-step]
                g = weight = 0.0
                if a > 0:
                    g = f32(g + f32(f32(p[i+step]-p[i])*a)); weight = f32(weight+a)
                if b > 0:
                    g = f32(g + f32(f32(p[i]-p[i-step])*b)); weight = f32(weight+b)
                if weight > 0:
                    g = f32(g/weight)
                out.append(f32(f32(vel[i]-f32(acceleration*g))*mask))
            speed = math.hypot(*out); finite(speed)
            if speed > peak[0]: peak = (speed, i, *out)
    return dict(maxSpeedMps=peak[0], cell=peak[1], vx=peak[2], vz=peak[3],
                acceleration=acceleration)


def raw_face_jets(h, s, p, vx, vz):
    """RecordChokedJets face targets; no inference about actual imprinted wind.

    CoupledCoarse's hypothetical terminal update is intentionally excluded.
    The matched C fixture has no active sky choke; reject other scopes.
    """
    need(not any(v < 1 for v in s['ms']), 'sky jet outside screen scope')
    need(mismatch(h, s) == 0, 'unrepresented final operator')
    expected = {2*i+axis for axis, key in enumerate(('mx','mz'))
                for i,v in enumerate(s[key]) if v < 1}
    need(expected <= set(s['faces']), 'nonunit face absent from candidate cache')
    jets = []
    for code in s['faces']:
        i, axis = divmod(code, 2)
        key = 'X' if axis == 0 else 'Z'
        m = s['mx' if axis == 0 else 'mz'][i]
        if m >= 1: continue
        nb = i + (1 if axis == 0 else h['width'])
        need(0 < i % h['width'] < h['width']-1 and 0 < i//h['width'] < h['height']-1,
             'jet face outside interior')
        face = s[key][i]
        if face <= 0: continue
        v = vx if axis == 0 else vz
        phi = f32(f32(f32(.5*f32(v[i]+v[nb]))/h['h']) + f32(p[i]-p[nb]))
        up, down = (i, nb) if phi >= 0 else (nb, i)
        p_up = max(1000., f32(h['ambient']+f32(p[up]*h['toPa'])))
        q = f32(f32(h['k']*face)*abs(phi))
        speed = f32(f32(f32(q*PSTD)/p_up)/h['dt']); finite(speed)
        jets.append(dict(faceCode=code, upstream=up, downstream=down, multiplier=m,
                         representedConductance=face, rawJetTargetMps=speed))
    return jets


def mixing_certificate(key_count, ports, chains, dt):
    """Independent passive mixing-matrix screen for a FUTURE FinishStep export.

    ports: (key, signed standard Q into network); chains: (start key, end
    key, signed standard Q start->end). No sky/fan, not a solver mutation.
    Validate actual local balance (not just port balance), then construct the
    represented AdvectWithScratch matrix and its no-pivot elimination pivots.
    The hold term is numerical regularization, not a physical inventory.
    """
    finite(dt); need(type(key_count) is int and 1 <= key_count <= 64 and dt > 0,
                    'mixing matrix shape/time')
    balance = [0.] * key_count; scale = [0.] * key_count; incoming = [0.] * key_count
    a = [[0.] * key_count for _ in range(key_count)]
    def key(k): need(type(k) is int and 0 <= k < key_count, 'mixing key')
    for k, q in ports:
        key(k); finite(q); need(abs(q) <= MAX_STANDARD_Q, 'port flow guard')
        balance[k] += q; scale[k] += abs(q)
        if q > 0: incoming[k] += q * dt
    for u, v, q in chains:
        key(u); key(v); finite(q); need(u != v or q == 0, 'self-chain flow')
        balance[u] -= q; balance[v] += q; scale[u] += abs(q); scale[v] += abs(q)
        if q:
            src, dst = (u,v) if q > 0 else (v,u)
            flow = abs(q)*dt
            incoming[dst] += flow; a[dst][src] -= flow
    need(all(abs(b) <= 1e-12+1e-9*s for b,s in zip(balance,scale)), 'key flow balance')
    for i in range(key_count): a[i][i] += incoming[i]+HOLD
    margins = [row[i]-sum(abs(v) for j,v in enumerate(row) if j != i) for i,row in enumerate(a)]
    need(all(math.isfinite(m) and m > 0 for m in margins), 'mixing diagonal dominance')
    pivots = []; b = [row[:] for row in a]
    for p in range(key_count):
        pivot = b[p][p]; finite(pivot); need(pivot > 0, 'mixing pivot'); pivots.append(pivot)
        for r in range(p+1,key_count):
            f = b[r][p]/pivot
            for c in range(p,key_count):
                b[r][c] -= f*b[p][c]; finite(b[r][c])
    return dict(keyBalance=balance, matrix=a, minDominanceMargin=min(margins), minPivot=min(pivots),
                transportAuthorized=False)


def terminal_inputs(data):
    """Extract actual terminal pre-probe inputs from the exact previously replayed archive.

    This is not a standalone wire validator: screen() checks the immutable 0020 digest and both manifests; optional --reverify
    also repeats the full replay.
    """
    r = Reader(data); h = read_header(r); n = h['n']; total = h['sweeps']
    s = read_state(r,n); initial = read_sample(r,h,0,0)
    check_normalized_initial(h, initial['p'])
    def update(sample,sweep,terminal,state):
        need(r.u8()==2 and r.i32()==sweep and r.flag()==terminal,'screen update cadence')
        p,vx,vz,t = (r.vec('f',n) for _ in range(4))
        need(p.tobytes()==sample['p'].tobytes(),'screen update pressure')
        before=read_state(r,n); need(state_equal(state,before),'screen state continuity')
        r.f32(); after=read_state(r,n)
        return after,(p,vx,vz,t)
    for k in range(1,total+1):
        sample=read_sample(r,h,1,k)
        if h['solver']=='Legacy' and (k%4==0 or k==total):
            s,_=update(sample,k,False,s)
        if k in (8,16,total): read_sample(r,h,2,k)
    final=read_sample(r,h,3,total)
    _,inputs=update(final,total,True,s)
    need(r.u8()==3,'screen restore tag');r.string();need(r.flag(),'screen restore flag')
    restored=read_state(r,n);need(state_equal(s,restored),'screen restored state')
    need(state_equal(final,read_sample(r,h,4,total)),'screen restored sample')
    need(r.u8()==255 and r.f.read()==b'','screen trailer')
    need(final['recorded'],'screen missing recorded flows')
    return h,s,final,inputs


def screen(path, *, reverify=False):
    # This screen is scoped to the exact independently replayed 0020 archive.
    # Optional full replay is expensive; by default reuse the accepted
    # replay disposition only for the immutable digest, rechecking both
    # manifests and all arm markers before extracting the actual arrays.
    path=Path(path); before=hashlib.sha256(path.read_bytes()).hexdigest()
    need(before==ACCEPTED_ARCHIVE,'not the accepted 0020 archive')
    if reverify: inspect_live_bundle(path)
    arms=[]; seen=set()
    with zipfile.ZipFile(path) as outer, zipfile.ZipFile(io.BytesIO(outer.read('runtime.zip'))) as inner:
        check_files(outer,jread(outer,'manifest.json'))
        manifest=jread(inner,'manifest.json'); entries={}
        need(manifest['schema']=='ao.regression-export.v1' and len(manifest['runs'])==4,'screen manifest')
        for arm in manifest['runs']:
            for f in arm['files']:
                name=arm['runId']+'/'+f['path'];need(name not in entries,'duplicate screen manifest path')
                entries[name]={'size':f['bytes'],'sha256':f['sha256']}
        check_files(inner,entries)
        for arm in manifest['runs']:
            rid=arm['runId']; prefix=rid+'/result/'; read=lambda name:inner.read(rid+'/'+name)
            solver,sweeps,mid=validate_request(jread(inner,rid+'/launcher.json'),jread(inner,prefix+'run.json'))
            need((solver,sweeps) not in seen,'duplicate screen arm');seen.add((solver,sweeps))
            validate_markers(read,rid,mid,sweeps);pressure_initialization(read,rid,mid,True)
            h,s,final,(p,vx,vz,t)=terminal_inputs(inner.read(prefix+'b03b-observation.bin'))
            need(h['runId']==rid and h['solver']==solver and h['sweeps']==sweeps and h['mvid'].lower()==mid and h['ambient']==2000 and h['resetVersion']==2,
                 'normalized v2 projection required')
            ports=[]
            for i,c in enumerate(h['ports']):
                # Use recorded port evaluation pressure for the flow identity;
                # final pressure is a separate approximation to later PortAbs.
                q=final['frec'][i]/h['fq']; finite(q)
                need(abs(q)<=MAX_STANDARD_Q,'recorded standard flow guard')
                row=port_demand(q,h['dt'],h['ambient']+p[c]*h['pa'],t[c])
                row.update(cell=c, recordEvaluationGaugePa=final['prec'][i]*h['pa'])
                ports.append(row)
            gradient=scalar_gradient(h,s,p,vx,vz); jets=raw_face_jets(h,s,p,vx,vz)
            max_fraction=max(x['modelCellExchangeFraction'] for x in ports)
            arms.append(dict(runId=rid,solver=h['solver'],sweeps=h['sweeps'],dt=h['dt'],ports=ports,
                             scalarPreCancelGradient=gradient,rawFaceJets=jets,
                             maxRawJetTargetMps=max((j['rawJetTargetMps'] for j in jets),default=0.),
                             maxCellExchangeFraction=max_fraction,
                             proposedPortScreenSatisfied=max_fraction<=PROPOSED_PORT_FRACTION,
                             missing=['postFinalize fields/settings','wall leak ledger','FinishStep chain/key/node state',
                                      'actual port amounts/temperatures at transport','Advect and gas content ledger'],
                             transportAuthorized=False))
    need(seen==ARMS,'screen arm coverage')
    need(hashlib.sha256(path.read_bytes()).hexdigest()==before,'archive changed during screen')
    return dict(schema='ao.b03b-pretransport-screen.v1',archiveSha256=before,
                status='PRETRANSPORT_SCREEN_ONLY',replayDisposition='FULL_REPLAY' if reverify else 'REUSE_ACCEPTED_0020_DIGEST',completedCycles=0,transportAuthorized=False,
                candidateAuthorized=False,proposedPortFractionLimit=PROPOSED_PORT_FRACTION,arms=arms)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('archive',type=Path);ap.add_argument('--output',type=Path);ap.add_argument('--reverify',action='store_true');a=ap.parse_args()
    try:
        result=screen(a.archive,reverify=a.reverify);text=json.dumps(result,indent=2,allow_nan=False)+'\n'
        if a.output:
            with a.output.open('x',encoding='utf-8') as f:f.write(text)
        else: print(text,end='')
    except (ValueError,OSError,KeyError,OverflowError) as ex:
        print(str(ex),file=sys.stderr);raise SystemExit(1)
