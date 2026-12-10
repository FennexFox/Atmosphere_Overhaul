using System;
using System.IO;
using System.Collections.Generic;
using AtmosphereOverhaul.RimWorld;
using AtmosphereOverhaul.Debugging;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Authenticated observation of the independent transaction. The
        // production candidate does not need this diagnostic session or writer.
        private LocalAtmosphereSolverPath SolveIndependentPassiveWitness(AffineDispatch dispatch,int iterations,
            LocalAtmosphereSettings settings,float sky,float h,float dt,float toSolver,float k,
            float[] alpha,float[] beta,float[] pn,float[] rhs,ExperimentalDuctSolverMode mode,float[] physicalX,float[] physicalZ)
        {
            try
            {
                B05Validate(iterations,settings,mode);
                var request=B05Request;
                B04Need(request.Kind==AffineRegressionProtocol.R10 && dispatch.IndependentPassive && dispatch.ObserveRegression
                    && B04Field("B10_CYCLE_FAULT","OrdinaryNominal") && B04Field("TEMPORAL_PROBE","0"),"independent witness scope");
                var net=Ducts;
                var session=System.Threading.Volatile.Read(ref coupledDiagnosticSession);
                B04Need(session!=null && session.Enabled && b04PendingNetwork==null,"independent witness session");
                B06RequireR10Passive(net);
                var run=session.Begin();
                var solvePolicy=AffineRegressionSolvePolicy.ForValidatedScope(request,run.Ordinal);
                B04Need(solvePolicy.CanRecord && dispatch.PressureLimitPa==B05PressureLimitPa
                    && dispatch.ScratchLimitQ==solvePolicy.ScratchLimitQ && dispatch.RecordLimitQ==solvePolicy.RecordLimitQ,
                    "independent witness envelope identity");
                var path=B04Path("record",run.Ordinal);
                B04Need(!File.Exists(path) && !File.Exists(path+".tmp"),"duplicate independent Record evidence");
                var epochAudit=B04Selected(run.Ordinal)?new List<string>():null;
                float[] baseBefore=null;
                bool published=false;
                try
                {
                    return SolvePreparedPassiveTransaction(dispatch,iterations,settings,sky,h,dt,toSolver,k,
                        alpha,beta,pn,rhs,physicalX,physicalZ,
                        (basis,atmospheric,groups)=>B06RequireJointAggregateGroups(basis,atmospheric,run.Ordinal,groups),
                        ()=>{ if(epochAudit!=null)baseBefore=(float[])rhs.Clone(); },
                        (update,nextRhs)=>{ if(epochAudit!=null)epochAudit.Add(B05EpochAudit(update,FaceOpenX,FaceOpenZ,beta,nextRhs,baseBefore,rhs)); },
                        (serial,response,basis,atmospheric,result,exact)=>{
                            if(run.Sampled)
                            {
                                TryCaptureCoupledDiagnosticSample(run,net,Pressure.Read,exact,true,mode);
                                B04Need(run.FinalValid && run.Recorded,"invalid independent final diagnostics");
                            }
                            B04WriteRecord(path,run.Ordinal,serial,response,basis,result,net,atmospheric,physicalX,physicalZ,
                                null,0f,rhs,null,epochAudit,solvePolicy); published=true;
                            File.AppendAllText(Path.Combine(B04Root(),"result","b10-independent-passive.csv"),
                                FormattableString.Invariant($"{run.Ordinal},{serial},{result.Solve.Windows.Count},{result.Solve.Transitions.Count},{result.Solve.Final.CoarseGroups.Length}\n"));
                            session.Complete(run);
                            b04PendingNetwork=net; b04PendingOrdinal=run.Ordinal; b04PendingGeneration=serial;
                        });
                }
                catch(Exception ex)
                {
                    var errors=new List<Exception>();
                    try { session.Fail(); } catch(Exception e) { errors.Add(e); }
                    try { if(published && File.Exists(path))File.Delete(path); } catch(Exception e) { errors.Add(e); }
                    if(errors.Count!=0) { errors.Insert(0,ex); throw new AggregateException("independent witness failure",errors); }
                    throw;
                }
            }
            catch { AbandonDynamicPreparation(); throw; }
        }
    }
}
