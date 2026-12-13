"""Measure frozen Immediate cost without adding timers to shipped or opt-in game code."""
import argparse
import json
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
from tempfile import TemporaryDirectory

from audit_b10_r01_entry import PINS, compare

PROJECT = Path('Tests/B10NoCoarseSchedule')
SIM = Path('1.6/Source/AtmosphereOverhaul/Simulation')
ROOT = Path(__file__).resolve().parents[2]
STAGES = ('precondition', 'dot', 'axpy', 'matrix', 'setup', 'guardedSweep', 'window')
METER = """
internal struct FrozenMeter : System.IDisposable
{
    static readonly long[] ticks = new long[18];
    internal static readonly long[] Bytes = new long[7];
    readonly long start, bytes;
    readonly int index;
    internal FrozenMeter(int i)
    {
        index = i;
        bytes = System.GC.GetAllocatedBytesForCurrentThread();
        start = System.Diagnostics.Stopwatch.GetTimestamp();
    }
    public void Dispose()
    {
        ticks[index] += System.Diagnostics.Stopwatch.GetTimestamp() - start;
        Bytes[index] += System.GC.GetAllocatedBytesForCurrentThread() - bytes;
    }
    internal static void Sweep(int stage, long elapsed) => ticks[7 + stage] += elapsed;
    internal static void Clear() { System.Array.Clear(ticks); System.Array.Clear(Bytes); }
    internal static double[] Times() => System.Array.ConvertAll(ticks,
        v => 1000d * v / System.Diagnostics.Stopwatch.Frequency);
}
"""


def stage(folder):
    for path in [*(ROOT/PROJECT).glob('*.cs*'), *(ROOT/SIM).glob('*.cs')]:
        target = folder/path.relative_to(ROOT)
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(path, target)

    def patch(path, changes, suffix=''):
        source = path.read_text(encoding='utf8')
        for old, new in changes:
            if source.count(old) != 1:
                raise ValueError(f'Unexpected instrumentation site in {path.name}: {old}')
            source = source.replace(old, new)
        path.write_text(source+suffix, encoding='utf8')

    methods = ['private void Precondition(GuardedPortBlock.Input a, double[] v, Correction result)',
               'private double Dot(double[] x, double[] y)',
               'private void Axpy(double[] y, double alpha, double[] x)',
               'private void Apply(GuardedPortBlock.Input a, double[] x, double[] result, bool symmetric = false)']
    sites = [name+'\n    {' for name in methods]
    patch(folder/PROJECT/'GeneralizedGmres.cs', [
        (site, site+f'\n        using var meter = new FrozenMeter({i});') for i, site in enumerate(sites)])
    patch(folder/SIM/'DynamicGuardedSolve.cs', [
        ('if(scratch==null) scratch=', 'using var setupMeter=new FrozenMeter(4); if(scratch==null) scratch='),
        ('solved=initialCoarse?', 'using var sweepMeter=new FrozenMeter(5); solved=initialCoarse?'),
        ('var corrected=factor.Correct', 'using var windowMeter=new FrozenMeter(6); var corrected=factor.Correct')])
    patch(folder/PROJECT/'SeedReplay.cs', [
        ('                long before=GC.GetAllocatedBytesForCurrentThread();',
         '                FrozenMeter.Clear(); long before=GC.GetAllocatedBytesForCurrentThread();'),
        ('? DynamicGuardedSolve.RunImmediate(a,topology,u=>{},Evaluate,entry:policy)',
         '? DynamicGuardedSolve.RunImmediate(a,topology,u=>{},Evaluate,timing:FrozenMeter.Sweep,entry:policy)'),
        ('round,immediate,ms,bytes', 'round,immediate,ms,bytes, time=FrozenMeter.Times(), allocations=FrozenMeter.Bytes.Clone()')
    ], METER)
    subprocess.run(['dotnet', 'build', str(folder/PROJECT), '-c', 'Release'], check=True)


def summarize(result):
    costs = [x for x in result['costs'] if x['immediate']]
    if len(costs) != 9 or any(result[k]['failures'] for k in ('direct', 'preconditioned')):
        raise ValueError('Incomplete or rejected frozen comparison')
    def components(x):
        t = x['time']
        return [*t[:6], t[6]-sum(t[:4]), x['ms']-sum(t[4:7])]
    # These are exclusive spans. The eleven existing sweep timers are nested diagnostics.
    names = (*STAGES[:6], 'windowOther', 'outer')
    for x in costs:
        if min(components(x)) < 0 or sum(x['time'][7:]) > x['time'][5]:
            raise ValueError('Overlapping timing scopes')
    residual = [x['ms']-max(components(x)) for x in costs]
    groups = ('setup', 'sweep', 'window', 'outer')
    def allocation(x):
        setup, sweep, window = x['allocations'][4:]
        return setup, sweep, window, x['bytes']-setup-sweep-window
    if min(min(allocation(x)) for x in costs) < 0:
        raise ValueError('Overlapping allocation scopes')
    return dict(seed=result['seed'], archiveSha=result['sha256'], ms=median(x['ms'] for x in costs),
                stageMs=dict(zip(names, map(median, zip(*map(components, costs))))),
                sweepMs=list(map(median, zip(*(x['time'][7:] for x in costs)))),
                medianBytes=dict(zip(groups, map(median, zip(*map(allocation, costs))))),
                optimisticMs=median(residual), bestOptimisticMs=min(residual), samples=costs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    os.environ.update(AO_R01_COST='1', DOTNET_TieredCompilation='0')
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        stage(folder)
        dll = folder/PROJECT/'bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll'
        data = [summarize(compare(args.archives, k, dll=dll)) for k in PINS]
        args.output.write_text(json.dumps(data, indent=2, allow_nan=False), encoding='utf8')
