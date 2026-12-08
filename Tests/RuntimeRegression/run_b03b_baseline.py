"""B03b baseline collection and explicit isolated candidate projection.
Explicit isolated projection, rollback and bounded transport protocols.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from inspect_b03b_baseline import inspect_export, need, sha

BASE = '29632fd7a93382f42420e8267a0ded770829ab80'
BRANCH = 'feat/phase35-a-atmospheric-correction'
ARMS = [('Legacy', 24), ('CoupledCoarse', 24), ('Legacy', 23), ('CoupledCoarse', 23)]
# Source identities from the accepted RW17 compile, excluding amended documentation.
EXPECTED = {
    'Tests/RuntimeRegression/test_b03b_weighted.py': '13f7d84ee693d8234db2761da018b97c10eb4468',
    'Tests/RuntimeRegression/inspect_b03b_weighted.py': 'e48aadfe0783e2bce770f0ae1a374ba178494448',
    'Tests/RuntimeRegression/test_b03b_pretransport.py': '4fd7f3042fb928efebca13276cab3415d066a747',
    'Tests/RuntimeRegression/screen_b03b_pretransport.py': 'c4f145ca7fb28b6debb4261f0c6a50aba11663fb',
    'Tests/RuntimeRegression/test_b03b_transport.py': 'c69c038f4512243cb83d439a2352b71f3b723255',
    'Tests/RuntimeRegression/inspect_b03b_transport.py': '70f405872f55946ea9bd9ee7a29d58678bd556a2',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.B03bTransport.cs': '7c91ef598722cedb990320f053451c2d01cf64a5',
    '1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.B03bTransport.cs': '48e08ba537c98873ea07c5aea47b7596c24998bd',
    'Tests/RuntimeRegression/test_b03b_rollback.py': 'bdf21466859eefe9b506872f827add5abafc77be',
    'Tests/RuntimeRegression/inspect_b03b_rollback.py': '3ba7b3442e55f3a9360e997dd75752ef9e5102c2',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.B03bRollback.cs': '6d09d656b4fa7f3c3ef1270a459fc9f97585c93b',
    'Tests/RuntimeRegression/test_b03b_candidate.py': 'd606d2d275a0339fa8e72ea77d73c98ef6ea17a6',
    'Tests/RuntimeRegression/inspect_b03b_candidate.py': '69ce06d516e93ef127515bac4bc53cd8dd179a36',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.B03bCandidate.cs': '5a1992db7d2605b00aaf82aaebc15817ccf7db26',
    'Tests/RuntimeRegression/test_b03b_live_projection.py': '4a78ae32f8feed21c854f90233c515fd489e6a88',
    'Tests/RuntimeRegression/inspect_b03b_live.py': '9fc9b05bb7ff9f6b90b55a738a74f103e78d6beb',
    '1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.B03bLive.cs': 'ad2fe04698e6f5174ba77bdb01e35355c1d265f6',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.B03bLive.cs': '3d00afc770be33399824738cbc7aab2a6036da3b',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs': '5ac06326fd6955c97e0fcee6b54c72d3663f5c38',
    '1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.Regression.cs': 'b684f9fae42b8ce749c13f78678be0df4e6acb2a',
    '1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.RegressionFixture.cs': '5a02431fa68c71167d26eebce2146665351e524e',
    '1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs': 'c7a532742c0bb00cea38595d39a8ae9ab3de1664',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.B03bManufactured.cs': '0f41cb5e48734645f17facb578d3fb51406c0d1a',
    'Tests/RuntimeRegression/inspect_b03b_manufactured.py': '7e5c3a4acb63013cd8c71eee88116b5ca73c1742',
    'Tests/RuntimeRegression/test_b03b_manufactured.py': '908d4a971ddc9accaa8fd309ac1c5f69d346f946',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.B03bObservation.cs': 'e17f38cd375b5ef6e7022cddbb69af5c31e53379',
    'Tests/RuntimeRegression/inspect_b03b_observation.py': '32555d55582aa1b78c60ce226a5ddcc250374daa',
    'Tests/RuntimeRegression/test_b03b_observation.py': 'a69e63366779c9fc242263e82d953ade5965961e',
    'Tests/RuntimeRegression/inspect_b03b_baseline.py': '207bd7a313d5e2f84d77dcb486266a41ec324009',
    'Tests/RuntimeRegression/test_b03b_baseline.py': 'e07c1fe8b9011c63379f1c4056bc575b4782d596',
    '1.6/Source/AtmosphereOverhaul/Simulation/DynamicGuardedSolve.cs': '50846ff9718b26bc2b089737f44d5c09f283ddca',
    '1.6/Source/AtmosphereOverhaul/Simulation/DynamicStateCheckpoint.cs': '4f8f6d86accc6ad5792ac2d5daeeec738dc426ad',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.DynamicGuarded.cs': '5a883fd555366cac6b5560c75cb8a702bb0642d9',
    'Tests/DynamicNativeTransaction/Cases.cs': '8c7d078cbfc4395bb35db12235ed3ea25e1c5f98',
    'Tests/DynamicNativeTransaction/DynamicNativeTransaction.Tests.csproj': '1541b73e5cb7f215be1151ddb210f80eeeda3ab5',
    'Tests/DynamicGuardedSolve/Cases.cs': '504726921f0398c54d0b89c98511564a071aee3f',
    'Tests/DynamicGuardedSolve/DynamicGuardedSolve.Tests.csproj': '6c1ee74f5160aa22f0c762dffdab53256d2c5f5e',
    '1.6/Source/AtmosphereOverhaul/Simulation/GuardedPortBlock.cs': '157b575f5bb06cdbfc026ae187a58122a8c5e822',
    '1.6/Source/AtmosphereOverhaul/Simulation/DynamicOperatorEpoch.cs': 'a9cf6686679b396df97a4178ffe292ef3eaae2a5',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Choke.cs': 'b2cc4a725639e30492ae88e4cca9c8aa5e2cddf7',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs': 'f6c04db9ac6b35dd635803a144bd3a2bd2d763a6',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.GuardedPortBlock.cs': '75e94468ff9483434923da274f0308f706661ea9',
    '1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledDucts.cs': '2c877ea30dfdf835045cdb1f35a4e129fa2b079b',
    '1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs': '9d9e80f08cb83b66dedd834b965e518677f87c03',
    '1.7/Source/AtmosphereOverhaul.csproj': 'dc029d9446b01f3f59f3e3860fb356b1e6e91f24',
    '1.7/Source/GlobalEngine/GlobalEngine.csproj': '39149343eaeda177b48cf95bd2989dd94c823fd7',
    '1.6/Source/AtmosphereOverhaul/AtmosphereOverhaul.csproj': 'd10e6c16c86ce782c607234d1c845b49dc4374f1',
    'Tests/RuntimeRegression/RunRegression.ps1': '0921cf0fb61dbe0c9d764880202ae7dd3d193827',
    'Tests/RuntimeRegression/inspect_run.py': '943f9301199c481be6412bd8fa2955e3a8d88694',
    'Tests/RuntimeRegression/export_regression.py': '0ea0789ba9e14767f1cb39943b02634ab6f6cdd8',
    'Tests/RuntimeRegression/ExportRegression.ps1': 'b08496e98ebd6c2403c67f4692fda91cab1a680b',
}
EXCLUDES = ['.', ':(exclude,glob)**/bin/**', ':(exclude,glob)**/obj/**',
            ':(exclude,glob)**/Assemblies/**', ':(exclude,glob)**/__pycache__/**']


def git(repo, *args):
    return subprocess.check_output(['git', *args], cwd=repo)


def blob(data):
    data = data.replace(b'\r\n', b'\n')
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def snapshot(repo, folder):
    folder.mkdir()
    head = git(repo, 'rev-parse', 'HEAD').decode().strip()
    branch = git(repo, 'branch', '--show-current').decode().strip()
    need(branch == BRANCH, 'wrong branch')
    git(repo, 'merge-base', '--is-ancestor', BASE, 'HEAD')
    files = {}
    mismatches = {}
    for p, expected in EXPECTED.items():
        try:
            actual = blob((repo / p).read_bytes())
        except OSError as ex:
            mismatches[p] = {'expected': expected, 'actual': None, 'error': str(ex)}
            continue
        files[p] = actual
        if actual != expected:
            mismatches[p] = {'expected': expected, 'actual': actual}
    # Preserve diagnostic evidence even when the preflight fails. Never accept
    # an unexpected source or proceed to the build/launch checks in that case.
    if mismatches:
        dump(folder / 'source-mismatch.json', {
            'head': head, 'branch': branch, 'mismatches': mismatches})
        for p, detail in mismatches.items():
            print(f'{p}: expected {detail["expected"]}, actual {detail["actual"]}', file=sys.stderr)
        need(False, 'compile/launcher source identity mismatch')
    need(files == EXPECTED, 'compile/launcher source identity mismatch')
    data = {'head': head, 'branch': branch, 'expectedBlobs': files}
    for name, flags in [('staged', ['--cached']), ('unstaged', [])]:
        raw = git(repo, 'diff', *flags, '--binary', '--no-ext-diff', '--no-textconv', '--', *EXCLUDES)
        (folder / (name+'.diff')).write_bytes(raw)
        data[name+'Sha256'] = sha(raw)
    names = git(repo, 'ls-files', '--others', '--exclude-standard', '-z', '--', *EXCLUDES)
    (folder / 'untracked.z').write_bytes(names)
    data['untrackedPathsSha256'] = sha(names)
    # All non-generated untracked regular files, not just source extensions.
    data['untrackedFiles'] = {}
    for raw in names.split(b'\0'):
        if not raw: continue
        name = os.fsdecode(raw); p = repo / name
        need(p.is_file() and not p.is_symlink(), 'unexpected untracked entry: '+name)
        data['untrackedFiles'][name] = sha(p.read_bytes())
    (folder / 'status.txt').write_bytes(git(repo, 'status', '--short', '-uall'))
    dump(folder / 'source.json', data)
    return data


def invoke(args, log, repo, env):
    print(' '.join(map(str,args)), flush=True)
    with log.open('w', encoding='utf-8') as f:
        with subprocess.Popen(args, cwd=repo, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors='replace') as p:
            for line in p.stdout:
                print(line, end='', flush=True); f.write(line); f.flush()
            return p.wait()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fixture-base', required=True)
    ap.add_argument('--game-dir', default=r'C:\Program Files (x86)\Steam\steamapps\common\RimWorld')
    ap.add_argument('--build-manifest')
    ap.add_argument('--observe-choke', action='store_true', help='collect bounded B03b observer evidence; no candidate')
    ap.add_argument('--manufactured-choke', action='store_true', help='also run the detached low-pressure choke/reset control; no candidate')
    ap.add_argument('--live-choke', action='store_true', help='one isolated low-pressure solve per arm; deliberate stop before gradient/transport')
    ap.add_argument('--nominal-no-op', action='store_true', help='two normal-ambient fixed-operator candidate controls; no transport')
    ap.add_argument('--candidate-projection', action='store_true', help='four isolated DynamicGuardedSolve Native projections')
    ap.add_argument('--weighted-jacobi-projection', action='store_true', help='four 0024 bitwise controls then two weighted Jacobi23 projections')
    ap.add_argument('--weighted-jacobi-rollback', action='store_true', help='three isolated WeightedJacobi23 coarse-enabled Native rollback trials')
    ap.add_argument('--candidate-rollback', action='store_true', help='three isolated SOR24 coarse-enabled Native rollback trials')
    ap.add_argument('--weighted-jacobi-transport', action='store_true', help='one approved WeightedJacobi23 coarse-ON transport cycle')
    ap.add_argument('--candidate-transport', action='store_true', help='one completed matched SOR24 cycle per Legacy/Coupled/Dynamic arm')
    ap.add_argument('--output-dir', default=str(Path(os.environ.get('USERPROFILE', str(Path.home())))/'Downloads'))
    a=ap.parse_args()
    if a.weighted_jacobi_projection:
        if a.candidate_projection:ap.error('weighted projection already includes the four original controls')
        a.candidate_projection=True
    if a.weighted_jacobi_rollback:
        if a.candidate_rollback:ap.error('weighted rollback has its own matrix')
        a.candidate_rollback=True
    if a.weighted_jacobi_transport:
        if a.candidate_transport:ap.error('weighted transport has its own single-arm matrix')
        a.candidate_transport=True
    if a.nominal_no_op:
        if a.candidate_projection or a.candidate_rollback or a.candidate_transport or a.live_choke or a.observe_choke or a.manufactured_choke:
            ap.error('nominal no-op mode is exclusive')
        a.candidate_projection=True
    candidate=a.candidate_projection or a.candidate_rollback
    if a.candidate_transport and (candidate or a.live_choke or a.observe_choke or a.manufactured_choke):ap.error('transport mode is exclusive')
    if candidate and (a.live_choke or a.observe_choke or a.manufactured_choke or (a.candidate_projection and a.candidate_rollback)):ap.error('candidate modes are exclusive')
    if a.live_choke and a.manufactured_choke:ap.error('live and manufactured probes are mutually exclusive')
    if a.manufactured_choke or a.live_choke:a.observe_choke=True
    repo=Path(__file__).resolve().parents[2]
    output=Path(a.output_dir).resolve()
    need(output != repo and repo not in output.parents, 'output must be outside repo')
    output.mkdir(parents=True, exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix=('AO-phase35-b03b-nominal-no-op-' if a.nominal_no_op else 'AO-phase35-b03b-weighted-jacobi-projection-' if a.weighted_jacobi_projection else 'AO-phase35-b03b-weighted-jacobi-transport-' if a.weighted_jacobi_transport else 'AO-phase35-b03b-candidate-transport-' if a.candidate_transport else 'AO-phase35-b03b-weighted-jacobi-rollback-' if a.weighted_jacobi_rollback else 'AO-phase35-b03b-candidate-rollback-' if a.candidate_rollback else 'AO-phase35-b03b-candidate-projection-' if a.candidate_projection else 'AO-phase35-b03b-live-projection-' if a.live_choke else 'AO-phase35-b03b-manufactured-' if a.manufactured_choke else 'AO-phase35-b03b-observation-' if a.observe_choke else 'AO-phase35-b03b-baseline-')+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ-'),dir=output))
    result={'schema':'ao.b03b-baseline-bundle.v1','status':'NOT_RUN','candidate':'NOT_RUN','arms':[],'observeChoke':a.observe_choke,'manufacturedChoke':a.manufactured_choke,'liveChoke':a.live_choke,'candidateProjection':a.candidate_projection,'candidateRollback':a.candidate_rollback,'candidateTransport':a.candidate_transport}
    if a.nominal_no_op:result['nominalNoOp']=True
    if a.weighted_jacobi_projection:result['weightedJacobiProjection']=True
    if a.weighted_jacobi_rollback:result['weightedJacobiRollback']=True
    if a.weighted_jacobi_transport:result['weightedJacobiTransport']=True
    parent=Path(os.environ['LOCALAPPDATA'])/'AO-DuctDiagnostics'/'isolated-regression'
    ids=[]; before=None; env=dict(os.environ)
    # Never inherit a dynamic or unrelated AO regression opt-in.
    for key in list(env):
        if key.upper().startswith('AO_REGRESSION_'): del env[key]
    ps=shutil.which('powershell.exe') or shutil.which('pwsh')
    manifest=Path(a.build_manifest or repo.parent/'AO_DevTools/artifacts/build/1.7/build-success.json').resolve()
    game=Path(a.game_dir).resolve(); fixture=Path(a.fixture_base).resolve()
    try:
        need(ps is not None,'PowerShell not found')
        before=snapshot(repo,folder/'before')
        descriptor=(fixture/'fixture-base.txt').read_text(encoding='utf-8-sig').strip().split(',')
        need(len(descriptor)==13 and descriptor[:6]==['ao.fixture-base.v1','C','12','12','9','1'],'expected nominal prepared C geometry')
        need(sha((fixture/'Saves/ao-regression-fixture.rws').read_bytes())==descriptor[12].lower(),'fixture save identity')
        shutil.copyfile(manifest,folder/'build-success.json')
        build=json.loads(manifest.read_text(encoding='utf-8-sig'))
        ao=[x for x in build['Assemblies'] if x['Name']=='AtmosphereOverhaul.dll']
        need(len(ao)==1,'build manifest AO identity')
        need(build['BuildExitCode']==0,'build manifest BuildExitCode mismatch')
        need(build['SourceCommit']==before['head'],'build manifest SourceCommit mismatch')
        need(build['RimWorldVersion'].startswith('1.7.'),'build manifest RimWorldVersion mismatch')
        if a.observe_choke or candidate or a.candidate_transport:
            from inspect_b03b_observation import SAVE
            need(descriptor[12].lower()==SAVE and build['RimWorldVersion']=='1.7.5028 rev893','historical baseline fixture/game mismatch')
            # AO_DevTools records the actual source staging tree in its DLL path.
            # Require its reviewed core source blobs to agree with the worktree.
            staged_root=Path(ao[0]['Path']).resolve().parents[2]
            copied={p:blob((staged_root/p).read_bytes()) for p in EXPECTED if p.startswith(('1.6/Source/','1.7/Source/')) and not p.endswith('1.6/Source/AtmosphereOverhaul/AtmosphereOverhaul.csproj')}
            dump(folder/'build-source-blobs.json',copied)
            need(all(v==EXPECTED[p] for p,v in copied.items()),'AO_DevTools build source mismatch; rebuild/deploy')
        deployed=game/'Mods/Atmosphere_Overhaul_Dev/1.7/Assemblies/AtmosphereOverhaul.dll'
        need(sha(deployed.read_bytes())==ao[0]['SHA256'].lower(),'deployment hash mismatch')
        result.update(fixtureSha256=descriptor[12].lower(),assemblySha256=ao[0]['SHA256'].lower(),assemblyMvid=ao[0]['MVID'],revision=before['head'])
        parent.mkdir(parents=True,exist_ok=True)
        arms=([('Legacy',24,None,None),('CoupledCoarse',24,None,None),('RhsOnly',24,True,None)] if a.candidate_transport
              else [('RhsOnly',24,True,f) for f in ('Update','Scratch','Record')] if a.candidate_rollback
              else [('RhsOnly',s,c,None) for s in (24,23) for c in (False,True)] if a.candidate_projection
              else [(m,s,None,None) for m,s in ARMS])
        trials=[(*arm,False) for arm in arms]
        if a.nominal_no_op:trials=[('RhsOnly',24,True,None,False),('RhsOnly',23,True,None,True)]
        if a.weighted_jacobi_transport:trials=[('RhsOnly',23,True,None,True)]
        if a.weighted_jacobi_rollback:trials=[('RhsOnly',23,True,f,True) for f in ('Update','Scratch','Record')]
        if a.weighted_jacobi_projection:trials.extend(('RhsOnly',23,c,None,True) for c in (False,True))
        for solver,sweeps,coarse,fault,weighted in trials:
            dynamic=candidate or (a.candidate_transport and solver=='RhsOnly')
            label=f'Dynamic-24-coarse1-{fault}' if fault else f'Dynamic-{sweeps}-coarse{int(coarse)}' if dynamic else f'{solver}-{sweeps}'
            if weighted:label=f'WeightedJacobi23-coarse{int(coarse)}'+(f'-{fault}' if fault else '')
            low=a.live_choke or dynamic or a.candidate_transport
            previous={p.name for p in parent.iterdir() if p.is_dir()}
            cmd=[ps,'-NoProfile','-File',str(Path(__file__).with_name('RunRegression.ps1')),
                 '-FixtureBase',str(fixture),'-Fixture','C','-Solver',solver,'-Scenario','Default',
                 '-Profile','Off','-Warmup','0','-Measure','1','-DuctPressurePa','1' if low else '200',
                 '-LobePressureDifferencePa','200' if a.nominal_no_op else '1600' if low else '200','-CloseOnCompletion',
                 '-CloseOnValidationFailure','-GameDir',str(game),'-BuildManifest',str(manifest)]
            if dynamic:
                cmd+=['-B03bLive','-B03bCandidate']
                if coarse:cmd+=['-B03bCandidateCoarse']
                if fault:cmd+=['-B03bCandidateFault',fault]
                if weighted:cmd+=['-B03bWeightedJacobi']
            else:cmd+=['-MatrixTrace']
            if sweeps==23: cmd+=['-JacobiSweeps','23']
            if a.observe_choke: cmd+=['-B03bObserve']
            if a.manufactured_choke: cmd+=['-B03bManufactured']
            if a.live_choke: cmd+=['-B03bLive']
            if a.candidate_transport:
                cmd+=['-B03bTransport']
                if not dynamic:cmd+=['-B03bLive','-B03bObserve']
            rc=invoke(cmd,folder/f'{label}.log',repo,env)
            new=sorted(p.name for p in parent.iterdir() if p.is_dir() and p.name not in previous)
            ids.extend(new)
            result['arms'].append(dict(solver=solver,sweeps=sweeps,exitCode=rc,runIds=new))
            if dynamic:result['arms'][-1]['coarse']=coarse;result['candidate']='ATTEMPTED'
            if fault:result['arms'][-1]['fault']=fault
            if a.nominal_no_op or a.weighted_jacobi_projection or a.weighted_jacobi_rollback or a.weighted_jacobi_transport:result['arms'][-1]['weightedJacobi']=weighted
            if dynamic and rc!=0 and len(new)==1:
                rejection=parent/new[0]/'result/dynamic-guarded-port.json'
                if rejection.is_file():shutil.copyfile(rejection,folder/f'{label}-native-rejection.json')
            if a.live_choke and rc!=0 and len(new)==1:
                # Diagnostics do not turn a rejected arm into a successful run.
                try:
                    from inspect_b03b_live import inspect_live_rejected_root
                    diagnostic=inspect_live_rejected_root(parent/new[0],require_normalized=True)
                    dump(folder/f'{solver}-{sweeps}-rejected.json',diagnostic)
                    result['arms'][-1]['rejectedPrefixValidated']=True
                except Exception as ex:
                    result['arms'][-1]['rejectionDiagnosticError']=str(ex)
            need(rc==0 and len(new)==1,'baseline arm failed or ambiguous run ID; stop')
            if a.candidate_transport:
                from inspect_b03b_transport import inspect_root
                report=inspect_root(parent/new[0]);need(report['solver']==solver and report.get('weightedJacobi',False)==weighted,'transport arm mismatch')
                dump(folder/f'{label}-transport.json',report)
            elif a.candidate_rollback:
                from inspect_b03b_rollback import inspect_rollback_root
                report=inspect_rollback_root(parent/new[0]);need(report['fault']==fault and report.get('weightedJacobi',False)==weighted,'rollback arm mismatch')
                dump(folder/f'{label}-rollback.json',report)
            elif a.candidate_projection:
                from inspect_b03b_candidate import inspect_candidate_root
                report=inspect_candidate_root(parent/new[0])
                need((report['sweeps'],report['coarse'],report.get('weightedJacobi',False))==(sweeps,coarse,weighted),'candidate arm mismatch')
                need(report.get('nominalNoOp',False)==a.nominal_no_op,'nominal arm binding')
                if a.weighted_jacobi_projection and not weighted:
                    from inspect_b03b_weighted import canonical_control
                    report['controlProjectionSha256']=canonical_control((parent/new[0]/'result/b03b-candidate.bin').read_bytes(),new[0],result['assemblyMvid'],(sweeps,coarse))
                dump(folder/f'{label}-candidate.json',report)
            elif a.live_choke:
                from inspect_b03b_live import inspect_live_root
                report=inspect_live_root(parent/new[0],require_normalized=True)
                need(report['solver']==solver and report['sweeps']==sweeps,'live arm mismatch')
                dump(folder/f'{solver}-{sweeps}-live.json',report)
            elif a.observe_choke:
                from inspect_b03b_observation import inspect_observation
                root=parent/new[0]
                proof=root/'result/b03b-observation.bin'
                from inspect_b03b_observation import CAP
                need(proof.stat().st_size<=CAP,'observer file cap')
                capture={} if a.manufactured_choke else None
                launch=json.loads((root/'launcher.json').read_text(encoding='utf-8-sig'))
                trace=json.loads((root/'result/matrix-trace.json').read_text(encoding='utf-8-sig'))
                obs=inspect_observation(proof.read_bytes(),launch,trace,capture=capture)
                need(obs['runId']==new[0] and obs['solver']==solver and obs['sweeps']==sweeps,'observation arm mismatch')
                dump(folder/f'{solver}-{sweeps}-observation.json',obs)
                if a.manufactured_choke:
                    from inspect_b03b_manufactured import inspect_manufactured
                    manufactured=root/'result/b03b-manufactured.bin'
                    need(manufactured.stat().st_size<=CAP,'manufactured file cap')
                    report=inspect_manufactured(manufactured.read_bytes(),capture['header'],capture['state'],launch)
                    need(report.get('resetReconciled') is True and not report['forcedResetDefectReproduced'],'expected v2 reset reconciliation evidence')
                    dump(folder/f'{solver}-{sweeps}-manufactured.json',report)
        result['status']='COLLECTED'
    except Exception as ex:
        result['error']=str(ex); result['status']='INCOMPLETE' if result['arms'] else 'NOT_RUN'; print(str(ex),file=sys.stderr)
    finally:
        if ids and ps:
            try:
                # -File on Windows PowerShell does not bind an array parameter
                # from comma-delimited strings reliably. Invoke existing Python
                # exporter directly only after checking no client is running.
                check=subprocess.run([ps,'-NoProfile','-Command',"if (Get-Process -Name 'RimWorld*' -ErrorAction SilentlyContinue) { exit 1 }"],env=env)
                need(check.returncode==0,'client remains open; close it and export retained IDs manually')
                cmd=[sys.executable,str(Path(__file__).with_name('export_regression.py')),'--root',str(parent),
                     '--output',str(folder/'runtime.zip'),'--run-ids',*ids,'--all-runs','--include-incomplete','--include-player-log','--include-tracked-diff']
                need(invoke(cmd,folder/'export.log',repo,env)==0,'runtime export failed')
                if result['status']=='COLLECTED' and a.candidate_transport:
                    from inspect_b03b_transport import inspect_export as transport_export
                    report=transport_export(folder/'runtime.zip',result)
                    dump(folder/'transport-metrics.json',report)
                    result['status']='WEIGHTED_JACOBI_TRANSPORT_COLLECTED' if a.weighted_jacobi_transport else 'NATIVE_TRANSPORT_COLLECTED'
                    result['candidate']='WEIGHTED_JACOBI_ONE_CYCLE_TRANSPORT_ONLY' if a.weighted_jacobi_transport else 'ONE_CYCLE_TRANSPORT_ONLY'
                elif result['status']=='COLLECTED' and a.candidate_rollback:
                    from inspect_b03b_rollback import inspect_rollback_export
                    report=inspect_rollback_export(folder/'runtime.zip',result)
                    dump(folder/'rollback-metrics.json',report)
                    result['status']='WEIGHTED_JACOBI_ROLLBACK_COLLECTED' if a.weighted_jacobi_rollback else 'NATIVE_ROLLBACK_COLLECTED'
                    result['candidate']='ROLLBACK_ONLY'
                elif result['status']=='COLLECTED' and a.candidate_projection:
                    from inspect_b03b_candidate import inspect_candidate_export
                    report=inspect_candidate_export(folder/'runtime.zip',result)
                    dump(folder/'candidate-metrics.json',report)
                    result['status']='NOMINAL_NO_OP_COLLECTED' if a.nominal_no_op else 'WEIGHTED_JACOBI_PROJECTIONS_COLLECTED' if a.weighted_jacobi_projection else 'CANDIDATE_PROJECTIONS_COLLECTED'
                    if a.weighted_jacobi_projection:result['controlReproduced']=report['controlReproduced']
                    result['candidate']='PROJECTIONS_ONLY'
                    result['qualityPassed']=report['qualityPassed']
                    result['nonunitCoverage']=report['nonunitCoverage']
                elif result['status']=='COLLECTED' and a.live_choke:
                    from inspect_b03b_live import inspect_live_export
                    dump(folder/'live-metrics.json',inspect_live_export(folder/'runtime.zip',expected=result,require_normalized=True))
                    result['status']='LIVE_PROJECTIONS_COLLECTED'
                elif result['status']=='COLLECTED':
                    metrics=inspect_export(folder/'runtime.zip', expected=result)
                    dump(folder/'baseline-metrics.json',metrics)
                    if a.observe_choke:
                        from inspect_b03b_observation import inspect_observed_export
                        observed=inspect_observed_export(folder/'runtime.zip',expected=result)
                        dump(folder/'observation-metrics.json',observed)
                        result['status']='OBSERVATIONS_COLLECTED'
                        if a.manufactured_choke:
                            from inspect_b03b_manufactured import inspect_manufactured_export
                            manufactured=inspect_manufactured_export(folder/'runtime.zip',observed)
                            dump(folder/'manufactured-metrics.json',manufactured)
                            result['status']='MANUFACTURED_COLLECTED'
                    else:result['status']='BASELINE_COLLECTED'
            except Exception as ex:
                result['exportError']=str(ex); result['status']='INCOMPLETE'; print(str(ex),file=sys.stderr)
        if before is not None:
            try:
                result['sourceUnchanged']=snapshot(repo,folder/'after')==before
                need(result['sourceUnchanged'],'source changed during baseline')
                if 'assemblySha256' in result:
                    need(sha(deployed.read_bytes())==result['assemblySha256'],'deployed assembly changed')
            except Exception as ex:
                result['status']='INVALID_EVIDENCE';result['provenanceError']=str(ex)
        dump(folder/'result.json',result)
        files=sorted(p for p in folder.rglob('*') if p.is_file())
        index={p.relative_to(folder).as_posix():dict(size=p.stat().st_size,sha256=sha(p.read_bytes())) for p in files}
        archive=Path(str(folder)+'.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for p in files:z.write(p,p.relative_to(folder).as_posix())
            z.writestr('manifest.json',json.dumps(index,indent=2)+'\n')
        print('B03b nominal no-op:' if a.nominal_no_op else 'B03b weighted Jacobi projection:' if a.weighted_jacobi_projection else 'B03b weighted Jacobi transport:' if a.weighted_jacobi_transport else 'B03b candidate transport:' if a.candidate_transport else 'B03b weighted Jacobi rollback:' if a.weighted_jacobi_rollback else 'B03b candidate rollback:' if a.candidate_rollback else 'B03b candidate projection:' if a.candidate_projection else 'B03b live projection:' if a.live_choke else 'B03b manufactured:' if a.manufactured_choke else 'B03b observation:' if a.observe_choke else 'B03b baseline:',result['status'],'\nEvidence:',archive,flush=True)
        shutil.rmtree(folder)
    return 0 if result['status'] in ('NOMINAL_NO_OP_COLLECTED','BASELINE_COLLECTED','OBSERVATIONS_COLLECTED','MANUFACTURED_COLLECTED','LIVE_PROJECTIONS_COLLECTED','CANDIDATE_PROJECTIONS_COLLECTED','WEIGHTED_JACOBI_PROJECTIONS_COLLECTED','NATIVE_ROLLBACK_COLLECTED','WEIGHTED_JACOBI_ROLLBACK_COLLECTED','NATIVE_TRANSPORT_COLLECTED','WEIGHTED_JACOBI_TRANSPORT_COLLECTED') else 1


if __name__=='__main__':
    raise SystemExit(main())
