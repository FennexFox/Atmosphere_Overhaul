using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;
using Block = AtmosphereOverhaul.Simulation.GuardedPortBlock;

// Frozen first-solve comparison only. No Native state, Choke feedback or Record.
internal static class SeedReplay
{
    static void Need(bool ok, string message)
    {
        if (!ok) throw new InvalidDataException(message);
    }

    internal static int Run(Block.Input a, DynamicOperatorEpoch.Topology topology, JsonElement raw,
        int seed, string output)
    {
        if (raw.TryGetProperty("r02DetachedFourPort", out var r02) && r02.GetBoolean())
            return RunR02(a, topology, raw, seed, output);
        bool bounded = raw.TryGetProperty("boundedSeedComparison", out var comparison) && comparison.GetBoolean();
        bool high = seed == 4000;
        Need((seed is 600 or 1600 or 4000) && a.FlowLimitQ == (high ? 40 : 20) &&
             a.Ports.SequenceEqual(new[]{2578,2585}) && a.F0.All(v => v == 0), "R01 input");
        a.Sweeps = 24;
        a.Omega = raw.GetProperty("omega").Deserialize<float[]>();
        var start = a.Pressure;
        var flow = a.InitialFlow;
        var groups = a.CoarseGroups;
        void Evaluate(float[] p, double[] f)
        {
            for (int g=0; g<2; g++) f[g] = a.Y[g,0]*p[a.Ports[0]] + a.Y[g,1]*p[a.Ports[1]];
        }
        Block.RequireAffineResourceBudget(a);
        string rejection;
        try
        {
            Block.RequireAffineSeed(a,false);
            throw new InvalidDataException("Expected WorkingOnly rejection");
        }
        catch (Block.SeedEnvelopeException e)
        {
            Need(e.Quantity==(high ? Block.SeedQuantity.PressurePa : Block.SeedQuantity.FlowQ),
                "unexpected reason for entry rejection");
            rejection=e.Message;
        }

        // The first three independent evaluations are seed, coarse trial,
        // and verified initial iterate. Keep only the pre-SOR snapshot.
        float[] initialized = null;
        int calls = 0;
        var control = DynamicGuardedSolve.RunAffine(a,topology,u=>{},(p,f)=>{
            Evaluate(p,f);
            if (++calls == 3) initialized=(float[])p.Clone();
        },seedPolicy:high ? Block.SeedPolicy.HighInitialCoarse : Block.SeedPolicy.InitialCoarse);
        var first=control.Windows[0].Solve;
        Need(first.InitialCoarseApplied && initialized!=null &&
            first.SeedMaxPa==raw.GetProperty("seedMaxPa").GetDouble() && first.SeedMaxQ==raw.GetProperty("seedMaxQ").GetDouble()
            && first.InitialMaxQ==raw.GetProperty("initialCoarseMaxQ").GetDouble()
            && control.Final.Pressure.SequenceEqual(raw.GetProperty("terminal").Deserialize<float[]>())
            && control.Final.InitialFlow.SequenceEqual(raw.GetProperty("recordedFlow").Deserialize<double[]>()),
            "SOR24 receipt mismatch");
        var adopted = new double[2];
        Evaluate(initialized,adopted);
        Need(adopted.Max(Math.Abs)/a.FPerQ==first.InitialMaxQ &&
             initialized.Max(v=>Math.Abs((double)v))*a.PaPerUnit==first.InitialMaxPa, "initial checkpoint");

        var policy=high ? Block.SeedPolicy.HighInitialCoarse : Block.SeedPolicy.InitialCoarse;
        // A high raw input never grants flow publication or a second relaxed
        // window. Force the first stored correction over a tighter test limit.
        void ExpectRejection(Block.SeedPolicy entry,Block.SeedQuantity quantity)
        {
            var original=(float[])a.Pressure.Clone();
            var originalFlow=(double[])a.InitialFlow.Clone();
            int updates=0;
            try
            {
                DynamicGuardedSolve.RunImmediate(a,topology,u=>updates++,Evaluate,entry:entry);
                throw new InvalidDataException("Immediate accepted an out-of-domain state");
            }
            catch(Block.SeedEnvelopeException e)
            {
                Need(e.Quantity==quantity && updates==0 && a.Pressure.SequenceEqual(original) &&
                     a.InitialFlow.SequenceEqual(originalFlow),"rejection mutated the seed or reached Choke");
            }
        }
        ExpectRejection(Block.SeedPolicy.WorkingOnly,high ? Block.SeedQuantity.PressurePa : Block.SeedQuantity.FlowQ);
        if(high)
            ExpectRejection(Block.SeedPolicy.InitialCoarse,Block.SeedQuantity.PressurePa);
        else
        {
            double limit=a.FlowLimitQ;
            a.FlowLimitQ=1d;
            try { ExpectRejection(policy,Block.SeedQuantity.FlowQ); }
            finally { a.FlowLimitQ=limit; }
        }
        var rawIntegrated=DynamicGuardedSolve.RunImmediate(a,topology,u=>{},Evaluate,entry:policy,captureInputs:bounded);
        Need(rawIntegrated.FinalEpoch==1 && rawIntegrated.FactorBuilds==1 && rawIntegrated.Final.Sweeps==7 &&
             rawIntegrated.Windows.All(w=>!w.Solve.InitialCoarseApplied),"direct integration");
        // Pair the actual guarded paths on identical frozen inputs. Exclude
        // receipt comparisons, file I/O and all game-side work from timing.
        var costs=new List<object>();
        if (Environment.GetEnvironmentVariable("AO_R01_COST")=="1")
        {
            var originalPressure=(float[])start.Clone();
            var originalFlow=(double[])flow.Clone();
            for (int round=-3; round<9; round++)
            for (int slot=0; slot<2; slot++)
            {
                bool immediate=((round+slot)&1)==0;
                long before=GC.GetAllocatedBytesForCurrentThread();
                long stamp=Stopwatch.GetTimestamp();
                var result=immediate
                    ? DynamicGuardedSolve.RunImmediate(a,topology,u=>{},Evaluate,entry:policy)
                    : DynamicGuardedSolve.RunAffine(a,topology,u=>{},Evaluate,seedPolicy:policy);
                double ms=Stopwatch.GetElapsedTime(stamp).TotalMilliseconds;
                long bytes=GC.GetAllocatedBytesForCurrentThread()-before;
                var expected=immediate ? rawIntegrated : control;
                Need(result.FinalEpoch==1 && result.Final.Pressure.SequenceEqual(expected.Final.Pressure)
                    && result.Final.InitialFlow.SequenceEqual(expected.Final.InitialFlow)
                    && a.Pressure.SequenceEqual(originalPressure) && a.InitialFlow.SequenceEqual(originalFlow),"cost replay drift");
                if (round>=0) costs.Add(new {round,immediate,ms,bytes});
            }
        }
        a.Pressure=initialized;
        a.InitialFlow=adopted;
        var integrated=DynamicGuardedSolve.RunImmediate(a,topology,u=>{},Evaluate);
        Need(integrated.FactorBuilds==1 && integrated.FinalEpoch==1, "frozen integrated control");

        object Trial(bool coarse)
        {
            a.Pressure=coarse ? initialized : start;
            a.InitialFlow=coarse ? adopted : flow;
            a.Sweeps=24;
            a.CoarseGroups=groups;
            a.Evaluate=null;
            var epoch=new DynamicOperatorEpoch();
            epoch.Observe(a,topology);
            var rows=new List<object>();
            int steps=0, products=0, projections=0, solves=0;
            var timer=Stopwatch.StartNew();
            long before=GC.GetAllocatedBytesForCurrentThread();
            var solver=GridOnlyGmres.Create(a,epoch,epoch.Current,topology,
                reusableScratch:new GridOnlyGmres.Scratch(start.Length));
            for(int i=0;i<7;i++)
            {
                var corrected=solver.Correct(a,topology,i<5?6:3,entry:!coarse && i==0 ? policy : Block.SeedPolicy.WorkingOnly);
                var check=corrected.Checkpoints.Single();
                var independent=new double[2];
                Evaluate(a.Pressure,independent);
                Need(independent.SequenceEqual(a.InitialFlow),"checkpoint flow");
                epoch.RequireCurrent(epoch.Current,a,topology);
                steps+=check.KrylovSteps;
                products+=corrected.MatrixProducts;
                projections+=corrected.ProjectionProducts;
                solves+=corrected.PreconditionerApplications;
                a.Sweeps=1;
                a.CoarseGroups=i is 1 or 3 or 6 ? groups : null;
                a.Evaluate=Evaluate;
                var sweep=Block.SolveAffine(a);
                var frame=sweep.Frames.Single();
                {
                    timer.Stop();
                    var expected=(coarse ? integrated : rawIntegrated).Windows[i].Solve;
                    Need(expected.Pressure.SequenceEqual(sweep.Pressure) && expected.Flow.SequenceEqual(sweep.Flow)
                         && expected.Frames.Single().CoarseSkippedEnergy==frame.CoarseSkippedEnergy,"schedule mismatch");
                    timer.Start();
                }
                rows.Add(new {check,frame.MaxFlowQ,frame.MaxPressurePa,frame.CoarseSkippedEnergy,
                              skippedUpper=frame.CoarseSkippedEnergy ? frame.CoarseSkippedEnergyUpper : 0d,
                              endQ=sweep.Flow.Max(Math.Abs)/a.FPerQ});
                a.Pressure=sweep.Pressure;
                a.InitialFlow=sweep.Flow;
                a.CoarseGroups=groups;
                a.Evaluate=null;
            }
            long bytes=GC.GetAllocatedBytesForCurrentThread()-before;
            timer.Stop();
            Need(steps==36 && epoch.Current.Version==1,"work");
            return new {steps,products,projections,solves,bytes,ms=timer.Elapsed.TotalMilliseconds,
                        rows,pressure=a.Pressure,flow=a.InitialFlow};
        }
        var direct=Trial(false);
        var preconditioned=Trial(true);
        object report = new { rejection, first.SeedMaxQ, first.InitialMaxQ, direct, preconditioned, costs };
        if (bounded)
        {
            // Reuse the existing detached Immediate correction, before its
            // exterior sweep. The bounded continuation receives WorkingOnly.
            var firstImmediate = rawIntegrated.Windows[0];
            Need(firstImmediate.EntryPressure.SequenceEqual(start) && firstImmediate.EntryFlow.SequenceEqual(flow),
                "R01 detached Immediate entry drift");
#if AO_B10_BOUNDED
            a.Pressure=start; a.InitialFlow=flow; a.Sweeps=24;
            var original=(float[])start.Clone();
            var originalFlow=(double[])flow.Clone();
            int updates=0;
            try
            {
                DynamicGuardedSolve.RunAffine(a,topology,u=>updates++, (p,f)=>{
                    Evaluate(p,f);
                    f[0]+=1;
                },seedPolicy:policy,interiorMic:true);
                throw new InvalidDataException("bounded R01 ignored a mismatched evaluator");
            }
            catch (InvalidOperationException e) when (e.Message.Contains("immediate affine flow mismatch"))
            {
                Need(updates==0 && original.SequenceEqual(start) && originalFlow.SequenceEqual(flow),
                    "bounded mismatch modified caller inputs or reached Choke");
            }
            var live=DynamicGuardedSolve.RunAffine(a,topology,u=>updates++,Evaluate,seedPolicy:policy,interiorMic:true);
            Need(live.KrylovSteps==6 && live.SeedFactorBuilds==1 && live.FactorBuilds==1 &&
                live.Windows.Count==7 && updates==6 && live.Final.Sweeps==24 &&
                live.Windows.All(w=>!w.Solve.InitialCoarseApplied) && original.SequenceEqual(start) &&
                originalFlow.SequenceEqual(flow),"integrated bounded R01 projection");
#endif
            a.Pressure = firstImmediate.ProjectedPressure;
            a.InitialFlow = firstImmediate.ProjectedFlow;
            a.Sweeps = 24;
            var continuation = ContinueBounded(a, topology, raw.GetProperty("recordLimitQ").GetDouble(), Evaluate);
#if AO_B10_BOUNDED
            var reference=DynamicGuardedSolve.RunAffine(a,topology,u=>{},Evaluate,interiorMic:true);
            Need(reference.Windows.Zip(live.Windows).All(pair=>
                pair.First.Solve.Pressure.SequenceEqual(pair.Second.Solve.Pressure) &&
                pair.First.Solve.Flow.SequenceEqual(pair.Second.Solve.Flow)),"bounded R01 frozen trajectory drift");
#endif
            report = new { rejection, first.SeedMaxQ, first.InitialMaxQ, direct, preconditioned, costs, seed,
                entry = "Immediate projected store before first exterior pair", continuation };
        }
        File.WriteAllText(output, JsonSerializer.Serialize(report, new JsonSerializerOptions{IncludeFields=true}));
        return 0;
    }

