using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using AtmosphereOverhaul.Simulation;
using Block = AtmosphereOverhaul.Simulation.GuardedPortBlock;
using Schedule = AtmosphereOverhaul.Simulation.DynamicGuardedSolve;

// One authenticated input per process. Measure the solve through terminal flow
// validation, excluding file I/O, report assembly and the independent oracle.
internal static class LocalComparison
{
    internal sealed class Sample
    {
        public float[] Pressure;
        public double[] Flow;
        public object Work;
        public object[] Frames;
        public double ElapsedMs;
        public long AllocatedBytes;
        public long? PeakWorkingSetBytes;
        public string Rejection;
    }

    internal static Schedule.Result Solve(string method, Block.Input a, DynamicOperatorEpoch.Topology t,
        Action<Schedule.Update> update, Action<float[],double[]> evaluate, int seed = 0, bool capture = false)
    {
        var policy = seed switch {
            0 => Block.SeedPolicy.WorkingOnly,
            600 or 1600 => Block.SeedPolicy.InitialCoarse,
            4000 => Block.SeedPolicy.HighInitialCoarse,
            _ => throw new InvalidDataException("unsupported seed")
        };
        return method switch {
            "mic" => Schedule.RunAffine(a,t,update,evaluate,seedPolicy:policy,interiorMic:true),
            "full" => Schedule.RunImmediate(a,t,update,evaluate,entry:policy,captureInputs:capture),
            "direct" or "local" => Schedule.CompareLocal(a,t,update,evaluate,method == "direct",policy,capture),
            _ => throw new InvalidDataException("unsupported local comparison arm")
        };
    }

    private static void Require(bool ok, string reason)
    {
        if (!ok) throw new InvalidDataException(reason);
    }

    private static Sample Describe(string method, Block.Input a, Schedule.Result result)
    {
        var frames = new List<object>();
        void Add(Block.Frame f, int sweep, double peakPa = 0, double peakQ = 0)
        {
            Require(!f.BlockSkippedEnergy, "unexpected floor policy");
            bool skew = f.ResidualGuardUsed;
            if (f.CoarseRows != null)
            {
                if (skew) Require(f.CoarseResidualAfter <= f.CoarseResidualLimit, "raw coarse guard");
                else if (f.CoarseSkippedEnergy)
                    Require(f.CoarseRows.All(x => x[11] == x[12]) && f.Flow.SequenceEqual(f.CoarseFlow),
                        "discarded coarse proposal changed state");
                else Require(double.IsFinite(f.CoarseEnergyUpper) && f.CoarseEnergyUpper <= 0, "coarse guard");
            }
            frames.Add(new {
                sweep, maxPa = Math.Max(peakPa,f.MaxPressurePa), maxQ = Math.Max(peakQ,f.MaxFlowQ),
                coordinate = f.InteriorCoordinate, residualGuard = skew,
                energyUpper = skew ? (double?)null : f.EnergyUpper,
                residualAfter = skew ? f.BlockResidualAfter : (double?)null,
                residualLimit = skew ? f.BlockResidualLimit : (double?)null,
                coarse = f.CoarseRows != null, skippedCoarse = f.CoarseSkippedEnergy
            });
        }
        if (result.InteriorSeed != null) Add(result.InteriorSeed,0);
        int count = 0;
        foreach (var w in result.Windows)
        foreach (var f in w.Solve.Frames)
        {
            // The first window's entry observation belongs to the uncorrected seed.
            bool seed = result.InteriorSeed != null && w.FirstSweep == 1;
            Add(f,++count,seed ? 0 : w.Solve.InitialMaxPa,seed ? 0 : w.Solve.InitialMaxQ);
        }
        var ports = a.Ports.ToHashSet();
        int rows = 0;
        for (int z = 1; z < a.Height-1; z++)
        for (int x = 1; x < a.Width-1; x++)
        {
            int c = z*a.Width+x;
            if (a.Mask[c] > 0 && a.Beta[c] == 0 && !ports.Contains(c)) rows++;
        }
        Require(count == result.Final.Sweeps && result.FinalEpoch == 1 && result.FactorBuilds == 1
            && result.Windows.Count == 7 && result.Transitions.Count == 6, "frozen cadence");
        return new Sample { Pressure = result.Final.Pressure, Flow = result.Final.InitialFlow,
            Frames = frames.ToArray(), Work = new {
                sweeps = count, exteriorSweeps = count + result.ExteriorPairs,
                interiorRows = rows, ports = ports.Count,
                factorWork = result.InteriorWork, factorNonzeros = result.InteriorNonzeros,
                result.FactorBuilds, result.KrylovSteps, result.FullProducts, result.GridSolves,
#if AO_B10_BOUNDED
                result.BoundedRows, result.BoundedBuilds,
#endif
                result.ProjectionProducts, result.MicSteps, result.MicCapped, result.MicRows, result.MicReuses
            } };
    }

