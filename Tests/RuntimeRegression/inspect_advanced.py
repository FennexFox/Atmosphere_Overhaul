"""Independent C replay scenario checks. No physical mass/convergence verdict."""
import csv
import json
import math
from collections import Counter
from inspect_matrix_trace import inspect as inspect_matrix, finite, norm

SCENARIOS = ('R09', 'R10', 'R11Sky', 'R11Open', 'R12Inlet', 'R12Outlet', 'R12Zero', 'R12Jet')
NO_ELIGIBLE = ('R11Open', 'R12Inlet', 'R12Outlet', 'R12Zero')
PROJECTED_NOISE_FLOOR = 1e-6  # existing matrix trace / advanced residual gate
COARSE_STATUSES = ('Accepted', 'AlreadyConverged', 'Skipped', 'Rejected', 'Error')


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def verify_scenario_rows(directory, scenario, ticks):
    errors = []
    sky = scenario.startswith('R11')
    opened = scenario == 'R11Open'
    seen = set(); nonzero_sky = False
    for r in rows(directory / 'scenario.csv'):
        k = int(r['cycle'])
        q = float(r['skyStandardFlow'])
        if k in seen or ticks.get(k) != int(r['gameTick']):
            errors.append('scenario cycle/tick mismatch')
        seen.add(k)
        nonzero_sky |= k > 0 and abs(q) > 1e-9
        if (r['scenario'] != scenario or int(r['roomSealed']) != int(not opened)
                or (int(r['roomCells']) <= 35 if opened else int(r['roomCells']) != 35)
                or int(r['openGrilles']) != (0 if scenario == 'R09' else 1 if sky else 2)
                or int(r['skyPorts']) != int(sky) or int(r['activeSkyPorts']) != int(sky and k > 0)
                or int(r['ductNodes']) != 8 or int(r['ductComponents']) != 1
                or not math.isfinite(q) or abs(q) > 1000 or ((not sky or k == 0) and q != 0)):
            errors.append('actual scenario topology/sky state mismatch')
    if seen != set(ticks): errors.append('scenario row coverage mismatch')
    if scenario == 'R11Sky' and not nonzero_sky: errors.append('sky terminal never exchanged measurable flow')
    return errors


def verify_coarse_outcomes(records, evidence, excluded):
    """Match every traced outcome to summary counts and retained samples.

    A no-decrease rejection below the existing noise floor may pass only
    when the complete traced pressure/flow/residual state is unchanged.
    Do not relabel the native solver's outcome or accept missing evidence.
    """
    errors = []
    counts = Counter()
    by_key = {}
    for r in records:
        key = (r['solve'], r['sweep'])
        outcome = r.get('coarseOutcome')
        if not isinstance(outcome, dict) or outcome.get('status') not in COARSE_STATUSES or 'reason' not in outcome:
            errors.append('missing or invalid traced coarse outcome')
            continue
        status, reason = outcome['status'], outcome['reason']
        counts[status] += 1
        by_key[key] = (status, reason)
        if excluded:
            if status != 'Skipped' or reason != 'no_eligible_closed_duct_component':
                errors.append('unexpected traced coarse skip outcome')
        elif status == 'Rejected':
            before, after = r.get('before'), r.get('after')
            residual = before.get('projectedResidual') if isinstance(before, dict) else None
            if (reason != 'no_projected_residual_decrease' or not residual
                    or not all(finite(v) for v in residual)
                    or norm(residual) > PROJECTED_NOISE_FLOOR or before != after):
                errors.append('unexpected coarse rejection')
        elif status not in ('Accepted', 'AlreadyConverged'):
            errors.append('unexpected coarse skip/error')
    totals = evidence['summary']['coarseOutcomes']
    if any(counts[k] != totals[k] for k in COARSE_STATUSES):
        errors.append('traced coarse outcomes differ from evidence summary')
    for sample in evidence['samples']:
        for c in sample['corrections']:
            if by_key.get((sample['solve'], c['sweep'])) != (c['status'], c['reason']):
                errors.append('traced coarse outcome differs from retained sample')
    return errors