    // GridReplay routes pinned seed receipts here. R02's archived terminal
    // stores supply a frozen operator, but the runtime omega map was not saved.
    private static int RunR02(Block.Input a, DynamicOperatorEpoch.Topology topology, JsonElement raw,
        int seed, string output)
    {
        Need(seed == 200 && a.Width == 250 && a.Height == 250 && a.FlowLimitQ == 20 &&
            a.Ports.SequenceEqual(new[] {2346,2353,4846,7346}) && a.F0.All(v => v == 0) &&
            a.Pressure.SequenceEqual(a.Pn), "R02 pinned four-port seed");
        foreach (int z in new[] {7,17,27})
        {
            var room = Enumerable.Range(0,5).SelectMany(dz => Enumerable.Range(92,7).Select(x => (z+dz)*250+x));
            Need(a.CoarseGroups.Any(group => group.Order().SequenceEqual(room)), "R02 pinned room membership");
        }
        a.Sweeps = 24;
        a.Omega = Enumerable.Repeat(1.65f, a.Pressure.Length).ToArray();
        double rawQ = a.InitialFlow.Max(Math.Abs)/a.FPerQ;
        double rawPa = a.Pressure.Max(p => Math.Abs((double)p))*a.PaPerUnit;
        Need(rawQ == raw.GetProperty("rawQ").GetDouble() && rawPa == raw.GetProperty("rawPa").GetDouble(),
            "R02 archived raw envelope mismatch");
        var policy = Block.SeedPolicy.DetachedFourPort;
        Need(DynamicGuardedSolve.SelectImmediateSeed(a, topology, policy), "R02 detached scope");
        string rejection;
        try
        {
            Block.RequireAffineSeed(a, false);
            throw new InvalidDataException("R02 raw WorkingOnly guard accepted");
        }
        catch (Block.SeedEnvelopeException ex)
        {
            Need(ex.Quantity == Block.SeedQuantity.FlowQ, "R02 raw WorkingOnly rejection kind");
            rejection = ex.Message;
        }

        var epoch = new DynamicOperatorEpoch();
        epoch.Observe(a, topology);
        var factor = GridOnlyGmres.Create(a, epoch, epoch.Current, topology);
        var accepted = factor.Correct(a, topology, 6, entry:policy);
        Need(accepted.Checkpoints.Count == 1 && accepted.Checkpoints[0].KrylovSteps == 6,
            "R02 detached first correction work");
        void Evaluate(float[] p, double[] f)
        {
            for (int g=0; g<a.Ports.Length; g++)
            {
                f[g] = a.F0[g];
                for (int h=0; h<a.Ports.Length; h++) f[g] += a.Y[g,h]*p[a.Ports[h]];
            }
        }
        var continuation = ContinueBounded(a, topology, raw.GetProperty("recordLimitQ").GetDouble(), Evaluate);
        File.WriteAllText(output, JsonSerializer.Serialize(new {
            seed, rawPa, rawQ, rejection, entry="DetachedFourPort Immediate projected store before first exterior pair",
            omega="fixed 1.65 for detached continuation only", continuation
        }));
        return 0;
    }

