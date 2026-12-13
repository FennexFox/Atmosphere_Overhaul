"""Compare frozen FanRamp kernels in a temporary instrumented copy of the sources."""
import json
import os
import sys
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Tests/RuntimeRegression'))
from audit_b10_frozen_cost import stage, PROJECT, SIM

PINS = {8:'BEA62D8584BA8B93E84A0364DBCF1B2A08123A60FE4C1C03E5D4CF982B56FB7F',
        24:'E73E4C15DE839ADB9EA86F811541A9263055402385EDC0996738D49936873553',
        33:'9C1D35AF66F6D521F79A5179841A348BC9B0993131992072733C3F2D150A04DB'}


def patch(file, old, new):
    text = file.read_text(encoding='utf8')
    if text.count(old) != 1:
        raise ValueError(old)
    file.write_text(text.replace(old, new), encoding='utf8')


def run(root, output):
    paths = [root / 'result' / f'b10-direct-terminal-{i:04}.json' for i in PINS]
    for path, digest in zip(paths, PINS.values()):
        if sha256(path.read_bytes()).hexdigest().upper() != digest:
            raise ValueError(path)
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        stage(base)
        project = base / PROJECT
        (project/'Probe.cs').write_bytes(Path(__file__).with_name('Probe.cs').read_bytes())
        proj = project/'B10NoCoarseSchedule.Tests.csproj'
        patch(proj,'<OutputType>Exe</OutputType>', '<OutputType>Exe</OutputType><StartupObject>Probe</StartupObject>')
        patch(proj,'<Compile Include="Cases.cs" />','<Compile Include="Cases.cs" /><Compile Include="Probe.cs" />')
        # Under single ownership compare immutable rows before deciding to clone.
        # A new lease must still own detached copies. Keep all finite checks.
        epoch = base/SIM/'DynamicOperatorEpoch.cs'
        patch(epoch, 'Snapshot next = Capture(a,t);','Snapshot next = Capture(a,t,detachFloats:!Probe.Fast);')
        patch(epoch, 'current = next;', 'current = Probe.Fast ? Capture(a,t) : next;')
        # The caller retains input.Pressure separately from reusable scratch.
        # No caller consumes the duplicate diagnostic output arrays on this path.
        gmres = project/'GeneralizedGmres.cs'
        patch(gmres,'result.Pressure = (float[])stored.Clone();','result.Pressure = Probe.Fast ? input.Pressure : (float[])stored.Clone();')
        patch(gmres,'result.Flow = (double[])flow.Clone();','result.Flow = Probe.Fast ? input.InitialFlow : (double[])flow.Clone();')
        # Both projections are nested inside Precondition. Separate them for attribution.
        for site in ('q = coarse.Solve(v);', 'ApplyRows(a, v, coarse.Product, coarse.Rows, symmetricResponse != null);'):
            patch(gmres, site, 'using var projectionMeter=new Probe.SpanMeter(true); '+site)
        dynamic = base/SIM/'DynamicGuardedSolve.cs'
        patch(dynamic, 'var u=new Update(a,first+length-1,done==total-1);',
              'using var refreshMeter=new Probe.SpanMeter(false); var u=new Update(a,first+length-1,done==total-1);')
        # The solver already detached a from the caller. Preserve the separation
        # from callback buffers and reuse the solver-owned destinations.
        old='a.X=Copy(u.X); a.Z=Copy(u.Z); a.Beta=Copy(u.Beta); a.Rhs=Copy(u.Rhs);'
        reuse=' '.join(f'Array.Copy(u.{name},a.{name},a.{name}.Length);' for name in ('X','Z','Beta','Rhs'))
        patch(dynamic, old, 'if(Probe.Fast) { '+reuse+' } else { '+old+' }')
        subprocess.run(['dotnet','build',str(project),'-c','Release'], check=True)
        dll = project/'bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll'
        with output.open('w', encoding='utf8') as f:
            subprocess.run(['dotnet',str(dll),*map(str,paths)], stdout=f, check=True,
                           env=dict(os.environ, DOTNET_TieredCompilation='0'))


def summarize(output):
    from statistics import median
    rows = [json.loads(line) for line in output.read_text(encoding='utf8').splitlines()]
    if len(rows) != 9 * 3 * len(PINS):
        raise ValueError('Incomplete measurement')
    for r in rows:
        t = r['time']
        r.update(setup=t[4], ic=t[0]-r['projection'], matrix=t[3], vector=t[1]+t[2],
                 windowOther=t[6]-sum(t[:4]), sweep=t[5], outer=r['ms']-sum(t[4:7])-r['refresh'])
        if min(r[k] for k in ('ic','windowOther','outer')) < 0:
            raise ValueError('Nested timer overlap')
    for cycle in PINS:
        samples = {arm:sorted((x for x in rows if x['cycle']==cycle and x['arm']==arm),
                              key=lambda x:x['round']) for arm in 'BCD'}
        for arm, group in samples.items():
            if [x['round'] for x in group] != list(range(9)):
                raise ValueError('Round coverage')
            summary = {k:round(median(r[k] for r in group),3)
                       for k in ('ms','bytes','setup','ic','projection','matrix','vector','windowOther','sweep','refresh','outer')}
            print(cycle, arm, summary)
        for a,b in ('BC','CD'):
            print(cycle, a+'-'+b, 'paired median ms',
                  round(median(x['ms']-y['ms'] for x,y in zip(samples[a],samples[b])),3))

if __name__=='__main__':
    run(Path(sys.argv[1]), Path(sys.argv[2]))
    summarize(Path(sys.argv[2]))
