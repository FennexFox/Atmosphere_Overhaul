"""Detached 0024 Jacobi23 counterfactual screen; optional NumPy dependency.

Read only the accepted, SHA-256-pinned original Native archive. Replay the
represented float32 smoother, float64 direct port/coarse solves, and scalar
choke update against recorded velocity and temperature inputs. Require exact
historical boundary reproduction before screening. The floating-point energy
calculation is descriptive only, not the Native outward-rounded certificate.
No Native invocation, production acceptance, or transport authorization.
"""
import argparse
import io, json, zipfile, pathlib
import numpy as np
from array import array
from inspect_b03b_candidate import read_header, Reader, read_state, state_equal, quality
from inspect_b03b_observation import replay
from inspect_b03b_baseline import jread, check_files, need, sha
EXPECTED = 'f7d8747626901d702f7cfca22ea264c8beb9193ada879e5b15330ef6434e1cd2'
SCHEDULES = {'original': (4, 8, 12, 16, 20, 22), 'terminal21': (4, 8, 12, 16, 20, 21), 'terminal20': (4, 8, 12, 16, 19, 20)}
WEIGHTS = (1.0, 0.8, 2 / 3)

def load(path):
    need(sha(path.read_bytes()) == EXPECTED, 'not accepted 0024 archive')
    with zipfile.ZipFile(path) as z:
        check_files(z, jread(z, 'manifest.json'))
        meta = jread(z, 'result.json')
        need(meta['status'] == 'CANDIDATE_PROJECTIONS_COLLECTED', 'archive status')
        with zipfile.ZipFile(io.BytesIO(z.read('runtime.zip'))) as zz:
            m = jread(zz, 'manifest.json')
            entries = {r['runId'] + '/' + f['path']: dict(size=f['bytes'], sha256=f['sha256']) for r in m['runs'] for f in r['files']}
            check_files(zz, entries)
            out = []
            for arm in meta['arms']:
                if arm['sweeps'] != 23:
                    continue
                rid = arm['runIds'][0]
                r = Reader(zz.read(rid + '/result/b03b-candidate.bin'))
                h = read_header(r, candidate=True)
                n = h['n']
                groups = [list(r.ints(4096)) for _ in range(r.i32())]
                s = read_state(r, n)
                p = r.vec('f', n)
                flow = r.vec('d', 2)
                events = []
                inputs = None
                state = s
                for end in (*SCHEDULES['original'], 23):
                    need(r.u8() == 2 and r.i32() == end and (r.flag() == (end == 23)), 'event cadence')
                    q = r.vec('f', n)
                    v = tuple((r.vec('f', n) for _ in range(3)))
                    b = read_state(r, n)
                    change = r.f32()
                    a = read_state(r, n)
                    need(state_equal(state, b), 'state continuity')
                    need(inputs is None or all((x.tobytes() == y.tobytes() for x, y in zip(inputs, v))), 'inputs vary')
                    inputs = v
                    events.append((end, q, a, change))
                    state = a
                restored = read_state(r, n)
                final = r.vec('f', n)
                ex = r.vec('d', 2)
                work = r.vec('d', 2)
                rec = r.flag()
                frec = r.vec('d', 2)
                prec = r.vec('d', 2)
                need(rec and ex == work == frec and (final == events[-1][1]) and state_equal(restored, events[-2][2]) and (r.u8() == 255) and (r.f.read() == b''), 'terminal identity')
                out.append((h, groups, s, p, inputs, events))
            need(len(out) == 2 and {bool(x[1]) for x in out} == {False, True}, 'matched Jacobi arm matrix')
            return out

