using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using AtmosphereOverhaul.Simulation;

internal static class Cases
{
    private static void Need(bool ok,string message)
    { if(!ok)throw new InvalidOperationException("B10-0034: "+message); }
    private static float[] F(JsonElement a,string key)=>a.GetProperty(key).EnumerateArray().Select(v=>v.GetSingle()).ToArray();
    private static double[] D(JsonElement a,string key)=>a.GetProperty(key).EnumerateArray().Select(v=>v.GetDouble()).ToArray();
    private static int[] I(JsonElement a,string key)=>a.GetProperty(key).EnumerateArray().Select(v=>v.GetInt32()).ToArray();
    private static int Main(string[] args)
    {
        try
        {
            if (args.Length == 5 && args[0] == "--compare-local")
                return ChangedEpochReplay.Run(args[1],args[2],feedback:args[4] != "archived",arm:args[4],method:args[3]);
            if (args.Length == 1 && args[0] == "--interior-boundary") return InteriorRoof.Boundary();
            if (args.Length == 1 && args[0] == "--interior-roof") return InteriorRoof.Run();
            if (args.Length == 1 && args[0] == "--compare-roof") return InteriorRoof.Compare();
            if (args.Length == 1 && args[0] == "--interior-checks")
                return InteriorChecks.Run();
            if (args.Length == 3 && args[0] == "--fixed-krylov")
                return FixedKrylov.Run(args[1], args[2]);
            if (args.Length == 3 && args[0] == "--grid-replay")
                return GridReplay.Run(args[1], args[2]);
            if (args.Length == 3 && args[0] == "--cost-replay")
                return CostReplay.Run(args[1], args[2]);
            if (args.Length == 3 && args[0] == "--krylov-cost")
                return CostReplay.CompareKrylov(args[1], args[2]);
            if (args.Length is 3 or 4 && args[0] == "--interior-epoch")
                return ChangedEpochReplay.Run(args[1], args[2], feedback: args.Length == 4,
                    arm: args.Length == 4 ? args[3] : "interior");
            if (args.Length == 3 && args[0] == "--choke-oracle-resumed")
                return ChokeOracle.Run(args[1], args[2], checkpoint: true);
            if (args.Length is 3 or 4 && args[0] == "--choke-oracle")
                return ChokeOracle.Run(args[1], args[2], immediateFixture:args.Length==4 ? args[3] : null);
            if (args.Length == 3 && args[0] == "--effects")
                return ChokeOracle.Run(args[1], args[2], true);
            if (args.Length is 3 or 4 && args[0] == "--feedback-epoch")
                return ChangedEpochReplay.Run(args[1], args[2], feedback: true, arm: args.Length == 4 ? args[3] : "balanced36Sor7");
            if (args.Length == 3 && args[0] == "--changed-epoch")
                return ChangedEpochReplay.Run(args[1], args[2]);
            Need(args.Length==2,"arguments: pinned witness JSON, output JSON");
            using var doc=JsonDocument.Parse(File.ReadAllBytes(args[0]));
            var a=doc.RootElement; var windows=a.GetProperty("windowWitness"); var first=windows[0];
            var y=D(a,"packedY");
            var s=new GuardedPortBlock.Input {
                Width=a.GetProperty("width").GetInt32(),Height=a.GetProperty("height").GetInt32(),Sweeps=24,
                Pressure=F(first,"pressureIn"),InitialFlow=D(first,"flowIn"),Mask=F(a,"mask"),Alpha=F(a,"alpha"),Pn=F(a,"pn"),
                X=F(first,"x"),Z=F(first,"z"),Beta=F(first,"beta"),Rhs=F(first,"rhs"),Omega=F(a,"omega"),
                Ports=I(a,"portCells"),Y=new double[,]{{y[0],y[1]},{y[2],y[3]}},F0=D(a,"f0"),
                PaPerUnit=a.GetProperty("paPerUnit").GetDouble(),FPerQ=a.GetProperty("fPerQ").GetDouble(),
                CertifyCombinedDominance=true,PressureLimitPa=2000d,FlowLimitQ=20d
            };
            var t=new DynamicOperatorEpoch.Topology {AirStamp=1,DuctPrepareSerial=1,GrilleOpen=new[]{true,true},GrilleComponents=new[]{0,0}};
            var leaseTracker=new DynamicOperatorEpoch(); leaseTracker.Observe(s,t); var originalLease=leaseTracker.Current;
            var originalPressure=(float[])s.Pressure.Clone(); var originalFlow=(double[])s.InitialFlow.Clone();
            void Unchanged(){leaseTracker.RequireCurrent(originalLease,s,t);Need(s.Pressure.SequenceEqual(originalPressure)&&s.InitialFlow.SequenceEqual(originalFlow),"caller state changed");}
            void Evaluate(float[] p,double[] flow)
            {
                for(int g=0;g<2;g++){double q=s.F0[g];for(int h=0;h<2;h++)q+=s.Y[g,h]*p[s.Ports[h]];flow[g]=q;}
            }
            void CheckFrames(DynamicGuardedSolve.Result r,Action unchanged=null)
            {
                Need(r.Windows.Count==7 && r.Transitions.Count==6,"window coverage");
                int done=0;
                foreach(var w in r.Windows)
                {
                    Need(w.FirstSweep==done+1 && w.Solve.Frames.Count==w.LastSweep-done && !w.Solve.InitialCoarseApplied,"window identity");
                    foreach(var f in w.Solve.Frames)
                        Need(f.CoarseRows==null && f.MaxPressurePa<=2000 && f.MaxFlowQ<=20 && !f.BlockSkippedEnergy,"sweep guard");
                    done=w.LastSweep;
                }
                Need(done==24 && r.Final.InitialFlow.All(v=>Math.Abs(v)/s.FPerQ<=6),"terminal transport envelope");
                Need(r.FinalEpoch==r.Windows[6].Epoch,"terminal epoch");
                var flow=new double[2];Evaluate(r.Final.Pressure,flow);
                Need(flow.SequenceEqual(r.Final.InitialFlow),"terminal exact flow");
                if(unchanged==null)Unchanged();else unchanged();
            }
            var baseline=DynamicGuardedSolve.RunAffine(s,t,null,Evaluate,captureWindows:true);
            CheckFrames(baseline);
            Need(baseline.Schedule==DynamicGuardedSolve.NumericalSchedule.ExistingMap && baseline.FinalEpoch==1
                && baseline.Transitions.All(v=>v.Change==DynamicOperatorEpoch.Change.None),"baseline schedule");
            double maxPa=0,maxQ=0;
            for(int j=0;j<7;j++)
            {
                var w=baseline.Windows[j];var expected=windows[j];
                Need(w.FirstSweep==expected.GetProperty("first").GetInt32()&&w.LastSweep==expected.GetProperty("last").GetInt32(),"baseline window cadence");
                var p=F(expected,"pressureOut");var f=D(expected,"flowOut");
                for(int i=0;i<p.Length;i++)maxPa=Math.Max(maxPa,Math.Abs((double)p[i]-w.Solve.Pressure[i])*s.PaPerUnit);
                for(int i=0;i<f.Length;i++)maxQ=Math.Max(maxQ,Math.Abs(f[i]-w.Solve.Flow[i])/s.FPerQ);
            }
            Need(maxPa<=1e-4 && maxQ<=1e-5,"baseline native witness reproduction");
            var candidate=DynamicGuardedSolve.RunDetachedNoCoarseSchedule(s,t,null,Evaluate);
            CheckFrames(candidate);
            var routed=DynamicGuardedSolve.RunAffine(s,t,null,Evaluate,stagedNoCoarse:true);
            CheckFrames(routed);
            Need(routed.Schedule==candidate.Schedule && routed.FinalEpoch==candidate.FinalEpoch
                && routed.Final.Pressure.SequenceEqual(candidate.Final.Pressure)
                && routed.Final.InitialFlow.SequenceEqual(candidate.Final.InitialFlow)
                && routed.Transitions.Select(v=>v.Change).SequenceEqual(candidate.Transitions.Select(v=>v.Change))
                && routed.Windows.All(v=>v.CapturedInput==null),"bounded routed entry differs from detached candidate");
            Need(candidate.Schedule==DynamicGuardedSolve.NumericalSchedule.DetachedNoCoarse192Then100 && candidate.FinalEpoch==2,"candidate identity");
            for(int j=0;j<7;j++)
            {
                var w=candidate.Windows[j];float weight=j==6?1f:1.92f;
                Need(w.Epoch==(j==6?2:1) && w.CapturedInput.Omega.All(x=>x==weight),"candidate map/epoch");
            }
            Need(candidate.Transitions.Take(5).All(v=>v.Change==DynamicOperatorEpoch.Change.None)
                && candidate.Transitions[5].Change==DynamicOperatorEpoch.Change.Relaxation,"relaxation transition");
            // Changed RHS at the final coefficient boundary: distinguish both domains.
            var changed=DynamicGuardedSolve.RunDetachedNoCoarseSchedule(s,t,u=>{
                if(u.IsFinal)u.Rhs[s.Ports[0]]+=0.0001f;
            },Evaluate);
            CheckFrames(changed);
            Need(changed.Transitions[5].Change==(DynamicOperatorEpoch.Change.Rhs|DynamicOperatorEpoch.Change.Relaxation),"combined transition");
            // Faults must reject without publishing any candidate result or mutating input.
            foreach(var fault in new[]{DynamicGuardedSolve.Fault.AfterUpdate,DynamicGuardedSolve.Fault.AfterWindow,DynamicGuardedSolve.Fault.BeforeReturn})
            {
                bool rejected=false;
                try { DynamicGuardedSolve.RunDetachedNoCoarseSchedule(s,t,null,Evaluate,fault); }
                catch(InvalidOperationException e) { Need(e.Message.Contains("injected"),"unexpected pre-fault rejection: "+e.Message); rejected=true; }
                Need(rejected,"missing fault rejection");Unchanged();
            }
            // Every changed admission condition must still reject before
            // a coefficient callback or evaluator; the detail identifies it.
            void RejectScope(string clause,Action change,Action restore)
            {
                int callbacks=0;bool rejected=false;
                change();
                try
                {
                    DynamicGuardedSolve.RunAffine(s,t,u=>{callbacks++;},
                        (p,q)=>{callbacks++;},stagedNoCoarse:true);
                }
                catch(InvalidOperationException e)
                {
                    Need(e.Message.Contains("bounded no-coarse schedule scope: "+clause),"unexpected scope rejection: "+e.Message);
                    rejected=true;
                }
                finally{restore();}
                Need(rejected && callbacks==0,"unsupported scope invoked solver: "+clause);
                Unchanged();
            }
            RejectScope("open=[True,False]",()=>t.GrilleOpen[1]=false,()=>t.GrilleOpen[1]=true);
            RejectScope("ports=[2585,2578]",()=>{s.Ports[0]=2585;s.Ports[1]=2578;},()=>{s.Ports[0]=2578;s.Ports[1]=2585;});
            RejectScope("F0=[0.125,0]",()=>s.F0[0]=0.125,()=>s.F0[0]=0d);
            RejectScope("F0=[NaN,0]",()=>s.F0[0]=double.NaN,()=>s.F0[0]=0d);
            RejectScope("F0=",()=>s.F0[0]=double.PositiveInfinity,()=>s.F0[0]=0d);
            RejectScope("envelope Pa=2000 Q=40",()=>s.FlowLimitQ=40d,()=>s.FlowLimitQ=20d);
            RejectScope("support coarse=0 additional=-1",()=>s.CoarseGroups=new int[0][],()=>s.CoarseGroups=null);
            RejectScope("components=[0,1]",()=>t.GrilleComponents[1]=1,()=>t.GrilleComponents[1]=0);
            RejectScope("components=[-1,-1]",()=>{t.GrilleComponents[0]=-1;t.GrilleComponents[1]=-1;},
                ()=>{t.GrilleComponents[0]=0;t.GrilleComponents[1]=0;});
            RejectScope("F0=[0.125,0]; envelope Pa=2000 Q=40",
                ()=>{s.F0[0]=0.125;s.FlowLimitQ=40d;},
                ()=>{s.F0[0]=0d;s.FlowLimitQ=20d;});
            // The observed 0036 intercept is legitimate inertial memory.
            // This is a manufactured injection into the archived first-solve
            // operator, not a reconstruction of the missing second solve.
            void AcceptBalanced(double a0,double b0)
            {
                var savedF0=s.F0;var savedFlow=s.InitialFlow;
                try
                {
                    s.F0=new[]{a0,b0};s.InitialFlow=new double[2];
                    Evaluate(s.Pressure,s.InitialFlow);
                    var tracker=new DynamicOperatorEpoch();tracker.Observe(s,t);
                    var lease=tracker.Current;var expectedFlow=(double[])s.InitialFlow.Clone();
                    var result=DynamicGuardedSolve.RunAffine(s,t,null,Evaluate,stagedNoCoarse:true);
                    CheckFrames(result,()=>{
                        tracker.RequireCurrent(lease,s,t);
                        Need(s.Pressure.SequenceEqual(originalPressure)&&s.InitialFlow.SequenceEqual(expectedFlow),"balanced caller mutation");
                    });
                    Need(result.Schedule==candidate.Schedule && result.FinalEpoch==2
                        && result.Final.F0.SequenceEqual(s.F0)
                        && result.Transitions[5].Change==DynamicOperatorEpoch.Change.Relaxation,
                        "balanced intercept identity");
                }
                finally{s.F0=savedF0;s.InitialFlow=savedFlow;}
                Unchanged();
            }
            const double observedIntercept=0.009706787297107599;
            AcceptBalanced(observedIntercept,-observedIntercept);
            AcceptBalanced(observedIntercept,-observedIntercept+5e-11);
            RejectScope("F0=",()=>{s.F0[0]=observedIntercept;s.F0[1]=-observedIntercept+2e-10;},
                ()=>{s.F0[0]=0d;s.F0[1]=0d;});
            Console.WriteLine("B10-0037 balanced intercept cases PASS");
            var output=new {status="GUARDED_DETACHED_COMPLETE",baselineMaxDeltaPa=maxPa,baselineMaxDeltaQ=maxQ,
                pressure=candidate.Final.Pressure,flow=candidate.Final.InitialFlow,
                epochs=candidate.Windows.Select(w=>w.Epoch).ToArray(),changes=candidate.Transitions.Select(v=>(int)v.Change).ToArray(),
                changedRhsFinalChange=(int)changed.Transitions[5].Change,faultsRejected=3,
                maxScratchPa=candidate.Windows.SelectMany(w=>w.Solve.Frames).Max(f=>f.MaxPressurePa),
                maxScratchQ=candidate.Windows.SelectMany(w=>w.Solve.Frames).Max(f=>f.MaxFlowQ)};
            File.WriteAllText(args[1],JsonSerializer.Serialize(output));
            Console.WriteLine("B10-0034 guarded detached schedule PASS (reference quality checked separately)");return 0;
        }
        catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
}
