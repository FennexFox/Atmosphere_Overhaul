"""Predeclared four-arm terminal experiment, two pressure seed pairs.

Native comparison is conditional on recorded exterior port; no transport or
full-map conservation verdict. No claim of matched work for terminal arm.
"""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path
from audit_schedule_native import audit_native_pair, verify_export
from frozen_schedule import post_smooth, terminal_projection
from inspect_frozen_coupled import inspect_root as inspect_coupled
from inspect_frozen_pressure import load, require

EXPECTED = {(200,200), (800,800)}  # duct seed, lobe differential
ARMS = {'legacy','baseline','post','terminal'}


def group_runs(root):
    manifest=load(root/'manifest.json'); groups={}; builds=set()
    for entry in manifest['runs']:
        run=root/entry['runId']; launch=load(run/'launcher.json')
        seeds=(launch['ductPressurePa'],launch['lobePressureDifferencePa'])
        require(seeds in EXPECTED, 'unexpected seed pair')
        require(launch['solver'] in ('Legacy','CoupledCoarse'), 'unexpected solver')
        post=post_smooth(launch); terminal=terminal_projection(launch)
        require(launch['solver']!='Legacy' or not (post or terminal), 'legacy experimental flag')
        arm='legacy' if launch['solver']=='Legacy' else ('terminal' if terminal else 'post' if post else 'baseline')
        arms=groups.setdefault(seeds,{})
        require(arm not in arms,'duplicate terminal arm'); arms[arm]=run
        require(launch['dirtyStatus']=='', 'dirty build')
        builds.add(tuple(launch[k] for k in ('revision','assemblyMvid','assemblySha256','baseSaveSha256','gameVersion')))
    require(set(groups)==EXPECTED and all(set(v)==ARMS for v in groups.values()), 'incomplete terminal experiment')
    require(len(builds)==1, 'mixed build or fixture base')
    return groups


def verify_preterminal_history(post, terminal):
    """Check every observed isolated stage, not only coarse snapshots."""
    a,b=(v['roundoffHistory'] for v in (post,terminal))
    require(a['omega']==b['omega'] and len(a['stages'])==51 and len(b['stages'])==52
            and a['stages']==b['stages'][:-1]
            and b['stages'][-1]['stage']=='afterTerminal'
            and b['stages'][-1]['sweep']==24, 'isolated preterminal history differs')


def audit(root):
    files=verify_export(root); groups=group_runs(root); report=[]
    for seeds,arms in sorted(groups.items()):
        legacy=arms['legacy']; comparisons={}; conditional={}; data={}
        for arm in ('baseline','post','terminal'):
            run=arms[arm]; comparisons[arm]=audit_native_pair(legacy,run)
            conditional[arm]=inspect_coupled(run)
            data[arm]=load(run/'result'/'frozen-coupled.json')
        # Same build, same preterminal trajectory, same observed external state.
        # Do not attribute any change to projection unless this identity holds.
        require(data['post']['snapshots'][:-1]==data['terminal']['snapshots'][:-2],
                'native preterminal trajectories differ')
        verify_preterminal_history(*(load(arms[k]/'result'/'frozen-pressure.json') for k in ('post','terminal')))
        terminal=conditional['terminal']['terminalProjection']
        applied=all(terminal[k]['applied'] for k in ('isolated','duct'))
        baseline=conditional['baseline']['finalConditional']; final=conditional['terminal']['finalConditional']
        strict=F(comparisons['terminal']['exactEnergyGap'])<=0
        improvements={k: final[k]<=baseline[k] for k in ('energyError','rms','pressureErrorRmsPa')}
        # Signed residual is separately certified against the actual storage
        # lattice in verify_terminal, not compared with an arbitrary tolerance.
        report.append(dict(ductPressurePa=seeds[0],lobePressureDifferencePa=seeds[1],
            comparisons=comparisons,conditional={k:v['finalConditional'] for k,v in conditional.items()},
            terminalProjection=terminal,strictLegacyNonRegression=strict,conditionalMetricsNonRegression=improvements,
            isolatedPreterminalHistoryIdentical=True, coupledPreterminalSnapshotsIdentical=True,
            bothProjectionsApplied=applied, allGates=strict and applied and all(improvements.values())))
    return dict(filesVerified=files,scope='restricted native conditional reference; extra terminal pass',
                results=report,allGates=all(v['allGates'] for v in report))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    result=audit(a.root);print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result['allGates'] else 1)
