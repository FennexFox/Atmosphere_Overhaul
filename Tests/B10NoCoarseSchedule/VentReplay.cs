using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;

// Frozen B06-0010 only. The Python driver verifies both full histories first.
internal static class VentReplay
{
    internal sealed record Arm(float[] Pressure, double[] Flow, object Work, object[] Frames,
        long[][] Updates = null, double[] InitialResidual = null, double[] FinalResidual = null);

    private static Arm Report(DynamicGuardedSolve.Result r)
    {
        var frames = new List<object>();
        foreach (var w in r.Windows)
        foreach (var f in w.Solve.Frames)
        {
            var row = new Dictionary<string,object> {
                ["sweep"] = frames.Count + 1, ["epoch"] = w.Epoch,
                ["coarse"] = f.CoarseRows != null, ["residualGuard"] = f.ResidualGuardUsed,
                ["maxPa"] = Math.Max(f.MaxPressurePa, w.Solve.InitialMaxPa),
                ["maxQ"] = Math.Max(f.MaxFlowQ, w.Solve.InitialMaxQ),
                ["blockEnergyUpper"] = f.ResidualGuardUsed ? null : f.EnergyUpper
            };
            if (f.ResidualGuardUsed)
            {
                row["blockResidualAfter"] = f.BlockResidualAfter;
                row["blockResidualLimit"] = f.BlockResidualLimit;
            }
            if (f.CoarseRows != null)
            {
                row["jointRows"] = f.CoarseRows.Length;
                row["jointGroups"] = f.CoarseShift.Length;
                row["coarseEnergyUpper"] = f.ResidualGuardUsed || f.CoarseSkippedEnergy ? null : f.CoarseEnergyUpper;
                if (f.CoarseSkippedEnergy)
                {
                    row["coarseSkippedEnergyUpper"] = f.CoarseSkippedEnergyUpper;
                    row["coarseUnchanged"] = f.CoarseRows.All(x => x[11] == x[12]) && f.Flow.SequenceEqual(f.CoarseFlow);
                }
                if (f.ResidualGuardUsed)
                {
                    row["coarseResidualAfter"] = f.CoarseResidualAfter;
                    row["coarseResidualLimit"] = f.CoarseResidualLimit;
                }
            }
            frames.Add(row);
        }
        return new Arm(r.Final.Pressure, r.Final.InitialFlow,
            new { r.Final.Sweeps, r.FactorBuilds, r.KrylovSteps, r.FullProducts, r.GridSolves, r.ProjectionProducts },
            frames.ToArray(), r.Transitions.Select(u => new long[] { u.CompletedSweeps, u.BeforeEpoch, u.AfterEpoch }).ToArray(),
            r.Windows[0].Solve.InitialResidual, r.Windows[^1].Solve.FinalResidual);
    }

    internal static int Run(GuardedPortBlock.Input a, DynamicOperatorEpoch.Topology t,
        JsonElement raw, string mode, string output)
    {
        T Read<T>(string key) => raw.GetProperty(key).Deserialize<T>();
        var order = Read<int[]>("order");
        var packed = Read<double[]>("packedY");
        var terminal = Read<float[]>("terminal");
        var recorded = Read<double[]>("recordedFlow");
        var enclosure = Read<int[]>("enclosure");
        a.Sweeps = 24;
        a.Omega = Read<float[]>("omega");
        t.AirStamp = Read<int>("airStamp");
        if (mode is not ("control" or "compare") || a.Width != 250 || a.Height != 250 ||
            a.FlowLimitQ != 40 || Read<double>("recordLimitQ") != 4 || Read<double>("pressureLimitPa") != 2000 ||
            !a.Pressure.SequenceEqual(a.Pn) || a.Ports.Length != 4 || !order.SequenceEqual(new[] {0,1,2,3}) ||
            !Read<int[]>("counts").SequenceEqual(new[] {4}) || !Read<int[]>("open").SequenceEqual(new[] {1,1,1,1}) ||
            !a.Y.Cast<double>().SequenceEqual(packed) || t.GrilleComponents.Distinct().Count() != 1)
            throw new InvalidDataException("B06 four-port frozen input required");
        void Evaluate(float[] p, double[] flow)
        {
            for (int g = 0; g < 4; g++)
            {
                flow[g] = a.F0[g];
                for (int h = 0; h < 4; h++) flow[g] += packed[4*g+h] * p[a.Ports[h]];
            }
        }
        Arm Control()
        {
            var r = DynamicGuardedSolve.RunAffine(a, t, _ => {}, Evaluate);
            if (!r.Final.Pressure.SequenceEqual(terminal) || !r.Final.InitialFlow.SequenceEqual(recorded))
                throw new InvalidDataException("Frozen B06 SOR control mismatch");
            return Report(r);
        }
        var solvers = new Dictionary<string,Func<Arm>> { ["control"] = Control };
        if (mode == "compare")
        {
            solvers["immediate"] = () => Report(DynamicGuardedSolve.RunImmediate(a, t, _ => {}, Evaluate));
            solvers["repair"] = () => GuardedPortBlock.VentRepair(a, order, enclosure);
        }
        var results = new Dictionary<string,object>();
        foreach (var (name, run) in solvers)
        {
            try
            {
                long initialMemory = GC.GetAllocatedBytesForCurrentThread();
                long initialStart = Stopwatch.GetTimestamp();
                var sample = run();
                double firstMs = Stopwatch.GetElapsedTime(initialStart).TotalMilliseconds;
                long firstBytes = GC.GetAllocatedBytesForCurrentThread() - initialMemory;
                var exact = new double[4];
                Evaluate(sample.Pressure, exact);
                if (!exact.SequenceEqual(sample.Flow) || exact.Any(f => !double.IsFinite(f) || Math.Abs(f) > 4*a.FPerQ))
                    throw new InvalidOperationException("B06 terminal flow guard");
                var elapsed = new double[3];
                var bytes = new long[3];
                if (mode == "compare")
                for (int j = 0; j < elapsed.Length; j++)
                {
                    long memory = GC.GetAllocatedBytesForCurrentThread();
                    long start = Stopwatch.GetTimestamp();
                    var next = run();
                    elapsed[j] = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
                    bytes[j] = GC.GetAllocatedBytesForCurrentThread() - memory;
                    if (!sample.Pressure.SequenceEqual(next.Pressure) || !sample.Flow.SequenceEqual(next.Flow))
                        throw new InvalidDataException("Nonrepeatable " + name);
                }
                results[name] = new { sample.Pressure, sample.Flow, sample.Work, sample.Frames,
                    sample.Updates, sample.InitialResidual, sample.FinalResidual,
                    elapsedMs = mode == "control" ? firstMs : elapsed.Order().ElementAt(1),
                    allocatedBytes = mode == "control" ? firstBytes : bytes.Order().ElementAt(1) };
            }
            catch (InvalidOperationException e) when (name != "control")
            {
                results[name] = new { rejection = e.Message };
            }
        }
        File.WriteAllText(output, JsonSerializer.Serialize(results,
            new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase }));
        return 0;
    }
}
