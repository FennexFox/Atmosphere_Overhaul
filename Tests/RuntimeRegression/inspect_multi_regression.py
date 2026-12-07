"""Bounded expanded multi-aggregate regression. Not a release/physical gate.

The historical detailed B protocol remains in inspect_multi_aggregate.
Full audit is restricted to known fixture geometry (<=101 cells, <=5
groups), complete <=40-cycle traces. C long and R09 use existing strict
diagnostics; they cannot obtain a projected-residual exception.
"""
import json
from collections import Counter
from pathlib import Path

from inspect_multi_aggregate import require, verify_record
from audit_multi_roundoff import audit_record
from inspect_matrix_trace import inspect as inspect_matrix

EXCLUDED = ('R11Open','R12Inlet','R12Outlet','R12Zero')
SCENARIOS = ('Default','R09','R10','R11Sky') + EXCLUDED


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def request(launch, run, fixture):
    name, scenario, count = launch['fixture'], launch['scenario'], launch['measure']
    sweeps = launch.get('jacobiSweeps',24)
    trace = launch['matrixTrace']
    require(launch['schema']=='ao.regression-launch.v1' and launch['operation']=='run'
            and launch.get('fixtureBaseSource') and launch.get('loadMethod')=='ExplicitGameDataSaveLoader'
            and launch.get('multiAggregate') is True and run.get('multiAggregate') is True
            and launch.get('atmosphericCorrection') is True and run.get('atmosphericCorrection') is True
            and launch['solver']==run['solver']=='CoupledCoarse'
            and launch['profile']==run['profile']=='Off'
            and launch['warmup']==run['warmupTarget']==run['warmupCompleted']==0
            and name in ('A','B','C') and fixture['fixture']==name
            and fixture.get('geometryVersion',1)==launch['geometryVersion']==(4 if name=='B' else 1)
            and scenario in SCENARIOS and fixture.get('scenario','Default')==run['scenario']==scenario
            and (scenario=='Default' or name=='C')
            and run['status']=='completed' and run['reason']=='target_reached'
            and launch['assemblyMvid'].lower()==run['assemblyMvid'].lower()
            and type(count) is int and 1<=count<=500
            and count==run['measurementTarget']==run['measurementCompleted']
            and type(trace) is bool
            and sweeps in (23,24) and ('jacobiSweeps' not in launch or sweeps==23)
            and run['pressureIterations']==sweeps
            and run['jacobiConfigured'] is (sweeps==23)
            and (sweeps!=23 or (scenario=='Default' and trace))
            and not any(launch.get(k) or run.get(k) for k in
                        ('frozenPressure','frozenCoupled','temporalProbe','stiffnessDivisor','nativeProbe')),
            'expanded multi-aggregate request')
    if scenario=='R09':
        require(not trace and count<=40,'R09 dispatch-only window')
        return 'inactive'
    if trace:
        require(count<=40,'full correction trace capacity')
        return 'full'
    require(name=='C' and scenario=='Default' and count>40,'long C Default only without trace')
    return 'long'


def expected_groups(fixture, launch, width, cycle):
    ox,oz=fixture['originX'],fixture['originZ']
    def room(x0,x1,z0,z1):
        return frozenset((oz+z)*width+ox+x for x in range(x0,x1) for z in range(z0,z1))
    if launch['scenario'] in EXCLUDED:
        return set()
    duct=room(3,10,3,8)
    if fixture['fixture']!='B':
        return {duct}
    from inspect_run import vent_commands
    door=vent_commands(launch['doorSchedule'],launch['measure'])[cycle]
    vent=vent_commands(launch['ventSchedule'],launch['measure'])[cycle]
    # The exterior door opens the duct room, not the two lower rooms.
    groups={room(3,10,13,18),room(7,10,23,28)}
    if not door:
        groups.add(duct)
    if vent:
        groups.update((room(3,6,23,28),room(6,7,25,26)))
    return groups


def verify_partition(rec, fixture, launch, width):
    groups=rec['groups']
    expected=expected_groups(fixture,launch,width,rec['solve'])
    actual=[frozenset(g['cellIds']) for g in groups]
    require(len(actual)==len(expected) and set(actual)==expected,
            'fixture basis partition/coverage')
    if not groups:
        require(launch['scenario'] in EXCLUDED
                and rec['basisSkip']=='no_eligible_closed_duct_component'
                and rec['coarseOutcome']==dict(status='Skipped',reason='no_eligible_closed_duct_component')
                and rec['basisRowsBefore']==rec['basisRowsAfter']==[]
                and all(p['group']==-1 for p in rec['ports'])
                and rec['before']==rec['after'],'excluded correction mutated state or basis')
        return
    require(rec['basisSkip'] is None and rec['nozzleCount']==0,'unexpected basis skip/nozzle')
    # Check each component union against the independently expected fixture
    # geometry and the recorded component size of its identifying port.
    ox,oz=fixture['originX'],fixture['originZ']
    def cell(x,z): return (oz+z)*width+ox+x
    ports={p['z']*width+p['x']:p for p in rec['ports']}
    by_component={}
    for g in groups:
        by_component.setdefault(g['component'],set()).update(g['cellIds'])
    candidates=[cell(7,5)]
    if fixture['fixture']=='B':
        candidates += [cell(7,15),cell(7,25)]
    exterior=cell(16 if fixture['fixture']=='B' else 14,5)
    require(len(ports)==len(rec['ports']) and set(ports)==set(candidates+[exterior]),
            'fixture port coordinates')
    selected=set()
    for c in candidates:
        p=ports[c]
        group=next((g for g in groups if c in g['cellIds']),None)
        if group is None:
            require(p['group']==-1 and p['airOpen'] is True,'unselected fixture port')
        else:
            component=group['component']
            require(p['airOpen'] is False and p['airComponent']==component
                    and p['airCells']==len(by_component[component]),
                    'component/port coverage')
            selected.add(component)
    require(selected==set(by_component) and ports[exterior]['group']==-1,
            'unidentified component or exterior port selected')
    # Distinct rooms must not be disguised as one component; only the open
    # vent's 15+1+15-cell region may share a component ID.
    target=cell(7,25)
    for component, cells in by_component.items():
        members=[g for g in groups if g['component']==component]
        if len(members)>1:
            require(fixture['fixture']=='B' and len(members)==3 and len(cells)==31
                    and target in cells,'unexpected refined component')
        else:
            require(members[0]['aggregate']==0,'single basis must retain aggregate zero')


