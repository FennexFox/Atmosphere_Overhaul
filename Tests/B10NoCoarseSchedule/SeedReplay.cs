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
        var rawIntegrated=DynamicGuardedSolve.RunImmediate(a,topology,u=>{},Evaluate,entry:policy);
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
        File.WriteAllText(output,JsonSerializer.Serialize(new {rejection,first.SeedMaxQ,first.InitialMaxQ,
            direct,preconditioned,costs},new JsonSerializerOptions{IncludeFields=true}));
        return 0;
    }
}
