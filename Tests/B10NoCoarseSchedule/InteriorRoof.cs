using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;
using Input = AtmosphereOverhaul.Simulation.GuardedPortBlock.Input;

internal static class InteriorRoof
{
    private const int Width = 250, BoundaryWidth = 64, BoundaryInset = 10, Sweeps = 4;
    private const float Alpha = (4f + .0003f) - 4f;
    private const float BoundaryAlpha = (16f + .0003f) - 16f;
    private const double WaveGrid = 1 << 22;

    internal static int Run()
    {
        bool constant = Check("constant", (_, _) => .1f);
        bool wave = Check("long-wave", RoofWave);
        return constant && wave ? 0 : 1;
    }

    internal static int Boundary()
    {
        foreach (bool boundary in new[] {false,true})
        {
            var a = Fixture(BoundaryWave,24,true,out int[] active);
            var t = Topology();
            var cache = new GuardedPortBlock.InteriorCache(boundary);
            var epoch = new DynamicOperatorEpoch();
            a.Evaluate = (p,f) => RawFlow(a.Ports,p).CopyTo(f,0);
            epoch.Observe(a,t);
            var trajectory = new List<object>();
            var timer = Stopwatch.StartNew();
            long allocated = GC.GetAllocatedBytesForCurrentThread();
            string rejection = null;
            try
            {
                foreach (int count in new[] {4,4,4,4,4,3,1})
                {
                    var window = cache.Run(a,epoch,epoch.Current,t,count,null);
                    a.Pressure = window.Pressure;
                    a.InitialFlow = window.Flow;
                    Need(RawFlow(a.Ports,a.Pressure).SequenceEqual(a.InitialFlow), "boundary affine flow");
                    trajectory.Add(new { count, cache.Rows, cache.Nonzeros, cache.Steps, cache.Reuses, cache.Capped,
                        error = active.Max(c => Math.Abs((double)a.Pressure[c]-a.Pn[c])),
                        residual = active.Max(c => Math.Abs(RightHandSide(a,c)-Applied(a,c,a.Pressure,a.InitialFlow))),
                        flowError = a.InitialFlow.Zip(RawFlow(a.Ports,a.Pn),(x,y) => Math.Abs(x-y)).Max() });
                }
            }
            catch (InvalidOperationException e) { rejection = e.Message; }
            timer.Stop();
            Console.WriteLine(JsonSerializer.Serialize(new { boundary, rejection, elapsed = timer.Elapsed.TotalMilliseconds,
                allocated = GC.GetAllocatedBytesForCurrentThread()-allocated, trajectory }));
        }
        return 0;
    }

    internal static int Compare()
    {
        Measure("constant", (_, _) => .1f);
        Measure("long-wave", RoofWave);
        Measure("strong-boundary", BoundaryWave, strongBoundary: true);
        return 0;
    }

    private static float RoofWave(int x, int z) => (float)(Math.Round(WaveGrid *
        .1 * (Math.Cos(4d * x / Width) + Math.Cos(6d * z / Width))) / WaveGrid);

    private static bool Core(int x, int z) => x >= BoundaryInset && x < BoundaryWidth - BoundaryInset &&
        z >= BoundaryInset && z < BoundaryWidth - BoundaryInset;

    private static float BoundaryWave(int x, int z)
    {
        const double grid = 1 << 20;
        double wave = .1 * (Math.Cos(4d * x / BoundaryWidth) + Math.Cos(6d * z / BoundaryWidth));
        return (float)(Math.Round(grid * (wave + (Core(x, z) ? .1 : -.1))) / grid);
    }

