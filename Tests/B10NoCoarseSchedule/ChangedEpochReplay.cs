using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;
using Block = AtmosphereOverhaul.Simulation.GuardedPortBlock;

internal static class ChangedEpochReplay
{
    private static readonly int[] Ends = { 4, 8, 12, 16, 20, 23, 24 };

    private sealed class TrialResult
    {
        internal object Report;
        internal float[][] Pressure;
        internal double[][] Flow;
        internal bool[] CoarseSkipped;
        internal long[] Epochs;
    }

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }

    private static T[] Field<T>(JsonElement data, string key) => data.GetProperty(key).Deserialize<T[]>();
    private static bool BitwiseEqual<T>(T[] a, T[] b) where T : unmanaged
        => MemoryMarshal.AsBytes(a.AsSpan()).SequenceEqual(MemoryMarshal.AsBytes(b.AsSpan()));

    private static object InteriorTrial(string arm, bool feedback, DynamicOperatorEpoch.Topology topology,
        Func<int, float[], double[], int, Action<float[], double[]>, Block.Input> inputFor,
        float[] pressure, double[] flow, Action<float[], double[]> evaluate, Action<int> refresh)
    {
        var epoch = new DynamicOperatorEpoch();
        var summaries = new List<object>();
        Block.Input previous = null;
        var cache = new Block.InteriorCache(boundary:true);
        int guardedSweeps = 0, staleRejections = 0, unobservedRejections = 0, evaluations = 0;
        int? rejectedAt = null;
        string rejection = null;

        for (int i = 0; i < Ends.Length; i++)
        {
            int last = Ends[i], count = last - (i == 0 ? 0 : Ends[i-1]);
            void CountEvaluation(float[] p, double[] f)
            {
                evaluations++;
                evaluate(p, f);
            }

            try
            {
                var input = inputFor(i, pressure, flow, count, CountEvaluation);
                var beforePressure = (float[])pressure.Clone();
                var beforeFlow = (double[])flow.Clone();
                var priorLease = epoch.Current;
                var expected = DynamicOperatorEpoch.Change.None;
                if (previous == null)
                    expected = DynamicOperatorEpoch.Change.Initial;
                else
                {
                    if (!previous.X.SequenceEqual(input.X) || !previous.Z.SequenceEqual(input.Z) ||
                        !previous.Beta.SequenceEqual(input.Beta)) expected |= DynamicOperatorEpoch.Change.Atmosphere;
                    if (!previous.Rhs.SequenceEqual(input.Rhs)) expected |= DynamicOperatorEpoch.Change.Rhs;
                }

                void RequireRejection(string cause)
                {
                    int beforeEvaluations = evaluations;
                    try { Block.SolveInteriorWindow(input, epoch, priorLease, topology, count, cache: cache); }
                    catch (InvalidOperationException error) when (error.Message == "DynamicOperatorEpoch: " + cause)
                    {
                        Require(evaluations == beforeEvaluations && BitwiseEqual(input.Pressure, beforePressure) &&
                                BitwiseEqual(input.InitialFlow, beforeFlow), "interior stale attempt touched state");
                        return;
                    }
                    throw new InvalidOperationException("interior accepted " + cause);
                }

                bool changed = previous != null && expected != DynamicOperatorEpoch.Change.None;
                if (changed)
                {
                    RequireRejection("unobserved operator change");
                    unobservedRejections++;
                }
                var change = epoch.Observe(input, topology);
                Require(change == expected && (feedback || i == 0 || change == DynamicOperatorEpoch.Change.Atmosphere),
                        "interior observed unexpected change");
                if (changed)
                {
                    RequireRejection("stale lease");
                    staleRejections++;
                }

                long started = Stopwatch.GetTimestamp(), beforeBytes = GC.GetAllocatedBytesForCurrentThread();
                var coordinates = new List<bool>();
                var result = Block.SolveInteriorWindow(input, epoch, epoch.Current, topology, count, coordinates, cache);
                long allocatedBytes = GC.GetAllocatedBytesForCurrentThread() - beforeBytes;
                double elapsedMs = Stopwatch.GetElapsedTime(started).TotalMilliseconds;
                Require(cache.Builds == epoch.Current.Version, "interior factor build count");
                Require(BitwiseEqual(input.Pressure, beforePressure) && BitwiseEqual(input.InitialFlow, beforeFlow),
                        "interior changed detached inputs");
                var exact = new double[flow.Length];
                evaluate(result.Pressure, exact);
                Require(BitwiseEqual(exact, result.Flow), "interior exact accepted flow mismatch");
                Require(result.Frames.Count == count && result.Frames.All(f =>
                        double.IsFinite(f.MaxPressurePa) && f.MaxPressurePa <= input.PressureLimitPa &&
                        double.IsFinite(f.MaxFlowQ) && f.MaxFlowQ <= input.FlowLimitQ &&
                        !f.BlockSkippedEnergy && !f.CoarseSkippedEnergy && f.CoarseRows == null &&
                        (f.ResidualGuardUsed
                            ? double.IsFinite(f.BlockResidualAfter) && double.IsFinite(f.BlockResidualLimit) &&
                                f.BlockResidualAfter <= f.BlockResidualLimit
                            : double.IsFinite(f.EnergyUpper) && f.EnergyUpper <= 0)), "interior stored sweep guards");
                Require(double.IsFinite(result.InitialMaxPa) && result.InitialMaxPa <= input.PressureLimitPa &&
                        double.IsFinite(result.InitialMaxQ) && result.InitialMaxQ <= input.FlowLimitQ,
                        "interior entry envelope");

                previous = input;
                pressure = result.Pressure;
                flow = result.Flow;
                guardedSweeps += count;
                summaries.Add(new { last, epoch = epoch.Current.Version, change = (int)change,
                    pressureOut = pressure, flowOut = flow, result.InitialResidual, result.FinalResidual,
                    elapsedMs, allocatedBytes, result.InitialMaxPa, result.InitialMaxQ,
                    frames = result.Frames.Select((f,k) => new {
                        coordinate = coordinates[k],
                        f.MaxPressurePa, f.MaxFlowQ, f.ResidualGuardUsed,
                        energyUpper = f.ResidualGuardUsed ? (double?)null : f.EnergyUpper,
                        residualAfter = f.ResidualGuardUsed ? f.BlockResidualAfter : (double?)null,
                        residualLimit = f.ResidualGuardUsed ? f.BlockResidualLimit : (double?)null
                    }).ToArray() });
                if (feedback)
                {
                    Console.WriteLine(JsonSerializer.Serialize(pressure));
                    if (i + 1 < Ends.Length) refresh(i + 1);
                }
            }
            catch (InvalidOperationException error)
            {
                rejectedAt = last;
                rejection = error.Message;
                break;
            }
        }
        return new { label = arm, windows = summaries, guardedSweeps, staleRejections, unobservedRejections,
            evaluations, rejectedAt, rejection };
    }

    private static object CompareTrial(string method, string arm, Block.Input source,
        DynamicOperatorEpoch.Topology topology, Action<float[], double[]> evaluate,
        Action<int, DynamicGuardedSolve.Update> refresh)
    {
        bool direct = method == "direct", feedback = arm != "archived";
        var entryPressure = (float[])source.Pressure.Clone();
        var entryFlow = (double[])source.InitialFlow.Clone();
        var owner = new DynamicOperatorEpoch();
        owner.Observe(source, topology);
        var checkpoints = new List<float[]>();
        var costs = new List<(double Ms, long Bytes, int Evaluations)>();
        int evaluations = 0, beforeEvaluations = 0;
        long started = Stopwatch.GetTimestamp(), beforeBytes = GC.GetAllocatedBytesForCurrentThread();
        void CaptureCost() => costs.Add((Stopwatch.GetElapsedTime(started).TotalMilliseconds,
            GC.GetAllocatedBytesForCurrentThread() - beforeBytes, evaluations - beforeEvaluations));

        void Update(DynamicGuardedSolve.Update u)
        {
            CaptureCost();
            int ordinal = checkpoints.Count;
            Require(ordinal < Ends.Length - 1 && u.IsFinal == (ordinal == Ends.Length - 2) &&
                    u.CompletedSweeps == (direct ? Ends[ordinal] : ordinal + 1), "comparison callback cadence");
            float[] pressure = u.CopyPressure();
            checkpoints.Add(pressure);
            if (feedback) Console.WriteLine(JsonSerializer.Serialize(pressure));
            refresh(ordinal + 1, u);
            beforeEvaluations = evaluations;
            beforeBytes = GC.GetAllocatedBytesForCurrentThread();
            started = Stopwatch.GetTimestamp();
        }

        void Evaluate(float[] p, double[] f)
        {
            evaluations++;
            evaluate(p, f);
        }

        DynamicGuardedSolve.Result result = null;
        string rejection = null;
        try { result = LocalComparison.Solve(method, source, topology, Update, Evaluate); }
        catch (InvalidOperationException error) { rejection = error.Message; }
        CaptureCost();
        owner.RequireCurrent(owner.Current, source, topology);
        Require(BitwiseEqual(entryPressure, source.Pressure) && BitwiseEqual(entryFlow, source.InitialFlow),
                "comparison changed detached seed");
        var summaries = new List<object>();
        if (result == null)
        {
            for (int i = 0; i < checkpoints.Count; i++)
            {
                var flow = new double[source.Ports.Length];
                evaluate(checkpoints[i], flow);
                summaries.Add(new { last = Ends[i], pressureOut = checkpoints[i], flowOut = flow,
                    elapsedMs = costs[i].Ms, allocatedBytes = costs[i].Bytes, evaluations = costs[i].Evaluations });
            }
            return new { label = arm, method, windows = summaries, evaluations, rejection,
                rejectedAt = Ends[checkpoints.Count], rejectedMs = costs[^1].Ms, rejectedBytes = costs[^1].Bytes };
        }

        Require(checkpoints.Count == Ends.Length - 1 && result.Windows.Count == Ends.Length &&
                result.Transitions.Count == Ends.Length - 1 && result.Final.Sweeps == (direct ? 24 : 7),
                "comparison schedule coverage");
        for (int i = 0; i < result.Windows.Count; i++)
        {
            var window = result.Windows[i];
            var solved = window.Solve;
            bool last = i == result.Windows.Count - 1;
            Require(BitwiseEqual(solved.Pressure, last ? result.Final.Pressure : checkpoints[i]),
                    "comparison accepted pressure continuity");
            var flow = new double[source.Ports.Length];
            evaluate(solved.Pressure, flow);
            Require(BitwiseEqual(solved.Flow, flow), "comparison accepted flow mismatch");
            if (!last)
            {
                var transition = result.Transitions[i];
                Require(transition.BeforeEpoch == window.Epoch && transition.AfterEpoch == result.Windows[i+1].Epoch &&
                        transition.CompletedSweeps == window.LastSweep, "comparison transition receipt");
            }
            bool coarse = !direct && Ends[i] is 8 or 16 or 24;
            Require(solved.Frames.Count == (direct ? Ends[i] - (i == 0 ? 0 : Ends[i-1]) : 1) &&
                    solved.Frames.Count(f => f.CoarseRows != null) == (coarse ? 1 : 0), "comparison frame cadence");
            foreach (var f in solved.Frames)
            {
                Require(double.IsFinite(f.MaxPressurePa) && f.MaxPressurePa <= source.PressureLimitPa &&
                        double.IsFinite(f.MaxFlowQ) && f.MaxFlowQ <= source.FlowLimitQ && !f.BlockSkippedEnergy &&
                        (f.ResidualGuardUsed
                            ? double.IsFinite(f.BlockResidualAfter) && f.BlockResidualAfter <= f.BlockResidualLimit
                            : double.IsFinite(f.EnergyUpper) && f.EnergyUpper <= 0), "comparison stored block guard");
                if (f.CoarseRows != null && !f.CoarseSkippedEnergy)
                    Require(f.ResidualGuardUsed
                        ? double.IsFinite(f.CoarseResidualAfter) && f.CoarseResidualAfter <= f.CoarseResidualLimit
                        : double.IsFinite(f.CoarseEnergyUpper) && f.CoarseEnergyUpper <= 0, "comparison stored coarse guard");
            }
            summaries.Add(new { last = Ends[i], epoch = window.Epoch,
                change = (int)(i == 0 ? DynamicOperatorEpoch.Change.Initial : result.Transitions[i-1].Change),
                pressureOut = solved.Pressure, flowOut = solved.Flow, solved.InitialResidual, solved.FinalResidual,
                elapsedMs = costs[i].Ms, allocatedBytes = costs[i].Bytes, evaluations = costs[i].Evaluations,
                window.FirstSweep, window.LastSweep, window.FactorBuilds, window.KrylovSteps, window.ExteriorPairs,
                window.InteriorNonzeros, window.InteriorWork, solved.InitialMaxPa, solved.InitialMaxQ,
                frames = solved.Frames.Select(f => new {
                    f.MaxPressurePa, f.MaxFlowQ, f.ResidualGuardUsed, coordinate = f.InteriorCoordinate,
                    energyUpper = f.ResidualGuardUsed ? (double?)null : f.EnergyUpper,
                    residualAfter = f.ResidualGuardUsed ? f.BlockResidualAfter : (double?)null,
                    residualLimit = f.ResidualGuardUsed ? f.BlockResidualLimit : (double?)null,
                    coarse = f.CoarseRows != null, f.CoarseSkippedEnergy,
                    coarseEnergyUpper = f.CoarseRows == null || f.ResidualGuardUsed || f.CoarseSkippedEnergy
                        ? (double?)null : f.CoarseEnergyUpper,
                    coarseRejectedUpper = f.CoarseSkippedEnergy ? f.CoarseSkippedEnergyUpper : (double?)null,
                    coarseResidualAfter = f.CoarseRows != null && f.ResidualGuardUsed ? f.CoarseResidualAfter : (double?)null,
                    coarseResidualLimit = f.CoarseRows != null && f.ResidualGuardUsed ? f.CoarseResidualLimit : (double?)null,
                    coarseWitness = f.CoarseRows == null ? null : new {
                        rows = f.CoarseRows, shift = f.CoarseShift, ports = f.CoarsePorts, flow = f.CoarseFlow,
                        portAfter = f.After,
                        energyUpper = f.ResidualGuardUsed || f.CoarseSkippedEnergy ? (double?)null : f.CoarseEnergyUpper
                    }
                }).ToArray() });
        }
        Require(BitwiseEqual(result.Final.InitialFlow, result.Windows[^1].Solve.Flow), "comparison final affine flow");
        if (feedback) Console.WriteLine(JsonSerializer.Serialize(result.Final.Pressure));
        return new { label = arm, method, windows = summaries, evaluations, rejection, rejectedAt = (int?)null,
            guardedSweeps = result.Final.Sweeps, result.FinalEpoch, result.FactorBuilds, result.KrylovSteps,
            result.FullProducts, result.GridSolves, result.ProjectionProducts, result.InteriorNonzeros, result.InteriorWork,
            result.ExteriorPairs };
    }

    internal static int Run(string path, string output, bool feedback = false, string arm = "balanced36Sor7",
        string method = null)
    {
        using var document = JsonDocument.Parse(File.ReadAllBytes(path));
        var raw = document.RootElement;
        var windows = raw.GetProperty("windows").EnumerateArray().ToArray();
        var groups = raw.GetProperty("groups").Deserialize<int[][]>();
        var ports = Field<int>(raw, "portCells");
        Require(raw.GetProperty("schema").GetString() == "ao.b10.changed-epoch-replay.v1" &&
                windows.Select(w => w.GetProperty("last").GetInt32()).SequenceEqual(Ends) &&
                windows.Select(w => w.GetProperty("epoch").GetInt32()).SequenceEqual(Enumerable.Range(1, 7)) &&
                ports.SequenceEqual(new[] { 2578, 2585 }) && groups.Length > 0, "B06 replay shape");

        var x = windows.Select(w => Field<float>(w, "x")).ToArray();
        var z = windows.Select(w => Field<float>(w, "z")).ToArray();
        var beta = windows.Select(w => Field<float>(w, "beta")).ToArray();
        var rhs = windows.Select(w => Field<float>(w, "rhs")).ToArray();
        var nativeIn = windows.Select(w => Field<float>(w, "pressureIn")).ToArray();
        var nativeOut = windows.Select(w => Field<float>(w, "pressureOut")).ToArray();
        var nativeFlow = windows.Select(w => Field<double>(w, "flowOut")).ToArray();
        var initialFlow = Field<double>(windows[0], "flowIn");
        var mask = Field<float>(raw, "mask");
        var alpha = Field<float>(raw, "alpha");
        var pn = Field<float>(raw, "pn");
        var omega = Field<float>(raw, "omega");
        var f0 = Field<double>(raw, "f0");
        var packed = Field<double>(raw, "packedY");
        var y = new double[,] { { packed[0], packed[1] }, { packed[2], packed[3] } };
        var topology = new DynamicOperatorEpoch.Topology {
            AirStamp = raw.GetProperty("airStamp").GetInt32(),
            DuctPrepareSerial = raw.GetProperty("generation").GetInt64(),
            GrilleOpen = Field<int>(raw, "open").Select(v => v == 1).ToArray(),
            GrilleComponents = Field<int>(raw, "components")
        };

        void Evaluate(float[] p, double[] f)
        {
            for (int g = 0; g < ports.Length; g++)
            {
                f[g] = f0[g];
                for (int h = 0; h < ports.Length; h++) f[g] += y[g,h] * p[ports[h]];
            }
        }

        Block.Input Input(int i, float[] p, double[] flow, int sweeps, int[][] support, Action<float[], double[]> evaluate)
            => new() {
                Width = raw.GetProperty("width").GetInt32(), Height = raw.GetProperty("height").GetInt32(),
                PaPerUnit = raw.GetProperty("paPerUnit").GetDouble(), FPerQ = raw.GetProperty("fPerQ").GetDouble(),
                PressureLimitPa = raw.GetProperty("pressureLimitPa").GetDouble(),
                FlowLimitQ = raw.GetProperty("flowLimitQ").GetDouble(),
                Pressure = p, InitialFlow = flow, Mask = mask, Alpha = alpha, Pn = pn, Omega = omega,
                X = x[i], Z = z[i], Beta = beta[i], Rhs = rhs[i], Ports = ports, Y = y, F0 = f0,
                Sweeps = sweeps, CoarseGroups = support, CertifyCombinedDominance = true, Evaluate = evaluate
            };

        int updates = 0;
        var baselineTimer = Stopwatch.StartNew();
        var baseline = DynamicGuardedSolve.RunAffine(Input(0, nativeIn[0], initialFlow, 24, groups, null), topology, u => {
            Require(u.CompletedSweeps == Ends[updates] && u.CopyPressure().SequenceEqual(nativeIn[updates+1]),
                    "SOR24 pressure diverged before an observed change");
            updates++;
            Array.Copy(x[updates], u.X, u.X.Length);
            Array.Copy(z[updates], u.Z, u.Z.Length);
            Array.Copy(beta[updates], u.Beta, u.Beta.Length);
            Array.Copy(rhs[updates], u.Rhs, u.Rhs.Length);
        }, Evaluate);
        baselineTimer.Stop();
        Require(updates == 6 && baseline.FinalEpoch == 7 &&
                baseline.Transitions.All(t => t.Change == DynamicOperatorEpoch.Change.Atmosphere),
                "SOR24 changed-epoch cadence");
        for (int i = 0; i < windows.Length; i++)
        {
            var solution = baseline.Windows[i].Solve;
            Require(solution.Pressure.SequenceEqual(nativeOut[i]) && solution.Flow.SequenceEqual(nativeFlow[i]),
                    "SOR24 archived terminal state mismatch");
            Require(solution.Frames.Count(f => f.CoarseRows != null && !f.CoarseSkippedEnergy) ==
                    (Ends[i] is 8 or 16 or 24 ? 1 : 0), "SOR24 archived coarse correction mismatch");
        }

        // Start a detached control from the first recorded post-choke operator.
        // No archived update is imposed after this checkpoint.
        bool resumed = feedback && (arm is "resumed36Sor7" or "resumedInterior" or "resumed");
        if(resumed)
        {
            x[0]=x[1]; z[0]=z[1]; beta[0]=beta[1]; rhs[0]=rhs[1];
            nativeIn[0]=nativeIn[1]; initialFlow=nativeFlow[0];
        }

        void RefreshRows(int i)
        {
            using var update = JsonDocument.Parse(Console.ReadLine());
            var next = update.RootElement;
            x[i] = Field<float>(next, "x");
            z[i] = Field<float>(next, "z");
            beta[i] = Field<float>(next, "beta");
            rhs[i] = Field<float>(next, "rhs");
        }

        if (method != null || arm is "interior" or "resumedInterior")
        {
            object trial;
            if (method == null)
                trial = InteriorTrial(arm, feedback, topology, (i,p,f,count,eval) => Input(i,p,f,count,groups,eval),
                    nativeIn[0], initialFlow, Evaluate, RefreshRows);
            else
            {
                Require((method is "full" or "direct" or "local") && (arm is "archived" or "cold" or "resumed"),
                        "unknown comparison method or start");
                trial = CompareTrial(method, arm, Input(0, nativeIn[0], initialFlow, 24, groups, null), topology,
                    Evaluate, (i, u) => {
                        if (feedback) RefreshRows(i);
                        x[i].CopyTo(u.X, 0);
                        z[i].CopyTo(u.Z, 0);
                        beta[i].CopyTo(u.Beta, 0);
                        rhs[i].CopyTo(u.Rhs, 0);
                    });
            }
            File.WriteAllText(output, JsonSerializer.Serialize(new {
                runId = raw.GetProperty("runId").GetString(), archiveSha = raw.GetProperty("archiveSha").GetString(),
                baselineMatches = true, trial
            }));
            return 0;
        }

        TrialResult Trial(string label, int[] steps, bool shorten, bool balance = false, bool reuseScratch = false,
            bool pcg = false)
        {
            var versions = new List<long>();
            var summaries = new List<object>();
            var pressures = new List<float[]>();
            var flows = new List<double[]>();
            var coarseSkips = new List<bool>();
            var epoch = new DynamicOperatorEpoch();
            GridOnlyGmres factor = null;
            GridOnlyGmres.Scratch sharedScratch = reuseScratch ? new GridOnlyGmres.Scratch(mask.Length) : null;
            float[] p = nativeIn[0];
            double[] flow = initialFlow;
            int staleRejections = 0, built = 0, sweeps = 0;
            int issuedKrylovSteps = 0;
            var coarseAt = new List<int>();
            var timer = Stopwatch.StartNew();
            string rejection = null;
            try
            {
                for (int i = 0; i < windows.Length; i++)
                {
                    int last = Ends[i];
                    bool coarse = last == 8 || last == 16 || last == 24;
                    var input = Input(i, p, flow, 24, groups, Evaluate);
                    var change = epoch.Observe(input, topology);
                    Require((feedback && i > 0 && change == DynamicOperatorEpoch.Change.None) || change == (i == 0 ? DynamicOperatorEpoch.Change.Initial : DynamicOperatorEpoch.Change.Atmosphere),
                            "candidate observed unexpected change");
                    if (factor != null && change != DynamicOperatorEpoch.Change.None)
                    {
                        try { factor.Correct(input, topology, 1); }
                        catch (InvalidOperationException error) when (error.Message.Contains("stale lease", StringComparison.Ordinal))
                        { staleRejections++; }
                        Require(staleRejections == built && ReferenceEquals(p, input.Pressure) && ReferenceEquals(flow, input.InitialFlow),
                                "stale factor changed the input or failed to reject");
                        factor = null;
                    }
                    if (steps[i] > 0)
                    {
                        if (factor == null)
                        {
                            factor = GridOnlyGmres.Create(input, epoch, epoch.Current, topology,
                                balance, reusableScratch: sharedScratch, pcg: pcg);
                            built++;
                        }
                        var correction = factor.Correct(input, topology, steps[i]);
                        if (correction.Checkpoints.Count > 0)
                            issuedKrylovSteps += correction.Checkpoints[^1].KrylovSteps;
                    }
                    int count = shorten && steps[i] > 0 ? 1 : last - (i == 0 ? 0 : Ends[i-1]);
                    var guard = Input(i, input.Pressure, input.InitialFlow, count, coarse ? groups : null, Evaluate);
                    var solved = Block.SolveAffine(guard);
                    epoch.RequireCurrent(epoch.Current, input, topology);
                    Require(solved.Frames.Count == count && solved.Frames.Count(f => f.CoarseRows != null) == (coarse ? 1 : 0),
                            "candidate guarded sweep/coarse cadence");
                    sweeps += count;
                    if (coarse) coarseAt.Add(last);
                    p = solved.Pressure;
                    flow = solved.Flow;
                    pressures.Add((float[])p.Clone());
                    flows.Add((double[])flow.Clone());
                    coarseSkips.Add(coarse && solved.Frames[count-1].CoarseSkippedEnergy);
                    if (feedback)
                    {
                        Console.WriteLine(JsonSerializer.Serialize(p));
                        if (i + 1 < windows.Length)
                        {
                            using var update = JsonDocument.Parse(Console.ReadLine());
                            var next = update.RootElement;
                            x[i+1] = Field<float>(next, "x");
                            z[i+1] = Field<float>(next, "z");
                            beta[i+1] = Field<float>(next, "beta");
                            rhs[i+1] = Field<float>(next, "rhs");
                        }
                    }
                    versions.Add(epoch.Current.Version);
                    summaries.Add(new { last, epoch=epoch.Current.Version, pressureOut=p, flowOut=flow,
                        coarseSkipped=coarse && solved.Frames[count-1].CoarseSkippedEnergy });
                }
            }
            catch (InvalidOperationException error) { rejection = error.Message; }
            return new TrialResult {
                Report = new { label, windows=summaries, elapsedMs=timer.Elapsed.TotalMilliseconds, issuedKrylovSteps,
                    built, staleRejections, guardedSweeps=sweeps, coarseAt, rejection, scratchReuse = reuseScratch },
                Epochs=versions.ToArray(), Pressure = pressures.ToArray(), Flow = flows.ToArray(), CoarseSkipped = coarseSkips.ToArray()
            };
        }

        object VerifyImmediate(TrialResult expected)
        {
            var seed=Input(0,nativeIn[0],initialFlow,24,groups,null);
            var original=(float[])seed.Pressure.Clone();
            int calls=0;
            void Refresh(DynamicGuardedSolve.Update u)
            {
                Require(u.CompletedSweeps==calls+1 && u.IsFinal==(calls==5) &&
                    BitwiseEqual(u.CopyPressure(),expected.Pressure[calls]),"immediate callback mismatch");
                calls++;
                x[calls].CopyTo(u.X,0);
                z[calls].CopyTo(u.Z,0);
                beta[calls].CopyTo(u.Beta,0);
                rhs[calls].CopyTo(u.Rhs,0);
            }
            var actual=DynamicGuardedSolve.RunImmediate(seed,topology,Refresh,Evaluate);
            Require(calls==6 && actual.Windows.Count==7 && actual.Final.Sweeps==7 &&
                actual.KrylovSteps==36 && actual.FactorBuilds==actual.FinalEpoch && actual.FinalEpoch==expected.Epochs.Last() &&
                actual.FullProducts==50 && actual.GridSolves==43 && actual.ProjectionProducts==86,
                "immediate work receipt");
            calls=0;
            try
            {
                DynamicGuardedSolve.RunImmediate(seed,topology,Refresh,(p,f)=>{
                    Evaluate(p,f);
                    if(calls==1) f[0]=double.NaN;
                });
                throw new Exception("invalid evaluator returned a immediate result");
            }
            catch(InvalidOperationException ex) when(ex.Message.Contains("immediate affine flow mismatch"))
            {
                Require(calls==1 && BitwiseEqual(seed.Pressure,original),"bad evaluator advanced solve");
            }
            for(int i=0;i<7;i++)
            {
                var w=actual.Windows[i];
                var last=w.Solve.Frames.Last();
                Require(w.FirstSweep==i+1 && w.LastSweep==1+i && w.Epoch==expected.Epochs[i] &&
                    BitwiseEqual(w.Solve.Pressure,expected.Pressure[i]) &&
                    BitwiseEqual(w.Solve.Flow,expected.Flow[i]) &&
                    (last.CoarseRows!=null)==(i==1 || i==3 || i==6) &&
                    last.CoarseSkippedEnergy==expected.CoarseSkipped[i],"immediate window mismatch");
            }
            foreach(var fault in new[]{DynamicGuardedSolve.Fault.AfterUpdate,
                DynamicGuardedSolve.Fault.AfterWindow,DynamicGuardedSolve.Fault.BeforeReturn})
            {
                calls=0;
                try
                {
                    DynamicGuardedSolve.RunImmediate(seed,topology,Refresh,Evaluate,fault);
                    throw new Exception("failure returned a immediate result");
                }
                catch(InvalidOperationException ex) when(ex.Message.Contains("injected"))
                {
                    Require(calls==(fault==DynamicGuardedSolve.Fault.BeforeReturn?6:1) &&
                        BitwiseEqual(seed.Pressure,original),"failure escaped detached boundary");
                }
            }
            return new { actual.KrylovSteps, actual.FactorBuilds, actual.FullProducts, actual.GridSolves,
                actual.ProjectionProducts, actual.Final.Sweeps, actual.FinalEpoch,
                updates=actual.Transitions.Select(t=>t.CompletedSweeps),
                coarse=actual.Windows.Where(w=>w.Solve.Frames.Last().CoarseRows!=null).Select(w=>w.LastSweep) };
        }
        if (feedback)
        {
            var adaptive = arm switch {
                "control" => Trial(arm, new int[7], false),
                "balanced36Sor7" or "resumed36Sor7" => Trial(arm, new[] { 6, 6, 6, 6, 6, 3, 3 }, true, true),
                "predict36Sor10" => Trial(arm, new[] { 0, 6, 6, 6, 6, 6, 6 }, true, true),
                "pcg36Sor7" => Trial(arm, new[] { 6, 6, 6, 6, 6, 3, 3 }, true, true, true, true),
                "pcg36Sor10" => Trial(arm, new[] { 0, 6, 6, 6, 6, 6, 6 }, true, true, true, true),
                "pcg42Sor10" => Trial(arm, new[] { 0, 7, 7, 7, 7, 7, 7 }, true, true, true, true),
                _ => throw new ArgumentException("Unknown feedback schedule")
            };
            if(arm=="balanced36Sor7" || resumed)
            {
                var report=JsonSerializer.SerializeToNode(adaptive.Report);
                report["integrated"]=JsonSerializer.SerializeToNode(VerifyImmediate(adaptive));
                adaptive.Report=report;
            }
            File.WriteAllText(output, JsonSerializer.Serialize(adaptive.Report));
            return 0;
        }
        var starter = Trial("starter36Sor24", new[] { 36, 0, 0, 0, 0, 0, 0 }, false);
        var window17 = Trial("windowGmres17Sor7", new[] { 3, 3, 3, 3, 3, 1, 1 }, true);
        var window36 = Trial("windowGmres36Sor7", new[] { 6, 6, 6, 6, 6, 3, 3 }, true);
        var balanced17 = Trial("balanced17Sor7", new[] { 3, 3, 3, 3, 3, 1, 1 }, true, true);
        var balanced36 = Trial("balanced36Sor7", new[] { 6, 6, 6, 6, 6, 3, 3 }, true, true);
        VerifyImmediate(balanced36);
        var balanced36Reuse = Trial("balanced36Sor7ScratchReuse", new[] { 6, 6, 6, 6, 6, 3, 3 }, true, true, true);
        Require(balanced36.Pressure.Length == Ends.Length && balanced36Reuse.Pressure.Length == Ends.Length &&
                balanced36.Flow.Length == Ends.Length && balanced36Reuse.Flow.Length == Ends.Length,
                "scratch reuse window count");
        for (int i = 0; i < Ends.Length; i++)
            Require(BitwiseEqual(balanced36.Pressure[i], balanced36Reuse.Pressure[i]) &&
                    BitwiseEqual(balanced36.Flow[i], balanced36Reuse.Flow[i]) &&
                    balanced36.CoarseSkipped[i] == balanced36Reuse.CoarseSkipped[i],
                    "scratch reuse changed a pressure, flow or coarse decision at window " + Ends[i]);
        var trials = new[] { starter.Report, window17.Report, window36.Report, balanced17.Report,
            balanced36.Report, balanced36Reuse.Report };
        File.WriteAllText(output, JsonSerializer.Serialize(new { runId=raw.GetProperty("runId").GetString(),
            archiveSha=raw.GetProperty("archiveSha").GetString(), baselineMatches=true, scratchReuseBitwiseEqual=true,
            baselineElapsedMs=baselineTimer.Elapsed.TotalMilliseconds, trials }));
        return 0;
    }
}
