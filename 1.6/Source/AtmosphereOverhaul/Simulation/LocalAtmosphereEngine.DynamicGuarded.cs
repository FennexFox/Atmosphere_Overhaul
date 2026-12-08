using System;
using System.Globalization;
using System.IO;
using System.Text;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private bool DynamicGuardedRequested => B03bLiveOwned && GuardedPortRequest("DYNAMIC_PORT")=="1";
        private static void DynamicNeed(bool ok,string reason)
        { if(!ok)throw new InvalidOperationException("DynamicGuardedNative: "+reason); }
        private static string DynamicBool(bool v)=>v?"true":"false";
        private static string DynamicArrayHash(Array values)
        {
            var bytes=new byte[Buffer.ByteLength(values)];Buffer.BlockCopy(values,0,bytes,0,bytes.Length);
            using(var sha=System.Security.Cryptography.SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
        }
        private static double DynamicLimit(string key,double max)
        {
            double v;DynamicNeed(double.TryParse(GuardedPortRequest(key),NumberStyles.Float,CultureInfo.InvariantCulture,out v)
                &&v>0&&v<=max,"missing/invalid predeclared limit "+key);return v;
        }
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
        // Capture all changed coefficients, not just UpdateChoke's relative
        // change scalar. Each row is [index, before, after].
        private static void DynamicDiff(StringBuilder b,string name,float[] old,float[] now)
        {
            b.Append(",\"").Append(name).Append("\":[");bool first=true;
            for(int i=0;i<old.Length;i++)if(old[i]!=now[i])
            {
                if(!first)b.Append(',');first=false;int c=i;
                GuardedNumbers(b,3,j=>j==0?c:j==1?old[c]:now[c]);
            }
            b.Append(']');
        }
        private string DynamicUpdateActual(float[] p,float[] beta,float[] rhs,float h,float dt,float toSolver,float k,int completed,bool terminalProbe,BinaryWriter proof)
        {
            DynamicCheckChoke(beta);
            int oldStamp=chokeCandidateStamp;
            // Do not allow EnsureChokeCandidates to erase retained multipliers
            // after BeginChoke applied them. Unit reset is harmless; nonunit
            // reset is a detected unsupported transition, not silently repaired.
            bool reset=oldStamp!=enclosureStamp||enclosureStamp<0;
            DynamicNeed(!reset||(DynamicUnit(chokeX)&&DynamicUnit(chokeZ)&&DynamicUnit(chokeSky)),
                "candidate reset would discard represented nonunit multiplier");
            var x=(float[])FaceOpenX.Clone();var z=(float[])FaceOpenZ.Clone();var b0=(float[])beta.Clone();var r=(float[])rhs.Clone();
            var mx=(float[])chokeX.Clone();var mz=(float[])chokeZ.Clone();var ms=(float[])chokeSky.Clone();
            proof.Write((byte)2);proof.Write(completed);proof.Write(terminalProbe);
            B03bFloats(proof,p);B03bFloats(proof,VelocityX.Read);B03bFloats(proof,VelocityZ.Read);B03bFloats(proof,Temperature.Read);
            B03bState(proof,beta,rhs);
            float reported=UpdateChoke(p,rhs,beta,h,dt,1f/toSolver,k);
            B03bLiveCheckOperator(beta,rhs);
            proof.Write(reported);B03bState(proof,beta,rhs);
            DynamicCheckChoke(beta);
            foreach(float value in rhs)DynamicNeed(!float.IsNaN(value)&&!float.IsInfinity(value),"nonfinite updated RHS");
            DynamicNeed(!float.IsNaN(reported)&&!float.IsInfinity(reported)&&reported>=0,"invalid choke change");
            if(B03bNominalRequested)
                DynamicNeed(reported==0f&&DynamicStateCheckpoint.Equal(x,FaceOpenX)&&DynamicStateCheckpoint.Equal(z,FaceOpenZ)
                    &&DynamicStateCheckpoint.Equal(b0,beta)&&DynamicStateCheckpoint.Equal(r,rhs)
                    &&DynamicStateCheckpoint.Equal(mx,chokeX)&&DynamicStateCheckpoint.Equal(mz,chokeZ)&&DynamicStateCheckpoint.Equal(ms,chokeSky),"nominal coefficient update changed");
            var b=new StringBuilder();b.Append("{\"completedSweeps\":").Append(completed)
                .Append(",\"terminalProbe\":").Append(DynamicBool(terminalProbe)).Append(",\"reset\":").Append(DynamicBool(reset))
                .Append(",\"oldCandidateStamp\":").Append(oldStamp).Append(",\"newCandidateStamp\":").Append(chokeCandidateStamp)
                .Append(",\"reportedChange\":").Append(reported.ToString("R",CultureInfo.InvariantCulture));
            DynamicDiff(b,"X",x,FaceOpenX);DynamicDiff(b,"Z",z,FaceOpenZ);DynamicDiff(b,"beta",b0,beta);DynamicDiff(b,"rhs",r,rhs);
            DynamicDiff(b,"multiplierX",mx,chokeX);DynamicDiff(b,"multiplierZ",mz,chokeZ);DynamicDiff(b,"multiplierSky",ms,chokeSky);
            return b.Append('}').ToString();
        }
        private LocalAtmosphereSolverPath SolveDynamicGuardedNative(int iterations,LocalAtmosphereSettings settings,float sky,
            float h,float dt,float toSolver,float k,float[] alpha,float[] beta,float[] pn,float[] rhs,ExperimentalDuctSolverMode mode)
        {
            // Only the normalized isolated projection pilot can enter this adapter.
            DynamicNeed(B03bLiveOwned && !b03bCandidateComplete && AmbientSurfacePressurePa==B03bExpectedAmbientPa && B03bNominalScopeAllowed
                && GuardedPortRequest("B03B_LIVE")=="1" && GuardedPortRequest("B03B_OBSERVE")=="0"
                && GuardedPortRequest("B03B_MANUFACTURED")=="0" && GuardedPortRequest("DUCT_PRESSURE_PA")=="1"
                && GuardedPortRequest("LOBE_PRESSURE_DIFFERENCE_PA")== (B03bNominalRequested ? "200" : "1600")
                && GuardedPortRequest("DYNAMIC_PORT_PROTOCOL")=="B03b-v1"&&mode==ExperimentalDuctSolverMode.RhsOnly
                &&GuardedPortRequest("GUARDED_PORT")=="0"&&GuardedPortRequest("OPERATION")=="run"
                &&GuardedPortRequest("FIXTURE")=="C"&&GuardedPortRequest("SCENARIO")=="Default"
                &&GuardedPortRequest("PROFILE")=="Off"&&GuardedPortRequest("WARMUP")=="0"&&GuardedPortRequest("MEASURE")=="1"
                &&GuardedPortRequest("ROOM_WIDTH")=="12"&&GuardedPortRequest("ROOM_HEIGHT")=="12"
                &&GuardedPortRequest("CORRIDOR_LENGTH")=="9"&&GuardedPortRequest("CORRIDOR_WIDTH")=="1"
                &&GuardedPortRequest("FAN_SCHEDULE")=="0:0"&&GuardedPortRequest("VENT_SCHEDULE")=="0:0"
                &&GuardedPortRequest("DOOR_SCHEDULE")=="0:0"&&GuardedPortRequest("GRILLE_SCHEDULE")=="0:1"
                &&GuardedPortRequest("DUCT_SCHEDULE")=="0:1"&&GuardedPortRequest("NATIVE_PROBE")=="None"
                &&UseEnclosureDeflation&&ChokeEvery==4&&DeflationEvery==8&&!ExperimentalMultiAggregateBasis,"unsupported isolated request");
            foreach(string flag in new[]{"MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH","FROZEN_TERMINAL_PROJECTION",
                "ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE","TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP"})
                DynamicNeed(GuardedPortRequest(flag)=="0","incompatible probe "+flag);
            string root=GuardedPortRequest("ROOT"),fault=GuardedPortRequest("DYNAMIC_PORT_FAULT"),coarse=GuardedPortRequest("DYNAMIC_PORT_COARSE");
            DynamicNeed(!string.IsNullOrEmpty(root)&&File.Exists(Path.Combine(root,"ao-regression.marker")),"missing isolation marker");
            DynamicNeed(B03bRollbackRequestAllowed(fault,coarse,GuardedPortRequest("JACOBI_SWEEPS")),"unsupported rollback trial");
            DynamicNeed(coarse=="0"||coarse=="1","missing coarse request");
            string path=Path.Combine(root,"result","dynamic-guarded-port.json");
            string proofPath=Path.Combine(root,"result","b03b-candidate.bin");
            string rollbackPath=Path.Combine(root,"result","b03b-rollback.bin");
            DynamicNeed(!File.Exists(rollbackPath)&&!File.Exists(rollbackPath+".tmp"),"duplicate rollback attempt");
            DynamicNeed(!File.Exists(path)&&!File.Exists(path+".tmp")&&!File.Exists(proofPath)&&!File.Exists(proofPath+".tmp"),"duplicate attempt");
            var net=Ducts;bool sor=settings.CompressibleSolver>=.5f;
            string weightedRequest=GuardedPortRequest("B03B_WEIGHTED_JACOBI");
            DynamicNeed(weightedRequest=="0"||weightedRequest=="1","invalid weighted Jacobi request");
            bool weighted=weightedRequest=="1";
            DynamicNeed(!weighted||(!sor&&iterations==23&&GuardedPortRequest("JACOBI_SWEEPS")=="23"
                &&(GuardedPortRequest("B03B_TRANSPORT")=="0" || (GuardedPortRequest("B03B_TRANSPORT")=="1"
                    &&coarse=="1"&&fault=="None"))),"weighted Jacobi trial scope");
            DynamicNeed(iterations==(sor?24:23)&&net!=null&&net.Prepared&&!net.Recorded&&net.Grilles.Length==2
                &&net.ComponentCount==1&&net.Skies.Length==0&&net.RegressionImpedanceDivisor==1&&nozzlePumps.Count==0,"unsupported native topology");
            for(int f=0;f<net.Fans.Length;f++)DynamicNeed(net.FanSpeed[f]==0&&net.RegressionFanSpin(f)==0,"nonpassive fan");
            for(int g=0;g<net.Grilles.Length;g++)DynamicNeed(net.GrilleIsOpen(g)&&net.Grilles[g].Floor&&net.GrilleComponent[g]==0,"unsupported grille");
            // PrepareDucts already built these caches. No rebuilding during the
            // transaction; topology change inside one solve is out of scope.
            DynamicNeed(!airMoverConnectivityDirty&&enclosureOf!=null&&enclosureStamp==airMoverConnectivityStamp&&enclosureStamp>=0,"stale enclosure cache");
            float[] omega=sor?EnsureSorOmegaMap(sky,settings.CompressibleSorOmega,Math.Max(0f,settings.CompressibleSorOmegaScale),iterations):null;
            var read=Pressure.Read;var write=Pressure.Write;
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
            var topology=new DynamicOperatorEpoch.Topology{AirStamp=airMoverConnectivityStamp,DuctPrepareSerial=1,
                GrilleComponents=(int[])net.GrilleComponent.Clone(),GrilleOpen=new[]{net.GrilleIsOpen(0),net.GrilleIsOpen(1)}};
            var rawY=(double[])net.Ys.Clone();var order=(int[])net.ComponentGrilles.Clone();
            var counts=(int[])net.ComponentGrilleCount.Clone();var starts=(int[])net.ComponentGrilleStart.Clone();var offsets=(int[])net.ComponentYOffset.Clone();
            Action checkTopology=()=>{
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
                DynamicNeed(fault!="Record","injected after Record");
                B03bLiveCheckSample(net,read,exact,3,iterations);
                // Capture restored terminal epoch and actual Record, not a hypothetical update.
                B03bState(proof,beta,rhs);B03bFloats(proof,read);B03bDoubles(proof,exact);
                B03bDoubles(proof,net.Fs);proof.Write(net.Recorded);
                B03bDoubles(proof,net.FRecorded);B03bDoubles(proof,net.PortEvalUnits);
                proof.Write((byte)255);proof.Flush();
                DynamicNeed(proofBuffer.Length<=128L*1024*1024,"candidate proof cap");
                TryCaptureCoupledDiagnosticSample(run,net,read,exact,sor,mode);DynamicNeed(run.FinalValid&&run.Recorded,"invalid final diagnostic");
                // B-specific evidence, never impersonate C's fixed-row schema.
                var b=new StringBuilder("{\"schema\":\"ao.dynamic-guarded-port.v1\",\"status\":\"accepted\",\"assemblyMvid\":\"");
                b.Append(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D")).Append("\",\"sweeps\":").Append(iterations)
                    .Append(",\"epoch\":").Append(answer.FinalEpoch).Append(",\"nativeEvaluations\":").Append(evalCount)
                    .Append(",\"coarseRequested\":").Append(DynamicBool(coarse=="1")).Append(",\"coarseSkip\":");MatrixTraceString(b,skip??"");
                if(weighted)b.Append(",\"jacobiWeight\":").Append(((double)input.JacobiWeight).ToString("R",CultureInfo.InvariantCulture));
                if(nominalReference!=null)
                    b.Append(",\"nominalReferencePressureSha256\":\"").Append(DynamicArrayHash(nominalReference.Pressure))
                        .Append("\",\"nominalReferenceFlowSha256\":\"").Append(DynamicArrayHash(nominalReference.Flow)).Append('"');
                b.Append(",\"runId\":");MatrixTraceString(b,Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
                b.Append(",\"pressureLimitPa\":").Append(input.PressureLimitPa.ToString("R",CultureInfo.InvariantCulture)).Append(",\"flowLimitQ\":").Append(input.FlowLimitQ.ToString("R",CultureInfo.InvariantCulture));
                b.Append(",\"paPerUnit\":").Append(input.PaPerUnit.ToString("R",CultureInfo.InvariantCulture)).Append(",\"fPerQ\":").Append(input.FPerQ.ToString("R",CultureInfo.InvariantCulture));
                b.Append(",\"ports\":");GuardedNumbers(b,input.Ports.Length,i=>input.Ports[i]);b.Append(",\"Y\":[");
                for(int i=0;i<input.Ports.Length;i++){if(i!=0)b.Append(',');int row=i;GuardedNumbers(b,input.Ports.Length,j=>input.Y[row,j]);}b.Append(']');
                b.Append(",\"F0\":");GuardedVector(b,input.F0);b.Append(",\"updates\":[").Append(string.Join(",",updates)).Append(']');
                b.Append(",\"terminalProbe\":").Append(terminal).Append(",\"windows\":[");
                foreach(var w in answer.Windows)
                {
                    if(w.FirstSweep!=1)b.Append(',');b.Append("{\"first\":").Append(w.FirstSweep).Append(",\"last\":").Append(w.LastSweep).Append(",\"epoch\":").Append(w.Epoch);
                    b.Append(",\"rows\":[");for(int i=0;i<w.Solve.Rows.Length;i++){if(i!=0)b.Append(',');GuardedVector(b,w.Solve.Rows[i]);}b.Append(']');
                    b.Append(",\"initialResidual\":");GuardedVector(b,w.Solve.InitialResidual);b.Append(",\"finalResidual\":");GuardedVector(b,w.Solve.FinalResidual);
                    b.Append(",\"frames\":[");for(int i=0;i<w.Solve.Frames.Count;i++)
                    {
                        var f=w.Solve.Frames[i];if(i!=0)b.Append(',');b.Append("{\"before\":");GuardedVector(b,f.Before);b.Append(",\"after\":");GuardedVector(b,f.After);
                        b.Append(",\"neighbours\":");GuardedVector(b,f.Neighbours);b.Append(",\"flow\":");GuardedVector(b,f.Flow);
                        b.Append(",\"maxPa\":").Append(f.MaxPressurePa.ToString("R",CultureInfo.InvariantCulture)).Append(",\"maxQ\":").Append(f.MaxFlowQ.ToString("R",CultureInfo.InvariantCulture));
                        b.Append(",\"energyUpper\":").Append(f.EnergyUpper.ToString("R",CultureInfo.InvariantCulture));GuardedCoarseEvidence(b,f);b.Append('}');
                    }
                    b.Append("]}");
                }
                b.Append("],\"recordedFlow\":");GuardedVector(b,net.FRecorded);b.Append(",\"recordedPorts\":");GuardedVector(b,net.PortEvalUnits);b.Append(",\"recorded\":true}");
                using(var stream=new FileStream(proofPath+".tmp",FileMode.CreateNew,FileAccess.Write))
                { proofBuffer.Position=0;proofBuffer.CopyTo(stream); }
                File.Move(proofPath+".tmp",proofPath);
                GuardedWriteEvidence(path,b.ToString());session.Complete(run);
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
                if(File.Exists(path))File.Delete(path);if(File.Exists(path+".tmp"))File.Delete(path+".tmp");
                if(File.Exists(proofPath))File.Delete(proofPath);if(File.Exists(proofPath+".tmp"))File.Delete(proofPath+".tmp");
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
                var b=new StringBuilder("{\"schema\":\"ao.dynamic-guarded-port.v1\",\"status\":\"rejected\",\"reason\":");MatrixTraceString(b,ex.GetType().Name+": "+ex.Message);
                if(weighted)b.Append(",\"jacobiWeight\":").Append(((double)input.JacobiWeight).ToString("R",CultureInfo.InvariantCulture));
                b.Append(",\"fault\":");MatrixTraceString(b,fault);
                b.Append(",\"runId\":");MatrixTraceString(b,Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
                b.Append(",\"assemblyMvid\":");MatrixTraceString(b,typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                b.Append(",\"injected\":").Append(DynamicBool(injected));b.Append(",\"commitStarted\":").Append(DynamicBool(commitStarted))
                    .Append(",\"recordedBeforeRollback\":").Append(DynamicBool(wasRecorded)).Append(",\"restored\":").Append(DynamicBool(restored))
                    .Append(",\"recorded\":").Append(DynamicBool(net.Recorded)).Append(",\"updates\":[").Append(string.Join(",",updates)).Append("]}");
                GuardedWriteEvidence(path,b.ToString());
                if(!restored){recovery.Insert(0,ex);throw new AggregateException("DynamicGuardedNative: rollback mismatch",recovery);}
                throw;
            }
            finally { if(proof!=null)proof.Dispose(); else if(proofBuffer!=null)proofBuffer.Dispose(); }
        }
    }
}