def audit_trace(data, launch, run, fixture):
    count,sweeps=launch['measure'],run['pressureIterations']
    inspect_matrix(data,'CoupledCoarse',launch['assemblyMvid'],count,run=run)
    require(len(data['solveEnds'])==count and all(s['sweeps']==sweeps and
            s['path']==('CoupledCoarseJacobi' if sweeps==23 else 'CoupledCoarseSor')
            for s in data['solveEnds']),'complete coupled dispatch')
    records=data['corrections']
    require([(r['solve'],r['sweep']) for r in records]==
            [(i,s) for i in range(1,count+1) for s in (8,16,sweeps)],
            'complete correction schedule')
    w,h=data['width'],data['height']
    audit={}
    results=[]
    for rec in records:
        verify_partition(rec,fixture,launch,w)
        key=(rec['solve'],rec['sweep'])
        if not rec['groups']:
            audit[key]=dict(status='Skipped',reason='no_eligible_closed_duct_component')
            continue
        try:
            result=verify_record(rec,w,h)
            proof=audit_record(rec,w)
        except ValueError as exc:
            raise ValueError(f"solve {key[0]} sweep {key[1]}: {exc}") from exc
        if proof['status']=='Rejected':
            require(proof['reason']=='no_projected_residual_decrease'
                    and proof['normBefore']<=1e-6
                    and rec['before']==rec['after'],'material coarse rejection')
        if proof['status']=='AlreadyConverged':
            require(proof['normBefore']<=1e-6 and rec['before']==rec['after'],
                    'material already-converged residual or state write')
        audit[key]=proof
        results.append(result)
    for s in data['solveEnds']:
        f=s['final']
        require(f['recorded'] is True and len(f['exactFlow'])==len(f['recordedFlow'])
                and all(abs(a-b)<=1e-12 for a,b in zip(f['exactFlow'],f['recordedFlow']))
                and all(abs(a-b)<=1e-6 for a,b in zip(f['portPressureUnits'],f['recordedPressureUnits'])),
                'full trace final affine recording gap')
    accepted=[v for v in audit.values() if v['status']=='Accepted']
    require(bool(accepted)==(launch['scenario'] not in EXCLUDED),'accepted correction coverage')
    if launch['scenario'] in EXCLUDED:
        require(all(v['status']=='Skipped' for v in audit.values()),'excluded outcome')
    return dict(mode='full',corrections=len(audit),outcomes=dict(Counter(v['status'] for v in audit.values())),
                refinedCorrections=sum(v.get('refined',False) for v in audit.values()),
                fullStepRoundedCells=sum(v['roundedCells'] for v in accepted),
                uniformStorageCorrections=sum(bool(v.get('uniformCells')) for v in accepted),
                uniformStorageCells=sum(v.get('uniformCells',0) for v in accepted),
                maxRawProjectedResidual=max((v['normAfter'] for v in accepted),default=None),
                maxComponentProjectedResidual=max((v['componentNorm'] for v in accepted),default=None),
                maxStorageRoundoffBound=max((v['bound'] for v in accepted),default=None),
                maxEnergyChange=max((v['energyChange'] for v in results),default=None)),audit


def inspect_root(root, *, with_audit=False):
    root=Path(root)
    launch=read(root/'launcher.json')
    run=read(root/'result'/'run.json')
    # Preserve the original stricter B v4 vent protocol, including its
    # independent 31-cell reference and historical exact checks.
    if launch.get('ventTransition') or run.get('ventTransition'):
        from inspect_multi_aggregate import inspect_root as inspect_original
        return inspect_original(root,with_audit=with_audit)
    fixture=read(root/'result'/'fixture.json')
    mode=request(launch,run,fixture)
    path=root/'result'/'matrix-trace.json'
    evidence=read(root/'result'/'evidence.json')
    if mode=='full':
        require(path.stat().st_size<=16*1024*1024,'full trace byte cap')
        report,audit=audit_trace(read(path),launch,run,fixture)
    else:
        require(not path.exists(),'unexpected partial matrix trace')
        audit=None
        if mode=='inactive':
            require(evidence['schema']=='ao.legacy-regression.v1'
                    and evidence['completedSolves']==launch['measure'],
                    'inactive dispatch evidence')
            report=dict(mode='inactive',corrections=0,independentRoundoffAudit=False)
        else:
            # No relaxation of the old scalar residual gate. Samples can
            # show selected group identities, not unsampled full-cell proof.
            require(evidence['schema']=='ao.coupled-diagnostics.v1','long numerical evidence')
            for sample in evidence['samples']:
                for c in sample['corrections']:
                    require(c['status'] in ('Accepted','AlreadyConverged','Rejected')
                            and all(g.get('aggregate',0)==0 for g in c['groupDetails']),
                            'unexpected long-window refined/unsupported group')
            report=dict(mode='long',sampledSolves=len(evidence['samples']),
                        independentRoundoffAudit=False,strictProjectedLimit=1e-6)
    return (report,audit) if with_audit else report
