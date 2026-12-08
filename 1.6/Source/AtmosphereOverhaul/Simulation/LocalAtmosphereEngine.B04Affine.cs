using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Explicit measurement-only protocol. RhsOnly is the existing diagnostic
        // carrier, as in B03b; the actual B04 block and coarse schedule is separate.
        private bool B04Requested => (B04Field("B04_AFFINE", "v1") || B04Field("B04_AFFINE", "v2"))
            && (ActiveCoupledDiagnosticsIdentity != null || ActiveRegressionSolveTrace != null);
        private bool B04ActiveRequested => B04Requested && GuardedPortRequest("B04_ARM") != "R09";
        private DuctNetwork b04PendingNetwork;
        private long b04PendingOrdinal, b04PendingGeneration;
        private const double B04FirstTrialPressurePa = 500d, B04FlowLimitQ = 40d, B04TransportLimitQ = 4d;
        // 0013 direct reference exceeded the first-trial screen on a closed
        // nonducted support. Only the exact joint B-v4 measurement may use
        // the existing core hard cap; no change to passive or default paths.
        private static bool B04SourceEnvelope => B04Field("B04_AFFINE","v2") && B04Field("B04_SOURCE_ENVELOPE","1");
        private static double B04PressureLimitPa => B04SourceEnvelope ? GuardedPortBlock.MaxPa : B04FirstTrialPressurePa;
        // 0015: one explicit, fixture-bounded fixed relaxation trial. Reuse
        // the upstream fixedOmega option; never write a global/user setting.
        private const float B04TrialOmega = 1.65f;
        private static bool B04FixedOmegaTrial => B04Field("B04_FIXED_OMEGA","1.65");

        private static void B04Need(bool ok, string why)
        { if (!ok) throw new InvalidOperationException("B04Affine: " + why); }
        private static string B04Root() => GuardedPortRequest("ROOT");
        private static bool B04Field(string key, string expected) => GuardedPortRequest(key) == expected;
        private void B04Validate(int iterations, LocalAtmosphereSettings settings, ExperimentalDuctSolverMode mode)
        {
            string root = B04Root(), arm = GuardedPortRequest("B04_ARM");
            bool inactive = arm == "R09";
            string fault = GuardedPortRequest("B04_FAULT");
            B04Need(string.IsNullOrEmpty(fault) || (arm=="R06" && B04SourceEnvelope && B04FixedOmegaTrial
                && (fault=="AfterUpdate" || fault=="AfterRecord")
                && string.IsNullOrEmpty(GuardedPortRequest("B04_ENVELOPE_DIAG"))), "fault outside bounded R06 scope");
            B04Need(string.IsNullOrEmpty(GuardedPortRequest("B04_SOURCE_ENVELOPE"))
                || (!inactive && B04SourceEnvelope), "source-envelope request outside joint active scope");
            B04Need(string.IsNullOrEmpty(GuardedPortRequest("B04_FIXED_OMEGA"))
                || (!inactive && B04SourceEnvelope && B04FixedOmegaTrial), "fixed omega outside joint active source-envelope scope");
            B04Need(B04Requested && !B05Trial && string.IsNullOrEmpty(GuardedPortRequest("B05_CONTROL_ROWS")) && !DynamicGuardedRequested && !B03bLiveOwned && iterations == 24
                && settings.CompressibleSolver >= .5f && UseEnclosureDeflation && ChokeEvery == 4 && DeflationEvery == 8
                && !ExperimentalMultiAggregateBasis && !FrozenPostSmoothActive && nozzlePumps.Count == 0
                && B04Field("OPERATION", "run") && B04Field("PROFILE", "Off") && B04Field("WARMUP", "0")
                && B04Field("MEASURE", "40") && B04Field("ROOM_WIDTH", "12") && B04Field("ROOM_HEIGHT", "12")
                && B04Field("CORRIDOR_LENGTH", "9") && B04Field("CORRIDOR_WIDTH", "1")
                && B04Field("DUCT_PRESSURE_PA", "200") && B04Field("LOBE_PRESSURE_DIFFERENCE_PA", "200")
                && !string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root, "ao-regression.marker"))
                && File.ReadAllText(Path.Combine(root, "ao-regression.marker")).Trim() == "ao-regression-v1", "isolated scope");
            foreach (string flag in new[]{"MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION","ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE",
                "TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP","GUARDED_PORT","B03B_OBSERVE","B03B_MANUFACTURED",
                "B03B_LIVE","B03B_TRANSPORT","B03B_WEIGHTED_JACOBI","DYNAMIC_PORT","B04_CONTROL_ROWS"})
                B04Need(flag == "B04_CONTROL_ROWS" ? string.IsNullOrEmpty(GuardedPortRequest(flag)) : B04Field(flag,"0"), "incompatible probe " + flag);
            B04Need(B04Field("NATIVE_PROBE","None") && B04Field("STIFFNESS_DIVISOR","0") && B04Field("JACOBI_SWEEPS","0"), "override");
            if (inactive)
            {
                B04Need(B04Field("B04_AFFINE", "v1") && mode == ExperimentalDuctSolverMode.CoupledCoarse && B04Field("SOLVER","CoupledCoarse")
                    && B04Field("FIXTURE","C") && B04Field("SCENARIO","R09") && ActiveRegressionSolveTrace != null
                    && string.Equals(GuardedPortRequest("BASE_SHA256"),"66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D",StringComparison.OrdinalIgnoreCase), "R09 scope");
                return;
            }
            B04Need((arm == "R05" || arm == "R06" || arm == "R07" || arm == "R08")
                && mode == ExperimentalDuctSolverMode.RhsOnly && B04Field("SOLVER","RhsOnly")
                && B04Field("FIXTURE","B") && B04Field("SCENARIO","Default") && ActiveCoupledDiagnosticsIdentity != null
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD",StringComparison.OrdinalIgnoreCase)
                && B04Field("VENT_SCHEDULE","0:0") && B04Field("FAN_SCHEDULE",arm == "R08" ? "0:0" : "0:100")
                && B04Field("DOOR_SCHEDULE",arm == "R05" ? "0:0,10:1,30:0" : "0:0")
                && B04Field("GRILLE_PORT",arm == "R07" ? "outside" : "insideA")
                && B04Field("GRILLE_SCHEDULE",arm == "R06" || arm == "R07" ? "0:1,10:0,30:1" : "0:1")
                && B04Field("DUCT_SCHEDULE",arm == "R08" ? "0:1,10:0,30:1" : "0:1"), "B v4 schedule/scope");
        }

        private static string B04Path(string stage,long ordinal)
            => Path.Combine(B04Root(),"result",(B05Trial?"b05-":"b04-")+stage+"-"+ordinal.ToString("D4",System.Globalization.CultureInfo.InvariantCulture)+".json");
        private static StringBuilder B04Header(string schema,long ordinal)
        {
            var b = new StringBuilder(); b.Append("{\"schema\":"); MatrixTraceString(b,B05Trial?schema.Replace(".b04.",".b05."):schema);
            b.Append(",\"assemblyMvid\":"); MatrixTraceString(b,typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            b.Append(",\"runId\":"); MatrixTraceString(b,Path.GetFileName(B04Root().TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
            b.Append(",\"arm\":"); MatrixTraceString(b,GuardedPortRequest(B05Trial?"SCENARIO":"B04_ARM"));
            if(B05Trial) b.Append(",\"protocol\":\"b05-v1\"");
            else if(B04Field("B04_AFFINE", "v2")) b.Append(",\"protocol\":\"v2\"");
            return b.Append(",\"solve\":").Append(ordinal);
        }
        private static void B04Vector(StringBuilder b,string name,int length,Func<int,double> value)
        { b.Append(",\"").Append(name).Append("\":"); MatrixTraceArray(b,length,value); }
        private static void B04FieldArray(StringBuilder b,string name,float[] values)
        { B04Vector(b,name,values.Length,i=>values[i]); }
        private static void B04DoubleArray(StringBuilder b,string name,double[] values)
        { B04Vector(b,name,values.Length,i=>values[i]); }
        private static void B04IntArray(StringBuilder b,string name,int[] values)
        { B04Vector(b,name,values.Length,i=>values[i]); }
        private static void B04Number(StringBuilder b,string name,double value)
        { b.Append(",\"").Append(name).Append("\":"); MatrixTraceNumber(b,value); }
        private static bool B04Selected(long n) => B05Trial ? n==1||n==20||n==40 : n==1||n==10||n==11||n==30||n==31||n==40;

        // A's existing strict support selector owns eligibility; no new region
        // predicate and no second independent correction on the same cells.
        private RestrictedAtmosphericSupport.Decision[] B04AtmosphericBasis(float[] physicalX,float[] physicalZ,CoupledCoarseSystem basis)
        {
            var groups = new List<RestrictedAtmosphericSupport.Decision>();
            foreach(var d in ClassifyAtmosphericSupports(physicalX,physicalZ,basis))
                if(d.Eligible) groups.Add(d);
            return groups.ToArray();
        }
        private void B04RequireAtmosphericBasis(float[] physicalX,float[] physicalZ,CoupledCoarseSystem basis,
            RestrictedAtmosphericSupport.Decision[] expected)
        {
            if(expected==null)return;
            var current=B04AtmosphericBasis(physicalX,physicalZ,basis);
            B04Need(current.Length==expected.Length,"atmospheric support count changed inside solve");
            for(int i=0;i<current.Length;i++)
                B04Need(current[i].Enclosure==expected[i].Enclosure && DynamicStateCheckpoint.Equal(current[i].Cells,expected[i].Cells),
                    "atmospheric support changed inside solve");
        }
        private LocalAtmosphereSolverPath SolveAffineNative(int iterations,LocalAtmosphereSettings settings,float sky,
            float h,float dt,float toSolver,float k,float[] alpha,float[] beta,float[] pn,float[] rhs,ExperimentalDuctSolverMode mode,
            float[] physicalX,float[] physicalZ)
        {
            try { return SolveAffineNativeCore(iterations,settings,sky,h,dt,toSolver,k,alpha,beta,pn,rhs,mode,physicalX,physicalZ); }
            catch { AbandonDynamicPreparation(); throw; }
        }
        private LocalAtmosphereSolverPath SolveAffineNativeCore(int iterations,LocalAtmosphereSettings settings,float sky,
            float h,float dt,float toSolver,float k,float[] alpha,float[] beta,float[] pn,float[] rhs,ExperimentalDuctSolverMode mode,
            float[] physicalX,float[] physicalZ)
        {
            bool boundary=B05Requested;
            if(boundary) B05Validate(iterations,settings,mode); else B04Validate(iterations,settings,mode);
            bool joint=boundary || B04Field("B04_AFFINE","v2");
            double pressureLimit=boundary?B05PressureLimitPa:B04PressureLimitPa;
            double flowLimit=boundary?B05FlowLimitQ:B04FlowLimitQ;
            double recordLimit=boundary?B05RecordLimitQ:B04TransportLimitQ;
            B04Need(joint ? physicalX!=null && physicalZ!=null : physicalX==null && physicalZ==null,"physical face capture policy");
            if (!boundary && B04Field("B04_ARM","R09"))
            {
                B04Need(!HasActiveDuctCoupling() && dynamicPreparationLease == null,"inactive dispatch must not acquire affine lease");
                long ordinal=ActiveRegressionSolveTrace.Completed+1L;
                var path=SolveLegacyCompressibleIterations(iterations,settings,sky,h,dt,toSolver,k,alpha,beta,pn,rhs);
                var b=B04Header("ao.b04.inactive.v1",ordinal); b.Append(",\"path\":"); MatrixTraceString(b,path.ToString());
                GuardedWriteEvidence(B04Path("inactive",ordinal),b.Append('}').ToString());
                return path;
            }
            var net=Ducts; var session=System.Threading.Volatile.Read(ref coupledDiagnosticSession);
            B04Need(session!=null && session.Enabled && b04PendingNetwork==null && HasActiveDuctCoupling()
                && net!=null && net.Prepared && !net.Recorded
                && net.RegressionImpedanceDivisor==1 && Size<=GuardedPortBlock.MaxCells,"active preparation/previous Finish");
            if(boundary) B05RequirePreparedSky(net);
            else B04Need(net.Grilles.Length==4 && net.Skies.Length==0 && net.Fans.Length==1,"B04 topology");
            foreach(var g in net.Grilles) B04Need(g.Floor,"unsupported non-floor grille");
            var run=session.Begin();
            B04Need(run.Ordinal>=1 && run.Ordinal<=40,"measurement ordinal");
            string fault=GuardedPortRequest("B04_FAULT");
            bool inject=!string.IsNullOrEmpty(fault);
            B04Need(!inject || run.Ordinal==1,"fault ordinal");
            int updatesCompleted=0;
            var pressureBefore=new DynamicStateCheckpoint();
            pressureBefore.ArraySlot(()=>Pressure.Read); pressureBefore.ArraySlot(()=>Pressure.Write);
            pressureBefore.ArraySlot(()=>net.Fs); pressureBefore.ArraySlot(()=>net.FRecorded); pressureBefore.ArraySlot(()=>net.PortEvalUnits);
            pressureBefore.ArraySlot(()=>ductPort,v=>ductPort=v); pressureBefore.ArraySlot(()=>ductEval,v=>ductEval=v); pressureBefore.ArraySlot(()=>ductShift,v=>ductShift=v);
            pressureBefore.Scalar(()=>net.Recorded,v=>net.Recorded=v); pressureBefore.Scalar(()=>ductLastWasCoarse,v=>ductLastWasCoarse=v);
            pressureBefore.Scalar(()=>LastSolveSweeps,v=>LastSolveSweeps=v);
            var coefficientsBefore=DynamicChokeCheckpoint(beta,rhs);
            var immutable=new DynamicStateCheckpoint();
            bool recordStarted=false, published=false; long serial=0; string pathEvidence=B04Path("record",run.Ordinal);
            try
            {
                B04Need(!File.Exists(pathEvidence) && !File.Exists(pathEvidence+".tmp"),"duplicate Record evidence");
                serial=AcquireDynamicPreparation(net);
                var omega=EnsureSorOmegaMap(sky,B04FixedOmegaTrial?B04TrialOmega:settings.CompressibleSorOmega,
                    Math.Max(0f,settings.CompressibleSorOmegaScale),iterations);
                if(B04FixedOmegaTrial)
                    B04Need(Array.TrueForAll(omega,value=>value==B04TrialOmega),"fixed omega map mismatch");
                immutable.ArraySlot(()=>ObstacleMask); immutable.ArraySlot(()=>alpha); immutable.ArraySlot(()=>pn); immutable.ArraySlot(()=>omega);
                immutable.ArraySlot(()=>RoofMask); immutable.ArraySlot(()=>enclosureOf); immutable.ArraySlot(()=>enclosureHole);
                immutable.ArraySlot(()=>chokeBaseX); immutable.ArraySlot(()=>chokeBaseZ); immutable.ArraySlot(()=>chokeBaseSky);
                immutable.ArraySlot(()=>VelocityX.Read); immutable.ArraySlot(()=>VelocityZ.Read); immutable.ArraySlot(()=>Temperature.Read);
                if(boundary)
                {
                    // Sky-specific preparation data is immutable until Finish.
                    // The existing lease also checks the represented Y/F0.
                    immutable.ArraySlot(()=>net.SkyOpen); immutable.ArraySlot(()=>net.SkyWindHeadPa);
                    immutable.ArraySlot(()=>net.SkyKey); immutable.ArraySlot(()=>net.SkyGrille);
                    immutable.ArraySlot(()=>net.SkyQ);
                }
                string skip; var basis=BuildCoupledCoarseSystem(net,Pressure.Read,out skip);
                if(boundary) B05RequireDuctBasis(basis,skip);
                else B04Need(basis!=null && basis.Groups.Length>0,"expected eligible support: "+skip);
                var groups=basis==null?new int[0][]:Array.ConvertAll(basis.Groups,g=>(int[])g.Cells.Clone());
                RestrictedAtmosphericSupport.Decision[] atmospheric=null;
                if(joint)
                {
                    // Existing preparation owns the current enclosure/aggregate cache.
                    // One constant indicator per complete eligible A enclosure is
                    // sufficient for the observed slow common mode. Do not add
                    // overlapping aggregate indicators or relax the existing cap.
                    atmospheric=B04AtmosphericBasis(physicalX,physicalZ,basis);
                    var joined=new List<int[]>(groups);
                    foreach(var d in atmospheric) joined.Add((int[])d.Cells.Clone());
                    int total=0; foreach(var cells in joined)total+=cells.Length;
                    B04Need((boundary || atmospheric.Length>0) && joined.Count<=16 && total<=4096,"joint basis bounds/eligibility");
                    groups=joined.ToArray();
                }
                // Null, not an empty array, is the core's no-coarse contract.
                if(groups.Length==0) groups=null;
                var extraBlock=boundary?B05OpenBlockCells(net,groups):null;
                var response=CaptureDynamicResponse(net).Capture();
                Action require=()=> { RequireDynamicPreparation(net); B04Need(nozzlePumps.Count==0 && immutable.Matches(),"fixed input/topology changed");
                    if(boundary) B05RequirePreparedSky(net); };
                require(); DynamicCheckChoke(beta);
                var input=new GuardedPortBlock.Input {Width=Width,Height=Height,Sweeps=iterations,Pressure=Pressure.Read,
                    Mask=ObstacleMask,Alpha=alpha,Beta=beta,Pn=pn,Rhs=rhs,X=FaceOpenX,Z=FaceOpenZ,Omega=omega,
                    CoarseGroups=groups,AdditionalBlockCells=extraBlock,PressureLimitPa=pressureLimit,FlowLimitQ=flowLimit};
                var initialFlow=(double[])net.Fs.Clone();
                var result=AffineDynamicSolve.Run(input,serial,()=>CaptureDynamicResponse(net),require,initialFlow,u=>{
                    B04Need(GuardedSame(u.X,FaceOpenX)&&GuardedSame(u.Z,FaceOpenZ)&&GuardedSame(u.Beta,beta)&&GuardedSame(u.Rhs,rhs),"live/scratch epoch mismatch");
                    DynamicRequireUpdateState(beta,chokeCandidateStamp);
                    DynamicApplyChoke(u.CopyPressure(),beta,rhs,h,dt,toSolver,k,_=>{});
                    B04RequireAtmosphericBasis(physicalX,physicalZ,basis,atmospheric);
                    Array.Copy(FaceOpenX,u.X,Size); Array.Copy(FaceOpenZ,u.Z,Size); Array.Copy(beta,u.Beta,Size); Array.Copy(rhs,u.Rhs,Size);
                    updatesCompleted++;
                },(p,f)=>net.EvaluateFlows(p,f,null),
                    fault=="AfterUpdate"?DynamicGuardedSolve.Fault.AfterUpdate:DynamicGuardedSolve.Fault.None);
                var final=result.Solve.Final;
                require(); DynamicCheckChoke(beta);
                B04RequireAtmosphericBasis(physicalX,physicalZ,basis,atmospheric);
                if(joint)
                {
                    int corrections=0;
                    foreach(var window in result.Solve.Windows) foreach(var frame in window.Solve.Frames)
                    {
                        if(frame.CoarseRows==null)continue;
                        int row=0;
                        for(int g=0;g<groups.Length;g++) foreach(int c in groups[g])
                        {
                            B04Need(row<frame.CoarseRows.Length && frame.CoarseRows[row][0]==c && frame.CoarseRows[row][1]==g,
                                "joint correction membership"); row++;
                        }
                        B04Need(row==frame.CoarseRows.Length,"joint correction coverage"); corrections++;
                    }
                    B04Need(corrections==(groups==null?0:3),"joint correction cadence");
                }
                B04Need(result.Generation==serial && pressureBefore.Matches() && GuardedSame(final.X,FaceOpenX)
                    && GuardedSame(final.Z,FaceOpenZ)&&GuardedSame(final.Beta,beta)&&GuardedSame(final.Rhs,rhs),"terminal represented state");
                var exact=new double[net.Grilles.Length]; net.EvaluateFlows(final.Pressure,exact,null);
                B04Need(GuardedSame(exact,result.FullFlow),"terminal exact flow");
                foreach(double f in exact) B04Need(Math.Abs(f)/net.FPerQ<=recordLimit,"terminal flow exceeds transport screen");
                recordStarted=true;
                Array.Copy(final.Pressure,Pressure.Read,Size); Array.Copy(exact,net.Fs,exact.Length);
                LastSolveSweeps=iterations; ductLastWasCoarse=false; DuctsEndSolve(Pressure.Read);
                B04Need(net.Recorded && GuardedSame(net.FRecorded,exact) && GuardedSame(net.PortEvalUnits,result.PortUnits)
                    && GuardedSame(Pressure.Read,final.Pressure),"Record mismatch");
                MarkDynamicRecorded(net);
                B04Need(fault!="AfterRecord","injected after Record receipt");
                if(run.Sampled)
                {
                    // No lagged RHS in this solver: use the actual exact pre-Record flow.
                    TryCaptureCoupledDiagnosticSample(run,net,Pressure.Read,exact,true,mode);
                    B04Need(run.FinalValid && run.Recorded,"invalid final diagnostics");
                }
                B04WriteRecord(pathEvidence,run.Ordinal,serial,response,basis,result,net,atmospheric,physicalX,physicalZ); published=true;
                session.Complete(run);
                b04PendingNetwork=net; b04PendingOrdinal=run.Ordinal; b04PendingGeneration=serial;
                return LocalAtmosphereSolverPath.CoupledRhsSor;
            }
            catch(Exception ex)
            {
                // Diagnostic only. Capture the live represented coefficients before
                // rollback, NOT the discarded scratch iterate. Never allow an
                // observation failure to prevent the existing recovery path.
                string envelopeCaptureError=null;
                if(!recordStarted && serial>0 && joint && B04Field("B04_ARM","R06")
                    && B04Field("B04_ENVELOPE_DIAG","1") && ex.Message.Contains("pressure envelope"))
                {
                    try { B04WriteEnvelopeSnapshot(run.Ordinal,serial,net,alpha,beta,pn,rhs,dt,toSolver,h); }
                    catch(Exception captureError) { envelopeCaptureError=captureError.ToString(); }
                }
                bool recordedAtFault=net.Recorded;
                bool receiptAtFault=dynamicPreparationReceipt!=null;
                var stageAtFault=dynamicPreparation==null?DuctPreparationIdentity.Stage.Empty:dynamicPreparation.CurrentStage;
                var errors=new List<Exception>();
                try { coefficientsBefore.Restore(); } catch(Exception e) { errors.Add(e); }
                try { pressureBefore.Restore(); } catch(Exception e) { errors.Add(e); }
                try { AbandonDynamicPreparation(); } catch(Exception e) { errors.Add(e); }
                try { session.Fail(); } catch(Exception e) { errors.Add(e); }
                bool coefficientsRestored=coefficientsBefore.Matches(), pressureRestored=pressureBefore.Matches(), fixedInputsUnchanged=immutable.Matches();
                bool leaseRetired=dynamicPreparationLease==null && dynamicPreparationReceipt==null
                    && dynamicPreparation!=null && dynamicPreparation.CurrentStage==DuctPreparationIdentity.Stage.Empty;
                bool noPending=b04PendingNetwork==null && b04PendingOrdinal==0 && b04PendingGeneration==0;
                bool restored=errors.Count==0 && coefficientsRestored && pressureRestored && fixedInputsUnchanged;
                if(inject) restored=restored && leaseRetired && noPending && !net.Recorded && !published;
                try {
                    if(published && File.Exists(pathEvidence)) File.Delete(pathEvidence);
                    var b=B04Header("ao.b04.rejection.v1",run.Ordinal).Append(",\"generation\":").Append(serial)
                        .Append(",\"recordStarted\":").Append(recordStarted?"true":"false")
                        .Append(",\"ownedRestored\":").Append(restored?"true":"false").Append(",\"reason\":");
                    MatrixTraceString(b,ex.ToString());
                    if(inject) {
                        b.Append(",\"fault\":"); MatrixTraceString(b,fault);
                        b.Append(",\"stageAtFault\":"); MatrixTraceString(b,stageAtFault.ToString());
                        b.Append(",\"updatesCompleted\":").Append(updatesCompleted)
                            .Append(",\"recordedAtFault\":").Append(recordedAtFault?"true":"false")
                            .Append(",\"receiptAtFault\":").Append(receiptAtFault?"true":"false")
                            .Append(",\"recordedAfterRollback\":").Append(net.Recorded?"true":"false")
                            .Append(",\"coefficientsRestored\":").Append(coefficientsRestored?"true":"false")
                            .Append(",\"pressureAndRecordRestored\":").Append(pressureRestored?"true":"false")
                            .Append(",\"fixedInputsUnchanged\":").Append(fixedInputsUnchanged?"true":"false")
                            .Append(",\"leaseRetired\":").Append(leaseRetired?"true":"false")
                            .Append(",\"noPendingHandoff\":").Append(noPending?"true":"false")
                            .Append(",\"published\":").Append(published?"true":"false");
                    }
                    if(envelopeCaptureError!=null) { b.Append(",\"envelopeCaptureError\":"); MatrixTraceString(b,envelopeCaptureError); }
                    GuardedWriteEvidence(B04Path("reject",run.Ordinal),b.Append('}').ToString());
                } catch(Exception e) { errors.Add(e); }
                if(!restored || errors.Count>0) { errors.Insert(0,ex); throw new AggregateException("B04 affine recovery/evidence failure",errors); }
                throw;
            }
        }

        // Failure-only observation for the R06 source/accounting question.
        // Pressure.Read is still the post-setup seed; the detached rejected
        // scratch pressure is deliberately not presented as the live field.
        private void B04WriteEnvelopeSnapshot(long ordinal,long generation,DuctNetwork net,
            float[] alpha,float[] beta,float[] pn,float[] rhs,float dt,float toSolver,float h)
        {
            RequireDynamicPreparation(net);
            var s=CaptureDynamicResponse(net).Capture();
            var p=(float[])Pressure.Read.Clone(); var f=new double[s.PortCells.Length];
            net.EvaluateFlows(p,f,null);
            RequireDynamicPreparation(net);
            B04Need(GuardedSame(p,Pressure.Read)&&s.Matches(CaptureDynamicResponse(net)),"envelope observation mutated state");
            var b=B04Header("ao.b04.envelope.v1",ordinal).Append(",\"generation\":").Append(generation)
                .Append(",\"width\":").Append(Width).Append(",\"height\":").Append(Height)
                .Append(",\"stage\":\"live_coefficients_before_rollback_seed_pressure\"")
                .Append(",\"thermalStepPresent\":").Append(thermalStep!=null?"true":"false");
            B04Number(b,"paPerUnit",s.PaPerUnit); B04Number(b,"fPerQ",s.FPerQ);
            B04Number(b,"ambientPa",AmbientSurfacePressurePa); B04Number(b,"standardPa",AtmosphereColorUtility.StandardPressurePascals);
            B04Number(b,"dt",dt); B04Number(b,"toSolver",toSolver); B04Number(b,"h",h);
            B04Number(b,"pressureLimitPa",B04PressureLimitPa);
            B04IntArray(b,"portCells",s.PortCells); B04IntArray(b,"components",s.Components);
            B04IntArray(b,"order",s.Order); B04IntArray(b,"counts",s.Counts); B04IntArray(b,"starts",s.Starts); B04IntArray(b,"offsets",s.Offsets);
            B04Vector(b,"open",s.Open.Length,i=>s.Open[i]?1:0); B04DoubleArray(b,"packedY",s.Y); B04DoubleArray(b,"f0",s.F0);
            B04DoubleArray(b,"exactFlow",f); B04FieldArray(b,"pressure",p); B04FieldArray(b,"mask",ObstacleMask);
            B04FieldArray(b,"x",FaceOpenX); B04FieldArray(b,"z",FaceOpenZ); B04FieldArray(b,"alpha",alpha);
            B04FieldArray(b,"beta",beta); B04FieldArray(b,"pn",pn); B04FieldArray(b,"rhs",rhs);
            B04FieldArray(b,"stored",StoredPressurePa); B04FieldArray(b,"temperature",Temperature.Read);
            B04FieldArray(b,"externalDivergence",externalDivergence); B04IntArray(b,"enclosure",enclosureOf);
            B04Vector(b,"thermalStep",Size,i=>thermalStep==null?0d:thermalStep[i]);
            GuardedWriteEvidence(B04Path("envelope",ordinal),b.Append('}').ToString());
        }

        private void B04WriteRecord(string path,long ordinal,long generation,DuctPreparationIdentity.Response s,
            CoupledCoarseSystem basis,AffineDynamicSolve.Result answer,DuctNetwork net,
            RestrictedAtmosphericSupport.Decision[] atmospheric,float[] physicalX,float[] physicalZ)
        {
            var b=B04Header("ao.b04.record.v1",ordinal).Append(",\"generation\":").Append(generation)
                .Append(",\"width\":").Append(Width).Append(",\"height\":").Append(Height).Append(",\"airStamp\":").Append(s.AirStamp)
                .Append(",\"finalEpoch\":").Append(answer.Solve.FinalEpoch).Append(",\"sweeps\":24,\"coarse\":")
                .Append(basis!=null || (atmospheric!=null && atmospheric.Length>0)?"true":"false");
            B04Number(b,"paPerUnit",s.PaPerUnit); B04Number(b,"fPerQ",s.FPerQ);
            if(B05Trial)
            {
                B04Number(b,"pressureLimitPa",B05PressureLimitPa); B04Number(b,"flowLimitQ",B05FlowLimitQ);
                B04Number(b,"recordLimitQ",B05RecordLimitQ); B04Number(b,"ambientPa",AmbientSurfacePressurePa);
                B04Number(b,"dt",net.LastDt); B04Number(b,"skyWindHeadPa",net.SkyWindHeadPa[0]);
                b.Append(",\"skyId\":").Append(net.Skies[0].Id).Append(",\"skyGrille\":").Append(net.SkyGrille[0])
                    .Append(",\"skyKey\":").Append(net.SkyKey[0]).Append(",\"skyActive\":").Append(net.SkyActive(0)?"true":"false");
            }
            if(B04SourceEnvelope) B04Number(b,"pressureLimitPa",B04PressureLimitPa);
            if(B04FixedOmegaTrial) B04Number(b,"fixedOmega",B04TrialOmega);
            B04IntArray(b,"portIds",s.PortIds); B04IntArray(b,"portCells",s.PortCells); B04IntArray(b,"components",s.Components);
            B04IntArray(b,"order",s.Order); B04IntArray(b,"counts",s.Counts); B04IntArray(b,"starts",s.Starts); B04IntArray(b,"offsets",s.Offsets);
            B04Vector(b,"open",s.Open.Length,i=>s.Open[i]?1:0); B04DoubleArray(b,"packedY",s.Y); B04DoubleArray(b,"f0",s.F0);
            B04DoubleArray(b,"recordedFlow",net.FRecorded); B04DoubleArray(b,"exactFlow",answer.FullFlow); B04DoubleArray(b,"recordedPressure",net.PortEvalUnits);
            if(basis==null) B04Vector(b,"portGroup",s.PortCells.Length,i=>-1);
            else B04IntArray(b,"portGroup",basis.PortGroup);
            b.Append(",\"groups\":[");
            for(int g=0;basis!=null && g<basis.Groups.Length;g++) {
                if(g>0)b.Append(','); b.Append("{\"component\":").Append(basis.Groups[g].Component);
                B04IntArray(b,"cells",basis.Groups[g].Cells); b.Append('}');
            }
            b.Append(']');
            if(atmospheric!=null)
            {
                b.Append(",\"atmosphericGroups\":[");
                for(int g=0;g<atmospheric.Length;g++)
                {
                    if(g>0)b.Append(','); b.Append("{\"enclosure\":").Append(atmospheric[g].Enclosure);
                    B04IntArray(b,"cells",atmospheric[g].Cells); b.Append('}');
                }
                b.Append(']');
            }
            if(answer.Solve.Final.AdditionalBlockCells!=null)
            {
                int[] block=answer.Solve.Windows[0].Solve.Cells;
                foreach(var w in answer.Solve.Windows)
                    B04Need(DynamicStateCheckpoint.Equal(block,w.Solve.Cells),"implicit block membership changed");
                B04IntArray(b,"blockCells",block);
            }
            b.Append(",\"updates\":[");
            for(int i=0;i<answer.Solve.Transitions.Count;i++) {
                if(i>0)b.Append(','); var t=answer.Solve.Transitions[i];
                b.Append('[').Append(t.CompletedSweeps).Append(',').Append(t.BeforeEpoch).Append(',').Append(t.AfterEpoch).Append(']');
            }
            b.Append("],\"frames\":["); int sweep=0;
            foreach(var w in answer.Solve.Windows) foreach(var f in w.Solve.Frames) {
                if(sweep>0)b.Append(','); b.Append("{\"sweep\":").Append(++sweep).Append(",\"epoch\":").Append(w.Epoch)
                    .Append(",\"coarse\":").Append(f.CoarseRows!=null?"true":"false").Append(",\"residualGuard\":").Append(f.ResidualGuardUsed?"true":"false");
                B04Number(b,"maxPa",Math.Max(f.MaxPressurePa,w.Solve.InitialMaxPa)); B04Number(b,"maxQ",Math.Max(f.MaxFlowQ,w.Solve.InitialMaxQ));
                B04Number(b,"blockEnergyUpper",f.EnergyUpper);
                if(f.BlockSkippedEnergy)
                {
                    B04Need(B05Trial && answer.Solve.Final.AdditionalBlockCells!=null && !f.ResidualGuardUsed
                        && f.EnergyUpper==0d && f.BlockSkippedEnergyUpper>0d
                        && f.BlockSkipResidualBefore<=f.BlockSkipResidualFloor && f.BlockSkipResidualTrial<=f.BlockSkipResidualFloor
                        && GuardedSame(f.Before,f.After),"extended block skip classification");
                    B04Number(b,"blockSkippedEnergyUpper",f.BlockSkippedEnergyUpper);
                    B04Number(b,"blockSkipResidualBefore",f.BlockSkipResidualBefore);
                    B04Number(b,"blockSkipResidualTrial",f.BlockSkipResidualTrial);
                    B04Number(b,"blockSkipResidualFloor",f.BlockSkipResidualFloor);
                    b.Append(",\"blockUnchanged\":true");
                }
                if(f.ResidualGuardUsed) { B04Number(b,"blockResidualAfter",f.BlockResidualAfter); B04Number(b,"blockResidualLimit",f.BlockResidualLimit); }
                if(f.CoarseRows!=null) {
                    if(atmospheric!=null) b.Append(",\"jointRows\":").Append(f.CoarseRows.Length);
                    B04Number(b,"coarseEnergyUpper",f.CoarseEnergyUpper);
                    if(f.CoarseSkippedEnergy)
                    {
                        B04Need(!f.ResidualGuardUsed && f.CoarseSkippedEnergyUpper>0 && double.IsNaN(f.CoarseEnergyUpper),"coarse skip classification");
                        foreach(var row in f.CoarseRows)
                            B04Need(row[11]==row[12],"coarse skip pressure changed");
                        foreach(double shift in f.CoarseShift) B04Need(shift==0d,"coarse skip shift");
                        B04Need(GuardedSame(f.Flow,f.CoarseFlow),"coarse skip flow changed");
                        B04Number(b,"coarseSkippedEnergyUpper",f.CoarseSkippedEnergyUpper);
                        b.Append(",\"coarseUnchanged\":true");
                    }
                    if(f.ResidualGuardUsed) { B04Number(b,"coarseResidualAfter",f.CoarseResidualAfter); B04Number(b,"coarseResidualLimit",f.CoarseResidualLimit); }
                }
                b.Append('}');
            }
            b.Append(']'); B04DoubleArray(b,"initialResidual",answer.Solve.Windows[0].Solve.InitialResidual);
            B04DoubleArray(b,"finalResidual",answer.Solve.Windows[answer.Solve.Windows.Count-1].Solve.FinalResidual);
            if(B04Selected(ordinal)) {
                var a=answer.Solve.Final; B04FieldArray(b,"pressure",a.Pressure); B04FieldArray(b,"mask",a.Mask);
                if(B05Trial) { B04IntArray(b,"airComponent",airMoverComponents); B04IntArray(b,"enclosure",enclosureOf); }
                B04FieldArray(b,"x",a.X); B04FieldArray(b,"z",a.Z); B04FieldArray(b,"alpha",a.Alpha);
                B04FieldArray(b,"beta",a.Beta); B04FieldArray(b,"pn",a.Pn); B04FieldArray(b,"rhs",a.Rhs); B04FieldArray(b,"omega",a.Omega);
                if(atmospheric!=null)
                {
                    B04FieldArray(b,"roof",RoofMask); B04FieldArray(b,"physicalX",physicalX); B04FieldArray(b,"physicalZ",physicalZ);
                    B04FieldArray(b,"ventX",chokeBaseX); B04FieldArray(b,"ventZ",chokeBaseZ);
                }
            }
            GuardedWriteEvidence(path,b.Append('}').ToString());
        }

        // Called only after actual FinishDucts and gas batch enqueue. This is
        // pressure-to-transport handoff evidence, not a gas-consumption ledger.
        internal void B04CaptureQueuedTransport(DuctNetwork net,int substeps)
        {
            if(b04PendingNetwork==null)return;
            B04Need(ReferenceEquals(net,b04PendingNetwork) && dynamicPreparationLease==null && net.Recorded && !net.Prepared
                && substeps>0,"Finish receipt/queue mismatch");
            var b=B04Header("ao.b04.queued.v1",b04PendingOrdinal).Append(",\"generation\":").Append(b04PendingGeneration)
                .Append(",\"substeps\":").Append(substeps); B04Number(b,"dt",net.LastDt);
            B04DoubleArray(b,"grilleQ",net.GrilleQ); B04DoubleArray(b,"chainQ",net.ChainQ); B04DoubleArray(b,"nodeAmount",net.NodeAmount);
            if(B05Trial)
            {
                B04Need(net.Skies.Length==1 && net.SkyActive(0),"missing finished sky terminal");
                B04DoubleArray(b,"skyQ",net.SkyQ);
                b.Append(",\"skyId\":").Append(net.Skies[0].Id).Append(",\"skyGrille\":").Append(net.SkyGrille[0]);
            }
            GuardedWriteEvidence(B04Path("queued",b04PendingOrdinal),b.Append('}').ToString());
            b04PendingNetwork=null; b04PendingOrdinal=b04PendingGeneration=0;
        }
    }
}
