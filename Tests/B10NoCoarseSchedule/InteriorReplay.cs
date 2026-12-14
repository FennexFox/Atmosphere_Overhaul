using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;

namespace AtmosphereOverhaul.Simulation;

internal static partial class GuardedPortBlock
{
    internal static void CheckExteriorColors(Input a)
    {
        var scalar=(float[])a.Pressure.Clone();
        var actual=(float[])scalar.Clone();
        var slots=new int[scalar.Length];
        for(int i=0;i<slots.Length;i++) slots[i]=a.Beta[i]==0 ? 0 : -1;
        foreach(int port in a.Ports) slots[port]=1;
        for(int step=0;step<48;step++)
        {
            Smooth(a,scalar,scalar,slots,step&1);
            SmoothExterior(a,actual,slots,step&1);
            var expectedBits=System.Runtime.InteropServices.MemoryMarshal.Cast<float,int>(scalar.AsSpan());
            var actualBits=System.Runtime.InteropServices.MemoryMarshal.Cast<float,int>(actual.AsSpan());
            Need(expectedBits.SequenceEqual(actualBits),"exterior red-black store changed");
        }
    }

    internal static void ExteriorPairs(Input a, int pairs, ref double peakPa, ref double peakQ)
    {
        if (pairs == 0) return;
        var exclusion = new int[a.Pressure.Length];
        for (int c = 0; c < exclusion.Length; c++) exclusion[c] = a.Beta[c] == 0 ? 0 : -1;
        foreach (int c in a.Ports) exclusion[c] = 0;
        for (int k = 0; k < pairs; k++)
        for (int color = 0; color < 2; color++)
        {
            Smooth(a,a.Pressure,a.Pressure,exclusion,color);
            var flow = Observe(a,a.Pressure,ref peakPa,ref peakQ);
            Need(flow.SequenceEqual(a.InitialFlow), "exterior pair changed port flow");
        }
    }

    internal static Result SolveInteriorWindow(Input a, DynamicOperatorEpoch epoch, DynamicOperatorEpoch.Lease lease,
        DynamicOperatorEpoch.Topology topology, int sweeps, List<bool> coordinates = null,
        InteriorCache cache = null)
        => (cache ?? new InteriorCache()).Run(a,epoch,lease,topology,sweeps,coordinates);

    private sealed record Trial(float[] Pressure, double[] Flow, object[] Frames, object Work);
    private static Trial FrozenInterior(Input a, double terminalQ, DynamicOperatorEpoch.Topology topology, int seed)
    {
        var system = new InteriorSystem(a,topology,seed,boundary:true);
        var result = InteriorSweeps(a,system,a.Sweeps,false,seed);
        var frames = result.Frames.Select((f,i) => (object)new {
            sweep = seed == 0 ? i+1 : i, maxPa = f.MaxPressurePa,
            maxQ = f.MaxFlowQ, residualGuard = system.Skew,
            coordinate = system.CoordinateSweeps[i],
            energyUpper = system.Skew ? (double?)null : f.EnergyUpper,
            residualAfter = system.Skew ? f.BlockResidualAfter : (double?)null,
            residualLimit = system.Skew ? f.BlockResidualLimit : (double?)null
        }).ToArray();
        Need(terminalQ > 0 && terminalQ <= a.FlowLimitQ &&
            result.Flow.All(f => Math.Abs(f)/a.FPerQ <= terminalQ), "interior terminal flow");
        var ports = a.Ports.Distinct().Count();
        var work = new { sweeps = a.Sweeps, interiorRows = system.Rows.Count(row => a.Beta[row[0]] == 0 && !a.Ports.Contains(row[0])), micRows = system.Rows.Length,
            ports, steps = system.Sparse?.Steps ?? 0, reuses = system.Sparse?.Reuses ?? 0, capped = system.Capped,
            factorNonzeros = system.Sparse?.Nonzeros ?? system.Direct.Nonzeros, factorWork = system.Sparse?.Work ?? system.Direct.Work };
        return new Trial(result.Pressure,result.Flow,frames,work);
    }

    internal static int InteriorReplay(Input a, double terminalQ, string output,
        DynamicOperatorEpoch.Topology topology, int seed)
    {
        object answer;
        try
        {
            var sample = FrozenInterior(a,terminalQ,topology,seed);
            var times = new double[3];
            var bytes = new long[3];
            for (int i = 0; i < times.Length; i++)
            {
                long memory = GC.GetAllocatedBytesForCurrentThread();
                long start = Stopwatch.GetTimestamp();
                var other = FrozenInterior(a,terminalQ,topology,seed);
                times[i] = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
                bytes[i] = GC.GetAllocatedBytesForCurrentThread() - memory;
                if (!sample.Pressure.SequenceEqual(other.Pressure) || !sample.Flow.SequenceEqual(other.Flow))
                    throw new InvalidDataException("interior repeat mismatch");
            }
            answer = new { sample.Pressure, sample.Flow, sample.Frames, sample.Work,
                elapsedMs = times.Order().ElementAt(1), allocatedBytes = bytes.Order().ElementAt(1) };
        }
        catch (InvalidOperationException ex)
        {
            answer = new { rejection = ex.Message };
        }
        File.WriteAllText(output,JsonSerializer.Serialize(answer,
            new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase }));
        return 0;
    }
}
