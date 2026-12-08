using System;

namespace AtmosphereOverhaul.Simulation
{
    // B04c: detached adapter for one immutable preparation. Native callers
    // must supply a live lease check and response capture under engine ownership.
    // This returns Record inputs only; no pressure write, Record, Finish or fallback.
    internal static class AffineDynamicSolve
    {
        internal sealed class Result
        {
            internal DynamicGuardedSolve.Result Solve;
            internal long Generation;
            internal double[] FullFlow, PortUnits;
        }
        private static void Need(bool ok,string reason)
        { if(!ok) throw new InvalidOperationException("AffineDynamicSolve: " + reason); }

        internal static Result Run(GuardedPortBlock.Input atmosphere,long generation,
            Func<DuctPreparationIdentity.Response> capture,Action requireCurrent,double[] initialFullFlow,
            Action<DynamicGuardedSolve.Update> update,Action<float[],double[]> evaluateFull,
            DynamicGuardedSolve.Fault fault=DynamicGuardedSolve.Fault.None)
        {
            Need(atmosphere!=null && atmosphere.Width>=3 && atmosphere.Height>=3
                && (long)atmosphere.Width*atmosphere.Height<=GuardedPortBlock.MaxCells,"grid bounds");
            Need(generation>0 && capture!=null && requireCurrent!=null && evaluateFull!=null,"missing preparation/evaluator");
            Need(atmosphere.Ports==null && atmosphere.Y==null && atmosphere.F0==null
                && atmosphere.InitialFlow==null && atmosphere.Evaluate==null,"ambiguous response input");
            requireCurrent();
            var response=capture();Need(response!=null,"missing response");
            var snapshot=response.Capture();
            var layout=AffinePortLayout.Build(snapshot,atmosphere.Width*atmosphere.Height);
            Need(layout.Ports.Length>0,"inactive preparation must use separate dispatch");
            Action require=()=>{
                requireCurrent();
                Need(snapshot.Matches(capture()),"response changed during solve");
            };
            Func<float[],double[]> evaluate=p=>{
                require();
                // A full evaluator must write every grille (including inactive).
                // Pass a detached pressure field; reject attempted writes to it.
                var observed=(float[])p.Clone();
                var full=new double[layout.FullCount];
                for(int g=0;g<full.Length;g++)full[g]=double.NaN;
                evaluateFull(observed,full);
                for(int c=0;c<p.Length;c++)Need(observed[c]==p[c],"evaluator changed pressure");
                require();
                layout.ProjectFlows(full); // finite and exact inactive zeros
                return full;
            };
            var source=new GuardedPortBlock.Input {
                Width=atmosphere.Width,Height=atmosphere.Height,Sweeps=atmosphere.Sweeps,
                Pressure=atmosphere.Pressure,Mask=atmosphere.Mask,X=atmosphere.X,Z=atmosphere.Z,
                Alpha=atmosphere.Alpha,Beta=atmosphere.Beta,Pn=atmosphere.Pn,Rhs=atmosphere.Rhs,
                Omega=atmosphere.Omega,JacobiWeight=atmosphere.JacobiWeight,
                CoarseGroups=atmosphere.CoarseGroups,AdditionalBlockCells=atmosphere.AdditionalBlockCells,PressureLimitPa=atmosphere.PressureLimitPa,
                FlowLimitQ=atmosphere.FlowLimitQ,Ports=layout.Ports,Y=layout.Y,F0=layout.F0,
                PaPerUnit=layout.PaPerUnit,FPerQ=layout.FPerQ,CertifyCombinedDominance=true,
                InitialFlow=layout.ProjectFlows(initialFullFlow)
            };
            var open=new bool[layout.Ports.Length];for(int i=0;i<open.Length;i++)open[i]=true;
            var topology=new DynamicOperatorEpoch.Topology {AirStamp=snapshot.AirStamp,
                DuctPrepareSerial=generation,GrilleComponents=layout.Components,GrilleOpen=open};
            require();
            var result=DynamicGuardedSolve.RunAffine(source,topology,u=>{
                require();update?.Invoke(u);require();
            },(p,f)=>Array.Copy(layout.ProjectFlows(evaluate(p)),f,f.Length),fault);
            var fullFinal=evaluate(result.Final.Pressure);
            var expanded=layout.ExpandFlows(result.Final.InitialFlow);
            for(int g=0;g<expanded.Length;g++)Need(expanded[g]==fullFinal[g],"terminal full flow mismatch");
            var units=new double[layout.FullCount];
            for(int g=0;g<units.Length;g++)units[g]=result.Final.Pressure[snapshot.PortCells[g]];
            require();
            return new Result {Solve=result,Generation=generation,FullFlow=fullFinal,PortUnits=units};
        }
    }
}
