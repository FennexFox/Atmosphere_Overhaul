using System;
using System.Collections.Generic;

namespace AtmosphereOverhaul.Simulation
{
    // B03a: detached, passive coefficient-transition adapter. Not a Native
    // dispatch path. Keep the closed C implementation and its guards unchanged.
    internal static class DynamicGuardedSolve
    {
        internal enum Fault { None, AfterUpdate, AfterWindow, BeforeReturn }

        internal sealed class Update
        {
            internal readonly int CompletedSweeps;
            internal readonly bool IsFinal;
            internal readonly float[] X, Z, Beta, Rhs;
            private readonly float[] pressure;
            internal Update(GuardedPortBlock.Input a, int completed, bool final)
            {
                CompletedSweeps = completed; IsFinal = final;
                X = Copy(a.X); Z = Copy(a.Z); Beta = Copy(a.Beta); Rhs = Copy(a.Rhs);
                pressure = Copy(a.Pressure);
            }
            internal float PressureAt(int cell) => pressure[cell];
            internal float[] CopyPressure() => Copy(pressure);
        }
        internal sealed class Transition
        {
            internal int CompletedSweeps;
            internal bool IsFinal;
            internal long BeforeEpoch, AfterEpoch;
            internal DynamicOperatorEpoch.Change Change;
        }
        internal sealed class Window
        {
            internal int FirstSweep, LastSweep;
            internal long Epoch;
            internal GuardedPortBlock.Result Solve;
        }
        internal sealed class Result
        {
            internal readonly List<Window> Windows = new List<Window>();
            internal readonly List<Transition> Transitions = new List<Transition>();
            internal GuardedPortBlock.Input Final;
            internal long FinalEpoch;
        }
        private static void Need(bool ok, string reason)
        {
            if (!ok) throw new InvalidOperationException("DynamicGuardedSolve: " + reason);
        }
        private static T[] Copy<T>(T[] a) => a == null ? null : (T[])a.Clone();
        private static GuardedPortBlock.Input Detach(GuardedPortBlock.Input a)
        {
            return new GuardedPortBlock.Input {
                Width=a.Width, Height=a.Height, Sweeps=a.Sweeps, Pressure=Copy(a.Pressure),
                Mask=Copy(a.Mask), Alpha=Copy(a.Alpha), Beta=Copy(a.Beta), Pn=Copy(a.Pn),
                Rhs=Copy(a.Rhs), X=Copy(a.X), Z=Copy(a.Z), Omega=Copy(a.Omega), JacobiWeight=a.JacobiWeight,
                Ports=Copy(a.Ports), Y=a.Y==null?null:(double[,])a.Y.Clone(), F0=Copy(a.F0),
                InitialFlow=Copy(a.InitialFlow), PaPerUnit=a.PaPerUnit, FPerQ=a.FPerQ,
                PressureLimitPa=a.PressureLimitPa, FlowLimitQ=a.FlowLimitQ,
                CertifyCombinedDominance=a.CertifyCombinedDominance,
                DiscardPortStoreFloorTrial=a.DiscardPortStoreFloorTrial,
                AllowCertifiedExtendedBacktrack=a.AllowCertifiedExtendedBacktrack,
                CoarseGroups=a.CoarseGroups==null?null:Array.ConvertAll(a.CoarseGroups,g=>Copy(g)),
                AdditionalBlockCells=Copy(a.AdditionalBlockCells)
            };
        }
        // Only the window length and execution of an already eligible coarse
        // basis differ from the full logical epoch input. No support reselection.
        private static GuardedPortBlock.Input WindowInput(GuardedPortBlock.Input a,int sweeps,bool coarse,Action<float[],double[]> evaluate)
        {
            return new GuardedPortBlock.Input {
                Width=a.Width, Height=a.Height, Sweeps=sweeps, Pressure=a.Pressure,
                Mask=a.Mask, Alpha=a.Alpha, Beta=a.Beta, Pn=a.Pn, Rhs=a.Rhs,
                X=a.X, Z=a.Z, Omega=a.Omega, JacobiWeight=a.JacobiWeight, Ports=a.Ports, Y=a.Y, F0=a.F0,
                InitialFlow=a.InitialFlow, PaPerUnit=a.PaPerUnit, FPerQ=a.FPerQ,
                PressureLimitPa=a.PressureLimitPa, FlowLimitQ=a.FlowLimitQ,
                CertifyCombinedDominance=a.CertifyCombinedDominance,
                DiscardPortStoreFloorTrial=a.DiscardPortStoreFloorTrial,
                AllowCertifiedExtendedBacktrack=a.AllowCertifiedExtendedBacktrack,
                CoarseGroups=coarse?a.CoarseGroups:null, AdditionalBlockCells=a.AdditionalBlockCells, Evaluate=evaluate
            };
        }
        private static bool UpdateAt(int done,int total)
            => done==total-1 || (done>0 && done<total && done%4==0);
        private static bool CoarseAt(int done,int total) => done%8==0 || done==total;