    private static object ContinueBounded(Block.Input a, DynamicOperatorEpoch.Topology topology, double terminalQ,
        Action<float[],double[]> evaluate)
    {
        Need(!a.DiscardPortStoreFloorTrial && !a.AllowCertifiedExtendedBacktrack && a.Evaluate == null &&
            terminalQ > 0 && terminalQ <= a.FlowLimitQ && a.Sweeps == 24, "detached continuation scope");
        Block.RequireAffineSeed(a, false);
        var entryPressure = (float[])a.Pressure.Clone();
        var entryFlow = (double[])a.InitialFlow.Clone();
        double entryPa = entryPressure.Max(p => Math.Abs((double)p))*a.PaPerUnit;
        double entryQ = entryFlow.Max(Math.Abs)/a.FPerQ;
        int updates = 0;
        long start = Stopwatch.GetTimestamp(), before = GC.GetAllocatedBytesForCurrentThread();
        try
        {
            var solved = DynamicGuardedSolve.RunAffine(a, topology, _ => updates++, evaluate, interiorMic:true);
            double ms = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
            long bytes = GC.GetAllocatedBytesForCurrentThread()-before;
            Need(solved.Schedule == DynamicGuardedSolve.InteriorSchedule && solved.FinalEpoch == 1 &&
                solved.FactorBuilds == 1 && solved.Windows.Count == 7 && updates == 6 &&
                solved.Final.Sweeps == 24 && !solved.Final.DiscardPortStoreFloorTrial, "continuation frozen schedule");
            var frames = solved.Windows.SelectMany(w => w.Solve.Frames).ToArray();
            Need(frames.Length == 24 && frames.All(f => !f.BlockSkippedEnergy && f.CoarseRows == null &&
                (f.ResidualGuardUsed ? f.BlockResidualAfter <= f.BlockResidualLimit : double.IsFinite(f.EnergyUpper) && f.EnergyUpper <= 0)),
                "continuation stored guard witness");
            double peakPa = Math.Max(solved.Windows.Max(w => w.Solve.InitialMaxPa), frames.Max(f => f.MaxPressurePa));
            double peakQ = Math.Max(solved.Windows.Max(w => w.Solve.InitialMaxQ), frames.Max(f => f.MaxFlowQ));
            Need(peakPa <= a.PressureLimitPa && peakQ <= a.FlowLimitQ, "continuation working envelope");
            var terminalFlow = new double[a.Ports.Length];
            evaluate(solved.Final.Pressure, terminalFlow);
            Need(terminalFlow.SequenceEqual(solved.Final.InitialFlow), "continuation stored terminal flow");
            double endQ = terminalFlow.Max(Math.Abs)/a.FPerQ;
            return new { entryPa, entryQ, updates, peakPa, peakQ, endQ, terminalQ, terminalPass = endQ <= terminalQ,
                maxEnergyUpper = frames.Where(f => !f.ResidualGuardUsed).Select(f => (double?)f.EnergyUpper).Max(),
                maxRawResidual = frames.Where(f => f.ResidualGuardUsed).Select(f => (double?)f.BlockResidualAfter).Max(),
                ms, bytes, pressure = solved.Final.Pressure, flow = terminalFlow, solved.FactorBuilds,
                solved.MicRows, solved.MicSteps, solved.MicCapped, solved.MicReuses,
#if AO_B10_BOUNDED
                method = solved.BoundedBuilds > 0 ? "bounded-direct" : "mic", solved.BoundedRows,
                solved.BoundedBuilds, solved.BoundedNonzeros, solved.BoundedWork, solved.TriangularVisits, solved.LiftVisits
#else
                method = "mic"
#endif
            };
        }
        catch (InvalidOperationException ex)
        {
            return new { entryPa, entryQ, updates, rejection = ex.Message };
        }
        finally
        {
            Need(entryPressure.SequenceEqual(a.Pressure) && entryFlow.SequenceEqual(a.InitialFlow),
                "continuation changed caller state");
        }
    }
}