def verify_trace(data, scenario, fixture, run, regions, evidence):
    errors = []
    n = run['measurementTarget']
    records = data['corrections']; ends = data['solveEnds']
    mode = run['solver']; sky = scenario.startswith('R11'); nozzle = scenario.startswith('R12')
    excluded = scenario in NO_ELIGIBLE
    ox, oz = fixture['originX'], fixture['originZ']; w = data['width']
    inside = (ox+7, oz+5); outside = (ox+14, oz+5)
    room_inlet = (oz+5)*w+ox+6; port_cell = (oz+5)*w+ox+7; exterior = (oz+5)*w+ox+14
    positive = False
    def nozzle_ok(pumps, room_comp=None):
        if not nozzle: return not pumps
        if len(pumps) != 1: return False
        p = pumps[0]; outlet = scenario == 'R12Outlet'; zero = scenario == 'R12Zero'
        requested, rate = p['requested'], p['rate']
        fp, fc = p['footprint'], p['footprintComponents']
        if (not finite(requested) or not finite(rate) or not math.isclose(requested,0 if zero else .02,abs_tol=1e-8)
                or not 0 <= rate <= requested+1e-8 or len(fp) != len(fc) or len(fp) != len(set(fp))): return False
        if (p['inlet'],p['outlet']) != ((exterior,port_cell) if outlet else (room_inlet,exterior)): return False
        if p['inletComponent'] <= 0 or p['outletComponent'] <= 0 or p['inletComponent'] == p['outletComponent']: return False
        if outlet:
            return not fp and (room_comp is None or p['outletComponent'] == room_comp)
        return (room_inlet in fp and port_cell in fp and len(fp)>1 and all(c == p['inletComponent'] for c in fc)
                and (room_comp is None or p['inletComponent'] == room_comp))
    if mode == 'CoupledCoarse':
        sweeps = run['pressureIterations']
        if len(ends) != n or any(s['sweeps'] != sweeps for s in ends):
            errors.append('advanced fixed sweep budget mismatch')
        schedule = list(range(8,sweeps+1,8)) + ([sweeps] if sweeps%8 else [])
        expected = [(i,s) for i in range(1,n+1) for s in schedule]
        if [(r['solve'],r['sweep']) for r in records] != expected: errors.append('advanced correction coverage mismatch')
    elif {r['solve'] for r in records} != set(range(1,n+1)):
        errors.append('advanced legacy correction coverage mismatch')
    for r in records:
        ps = {(p['x'],p['z']):p for p in r['ports']}
        if len(r['ports']) != 2 or set(ps) != {inside,outside}:
            errors.append('advanced port coordinates mismatch'); continue
        a,b = ps[inside],ps[outside]
        if (a['open'] is not True or b['open'] is not (not sky) or r['skyPorts'] != int(sky)
                or r['ductNodes'] != 8 or r['ductComponents'] != 1
                or a['airOpen'] is not (scenario == 'R11Open') or b['airOpen'] is not True
                or (a['airCells'] <= 35 if scenario == 'R11Open' else a['airCells'] != 35)
                or b['group'] != -1 or (a['group'] != -1 if excluded else a['group'] < 0)
                or len(r['groups']) != (0 if excluded else 1)):
            errors.append('advanced matrix topology/basis mismatch')
        if excluded and r['basisSkip'] != 'no_eligible_closed_duct_component': errors.append('advanced skip reason mismatch')
        if not excluded and r['basisSkip'] is not None: errors.append('unexpected advanced basis skip')
        if sky:
            j = r['ports'].index(b)
            if any(abs(v)>1e-12 for v in r['Y'][j]) or any(abs(row[j])>1e-12 for row in r['Y']) or abs(r['F0'][j])>1e-12:
                errors.append('closed cowl grille still coupled')
        if r['nozzleCount'] != int(nozzle) or not nozzle_ok(r['nozzles'], a['airComponent']): errors.append('advanced nozzle configuration mismatch')
        if mode == 'CoupledCoarse' and not excluded and norm(r['after']['projectedResidual']) > PROJECTED_NOISE_FLOOR: errors.append('advanced projected residual exceeds reference gate')
    for s in ends:
        if mode == 'CoupledCoarse':
            f=s['final']
            if (not f['recorded'] or len(f['exactFlow']) != 2 or len(f['recordedFlow']) != 2
                    or any(abs(a-b)>1e-12 for a,b in zip(f['exactFlow'],f['recordedFlow']))):
                errors.append('advanced final flow recording mismatch')
        rr=s['regionResiduals']
        if set(rr)!=set(regions): errors.append('region residual coverage mismatch')
        for label,count in regions.items():
            if label not in rr: continue
            z=rr[label]
            if z['cells']!=count or z['nonfiniteCells']!=0 or not all(finite(z[k]) for k in ('rms','signedSum','maxAbsResidual','meanAbsolutePressurePa')) or z['rms']<0 or z['maxAbsResidual']<0:
                errors.append('invalid scoped final residual')
            if z['relativeL2'] is not None and (not finite(z['relativeL2']) or z['relativeL2']<0): errors.append('invalid relative residual')
        if not nozzle_ok(s['nozzles']): errors.append('final nozzle configuration mismatch')
        if nozzle and s['nozzles'] and s['nozzles'][0]['rate']>1e-8: positive=True
        if s['activeSkyPorts'] != int(sky): errors.append('invalid prepared sky activity')
    if nozzle and scenario!='R12Zero' and not positive: errors.append('active nozzle never achieved positive rate')
    if mode=='CoupledCoarse':
        totals=evidence['summary']['coarseOutcomes']; expected_count=n*((run['pressureIterations']+7)//8)
        if sum(totals.values())!=expected_count: errors.append('advanced total correction count mismatch')
        errors.extend(verify_coarse_outcomes(records, evidence, excluded))
    return errors


def verify_advanced(directory,run,fixture,regions,ticks,evidence):
    scenario=fixture['scenario']
    if scenario not in SCENARIOS: return ['unknown advanced scenario']
    errors=verify_scenario_rows(directory,scenario,ticks)
    seen=set(); n=run['measurementTarget']
    for r in rows(directory/'thermo.csv'):
        k,label=int(r['cycle']),r['region']; key=(k,label)
        t,m,p=(float(r[x]) for x in ('meanTempC','idealDryMassProxyKg','ambientPa'))
        if key in seen or ticks.get(k)!=int(r['gameTick']) or regions.get(label)!=int(r['cells']) or not all(map(math.isfinite,(t,m,p))) or t<=-273.15 or m<=0 or p<=0:
            errors.append('invalid thermodynamic proxy row')
        seen.add(key)
    if seen!={(i,l) for i in range(n+1) for l in regions}: errors.append('thermo coverage mismatch')
    if scenario=='R09':
        if any(abs(float(r['standardVolumeFlow']))>1e-9 for r in rows(directory/'flows.csv')): errors.append('inactive grille flow is nonzero')
    elif scenario=='R12Jet':
        from inspect_b05_jet import verify
        verify(directory, run, fixture, ticks)
    elif run.get('b06R10Affine', False):
        if scenario!='R10' or not run.get('b05Affine', False): return errors+['invalid R10 affine protocol']
        from inspect_b06_r10_candidate import check
        options={"r01_initialization":run["b09R01Initialization"]} if "b09R01Initialization" in run else {}
        if "b09R01RecordEnvelope" in run: options["r01_record_envelope"]=run["b09R01RecordEnvelope"]
        if "b09TracerControl" in run: options["tracer_control"]=run["b09TracerControl"]
        if "b09R01HighSeedTracer" in run: options["high_seed_tracer"]=run["b09R01HighSeedTracer"]
        if "b09TracerRepeat" in run: options["tracer_repeat"]=run["b09TracerRepeat"]
        check(directory.parent, reference=False, r01_transport=run.get("b08R01Transport", False), **options)
    elif run.get('b05Affine', False):
        # New affine execution has no old lagged coarse correction trace.
        # Keep the common topology, thermodynamic and numerical window checks;
        # require the actual candidate Record/Finish and frame evidence instead.
        from inspect_b05_candidate import check as check_b05
        check_b05(directory.parent, scenario)
    else:
        data=json.loads((directory/'matrix-trace.json').read_text(encoding='utf-8-sig'))
        inspect_matrix(data,run['solver'],run['assemblyMvid'],n,run=run)
        errors.extend(verify_trace(data,scenario,fixture,run,regions,evidence))
    return errors
