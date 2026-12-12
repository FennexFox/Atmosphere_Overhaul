using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;

// The Python driver authenticates the original receipt and compacts open ports.
// This isolated runner only evaluates a frozen correction. It cannot Record.
internal static class GridReplay
{
    internal static int Run(string path, string output)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var raw = doc.RootElement;
        T Read<T>(string key) => raw.GetProperty(key).Deserialize<T>();
        var ports = Read<int[]>("ports");
        var rows = Read<double[][]>("response");
        var y = new double[ports.Length, ports.Length];
        for (int g = 0; g < ports.Length; g++)
            for (int h = 0; h < ports.Length; h++) y[g,h] = rows[g][h];
        var groups = Read<int[][]>("coarseGroups");
        var a = new GuardedPortBlock.Input {
            Width = Read<int>("width"), Height = Read<int>("height"), Mask = Read<float[]>("mask"),
            X = Read<float[]>("x"), Z = Read<float[]>("z"), Alpha = Read<float[]>("alpha"),
            Beta = Read<float[]>("beta"), Pn = Read<float[]>("pn"), Rhs = Read<float[]>("rhs"),
            Pressure = Read<float[]>("start"), Ports = ports, Y = y, F0 = Read<double[]>("offset"),
            CoarseGroups = groups.Length == 0 ? null : groups, InitialFlow = new double[ports.Length],
            PaPerUnit = Read<double>("paPerUnit"), FPerQ = Read<double>("fPerQ"),
            PressureLimitPa = 2000, FlowLimitQ = Read<double>("flowLimitQ"),
            CertifyCombinedDominance = true
        };
        for (int g = 0; g < ports.Length; g++)
        {
            a.InitialFlow[g] = a.F0[g];
            for (int h = 0; h < ports.Length; h++) a.InitialFlow[g] += y[g,h]*a.Pressure[ports[h]];
        }
        var topology = new DynamicOperatorEpoch.Topology {
            AirStamp = 1, DuctPrepareSerial = 1, GrilleComponents = Read<int[]>("components"),
            GrilleOpen = Enumerable.Repeat(true, ports.Length).ToArray()
        };
        var initial = a.Pressure;
        var initialFlow = a.InitialFlow;
        var epoch = new DynamicOperatorEpoch();
        GuardedPortBlock.RequireAffineResourceBudget(a);
        epoch.Observe(a, topology);
        var timer = Stopwatch.StartNew();
        var factor = GridOnlyGmres.Create(a, epoch, epoch.Current, topology);
        var setupMs = timer.Elapsed.TotalMilliseconds;
        timer.Restart();
        var result = factor.Correct(a, topology, Read<int>("budget"));
        var solveMs = timer.Elapsed.TotalMilliseconds;
        if (groups.Length > 0)
        {
            a.Pressure = initial;
            a.InitialFlow = initialFlow;
            var dense = GridOnlyGmres.Create(a, epoch, epoch.Current, topology, sparse:false)
                .Correct(a, topology, Read<int>("budget"));
            static bool Same<T>(T[] a, T[] b) where T : unmanaged =>
                MemoryMarshal.AsBytes(a.AsSpan()).SequenceEqual(MemoryMarshal.AsBytes(b.AsSpan()));
            if (!Same(result.Pressure, dense.Pressure) || !Same(result.Flow, dense.Flow))
                throw new InvalidDataException("Projection support changed the correction.");
        }
        object distributed = null, predictor = null;
        if (raw.TryGetProperty("omega", out var omega))
        {
            a.Pressure = initial;
            a.InitialFlow = initialFlow;
            a.Omega = omega.Deserialize<float[]>();
            a.Sweeps = 1;
            a.Evaluate = (pressure, flow) => {
                for (int g = 0; g < ports.Length; g++)
                {
                    flow[g] = a.F0[g];
                    for (int h = 0; h < ports.Length; h++) flow[g] += y[g,h]*pressure[ports[h]];
                }
            };
            object Schedule(int[] counts)
            {
                a.Pressure = initial;
                a.InitialFlow = initialFlow;
                epoch.Observe(a, topology);
                var scratch = new GridOnlyGmres.Scratch(initial.Length);
                var solver = GridOnlyGmres.Create(a, epoch, epoch.Current, topology, reusableScratch:scratch);
                int sweeps = 0, steps = 0;
                string rejection = null;
                timer.Restart();
                try
                {
                    foreach (int count in counts)
                    {
                        if (count > 0)
                        {
                            var correction = solver.Correct(a, topology, count);
                            steps += correction.Checkpoints.LastOrDefault()?.KrylovSteps ?? 0;
                        }
                        a.Sweeps = count == 0 ? 4 : 1;
                        var guarded = GuardedPortBlock.SolveAffine(a);
                        a.Pressure = guarded.Pressure;
                        a.InitialFlow = guarded.Flow;
                        sweeps += guarded.Frames.Count;
                    }
                }
                catch (InvalidOperationException error) { rejection = error.Message; }
                return new { sweeps, steps, rejection, pressure = a.Pressure, flow = a.InitialFlow,
                    elapsedMs = timer.Elapsed.TotalMilliseconds };
            }
            distributed = Schedule(new[] { 6, 6, 6, 6, 6, 3, 3 });
            predictor = Schedule(new[] { 0, 6, 6, 6, 6, 6, 6 });
        }
        File.WriteAllText(output, JsonSerializer.Serialize(new { setupMs, solveMs, result, distributed, predictor },
            new JsonSerializerOptions { IncludeFields = true }));
        return 0;
    }
}
