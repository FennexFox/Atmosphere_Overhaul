using System;
using System.Globalization;
using System.IO;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        internal int[] RegressionGuardedRegionCells { get; set; }
        private static string GuardedPortRequest(string key) => Environment.GetEnvironmentVariable("AO_REGRESSION_"+key);
        private static void GuardedPortNeed(bool ok,string reason)
        { if(!ok) throw new InvalidOperationException("GuardedPortBlock: "+reason); }
        private static bool GuardedSame(float[] a,float[] b)
        {
            if(a.Length!=b.Length)return false;
            for(int i=0;i<a.Length;i++)if(BitConverter.SingleToInt32Bits(a[i])!=BitConverter.SingleToInt32Bits(b[i]))return false;
            return true;
        }
        private static bool GuardedSame(double[] a,double[] b)
        {
            if(a.Length!=b.Length)return false;
            for(int i=0;i<a.Length;i++)if(BitConverter.DoubleToInt64Bits(a[i])!=BitConverter.DoubleToInt64Bits(b[i]))return false;
            return true;
        }
        private static void GuardedNumbers(StringBuilder b,int n,Func<int,double> get)
        {
            b.Append('[');for(int i=0;i<n;i++){if(i!=0)b.Append(',');b.Append(get(i).ToString("R",CultureInfo.InvariantCulture));}b.Append(']');
        }
        private static void GuardedVector(StringBuilder b,double[] a) => GuardedNumbers(b,a.Length,i=>a[i]);
        private string GuardedEvidenceHeader(string status)
        {
            return "{\"schema\":\"ao.guarded-port.v1\",\"assemblyMvid\":\""+typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D")
                +"\",\"runId\":\""+Path.GetFileName(GuardedPortRequest("ROOT").TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar))+"\",\"status\":\""+status+"\",\"width\":"+Width+",\"height\":"+Height;
        }
        private static void GuardedWriteEvidence(string path,string json)
        {
            // A second attempt must not replace the first proof. Temp+rename
            // avoids accepting a truncated record after an interrupted write.
            string tmp=path+".tmp";
            File.WriteAllText(tmp,json,new UTF8Encoding(false));File.Move(tmp,path);
        }
        // Only called after all scratch sweeps and the historical stiffness check
        // succeeded, but a terminal acceptance check is about to reject the solve.
        // Serialize port/coarse proof and fixture region, not whole-map native arrays.
        private static string GuardedR14RejectedScratch(GuardedPortBlock.Input input,GuardedPortBlock.Result answer,
            int divisor,double stiffness,double finalPa,double finalQ,double regionalPa,int[] regionCells)
        {
            var b=new StringBuilder(8192);
            b.Append("{\"stiffnessDivisor\":").Append(divisor)
                .Append(",\"stiffness\":").Append(stiffness.ToString("R",CultureInfo.InvariantCulture))
                .Append(",\"finalMaxPa\":").Append(finalPa.ToString("R",CultureInfo.InvariantCulture))
                .Append(",\"finalMaxQ\":").Append(finalQ.ToString("R",CultureInfo.InvariantCulture))
                .Append(",\"pressureGate\":").Append(regionalPa<=5d?"true":"false")
                .Append(",\"flowGate\":").Append(finalQ<=.05d?"true":"false")
                .Append(",\"residualGate\":").Append(answer.FinalResidual[1]<=answer.InitialResidual[1]?"true":"false")
                .Append(",\"paPerUnit\":").Append(input.PaPerUnit.ToString("R",CultureInfo.InvariantCulture))
                .Append(",\"fPerQ\":").Append(input.FPerQ.ToString("R",CultureInfo.InvariantCulture))
                .Append(",\"initialMaxPa\":").Append(answer.InitialMaxPa.ToString("R",CultureInfo.InvariantCulture))
                .Append(",\"initialMaxQ\":").Append(answer.InitialMaxQ.ToString("R",CultureInfo.InvariantCulture));
            int maxCell=0;
            for(int c=1;c<answer.Pressure.Length;c++)
                if(Math.Abs(answer.Pressure[c])>Math.Abs(answer.Pressure[maxCell]))maxCell=c;
            b.Append(",\"maxPressureCell\":").Append(maxCell)
                .Append(",\"maxPressureSignedPa\":").Append(((double)answer.Pressure[maxCell]*input.PaPerUnit).ToString("R",CultureInfo.InvariantCulture))
                .Append(",\"initialResidual\":");GuardedVector(b,answer.InitialResidual);
            b.Append(",\"finalResidual\":");GuardedVector(b,answer.FinalResidual);
            b.Append(",\"ports\":");GuardedNumbers(b,input.Ports.Length,i=>input.Ports[i]);
            b.Append(",\"cells\":");GuardedNumbers(b,answer.Cells.Length,i=>answer.Cells[i]);
            b.Append(",\"Y\":[");for(int g=0;g<input.Ports.Length;g++){if(g!=0)b.Append(',');int row=g;GuardedNumbers(b,input.Ports.Length,h=>input.Y[row,h]);}b.Append(']');
            b.Append(",\"F0\":");GuardedVector(b,input.F0);
            b.Append(",\"rows\":[");for(int i=0;i<answer.Rows.Length;i++){if(i!=0)b.Append(',');GuardedVector(b,answer.Rows[i]);}b.Append(']');
            b.Append(",\"initialPortPressure\":");GuardedNumbers(b,answer.Cells.Length,i=>input.Pressure[answer.Cells[i]]);
            b.Append(",\"initialFlow\":");GuardedVector(b,input.InitialFlow);
            b.Append(",\"frames\":[");for(int i=0;i<answer.Frames.Count;i++)
            {
                if(i!=0)b.Append(',');var frame=answer.Frames[i];b.Append("{\"sweep\":").Append(i+1);
                b.Append(",\"before\":");GuardedVector(b,frame.Before);b.Append(",\"after\":");GuardedVector(b,frame.After);
                b.Append(",\"neighbours\":");GuardedVector(b,frame.Neighbours);b.Append(",\"flow\":");GuardedVector(b,frame.Flow);
                b.Append(",\"maxPa\":").Append(frame.MaxPressurePa.ToString("R",CultureInfo.InvariantCulture))
                    .Append(",\"maxQ\":").Append(frame.MaxFlowQ.ToString("R",CultureInfo.InvariantCulture))
                    .Append(",\"energyUpper\":").Append(frame.EnergyUpper.ToString("R",CultureInfo.InvariantCulture));
                GuardedCoarseEvidence(b,frame);b.Append('}');
            }
            b.Append("],\"finalScratchFlow\":");GuardedVector(b,answer.Flow);
            b.Append(",\"finalScratchPorts\":");GuardedNumbers(b,input.Ports.Length,i=>answer.Pressure[input.Ports[i]]);
            GuardedRegionEvidence(b,answer,regionalPa,regionCells);
            return b.Append('}').ToString();
        }
        private static void GuardedCoarseEvidence(StringBuilder b,GuardedPortBlock.Frame frame)
        {
            if(frame.CoarseRows==null)return;
            b.Append(",\"coarse\":{\"rows\":[");
            for(int i=0;i<frame.CoarseRows.Length;i++){if(i!=0)b.Append(',');GuardedVector(b,frame.CoarseRows[i]);}
            b.Append("],\"shift\":");GuardedVector(b,frame.CoarseShift);
            b.Append(",\"ports\":");GuardedVector(b,frame.CoarsePorts);
            b.Append(",\"flow\":");GuardedVector(b,frame.CoarseFlow);
            b.Append(",\"energyUpper\":").Append(frame.CoarseEnergyUpper.ToString("R",CultureInfo.InvariantCulture)).Append('}');
        }
        private static void GuardedRegionEvidence(StringBuilder b,GuardedPortBlock.Result answer,double regionalPa,int[] cells)
        {
            b.Append(",\"coarseCandidate\":\"native-component-rounded-galerkin-v1\",\"finalRegionalMaxPa\":").Append(regionalPa.ToString("R",CultureInfo.InvariantCulture));
            b.Append(",\"regionCells\":");GuardedNumbers(b,cells.Length,i=>cells[i]);
            b.Append(",\"regionPressure\":");GuardedNumbers(b,cells.Length,i=>answer.Pressure[cells[i]]);
        }
        private LocalAtmosphereSolverPath RunGuardedPortBlock(int iterations,float[] omega,float[] alpha,float[] beta,float[] pn,float[] rhs,
            ExperimentalDuctSolverMode mode,DuctNetwork net,CoupledDiagnosticSession diagnosticSession,CoupledDiagnosticRun diagnosticRun
#if AO_B10_BOUNDED
            , LocalAtmosphereSettings captureSettings=null,float captureSky=float.NaN
#endif
            )
        {
            bool sor=omega!=null;
            // Keep the nominal C path and admit only the exact historical B v4
            // prepared replay for R14-C. Coarse only for this replay; no active fan or higher divisor.
            bool r14=GuardedPortRequest("FIXTURE")=="B";
            int divisor=net.RegressionImpedanceDivisor;
            GuardedPortNeed(mode==ExperimentalDuctSolverMode.RhsOnly&&diagnosticRun.Ordinal==1&&diagnosticRun.Sampled
                &&GuardedPortRequest("OPERATION")=="run"&&(r14||GuardedPortRequest("FIXTURE")=="C")&&GuardedPortRequest("SCENARIO")=="Default"
                &&GuardedPortRequest("PROFILE")=="Off"&&GuardedPortRequest("MEASURE")=="1"&&GuardedPortRequest("WARMUP")=="0"
                &&GuardedPortRequest("DUCT_PRESSURE_PA")== (r14?"1":"200")
                &&GuardedPortRequest("LOBE_PRESSURE_DIFFERENCE_PA")== (r14?"1":"200")
                &&(r14?(!sor&&iterations==23&&(divisor==1||divisor==128)
                    &&GuardedPortRequest("STIFFNESS_DIVISOR")==divisor.ToString(CultureInfo.InvariantCulture)
                    &&GuardedPortRequest("GUARDED_PORT_FAULT")=="None"&&GuardedPortRequest("GRILLE_PORT")=="insideA"):
                    (divisor==1&&GuardedPortRequest("STIFFNESS_DIVISOR")=="0"
                    &&GuardedPortRequest("ROOM_WIDTH")=="12"&&GuardedPortRequest("ROOM_HEIGHT")=="12"
                    &&GuardedPortRequest("CORRIDOR_LENGTH")=="9"&&GuardedPortRequest("CORRIDOR_WIDTH")=="1"))
                &&GuardedPortRequest("FAN_SCHEDULE")=="0:0"&&GuardedPortRequest("VENT_SCHEDULE")=="0:0"
                &&GuardedPortRequest("DOOR_SCHEDULE")=="0:0"&&GuardedPortRequest("GRILLE_SCHEDULE")=="0:1"
                &&GuardedPortRequest("DUCT_SCHEDULE")=="0:1"&&GuardedPortRequest("NATIVE_PROBE")=="None"
                &&(sor?iterations==24:iterations==23),"unsupported isolated request");
            foreach(string flag in new[]{"MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH","FROZEN_TERMINAL_PROJECTION",
                "ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE","TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP"})
                GuardedPortNeed(GuardedPortRequest(flag)=="0","incompatible probe "+flag);
            string root=GuardedPortRequest("ROOT");
            GuardedPortNeed(!string.IsNullOrEmpty(root)&&File.Exists(Path.Combine(root,"ao-regression.marker")),"missing isolation marker");
            string path=Path.Combine(root,"result","guarded-port-block.json");
            GuardedPortNeed(!File.Exists(path)&&!File.Exists(path+".tmp"),"duplicate guarded attempt");
            if(r14)
            {
                var fields=File.ReadAllText(Path.Combine(root,"fixture-base.txt")).Trim().Split(',');
                GuardedPortNeed(fields.Length==13&&fields[0]=="ao.fixture-base.v4"&&fields[1]=="B"
                    &&string.Equals(fields[12],"989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD",StringComparison.OrdinalIgnoreCase),"historical B fixture identity");
            }
            GuardedPortNeed(net.Prepared&&!net.Recorded&&net.Grilles.Length==(r14?4:2)&&net.ComponentCount==1
                &&(!r14||net.Fans.Length>0)&&net.Skies.Length==0&&nozzlePumps.Count==0,"unsupported native topology");
            for(int f=0;f<net.Fans.Length;f++)GuardedPortNeed(net.FanSpeed[f]==0&&net.RegressionFanSpin(f)==0,"nonpassive fan");
            for(int g=0;g<net.Grilles.Length;g++)GuardedPortNeed(net.GrilleIsOpen(g)&&net.Grilles[g].Floor&&net.GrilleComponent[g]==0,"unsupported port");
            // Never swap native read/write buffers or mutate coefficients. On
            // an exception after final copying/recording, restore every buffer
            // this adapter can change, including recorded transport fields.
            var read=Pressure.Read;var write=Pressure.Write;
            var oldRead=(float[])read.Clone();var oldWrite=(float[])write.Clone();
            var oldFlow=(double[])net.Fs.Clone();var oldRecorded=(double[])net.FRecorded.Clone();var oldPorts=(double[])net.PortEvalUnits.Clone();
            bool oldCoarse=ductLastWasCoarse,oldRecord=net.Recorded;int oldSweeps=LastSolveSweeps;
            string fault=GuardedPortRequest("GUARDED_PORT_FAULT");
            GuardedPortNeed(fault=="None"||fault=="Scratch"||fault=="Record","unsupported fault mode");
            var oldScratchPort=ductPort;var oldScratchEval=ductEval;var oldScratchShift=ductShift;
            var oldScratchValues=(double[])ductPort.Clone();
            bool commitStarted=false;
            string rejectedScratch=null;
#if AO_B10_BOUNDED
            MemoryStream fullCapture=null;
#endif
            try
            {
                var input=new GuardedPortBlock.Input{Width=Width,Height=Height,Sweeps=iterations,Pressure=oldRead,Mask=ObstacleMask,
                    Alpha=alpha,Beta=beta,Pn=pn,Rhs=rhs,X=FaceOpenX,Z=FaceOpenZ,Omega=omega,Ports=new int[net.Grilles.Length],
                    Y=MatrixTracePortMatrix(net),F0=(double[])net.F0s.Clone(),InitialFlow=oldFlow,PaPerUnit=net.PaPerUnit,FPerQ=net.FPerQ,
                    PressureLimitPa=r14?16d:GuardedPortBlock.MaxPa,FlowLimitQ=r14?32d:GuardedPortBlock.MaxQ,CertifyCombinedDominance=r14,
                    Evaluate=(p,f)=>net.EvaluateFlows(p,f,null)};
                for(int g=0;g<input.Ports.Length;g++)input.Ports[g]=net.Grilles[g].Port;
                if(r14)
                {
                    string skip;var basis=BuildCoupledCoarseSystem(net,oldRead,out skip);
                    GuardedPortNeed(basis!=null&&!ExperimentalMultiAggregateBasis,"R14-C native coarse basis unavailable: "+skip);
                    input.CoarseGroups=Array.ConvertAll(basis.Groups,g=>g.Cells);
                    GuardedPortNeed(RegressionGuardedRegionCells!=null&&RegressionGuardedRegionCells.Length>0,"R14-C missing fixture region membership");
#if AO_B10_BOUNDED
                    if(Environment.GetEnvironmentVariable("AO_REGRESSION_B10_STIFF_CAPTURE")=="1")
                        fullCapture=GuardedR14FullInput(root,input,divisor,captureSettings,captureSky);
#endif
                }
                var answer=GuardedPortBlock.Solve(input,fault=="Scratch"?2:0);
                GuardedPortNeed(fault!="Scratch","injected fault did not fire");
                double regionalPa=0;
                if(r14)
                {
                    double stiffness=0,finalPa=0,finalQ=0;
                    for(int g=0;g<input.Ports.Length;g++)
                    {
                        int i=Array.IndexOf(answer.Cells,input.Ports[g]);
                        stiffness=Math.Max(stiffness,input.Y[g,g]/answer.Rows[i][1]);
                        finalQ=Math.Max(finalQ,Math.Abs(answer.Flow[g])/input.FPerQ);
                    }
                    foreach(float p in answer.Pressure)finalPa=Math.Max(finalPa,Math.Abs((double)p)*input.PaPerUnit);
                    foreach(int c in RegressionGuardedRegionCells)
                    {
                        GuardedPortNeed(c>=0&&c<Size,"R14-C invalid fixture region cell");
                        regionalPa=Math.Max(regionalPa,Math.Abs((double)answer.Pressure[c])*input.PaPerUnit);
                    }
                    double target=divisor==1 ? 0.0445005 : 5.696066;
                    GuardedPortNeed(Math.Abs(stiffness-target)<=.01*target,"historical stiffness mismatch");
                    // Preserve detached numerical evidence before rejecting. Do not
                    // expose a rejected candidate as a recorded or transported state.
                    // Only the pressure gate scope is changed; all thresholds remain fixed.
                    if(regionalPa>5d||finalQ>.05d||answer.FinalResidual[1]>answer.InitialResidual[1])
                        rejectedScratch=GuardedR14RejectedScratch(input,answer,divisor,stiffness,finalPa,finalQ,regionalPa,RegressionGuardedRegionCells);
                    GuardedPortNeed(regionalPa<=5d&&finalQ<=.05d,"R14-C final pressure/flow envelope");
                    GuardedPortNeed(answer.FinalResidual[1]<=answer.InitialResidual[1],"R14-C full-row residual did not decrease");
                }
                GuardedPortNeed(ReferenceEquals(read,Pressure.Read)&&ReferenceEquals(write,Pressure.Write)&&GuardedSame(read,oldRead)
                    &&GuardedSame(write,oldWrite)&&GuardedSame(net.Fs,oldFlow)&&!net.Recorded&&GuardedSame(net.FRecorded,oldRecorded)
                    &&GuardedSame(net.PortEvalUnits,oldPorts),"premature native write");
                commitStarted=true;
                Array.Copy(answer.Pressure,read,Size);Array.Copy(answer.Flow,net.Fs,net.Fs.Length);
                LastSolveSweeps=iterations;ductLastWasCoarse=false;DuctsEndSolve(read);
                GuardedPortNeed(net.Recorded&&GuardedSame(net.FRecorded,answer.Flow)&&GuardedSame(read,answer.Pressure)&&GuardedSame(write,oldWrite),"final recording mismatch");
                for(int g=0;g<input.Ports.Length;g++)GuardedPortNeed(net.PortEvalUnits[g]==read[input.Ports[g]],"final recorded port mismatch");
                GuardedPortNeed(fault!="Record","injected rejection after recording");
                var b=new StringBuilder(8192);b.Append(GuardedEvidenceHeader("accepted"));
                b.Append(",\"method\":\"").Append(sor?"Sor":"Jacobi").Append("\",\"sweeps\":").Append(iterations)
                    .Append(",\"coarseCorrections\":").Append(r14?3:0).Append(",\"recorded\":true,\"writeBufferUnchanged\":true,\"precommitUnchanged\":true");
                b.Append(",\"paPerUnit\":").Append(input.PaPerUnit.ToString("R",CultureInfo.InvariantCulture))
                    .Append(",\"fPerQ\":").Append(input.FPerQ.ToString("R",CultureInfo.InvariantCulture))
                    .Append(",\"initialMaxPa\":").Append(answer.InitialMaxPa.ToString("R",CultureInfo.InvariantCulture))
                    .Append(",\"initialMaxQ\":").Append(answer.InitialMaxQ.ToString("R",CultureInfo.InvariantCulture));
                if(r14)
                {
                    b.Append(",\"stiffnessDivisor\":").Append(divisor);
                    b.Append(",\"pressureLimitPa\":16,\"flowLimitQ\":32,\"initialResidual\":");GuardedVector(b,answer.InitialResidual);
                    b.Append(",\"finalResidual\":");GuardedVector(b,answer.FinalResidual);
                    double maxFinal=0;foreach(float p in answer.Pressure)maxFinal=Math.Max(maxFinal,Math.Abs((double)p)*input.PaPerUnit);
                    b.Append(",\"finalMaxPa\":").Append(maxFinal.ToString("R",CultureInfo.InvariantCulture));
                    GuardedRegionEvidence(b,answer,regionalPa,RegressionGuardedRegionCells);
                }
                b.Append(",\"ports\":");GuardedNumbers(b,input.Ports.Length,i=>input.Ports[i]);
                b.Append(",\"cells\":");GuardedNumbers(b,answer.Cells.Length,i=>answer.Cells[i]);
                b.Append(",\"Y\":[");for(int g=0;g<input.Ports.Length;g++){if(g!=0)b.Append(',');int row=g;GuardedNumbers(b,input.Ports.Length,h=>input.Y[row,h]);}b.Append(']');
                b.Append(",\"F0\":");GuardedVector(b,input.F0);
                b.Append(",\"rows\":[");for(int i=0;i<answer.Rows.Length;i++){if(i!=0)b.Append(',');GuardedVector(b,answer.Rows[i]);}b.Append(']');
                b.Append(",\"initialPortPressure\":");GuardedNumbers(b,answer.Cells.Length,i=>oldRead[answer.Cells[i]]);
                b.Append(",\"initialFlow\":");GuardedVector(b,oldFlow);
                b.Append(",\"frames\":[");for(int i=0;i<answer.Frames.Count;i++)
                {
                    if(i!=0)b.Append(',');var frame=answer.Frames[i];b.Append("{\"sweep\":").Append(i+1);
                    b.Append(",\"before\":");GuardedVector(b,frame.Before);b.Append(",\"after\":");GuardedVector(b,frame.After);
                    b.Append(",\"neighbours\":");GuardedVector(b,frame.Neighbours);b.Append(",\"flow\":");GuardedVector(b,frame.Flow);
                    b.Append(",\"maxPa\":").Append(frame.MaxPressurePa.ToString("R",CultureInfo.InvariantCulture))
                     .Append(",\"maxQ\":").Append(frame.MaxFlowQ.ToString("R",CultureInfo.InvariantCulture))
                     .Append(",\"energyUpper\":").Append(frame.EnergyUpper.ToString("R",CultureInfo.InvariantCulture));
                    GuardedCoarseEvidence(b,frame);b.Append('}');
                }
                b.Append("],\"recordedFlow\":");GuardedVector(b,net.FRecorded);b.Append(",\"recordedPorts\":");GuardedVector(b,net.PortEvalUnits);
                string proof=b.Append('}').ToString();
                // Preserve the ordinary coupled diagnostic gate; no coarse
                // outcomes are emitted and no relaxed flow is sent to transport.
                TryCaptureCoupledDiagnosticSample(diagnosticRun,net,read,answer.Flow,sor,mode);
                GuardedPortNeed(diagnosticRun.FinalValid&&diagnosticRun.Recorded,"invalid final diagnostic");
                GuardedWriteEvidence(path,proof);
                diagnosticSession.Complete(diagnosticRun);
#if AO_B10_BOUNDED
                if(fullCapture!=null) GuardedR14FullPublish(root,fullCapture,read,net.FRecorded);
#endif
                return sor?LocalAtmosphereSolverPath.CoupledRhsSor:LocalAtmosphereSolverPath.CoupledRhsJacobi;
            }
            catch(Exception ex)
            {
                // Even if recording or proof export throws, the rejected solve
                // cannot return to SolveCompressible or call transport.
                bool recordedBeforeRollback=net.Recorded;
                Array.Copy(oldRead,read,Size);Array.Copy(oldWrite,write,Size);Array.Copy(oldFlow,net.Fs,oldFlow.Length);
                Array.Copy(oldRecorded,net.FRecorded,oldRecorded.Length);Array.Copy(oldPorts,net.PortEvalUnits,oldPorts.Length);
                net.Recorded=oldRecord;ductLastWasCoarse=oldCoarse;LastSolveSweeps=oldSweeps;
                ductPort=oldScratchPort;ductEval=oldScratchEval;ductShift=oldScratchShift;
                Array.Copy(oldScratchValues,ductPort,oldScratchValues.Length);
                bool restored=ReferenceEquals(read,Pressure.Read)&&ReferenceEquals(write,Pressure.Write)&&GuardedSame(read,oldRead)&&GuardedSame(write,oldWrite)
                    &&GuardedSame(net.Fs,oldFlow)&&GuardedSame(net.FRecorded,oldRecorded)&&GuardedSame(net.PortEvalUnits,oldPorts)&&!net.Recorded
                    &&LastSolveSweeps==oldSweeps&&ductLastWasCoarse==oldCoarse&&GuardedSame(ductPort,oldScratchValues);
                // An accepted proof must never survive a subsequent failure.
                if(File.Exists(path))File.Delete(path);if(File.Exists(path+".tmp"))File.Delete(path+".tmp");
                bool scratchFault=fault=="Scratch"&&ex.Message=="GuardedPortBlock: injected rejection after scratch sweep";
                bool recordFault=fault=="Record"&&ex.Message=="GuardedPortBlock: injected rejection after recording";
                bool injected=scratchFault||recordFault;
                var reason=new StringBuilder();MatrixTraceString(reason,ex.GetType().Name+": "+ex.Message);
                GuardedWriteEvidence(path,GuardedEvidenceHeader("rejected")+",\"failureReason\":"+reason.ToString()+",\"fault\":\""+fault+"\",\"injected\":"+(injected?"true":"false")
                    +",\"commitStarted\":"+(commitStarted?"true":"false")+",\"restored\":"+(restored?"true":"false")
                    +",\"recordedBeforeRollback\":"+(recordedBeforeRollback?"true":"false")+",\"recorded\":false,\"completedScratchSweeps\":"+(scratchFault?"2":recordFault||rejectedScratch!=null?iterations.ToString(CultureInfo.InvariantCulture):"null")
                    +(rejectedScratch==null?"":",\"rejectedScratch\":"+rejectedScratch)+"}");
                GuardedPortNeed(restored,"rollback verification failed");throw;
            }
#if AO_B10_BOUNDED
            finally { fullCapture?.Dispose(); }
#endif
        }
    }
}