    internal static Dictionary<string,Sample> Measure(Block.Input a, DynamicOperatorEpoch.Topology t,
        double terminalQ, int seed, string only = null, bool single = false)
    {
        void Evaluate(float[] p, double[] f)
        {
            for (int i = 0; i < f.Length; i++)
            {
                f[i] = a.F0[i];
                for (int j = 0; j < f.Length; j++) f[i] += a.Y[i,j]*p[a.Ports[j]];
            }
        }
        var arms = only == "mic" ? new[] { "mic" } : new[] { "full","direct","local" };
        Require(only == null || arms.Contains(only),"unknown memory comparison arm");
        var samples = new Dictionary<string,Sample>();
        var ms = new double[3,3];
        var bytes = new long[3,3];
        // Warm each once, then rotate the order through three measured rounds.
        for (int round = -1; round < (single ? 0 : 3); round++)
        for (int slot = 0; slot < arms.Length; slot++)
        {
            int i = (slot + Math.Max(0,round)) % arms.Length;
            string method = arms[i];
            if (only != null && method != only) continue;
            if (round >= 0 && samples[method].Rejection != null) continue;
            long before = GC.GetAllocatedBytesForCurrentThread();
            long start = Stopwatch.GetTimestamp();
            Schedule.Result result;
            try
            {
                result = Solve(method,a,t,_ => {},Evaluate,seed);
                var exact = new double[a.Ports.Length];
                Evaluate(result.Final.Pressure,exact);
                Require(exact.SequenceEqual(result.Final.InitialFlow), "terminal raw flow");
                if (!exact.All(f => Math.Abs(f)/a.FPerQ <= terminalQ))
                    throw new InvalidOperationException("terminal flow guard");
            }
            catch (InvalidOperationException error) when (round < 0)
            {
                samples.Add(method,new Sample { Rejection = error.Message, ElapsedMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds,
                    AllocatedBytes = GC.GetAllocatedBytesForCurrentThread()-before });
                continue;
            }
            double elapsed = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
            long allocated = GC.GetAllocatedBytesForCurrentThread()-before;
            if (round < 0)
            {
                samples.Add(method,Describe(method,a,result));
                if (single)
                {
                    samples[method].ElapsedMs = elapsed;
                    samples[method].AllocatedBytes = allocated;
                }
            }
            else
            {
                Require(result.Final.Pressure.SequenceEqual(samples[method].Pressure) &&
                    result.Final.InitialFlow.SequenceEqual(samples[method].Flow),"nondeterministic comparison");
                ms[i,round] = elapsed;
                bytes[i,round] = allocated;
            }
        }
        for (int i = 0; i < arms.Length; i++)
        {
            if (only != null && arms[i] != only) continue;
            if (only != null) samples[only].PeakWorkingSetBytes = Process.GetCurrentProcess().PeakWorkingSet64;
            if (single || samples[arms[i]].Rejection != null) continue;
            samples[arms[i]].ElapsedMs = Enumerable.Range(0,3).Select(k => ms[i,k]).Order().ElementAt(1);
            samples[arms[i]].AllocatedBytes = Enumerable.Range(0,3).Select(k => bytes[i,k]).Order().ElementAt(1);
        }
        return samples;
    }

    internal static int Write(Block.Input a, DynamicOperatorEpoch.Topology t, double terminalQ, int seed, string path, string only = null, bool single = false)
    {
        var report = Measure(a,t,terminalQ,seed,only,single);
        File.WriteAllText(path, JsonSerializer.Serialize(only == "mic" ? (object)report[only] : report,new JsonSerializerOptions {
            IncludeFields = true, PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
            DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
        }));
        return 0;
    }
}
