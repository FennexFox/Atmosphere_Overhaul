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
        if (raw.TryGetProperty("boundedR14Full", out var stiff) && stiff.GetBoolean())
        {
#if AO_B10_BOUNDED
            if (!Read<bool>("interior") || !Read<bool>("mic") || a.Width != 250 || a.Height != 250 ||
                Read<double>("pressureLimitPa") != 16 || a.FlowLimitQ != 32 || Read<double>("recordLimitQ") != .05 ||
                !ports.SequenceEqual(new[] { 2346,2355,4846,7346 }) ||
                !topology.GrilleComponents.SequenceEqual(new[] { 0,0,0,0 }) || groups.Length == 0)
                throw new InvalidDataException("R14-C detached scope");
            a.PressureLimitPa = 16;
            a.Sweeps = 24;
            a.Omega = Read<float[]>("omega");
            return LocalComparison.Write(a,topology,.05,0,output,"mic",single:true);
#else
            throw new InvalidDataException("R14-C requires the bounded build");
#endif
        }
        if (raw.TryGetProperty("interior", out var interior) && interior.GetBoolean())
        {
            a.Sweeps = 24;
            a.Omega = Read<float[]>("omega");
            if (raw.TryGetProperty("mic", out var mic) && mic.GetBoolean())
                return LocalComparison.Write(a,topology,Read<double>("recordLimitQ"),0,output,"mic");
            if (raw.TryGetProperty("compareLocal", out var matched) && matched.GetBoolean())
                return LocalComparison.Write(a,topology,Read<double>("recordLimitQ"),
                    raw.TryGetProperty("r01SeedPa", out var comparisonSeed) ? comparisonSeed.GetInt32() : 0,output,
                    raw.TryGetProperty("memoryArm",out var arm) ? arm.GetString() : null);
            return GuardedPortBlock.InteriorReplay(a, Read<double>("recordLimitQ"), output, topology,
                raw.TryGetProperty("r01SeedPa", out var r01) ? r01.GetInt32() : 0);
        }
        if (raw.TryGetProperty("ventB06", out var vent))
            return VentReplay.Run(a, topology, raw, vent.GetString(), output);
        if (raw.TryGetProperty("r01SeedPa", out var seed))
            return SeedReplay.Run(a, topology, raw, seed.GetInt32(), output);
        if ((raw.TryGetProperty("nominalR10", out var nominal) && nominal.GetBoolean()) ||
            (raw.TryGetProperty("transitionB04", out var transition) && transition.GetBoolean()))
        {
            // Match the archived SOR terminal on the same frozen rows before comparing Immediate.
            a.Omega = Read<float[]>("omega");
            a.Sweeps = 24;
            void Evaluate(float[] p, double[] flow)
            {
                for (int g = 0; g < ports.Length; g++)
                {
                    flow[g] = a.F0[g];
                    for (int h = 0; h < ports.Length; h++) flow[g] += y[g,h] * p[ports[h]];
                }
            }
            var control = DynamicGuardedSolve.RunAffine(a, topology, _ => {}, Evaluate);
            if (!control.Final.Pressure.SequenceEqual(Read<float[]>("terminal")) ||
                !control.Final.InitialFlow.SequenceEqual(Read<double[]>("recordedFlow")))
                throw new InvalidDataException("Frozen SOR control mismatch");
            var candidate = DynamicGuardedSolve.RunImmediate(a, topology, _ => {}, Evaluate);
            var frames = candidate.Windows.Select(w => w.Solve.Frames.Single()).ToArray();
            File.WriteAllText(output, JsonSerializer.Serialize(new {
                candidate.Final.Pressure, candidate.Final.InitialFlow, candidate.FinalEpoch,
                candidate.FactorBuilds, candidate.KrylovSteps, candidate.FullProducts,
                candidate.GridSolves, candidate.ProjectionProducts, candidate.Final.Sweeps,
                frames = frames.Select(f => new { f.MaxPressurePa, f.MaxFlowQ, f.CoarseSkippedEnergy,
                    scheduled = f.CoarseShift != null, f.ResidualGuardUsed,
                    upper = f.CoarseShift == null || f.ResidualGuardUsed ? 0d :
                        f.CoarseSkippedEnergy ? f.CoarseSkippedEnergyUpper : f.CoarseEnergyUpper,
                    residualAfter = f.CoarseShift != null && f.ResidualGuardUsed ? (double?)f.CoarseResidualAfter : null,
                    residualLimit = f.CoarseShift != null && f.ResidualGuardUsed ? (double?)f.CoarseResidualLimit : null })
            }));
            return 0;
        }
        var initial = a.Pressure;
        var initialFlow = a.InitialFlow;
        var epoch = new DynamicOperatorEpoch();
        GuardedPortBlock.RequireAffineResourceBudget(a);
        epoch.Observe(a, topology);
        if (raw.TryGetProperty("compareKrylov", out var compare) && compare.GetBoolean())
            return Compare(a, topology, epoch, output);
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
        object distributed = null, predictor = null, pcg42 = null;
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
            object Schedule(int[] counts, bool pcg=false)
            {
                a.Pressure = initial;
                a.InitialFlow = initialFlow;
                epoch.Observe(a, topology);
                var scratch = new GridOnlyGmres.Scratch(initial.Length);
                var solver = GridOnlyGmres.Create(a, epoch, epoch.Current, topology, reusableScratch:scratch,pcg:pcg);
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
            var expectedPressure=a.Pressure;
            var expectedFlow=a.InitialFlow;
            if (raw.TryGetProperty("breakEven",out var compare42) && compare42.GetBoolean())
                pcg42 = Schedule(new[] { 0, 7, 7, 7, 7, 7, 7 }, true);
            predictor = Schedule(new[] { 0, 6, 6, 6, 6, 6, 6 });
            a.Pressure=initial;
            a.InitialFlow=initialFlow;
            a.Sweeps=24;
            var evaluate=a.Evaluate;
            a.Evaluate=null;
            int updates=0;
            var integrated=DynamicGuardedSolve.RunImmediate(a,topology,u=>{
                if(u.CompletedSweeps!=1+updates || u.IsFinal!=(updates==5))
                    throw new InvalidDataException("Fixed immediate update cadence");
                updates++;
            },evaluate);
            if(updates!=6 || integrated.FactorBuilds!=1 || integrated.KrylovSteps!=36 ||
               integrated.FinalEpoch!=1 || integrated.Final.Sweeps!=7 || integrated.ProjectionProducts!=0 ||
               !integrated.Final.Pressure.SequenceEqual(expectedPressure) ||
               !integrated.Final.InitialFlow.SequenceEqual(expectedFlow))
                throw new InvalidDataException("Fixed immediate mismatch");
        }
        File.WriteAllText(output, JsonSerializer.Serialize(new { setupMs, solveMs, result, distributed, predictor, pcg42 },
            new JsonSerializerOptions { IncludeFields = true }));
        return 0;
    }

    // Match the existing checkpoint screens outside the timed section in Python.
    // Each observation includes a new factor and workspace, even for a short solve.
    private static int Compare(GuardedPortBlock.Input a, DynamicOperatorEpoch.Topology topology,
        DynamicOperatorEpoch epoch, string output)
    {
        var initial = a.Pressure;
        var initialFlow = a.InitialFlow;
        var reports = new System.Collections.Generic.List<object>();
        foreach (int budget in new[] { 6, 12, 24, 36 })
        {
            const int samples = 5;
            int arms = budget > 12 ? 3 : 2;
            var times = new double[arms,samples];
            var bytes = new long[arms,samples];
            var setup = new double[arms,samples];
            var results = new GridOnlyGmres.Correction[arms];
            for (int round=-2; round<samples; round++)
            for (int order=0; order<arms; order++)
            {
                int arm=(round+2+order)%arms;
                a.Pressure=initial;
                a.InitialFlow=initialFlow;
                long memory=GC.GetAllocatedBytesForCurrentThread();
                long start=Stopwatch.GetTimestamp();
                var solver=GridOnlyGmres.Create(a,epoch,epoch.Current,topology,pcg:arm!=0);
                long built=Stopwatch.GetTimestamp();
                var result=solver.Correct(a,topology,budget,arm==2 ? budget : 12);
                long finish=Stopwatch.GetTimestamp();
                if (round<0) continue;
                bytes[arm,round]=GC.GetAllocatedBytesForCurrentThread()-memory;
                times[arm,round]=Stopwatch.GetElapsedTime(start,finish).TotalMilliseconds;
                setup[arm,round]=Stopwatch.GetElapsedTime(start,built).TotalMilliseconds;
                if (round>0 && (!result.Pressure.SequenceEqual(results[arm].Pressure) ||
                                !result.Flow.SequenceEqual(results[arm].Flow)))
                    throw new InvalidDataException("Nonrepeatable correction");
                results[arm]=result;
            }
            for (int arm=0;arm<arms;arm++)
            {
                var r=results[arm];
                var ids=Enumerable.Range(0,samples);
                reports.Add(new { method=arm==0?"gmres":arm==1?"pcg":"pcgContinuous", budget, r.Pressure, r.Flow,
                    steps=r.Checkpoints.LastOrDefault()?.KrylovSteps ?? 0, r.MatrixProducts,
                    r.PreconditionerApplications, r.ProjectionProducts,
                    ms=ids.Select(i=>times[arm,i]).Order().ElementAt(samples/2),
                    setupMs=ids.Select(i=>setup[arm,i]).Order().ElementAt(samples/2),
                    allocated=ids.Select(i=>bytes[arm,i]).Order().ElementAt(samples/2) });
            }
        }
        File.WriteAllText(output,JsonSerializer.Serialize(reports));
        return 0;
    }
}