def simulate(item, weight, schedule):
    h, groups, s, p0, inputs, events = item
    w = h['width']
    n = h['n']
    p = np.array(p0, dtype='f')
    ports = np.array(h['ports'])
    Y = np.asarray(h['Y'], dtype='d').reshape(2, 2)
    c = np.arange(n)
    mask = np.array(h['mask']) > 0
    active = mask & (c % w > 0) & (c % w < w - 1) & (c // w > 0) & (c // w < h['height'] - 1)
    idx = c[active]
    nears = np.array([idx - 1, idx + 1, idx - w, idx + w])
    normal = ~np.isin(idx, ports)
    cells = idx[normal]
    alpha = np.asarray(h['alpha'])
    pn = np.asarray(h['pn'])
    groups = [np.asarray(g) for g in groups]
    slot = {int(c): i for i, c in enumerate(idx)}
    pi = np.array([slot[c] for c in ports])
    gi = [np.array([slot[c] for c in g]) for g in groups]
    peakp = 0.0
    peakq = 0.0
    minabs = float('inf')
    boundary = []
    max_energy = 0.0

    def rebuild(s):
        X, Z, beta, rhs = map(np.asarray, (s['X'], s['Z'], s['beta'], s['rhs']))
        faces = np.array([X[idx - 1], X[idx], Z[idx - w], Z[idx]], dtype='f')
        d = faces[0] + faces[1] + faces[2] + faces[3] + alpha[idx] + beta[idx]
        need(np.all(np.isfinite(d)) and np.all(d > 0), 'row positivity')
        B = Y.copy()
        B[np.diag_indices(2)] += d[pi]
        for i, port in enumerate(ports):
            for j, nb in enumerate(nears[:, pi[i]]):
                if nb in ports:
                    B[i, np.where(ports == nb)[0][0]] -= faces[j, pi[i]]
        need(np.array_equal(B, B.T) and np.linalg.eigvalsh(B).min() > 0, 'block SPD')
        return (faces, d, rhs, B)

    def affine_p():
        return Y @ p[ports].astype('d')

    def res():
        r = rhs[idx].astype('d') + alpha[idx].astype('d') * pn[idx] - d.astype('d') * p[idx]
        r += np.sum(faces.astype('d') * p[nears], axis=0)
        r[pi] -= affine_p()
        return r

    def obs():
        nonlocal peakp, peakq, minabs
        need(np.isfinite(p).all() and np.isfinite(affine_p()).all(), 'nonfinite pressure/flow')
        peakp = max(peakp, float(np.max(np.abs(p))) * h['pa'])
        minabs = min(minabs, float(np.min(p[mask])) * h['pa'] + h['ambient'])
        peakq = max(peakq, float(np.max(np.abs(affine_p()))) / h['fq'])

    def metrics():
        rr = res() * h['pa']
        i = int(np.argmax(abs(rr)))
        region = (idx // w == 23) & (idx % w >= 85) & (idx % w <= 94)
        r = rr[region]
        return dict(rmsPa=float(np.sqrt(np.mean(rr ** 2))), maxPa=float(abs(rr[i])), maxCell=int(idx[i]), corridorResidualPa=[float(x) for x in r], corridorAlternatingPa=float(abs(np.dot(r, (-1.0) ** (idx[region] % 2))) / len(r)))
    faces, d, rhs, B = rebuild(s)
    obs()
    # NumPy materializes the Jacobi target before writing any nonport cell.
    for sweep in range(1, 24):
        gs = (rhs[idx] + alpha[idx] * pn[idx] + p[nears[0]] * faces[0] + p[nears[1]] * faces[1] + p[nears[2]] * faces[2] + p[nears[3]] * faces[3]) / d
        p[cells] = gs[normal] if weight == 1 else p[cells] + np.float32(weight) * (gs[normal] - p[cells])
        obs()
        rr = res()[pi]
        old = p[ports].copy()
        p[ports] = (old.astype('d') + np.linalg.solve(B, rr)).astype('f')
        dd = p[ports].astype('d') - old
        max_energy = max(max_energy, float(dd @ (-rr + 0.5 * B @ dd)))
        obs()
        # One actual support group in this archive; rebuild its represented Galerkin scalar.
        if groups and sweep in (8, 16, 23):
            need(len(groups) == 1, 'single group only')
            g = groups[0]
            j = gi[0]
            r = res()
            M = float(np.sum(d[j].astype('d'))) - float(np.sum(np.where(np.isin(nears[:, j], g), faces[:, j], 0.0).astype('d'))) + sum((Y[a, b] for a in range(2) for b in range(2) if ports[a] in g and ports[b] in g))
            need(M > 0, 'coarse positive pivot')
            shift = float(np.sum(r[j])) / M
            old = p[g].copy()
            p[g] = (old.astype('d') + shift).astype('f')
            delta = np.zeros(n, dtype='d')
            delta[g] = p[g].astype('d') - old
            bd = d[j] * delta[g] - np.sum(faces[:, j] * delta[nears[:, j]], axis=0)
            flowdelta = Y @ delta[ports]
            for a, port in enumerate(ports):
                if port in g:
                    bd[np.where(g == port)[0][0]] += flowdelta[a]
            max_energy = max(max_energy, float(delta[g] @ (-r[j] + 0.5 * bd)))
            obs()
        if sweep in schedule or sweep == 23:
            new, change, reset = replay(h, s, array('f', p.tobytes()), *inputs)
            rec = dict(sweep=sweep, **metrics(), reportedChange=change, changedX=sum((x != y for x, y in zip(s['X'], new['X']))))
            if weight == 1 and schedule == SCHEDULES['original']:
                end, q, a, ch = events[len(boundary)]
                rec['historicalPressureMismatches'] = int(np.count_nonzero(p.view('u4') != np.asarray(q).view('u4')))
                rec['historicalMaxPressureErrorPa'] = float(np.max(np.abs(p.astype('d') - np.asarray(q)))) * h['pa']
                rec['historicalCoefficientMatch'] = state_equal(new, a)
                rec['historicalReportedChangeMatch'] = change == ch
            boundary.append(rec)
            # A terminal diagnostic never commits a new coefficient epoch.
            if sweep != 23:
                s = new
                faces, d, rhs, B = rebuild(s)
    rr = metrics()
    drift = boundary[-1]['reportedChange']
    return dict(coarse=bool(groups), weight=float(np.float32(weight)), schedule=list(schedule), **rr, terminalDrift=drift, peakGaugePa=peakp, minAbsPa=minabs, peakQ=peakq, maxApproxEnergyIncrease=max_energy, qualityPassed=quality(23, rr, {'reportedChange': drift}), envelopePassed=peakp <= 2000 and minabs >= 1000 and (peakq <= 0.1), boundaries=boundary)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=pathlib.Path)
    parser.add_argument('output', type=pathlib.Path)
    args = parser.parse_args()
    # Refuse counterfactual screening if historical controls cannot be reproduced.
    items = load(args.archive)
    out = []
    for item in items:
        a = simulate(item, 1.0, SCHEDULES['original'])
        need(len(a['boundaries']) == 7 and all((b['historicalPressureMismatches'] == 0 and b['historicalCoefficientMatch'] and b['historicalReportedChangeMatch'] for b in a['boundaries'])), 'historical control mismatch')
        a['scheduleName'] = 'original'
        out.append(a)
    for item in items:
        for name, schedule in SCHEDULES.items():
            for weight in WEIGHTS:
                if name == 'original' and weight == 1.0:
                    continue
                a = simulate(item, weight, schedule)
                a['scheduleName'] = name
                out.append(a)
    need(len(out) == 18, 'screen matrix')
    for a in out:
        print(a['coarse'], a['scheduleName'], a['weight'], a['rmsPa'], a['maxPa'], a['terminalDrift'], a['qualityPassed'], a['peakQ'], flush=True)
    args.output.write_text(json.dumps(dict(schema='ao.b03b.jacobi-screen.v1', archiveSha256=EXPECTED, historicalBoundaryReproduction=14, transportAuthorized=False, candidateAuthorized=False, arms=out), indent=2) + '\n', encoding='utf-8')
if __name__ == '__main__':
    main()