    private static void Measure(string name, Func<int, int, float> knownPressure, bool strongBoundary = false)
    {
        var a = Fixture(knownPressure, 24, strongBoundary, out int[] active);
        var topology = Topology();
        var epoch = new DynamicOperatorEpoch();
        epoch.Observe(a, topology);
        var lease = epoch.Current;
        var seed = (float[])a.Pressure.Clone();
        var knownFlow = RawFlow(a.Ports, a.Pn);
        var samples = LocalComparison.Measure(a, topology, a.FlowLimitQ, 0);
        epoch.RequireCurrent(lease, a, topology);
        Need(a.Sweeps == 24 && a.Evaluate == null && seed.SequenceEqual(a.Pressure) &&
            a.InitialFlow.SequenceEqual(RawFlow(a.Ports, seed)), "comparison changed the input");

        var arms = new Dictionary<string, object>();
        foreach (string key in new[] { "full", "direct", "local" })
        {
            Need(samples.TryGetValue(key, out var sample), "missing comparison arm " + key);
            if (sample.Rejection != null)
            {
                arms.Add(key, new { sample.Rejection, sample.ElapsedMs, sample.AllocatedBytes, sample.Work });
                continue;
            }
            var p = sample.Pressure;
            Need(p != null && p.Length == a.Pressure.Length && Enumerable.Range(0, p.Length).All(c =>
                float.IsFinite(p[c]) && (a.Mask[c] > 0 || p[c] == 0)), key + " invalid stored pressure");
            double[] storedFlow = RawFlow(a.Ports, p);
            Need(sample.Flow != null && storedFlow.SequenceEqual(sample.Flow), key + " raw flow mismatch");
            arms.Add(key, new {
                sample.ElapsedMs, sample.AllocatedBytes, sample.Work,
                storedResidual = active.Max(c => Math.Abs(RightHandSide(a, c) - Applied(a, c, p, storedFlow))),
                storedPressureError = active.Max(c => Math.Abs((double)p[c] - a.Pn[c])),
                rawFlow = storedFlow, rawFlowError = storedFlow.Zip(knownFlow, (actual, expected) => Math.Abs(actual - expected)).Max()
            });
        }

        int boundaryFaces = 0;
        double boundaryWeight = 0d, boundaryFlowAbs = 0d;
        foreach (int c in active)
        {
            BoundaryFace(c, c + 1, a.X[c]);
            BoundaryFace(c, c + a.Width, a.Z[c]);
        }
        Console.WriteLine(JsonSerializer.Serialize(new {
            name, width = a.Width, height = a.Height, sweeps = a.Sweeps, activeRows = active.Length,
            interiorRows = active.Count(c => a.Beta[c] == 0 && !a.Ports.Contains(c)),
            exteriorRows = active.Count(c => !Local(c)), exteriorPorts = a.Ports.Count(c => a.Beta[c] > 0),
            boundaryFaces, boundaryWeight, boundaryFlowAbs,
            initialResidual = active.Max(c => Math.Abs(RightHandSide(a, c) - Applied(a, c, seed, a.InitialFlow))),
            referenceRawFlow = knownFlow, arms
        }));

        bool Local(int c) => a.Beta[c] == 0 || a.Ports.Contains(c);

        void BoundaryFace(int c, int neighbour, float weight)
        {
            if (weight == 0 || Local(c) == Local(neighbour)) return;
            boundaryFaces++;
            boundaryWeight += weight;
            boundaryFlowAbs += weight * Math.Abs((double)a.Pn[c] - a.Pn[neighbour]);
        }
    }

    private static Input Fixture(Func<int, int, float> knownPressure, int sweeps, bool strongBoundary, out int[] active)
    {
        int width = strongBoundary ? BoundaryWidth : Width, size = width * width;
        var a = new Input {
            Width = width, Height = width, Sweeps = sweeps,
            Mask = new float[size], X = new float[size], Z = new float[size],
            Alpha = new float[size], Beta = new float[size], Pn = new float[size],
            Pressure = new float[size], Rhs = new float[size], Omega = new float[size],
            Ports = strongBoundary ? new[] { 16 * width + 10, 47 * width + 53, 25 * width + 9 }
                : new[] { 3 * width + 2, 3 * width + 4, 3 * width + 6 },
            Y = new double[,] { { .5, -.25, -.25 }, { -.25, .25, 0 }, { -.25, 0, .25 } },
            F0 = new double[3], PaPerUnit = 1, FPerQ = 1, CertifyCombinedDominance = true
        };
        Array.Fill(a.Omega, 1.65f);
        // Both roofs are connected. The larger roof contains solid posts and
        // unit faces. The smaller core has four-unit faces to the sky rows.
        for (int z = 1; z < width - 1; z++)
        for (int x = 1; x < width - 1; x++)
        {
            if (!strongBoundary && x % 5 == 1 && z % 5 == 1) continue;
            int c = z * width + x;
            a.Mask[c] = 1f;
            a.Alpha[c] = strongBoundary ? BoundaryAlpha : Alpha;
            if (strongBoundary && !Core(x, z)) a.Beta[c] = .25f;
            a.Pressure[c] = .15f;
            a.Pn[c] = knownPressure(x, z);
        }
        active = Enumerable.Range(0, size).Where(c => a.Mask[c] > 0).ToArray();
        foreach (int c in active)
        {
            a.X[c] = Face(c, c + 1);
            a.Z[c] = Face(c, c + width);
        }
        // Keep alpha*p in the storage term. The quantized wave and dyadic face
        // weights give exact binary32 forcing including beta and raw port flow.
        double[] knownFlow = RawFlow(a.Ports, a.Pn);
        foreach (int c in active)
        {
            double forcing = Applied(a, c, a.Pn, knownFlow, includeStorage: false);
            a.Rhs[c] = (float)forcing;
            Need(a.Rhs[c] == forcing && RightHandSide(a, c) == Applied(a, c, a.Pn, knownFlow),
                "manufactured pressure does not solve the represented row");
        }
        a.InitialFlow = RawFlow(a.Ports, a.Pressure);
        return a;

        float Face(int c, int neighbour) => a.Mask[neighbour] * (a.Beta[c] == a.Beta[neighbour] ? 1f : 4f);
    }