        // The callback may modify only its detached coefficients; external
        // side effects are prohibited. There is no Native evaluator or Record
        // callback in this increment. Caller-owned arrays are never written.
        // Intermediate updates follow a completed sweep (and its coarse action
        // if scheduled). The final update is moved before the last sweep.
        internal static Result Run(GuardedPortBlock.Input source, DynamicOperatorEpoch.Topology topology,
            Action<Update> update, Fault fault=Fault.None)
            => RunCore(source,topology,update,null,fault,false);

        // Native adapter owns all external mutation and rollback; the evaluator
        // is observational and the original B03a entry remains detached-only.
        internal static Result RunNative(GuardedPortBlock.Input source, DynamicOperatorEpoch.Topology topology,
            Action<Update> update, Action<float[],double[]> evaluate, Fault fault=Fault.None)
        {
            Need(evaluate!=null,"missing Native evaluator");
            return RunCore(source,topology,update,evaluate,fault,false);
        }
        // Explicit B04c path; the existing B03a/B03b entries remain passive.
        // Affine policy is immutable for the whole schedule, not a mutable Input flag.
        internal static Result RunAffine(GuardedPortBlock.Input source, DynamicOperatorEpoch.Topology topology,
            Action<Update> update, Action<float[],double[]> evaluate, Fault fault=Fault.None,Action<int,long> timing=null,bool initializeCoarse=false,bool detachedHighSeed=false,
            GuardedPortBlock.SeedPolicy seedPolicy=GuardedPortBlock.SeedPolicy.WorkingOnly)
        {
            Need(source!=null && source.CertifyCombinedDominance,"affine combined certificate required");
            Need(evaluate!=null,"missing affine evaluator");
            Need(source.Omega==null ? source.Sweeps==23 && source.JacobiWeight==2f/3f
                : source.Sweeps==24 && source.JacobiWeight==1f,"unsupported affine sweep method");
            GuardedPortBlock.RequireAffineResourceBudget(source);
            if(seedPolicy!=GuardedPortBlock.SeedPolicy.WorkingOnly)
            {
                Need(!initializeCoarse && !detachedHighSeed,"ambiguous initial seed authority");
                initializeCoarse=SelectInitialCoarse(source,topology,seedPolicy,out detachedHighSeed);
            }
            return RunCore(source,topology,update,evaluate,fault,true,timing,initializeCoarse,detachedHighSeed);
        }
        // Select initialization from represented state, not cycle ordinal.
        // The caller has already granted a bounded seed inspection policy.
        // Resource/shape checks precede this; the unchanged core certifies all
        // matrix, evaluator, initial correction and accepted-iterate conditions.
        internal static bool SelectInitialCoarse(GuardedPortBlock.Input source,DynamicOperatorEpoch.Topology topology,
            GuardedPortBlock.SeedPolicy policy,out bool high)
        {
            high=false;
            Need(policy==GuardedPortBlock.SeedPolicy.InitialCoarse || policy==GuardedPortBlock.SeedPolicy.HighInitialCoarse,
                "invalid initial seed policy");
            var disposition=GuardedPortBlock.RequireAffineSeed(source,true,policy==GuardedPortBlock.SeedPolicy.HighInitialCoarse);
            if(disposition==GuardedPortBlock.SeedDisposition.Working)return false;
            Need(topology!=null && topology.GrilleComponents!=null && topology.GrilleComponents.Length==2
                && topology.GrilleComponents[0]==topology.GrilleComponents[1]
                && source.Ports.Length==2 && source.Ports[0]!=source.Ports[1] && source.F0[0]==0d && source.F0[1]==0d
                && source.Omega!=null && source.Sweeps==24 && source.CoarseGroups!=null && source.AdditionalBlockCells==null
                && !source.DiscardPortStoreFloorTrial && !source.AllowCertifiedExtendedBacktrack,"initial coarse passive two-port scope");
            if(policy==GuardedPortBlock.SeedPolicy.HighInitialCoarse)
            {
                // Use the stricter ordinary seed path whenever it suffices.
                try { GuardedPortBlock.RequireAffineSeed(source,true); }
                catch(GuardedPortBlock.SeedEnvelopeException) { high=true; }
                Need(!high || (source.PressureLimitPa==GuardedPortBlock.MaxPa && source.FlowLimitQ==40d),"high seed working envelope");
            }
            return true;
        }
        private static Result RunCore(GuardedPortBlock.Input source, DynamicOperatorEpoch.Topology topology,
            Action<Update> update, Action<float[],double[]> evaluate, Fault fault,bool affine,Action<int,long> timing=null,bool initializeCoarse=false,bool detachedHighSeed=false)
        {
            Need(source!=null && topology!=null,"missing input");
            Need(!detachedHighSeed || (affine && initializeCoarse && source.Sweeps==24 && source.FlowLimitQ==40d && source.PressureLimitPa==GuardedPortBlock.MaxPa),"detached high seed schedule scope");
            Need(source.Sweeps==23 || source.Sweeps==24,"bounded sweep budget");
            Need(source.Evaluate==null,"Native evaluator not supported");
            Need(Enum.IsDefined(typeof(Fault),fault),"unknown fault");
            if(affine)GuardedPortBlock.RequireAffineSeed(source,initializeCoarse,detachedHighSeed);
            var a=Detach(source);
            var t=new DynamicOperatorEpoch.Topology {
                AirStamp=topology.AirStamp,DuctPrepareSerial=topology.DuctPrepareSerial,
                GrilleComponents=Copy(topology.GrilleComponents),GrilleOpen=Copy(topology.GrilleOpen)
            };
            var epoch=new DynamicOperatorEpoch();
            epoch.Observe(a,t);
            var result=new Result();
            int total=a.Sweeps,done=0;
            while(done<total)
            {
                int end=done+1;
                while(end<total && !UpdateAt(end,total) && !CoarseAt(end,total))end++;
                bool coarse=a.CoarseGroups!=null && CoarseAt(end,total);
                int length=end-done;
                Need(length>0 && length<=4,"window schedule");
                var lease=epoch.Current;
                epoch.RequireCurrent(lease,a,t);
                // C applies coarse at its own final sweep when groups are supplied.
                // Windows <=4 cannot hit its internal modulo-8 correction. Thus
                // exactly global 8/16/final, with no extra correction at updates.
                // Each call assembles its own represented block/factor and (when
                // scheduled) projected matrix; none survive an epoch change.
                bool initialCoarse=initializeCoarse && done==0;
                Need(!initialCoarse || (affine && a.Omega!=null && total==24 && end==4 && !coarse),"initial coarse scope");
                var input=WindowInput(a,length,coarse || initialCoarse,evaluate);
                var solved=initialCoarse?GuardedPortBlock.SolveAffineWithInitialCoarse(input,timing,detachedHighSeed):
                    affine?GuardedPortBlock.SolveAffine(input,timing:timing):GuardedPortBlock.Solve(input);
                epoch.RequireCurrent(lease,a,t);
                Need(solved.Frames.Count==length,"window sweep count");
                for(int i=0;i<length;i++)
                    Need((solved.Frames[i].CoarseRows!=null)==(coarse && i==length-1),"coarse cadence mismatch");
                result.Windows.Add(new Window {FirstSweep=done+1,LastSweep=end,Epoch=lease.Version,Solve=solved});
                a.Pressure=solved.Pressure; a.InitialFlow=solved.Flow;
                done=end;
                if(fault==Fault.AfterWindow && done>=8)throw new InvalidOperationException("DynamicGuardedSolve: injected after window");
                if(done<total && UpdateAt(done,total))
                {
                    var u=new Update(a,done,done==total-1);
                    update?.Invoke(u);
                    // Detach again so retained callback arrays cannot mutate the
                    // operator used by subsequent sweeps or the final result.
                    a.X=Copy(u.X); a.Z=Copy(u.Z); a.Beta=Copy(u.Beta); a.Rhs=Copy(u.Rhs);
                    if(fault==Fault.AfterUpdate)throw new InvalidOperationException("DynamicGuardedSolve: injected after update");
                    var change=epoch.Observe(a,t);
                    Need((change & ~(DynamicOperatorEpoch.Change.Atmosphere|DynamicOperatorEpoch.Change.Rhs))==0,"unsupported update domain");
                    result.Transitions.Add(new Transition {CompletedSweeps=done,IsFinal=u.IsFinal,
                        BeforeEpoch=lease.Version,AfterEpoch=epoch.Current.Version,Change=change});
                    // Pressure and Y/F0/ports are unchanged here, so exact affine
                    // flow from the preceding solve remains valid. The next
                    // window independently checks it and recomputes residual.
                }
            }
            var finalLease=epoch.Current;
            epoch.RequireCurrent(finalLease,a,t);
            var last=result.Windows[result.Windows.Count-1];
            Need(last.LastSweep==total && last.Epoch==finalLease.Version && result.Transitions.Count==6
                && result.Transitions[result.Transitions.Count-1].IsFinal,"final epoch/cadence mismatch");
            if(fault==Fault.BeforeReturn)throw new InvalidOperationException("DynamicGuardedSolve: injected before return");
            result.Final=Detach(a);result.FinalEpoch=finalLease.Version;
            return result;
        }
    }
}
