using System;
using System.IO;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private static void DynamicNeed(bool ok,string reason)
        { if(!ok)throw new InvalidOperationException("DynamicGuardedNative: "+reason); }
        private DynamicStateCheckpoint DynamicChokeCheckpoint(float[] beta,float[] rhs)
        {
            var c=new DynamicStateCheckpoint();
            c.ArraySlot(()=>FaceOpenX);c.ArraySlot(()=>FaceOpenZ);c.ArraySlot(()=>beta);c.ArraySlot(()=>rhs);
            c.ArraySlot(()=>chokeX,v=>chokeX=v);c.ArraySlot(()=>chokeZ,v=>chokeZ=v);c.ArraySlot(()=>chokeSky,v=>chokeSky=v);
            c.ArraySlot(()=>chokeBaseX,v=>chokeBaseX=v);c.ArraySlot(()=>chokeBaseZ,v=>chokeBaseZ=v);c.ArraySlot(()=>chokeBaseSky,v=>chokeBaseSky=v);
            c.ArraySlot(()=>chokeCandidate,v=>chokeCandidate=v);c.ArraySlot(()=>chokeHoleCells,v=>chokeHoleCells=v);
            c.Scalar(()=>chokeCandidateStamp,v=>chokeCandidateStamp=v);c.Scalar(()=>chokeAny,v=>chokeAny=v);c.Scalar(()=>chokeActive,v=>chokeActive=v);
            return c;
        }
        private void DynamicCheckChoke(float[] beta)
        {
            DynamicNeed(chokeActive,"choke disabled");
            DynamicOperatorEpoch.RequireChokeRepresentation(chokeBaseX,chokeX,FaceOpenX);
            DynamicOperatorEpoch.RequireChokeRepresentation(chokeBaseZ,chokeZ,FaceOpenZ);
            DynamicOperatorEpoch.RequireChokeRepresentation(chokeBaseSky,chokeSky,beta);
        }
        private static bool DynamicUnit(float[] a)
        { foreach(float v in a)if(v!=1f)return false;return true; }
        private bool DynamicRequireUpdateState(float[] beta,int oldStamp)
        {
            DynamicCheckChoke(beta);
            // Do not allow EnsureChokeCandidates to erase retained multipliers
            // after BeginChoke applied them. Unit reset is harmless; nonunit
            // reset is a detected unsupported transition, not silently repaired.
            bool reset=oldStamp!=enclosureStamp||enclosureStamp<0;
            DynamicNeed(!reset||(DynamicUnit(chokeX)&&DynamicUnit(chokeZ)&&DynamicUnit(chokeSky)),
                "candidate reset would discard represented nonunit multiplier");
            return reset;
        }
        private void DynamicRequireUpdatedState(float[] beta,float[] rhs,float reported)
        {
            DynamicCheckChoke(beta);
            foreach(float value in rhs)DynamicNeed(!float.IsNaN(value)&&!float.IsInfinity(value),"nonfinite updated RHS");
            DynamicNeed(!float.IsNaN(reported)&&!float.IsInfinity(reported)&&reported>=0,"invalid choke change");
        }
        private float DynamicApplyChoke(ReadOnlySpan<float> p,float[] beta,float[] rhs,float h,float dt,float toSolver,float k,
            Action<float> observe)
        {
            float reported=UpdateChoke(p,rhs,beta,h,dt,1f/toSolver,k);
            observe(reported);
            DynamicRequireUpdatedState(beta,rhs,reported);
            return reported;
        }
        private LocalAtmosphereSolverPath SolveDynamicGuardedNative(int iterations,LocalAtmosphereSettings settings,float sky,
            float h,float dt,float toSolver,float k,float[] alpha,float[] beta,float[] pn,float[] rhs,ExperimentalDuctSolverMode mode)
        {
            try
            {
                long serial = AcquireDynamicPreparation(Ducts);
                return SolveDynamicGuardedNativeCore(iterations,settings,sky,h,dt,toSolver,k,alpha,beta,pn,rhs,mode,serial);
            }
            catch
            {
                // Covers pre-checkpoint failures too. Existing inner recovery
                // remains responsible for actual pressure/Record/coefficient writes.
                AbandonDynamicPreparation();
                throw;
            }
        }

        private LocalAtmosphereSolverPath SolveDynamicGuardedNativeCore(int iterations,LocalAtmosphereSettings settings,float sky,
            float h,float dt,float toSolver,float k,float[] alpha,float[] beta,float[] pn,float[] rhs,ExperimentalDuctSolverMode mode,long serial)
        {
            B03bCandidateValidateRequest(mode,out string root,out string fault,out string coarse,
                out string path,out string proofPath,out string rollbackPath);
            var net=Ducts;bool sor=settings.CompressibleSolver>=.5f;
            bool weighted=B03bCandidateWeighted(sor,iterations,coarse,fault);
            DynamicNeed(iterations==(sor?24:23)&&net!=null&&net.Prepared&&!net.Recorded&&net.Grilles.Length==2
                &&net.ComponentCount==1&&net.Skies.Length==0&&net.RegressionImpedanceDivisor==1&&nozzlePumps.Count==0,"unsupported native topology");
            for(int f=0;f<net.Fans.Length;f++)DynamicNeed(net.FanSpeed[f]==0&&net.RegressionFanSpin(f)==0,"nonpassive fan");
            for(int g=0;g<net.Grilles.Length;g++)DynamicNeed(net.GrilleIsOpen(g)&&net.Grilles[g].Floor&&net.GrilleComponent[g]==0,"unsupported grille");
            // PrepareDucts already built these caches. No rebuilding during the
            // transaction; topology change inside one solve is out of scope.
            DynamicNeed(!airMoverConnectivityDirty&&enclosureOf!=null&&enclosureStamp==airMoverConnectivityStamp&&enclosureStamp>=0,"stale enclosure cache");
            float[] omega=sor?EnsureSorOmegaMap(sky,settings.CompressibleSorOmega,Math.Max(0f,settings.CompressibleSorOmegaScale),iterations):null;
            var read=Pressure.Read;
            var pressureBefore=new DynamicStateCheckpoint();pressureBefore.ArraySlot(()=>Pressure.Read);pressureBefore.ArraySlot(()=>Pressure.Write);
            pressureBefore.ArraySlot(()=>net.Fs);pressureBefore.ArraySlot(()=>net.FRecorded);pressureBefore.ArraySlot(()=>net.PortEvalUnits);
            pressureBefore.ArraySlot(()=>ductPort,v=>ductPort=v);pressureBefore.ArraySlot(()=>ductEval,v=>ductEval=v);pressureBefore.ArraySlot(()=>ductShift,v=>ductShift=v);
            pressureBefore.Scalar(()=>net.Recorded,v=>net.Recorded=v);pressureBefore.Scalar(()=>ductLastWasCoarse,v=>ductLastWasCoarse=v);pressureBefore.Scalar(()=>LastSolveSweeps,v=>LastSolveSweeps=v);
            var coefficientsBefore=DynamicChokeCheckpoint(beta,rhs);
            var immutable=new DynamicStateCheckpoint();immutable.ArraySlot(()=>ObstacleMask);immutable.ArraySlot(()=>alpha);
            immutable.ArraySlot(()=>pn);immutable.ArraySlot(()=>omega);
            immutable.ArraySlot(()=>RoofMask);immutable.ArraySlot(()=>enclosureOf);immutable.ArraySlot(()=>enclosureHole);
            immutable.ArraySlot(()=>chokeBaseX);immutable.ArraySlot(()=>chokeBaseZ);immutable.ArraySlot(()=>chokeBaseSky);
            immutable.ArraySlot(()=>VelocityX.Read);immutable.ArraySlot(()=>VelocityZ.Read);immutable.ArraySlot(()=>Temperature.Read);
            var input=new GuardedPortBlock.Input{Width=Width,Height=Height,Sweeps=iterations,Pressure=read,Mask=ObstacleMask,
                Alpha=alpha,Beta=beta,Pn=pn,Rhs=rhs,X=FaceOpenX,Z=FaceOpenZ,Omega=omega,JacobiWeight=weighted?2f/3f:1f,Ports=Array.ConvertAll(net.Grilles,g=>g.Port),
                Y=MatrixTracePortMatrix(net),F0=(double[])net.F0s.Clone(),InitialFlow=net.Fs,PaPerUnit=net.PaPerUnit,FPerQ=net.FPerQ,
                PressureLimitPa=DynamicLimit("DYNAMIC_PORT_LIMIT_PA",GuardedPortBlock.MaxPa),FlowLimitQ=DynamicLimit("DYNAMIC_PORT_LIMIT_Q",GuardedPortBlock.MaxQ)};
            DynamicNeed(input.PressureLimitPa==2000d && input.FlowLimitQ==.1d,"projection limits differ from frozen contract");
            var topology=new DynamicOperatorEpoch.Topology{AirStamp=airMoverConnectivityStamp,DuctPrepareSerial=serial,
                GrilleComponents=(int[])net.GrilleComponent.Clone(),GrilleOpen=new[]{net.GrilleIsOpen(0),net.GrilleIsOpen(1)}};
            var rawY=(double[])net.Ys.Clone();var order=(int[])net.ComponentGrilles.Clone();
            var counts=(int[])net.ComponentGrilleCount.Clone();var starts=(int[])net.ComponentGrilleStart.Clone();var offsets=(int[])net.ComponentYOffset.Clone();
            Action checkTopology=()=>{
                RequireDynamicPreparation(net);
                DynamicNeed(ReferenceEquals(net,Ducts)&&net.Prepared&&!net.Recorded&&!airMoverConnectivityDirty
                    &&airMoverConnectivityStamp==topology.AirStamp&&enclosureStamp==topology.AirStamp&&nozzlePumps.Count==0
                    &&net.PaPerUnit==input.PaPerUnit&&net.FPerQ==input.FPerQ&&GuardedSame(rawY,net.Ys)&&GuardedSame(input.F0,net.F0s)
                    &&DynamicStateCheckpoint.Equal(order,net.ComponentGrilles)&&DynamicStateCheckpoint.Equal(counts,net.ComponentGrilleCount)
                    &&DynamicStateCheckpoint.Equal(starts,net.ComponentGrilleStart)&&DynamicStateCheckpoint.Equal(offsets,net.ComponentYOffset)
                    &&DynamicStateCheckpoint.Equal(topology.GrilleComponents,net.GrilleComponent),"response/topology changed during solve");
                for(int g=0;g<input.Ports.Length;g++)DynamicNeed(net.Grilles[g].Port==input.Ports[g]&&net.GrilleIsOpen(g)==topology.GrilleOpen[g],"port changed during solve");
            };
            var session=System.Threading.Volatile.Read(ref coupledDiagnosticSession);
            DynamicNeed(session!=null&&session.Enabled,"missing measurement session");
            var run=session.Begin();
            var updates=new System.Collections.Generic.List<string>();string terminal=null;bool commitStarted=false;
            MemoryStream proofBuffer=null; BinaryWriter proof=null;
            GuardedPortBlock.Result nominalReference=null;
            B03bRollbackAudit audit=null;int evalCount=0;float[] lastEvalPressure=null;double[] lastEvalFlow=null;
            try
            {
                DynamicNeed(run!=null&&run.Ordinal==1&&run.Sampled,"unsupported diagnostic ordinal");
                checkTopology();DynamicCheckChoke(beta);
                if(fault!="None")audit=new B03bRollbackAudit(this,net,beta,rhs,omega);
                string skip=null;
                if(coarse=="1")
                {
                    var basis=BuildCoupledCoarseSystem(net,read,out skip);
                    if(basis!=null)input.CoarseGroups=Array.ConvertAll(basis.Groups,g=>g.Cells);
                    // No eligible group is a legitimate base-only solve.
                    DynamicNeed(!airMoverConnectivityDirty&&enclosureStamp==airMoverConnectivityStamp,"coarse selection changed topology");
                }
                if(B03bNominalRequested)
                {
                    DynamicNeed(input.CoarseGroups!=null&&input.CoarseGroups.Length==1,"nominal coarse support");
                    // One fixed-operator solve, no UpdateChoke calls. Use the
                    // same observational Native flow evaluator and initial field.
                    input.Evaluate=(p,f)=>{checkTopology();net.EvaluateFlows(p,f,null);
                        B03bLiveCheckPressure(p,net.PaPerUnit,"nominal fixed reference");};
                    try { nominalReference=GuardedPortBlock.Solve(input); }
                    finally { input.Evaluate=null; }
                    DynamicNeed(pressureBefore.Matches()&&coefficientsBefore.Matches()&&immutable.Matches(),"nominal reference mutated Native inputs");
                }
                proofBuffer=new MemoryStream();proof=new BinaryWriter(proofBuffer);
                B03bCandidateWriteInitial(proof,root,input,h,dt,toSolver,k,beta,rhs,net);
                var answer=DynamicGuardedSolve.RunNative(input,topology,u=>{
                    checkTopology();DynamicNeed(immutable.Matches(),"fixed input changed");
                    DynamicNeed(GuardedSame(u.X,FaceOpenX)&&GuardedSame(u.Z,FaceOpenZ)&&GuardedSame(u.Beta,beta)&&GuardedSame(u.Rhs,rhs),"live/scratch epoch mismatch");
                    updates.Add(DynamicUpdateActual(u.CopyPressure(),beta,rhs,h,dt,toSolver,k,u.CompletedSweeps,false,proof));
                    Array.Copy(FaceOpenX,u.X,Size);Array.Copy(FaceOpenZ,u.Z,Size);Array.Copy(beta,u.Beta,Size);Array.Copy(rhs,u.Rhs,Size);
                    DynamicNeed(fault!="Update","injected after update");
                },(p,f)=>{checkTopology();net.EvaluateFlows(p,f,null);
                    B03bLiveCheckPressure(p,net.PaPerUnit,"dynamic evaluation");evalCount++;
                    if(audit!=null)
                    {
                        if(lastEvalPressure==null){lastEvalPressure=new float[p.Length];lastEvalFlow=new double[f.Length];}
                        Array.Copy(p,lastEvalPressure,p.Length);Array.Copy(f,lastEvalFlow,f.Length);
                    }},
                    fault=="Scratch"?DynamicGuardedSolve.Fault.AfterWindow:DynamicGuardedSolve.Fault.None);
                var final=answer.Final;checkTopology();DynamicCheckChoke(beta);DynamicNeed(immutable.Matches(),"fixed input changed");
                DynamicNeed(final.JacobiWeight==input.JacobiWeight,"final relaxation configuration mismatch");
                DynamicNeed(GuardedSame(final.X,FaceOpenX)&&GuardedSame(final.Z,FaceOpenZ)&&GuardedSame(final.Beta,beta)&&GuardedSame(final.Rhs,rhs),"final coefficient mismatch");
                // A diagnostic nonlinear update at final pressure is NOT a
                // committed seventh update. Restore even if probe rejects.
                var terminalCheckpoint=DynamicChokeCheckpoint(beta,rhs);
                try { terminal=DynamicUpdateActual(final.Pressure,beta,rhs,h,dt,toSolver,k,iterations,true,proof); }
                finally { terminalCheckpoint.Restore(); }
                DynamicNeed(terminalCheckpoint.Matches()&&pressureBefore.Matches(),"premature native pressure/flow write");
                if(B03bNominalRequested)
                {
                    DynamicNeed(answer.FinalEpoch==1&&DynamicUnit(chokeX)&&DynamicUnit(chokeZ)&&DynamicUnit(chokeSky),"nominal operator changed");
                    DynamicNeed(nominalReference!=null&&DynamicStateCheckpoint.Equal(nominalReference.Pressure,final.Pressure)
                        &&DynamicStateCheckpoint.Equal(nominalReference.Flow,final.InitialFlow)
                        &&DynamicStateCheckpoint.Equal(nominalReference.FinalResidual,answer.Windows[answer.Windows.Count-1].Solve.FinalResidual),"nominal fixed reference mismatch");
                }
                checkTopology();var exact=new double[net.Grilles.Length];net.EvaluateFlows(final.Pressure,exact,null);
                DynamicNeed(GuardedSame(exact,final.InitialFlow),"final affine mismatch");
                commitStarted=true;Array.Copy(final.Pressure,read,Size);Array.Copy(exact,net.Fs,exact.Length);
                LastSolveSweeps=iterations;ductLastWasCoarse=false;DuctsEndSolve(read);
                DynamicNeed(net.Recorded&&GuardedSame(net.FRecorded,exact)&&GuardedSame(read,final.Pressure),"record mismatch");
                for(int g=0;g<input.Ports.Length;g++)DynamicNeed(net.PortEvalUnits[g]==read[input.Ports[g]],"recorded pressure mismatch");
                MarkDynamicRecorded(net);
                DynamicNeed(fault!="Record","injected after Record");
                B03bLiveCheckSample(net,read,exact,3,iterations);
                B03bCandidateWriteFinal(proof,proofBuffer,beta,rhs,read,exact,net);
                TryCaptureCoupledDiagnosticSample(run,net,read,exact,sor,mode);DynamicNeed(run.FinalValid&&run.Recorded,"invalid final diagnostic");
                B03bCandidatePublish(path,proofPath,root,iterations,answer,evalCount,coarse,skip,weighted,
                    input,nominalReference,updates,terminal,net,proofBuffer);
                session.Complete(run);
                b03bCandidateComplete=true;
                return sor?LocalAtmosphereSolverPath.CoupledRhsSor:LocalAtmosphereSolverPath.CoupledRhsJacobi;
            }
            catch(Exception ex)
            {
                bool wasRecorded=net.Recorded;
                byte[] failed=null;
                // Attempt each restoration and diagnostic abort independently.
                // A restoration failure must not leave an accepted proof behind.
                var recovery=new System.Collections.Generic.List<Exception>();
                // Evidence failure must never prevent restoration.
                try { if(audit!=null)failed=audit.Capture(); } catch(Exception e){recovery.Add(e);}
                try { coefficientsBefore.Restore(); } catch(Exception e){recovery.Add(e);}
                try { pressureBefore.Restore(); } catch(Exception e){recovery.Add(e);}
                try { session.Fail(); } catch(Exception e){recovery.Add(e);}
                B03bCandidateDeleteAcceptance(path,proofPath);
                bool restored=recovery.Count==0&&coefficientsBefore.Matches()&&pressureBefore.Matches()&&immutable.Matches();
                bool injected=(fault=="Update" && ex.Message=="DynamicGuardedNative: injected after update")
                    ||(fault=="Scratch" && ex.Message=="DynamicGuardedSolve: injected after window")
                    ||(fault=="Record" && ex.Message=="DynamicGuardedNative: injected after Record");
                if(restored&&injected&&audit!=null&&proof!=null&&failed!=null)
                {
                    try
                    {
                        proof.Flush();byte[] after=audit.Capture();
                        DynamicNeed(DynamicStateCheckpoint.Equal(audit.Entry,after),"independent rollback snapshot mismatch");
                        audit.Write(rollbackPath,root,fault,failed,after,proofBuffer,evalCount,lastEvalPressure,lastEvalFlow);
                    }
                    catch(Exception e){recovery.Add(e);restored=false;}
                }
                B03bCandidateReject(path,root,ex,weighted,input,fault,injected,commitStarted,wasRecorded,restored,net,updates);
                if(!restored){recovery.Insert(0,ex);throw new AggregateException("DynamicGuardedNative: rollback mismatch",recovery);}
                throw;
            }
            finally { if(proof!=null)proof.Dispose(); else if(proofBuffer!=null)proofBuffer.Dispose(); }
        }
    }
}