    private static DynamicOperatorEpoch.Topology Topology() => new DynamicOperatorEpoch.Topology {
        AirStamp = 1, DuctPrepareSerial = 1,
        GrilleComponents = new[] { 0, 0, 0 }, GrilleOpen = new[] { true, true, true }
    };

    private static bool Check(string name, Func<int, int, float> knownPressure)
    {
        var a = Fixture(knownPressure, Sweeps, strongBoundary: false, out int[] active);
        double[] knownFlow = RawFlow(a.Ports, a.Pn);
        var seed = (float[])a.Pressure.Clone();
        int observations = 0;
        a.Evaluate = (p, f) => { observations++; RawFlow(a.Ports, p).CopyTo(f, 0); };
        var topology = Topology();
        var epoch = new DynamicOperatorEpoch();
        epoch.Observe(a, topology);
        var coordinates = new List<bool>();
        long start = Stopwatch.GetTimestamp();
        GuardedPortBlock.Result result;
        try
        {
            var cache = new GuardedPortBlock.InteriorCache(boundary:true);
            result = cache.Run(a,epoch,epoch.Current,topology,Sweeps,coordinates);
            Need(cache.Nonzeros == 0 && cache.Steps > 0, "roof requires linear-storage solve");
        }
        catch (InvalidOperationException ex)
        {
            Console.WriteLine(JsonSerializer.Serialize(new {
                name, activeRows = active.Length, wallMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds,
                observations, rejection = ex.Message
            }));
            return false;
        }
        double wallMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
        Need(result.Frames.Count == Sweeps && coordinates.Count == Sweeps && observations > 0 && result.Frames.All(f =>
            !f.ResidualGuardUsed && double.IsFinite(f.EnergyUpper) && f.EnergyUpper <= 0 &&
            f.MaxPressurePa <= a.PressureLimitPa && f.MaxFlowQ <= a.FlowLimitQ), "working guard witness");
        Need(seed.SequenceEqual(a.Pressure) && a.InitialFlow.SequenceEqual(RawFlow(a.Ports, seed)), "caller state changed");
        Need(Enumerable.Range(0, a.Mask.Length).All(c => a.Mask[c] > 0 || result.Pressure[c] == 0), "fixed cell changed");
        double[] storedFlow = RawFlow(a.Ports, result.Pressure);
        Need(storedFlow.SequenceEqual(result.Flow) && storedFlow.SequenceEqual(result.Frames[^1].Flow), "raw flow mismatch");
        Console.WriteLine(JsonSerializer.Serialize(new {
            name, activeRows = active.Length, sweeps = Sweeps, wallMs, observations,
            initialResidual = active.Max(c => Math.Abs(RightHandSide(a, c) - Applied(a, c, seed, a.InitialFlow))),
            storedResidual = active.Max(c => Math.Abs(RightHandSide(a, c) - Applied(a, c, result.Pressure, storedFlow))),
            storedPressureError = active.Max(c => Math.Abs((double)result.Pressure[c] - a.Pn[c])),
            rawFlow = storedFlow, rawFlowError = storedFlow.Zip(knownFlow, (p, q) => Math.Abs(p - q)).Max(),
            workingPressureAbs = Math.Max(result.InitialMaxPa, result.Frames.Max(f => f.MaxPressurePa)) / a.PaPerUnit,
            workingRawFlowAbs = Math.Max(result.InitialMaxQ, result.Frames.Max(f => f.MaxFlowQ)) * a.FPerQ,
            energyUpper = result.Frames.Select(f => f.EnergyUpper), coordinates
        }));
        return true;
    }

    private static double RightHandSide(Input a, int cell) => a.Rhs[cell] + (double)a.Alpha[cell] * a.Pn[cell];

    private static double Applied(Input a, int c, float[] p, double[] flow, bool includeStorage = true)
    {
        int width = a.Width;
        float degree = a.X[c - 1] + a.X[c] + a.Z[c - width] + a.Z[c];
        double value = (double)(degree + (includeStorage ? a.Alpha[c] : 0f) + a.Beta[c]) * p[c]
            - (double)a.X[c - 1] * p[c - 1] - (double)a.X[c] * p[c + 1]
            - (double)a.Z[c - width] * p[c - width] - (double)a.Z[c] * p[c + width];
        for (int g = 0; g < a.Ports.Length; g++) if (a.Ports[g] == c) value += flow[g];
        return value;
    }

    private static double[] RawFlow(int[] ports, float[] p)
    {
        double left = p[ports[0]], a = p[ports[1]], b = p[ports[2]];
        return new[] { .25d * ((left - a) + (left - b)), .25d * (a - left), .25d * (b - left) };
    }

    private static void Need(bool condition, string reason)
    { if (!condition) throw new InvalidOperationException("Interior roof: " + reason); }
}
