using System;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private bool b03bCandidateComplete;
        // B03b fixture policy and evidence only. The Native transaction still owns
        // checkpoints, mutation ordering, topology, final Record and recovery.
        private bool DynamicGuardedRequested => B03bLiveOwned && GuardedPortRequest("DYNAMIC_PORT")=="1";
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
        private void B03bCandidateValidateRequest(ExperimentalDuctSolverMode mode,
            out string root,out string fault,out string coarse,out string path,out string proofPath,out string rollbackPath)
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
            root=GuardedPortRequest("ROOT");fault=GuardedPortRequest("DYNAMIC_PORT_FAULT");coarse=GuardedPortRequest("DYNAMIC_PORT_COARSE");
            DynamicNeed(!string.IsNullOrEmpty(root)&&File.Exists(Path.Combine(root,"ao-regression.marker")),"missing isolation marker");
            DynamicNeed(B03bRollbackRequestAllowed(fault,coarse,GuardedPortRequest("JACOBI_SWEEPS")),"unsupported rollback trial");
            DynamicNeed(coarse=="0"||coarse=="1","missing coarse request");
            path=Path.Combine(root,"result","dynamic-guarded-port.json");
            proofPath=Path.Combine(root,"result","b03b-candidate.bin");
            rollbackPath=Path.Combine(root,"result","b03b-rollback.bin");
            DynamicNeed(!File.Exists(rollbackPath)&&!File.Exists(rollbackPath+".tmp"),"duplicate rollback attempt");
            DynamicNeed(!File.Exists(path)&&!File.Exists(path+".tmp")&&!File.Exists(proofPath)&&!File.Exists(proofPath+".tmp"),"duplicate attempt");
        }
        private bool B03bCandidateWeighted(bool sor,int iterations,string coarse,string fault)
        {
            string weightedRequest=GuardedPortRequest("B03B_WEIGHTED_JACOBI");
            DynamicNeed(weightedRequest=="0"||weightedRequest=="1","invalid weighted Jacobi request");
            bool weighted=weightedRequest=="1";
            DynamicNeed(!weighted||(!sor&&iterations==23&&GuardedPortRequest("JACOBI_SWEEPS")=="23"
                &&(GuardedPortRequest("B03B_TRANSPORT")=="0" || (GuardedPortRequest("B03B_TRANSPORT")=="1"
                    &&coarse=="1"&&fault=="None"))),"weighted Jacobi trial scope");
            return weighted;
        }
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
            int oldStamp=chokeCandidateStamp;
            bool reset=DynamicRequireUpdateState(beta,oldStamp);
            var x=(float[])FaceOpenX.Clone();var z=(float[])FaceOpenZ.Clone();var b0=(float[])beta.Clone();var r=(float[])rhs.Clone();
            var mx=(float[])chokeX.Clone();var mz=(float[])chokeZ.Clone();var ms=(float[])chokeSky.Clone();
            proof.Write((byte)2);proof.Write(completed);proof.Write(terminalProbe);
            B03bFloats(proof,p);B03bFloats(proof,VelocityX.Read);B03bFloats(proof,VelocityZ.Read);B03bFloats(proof,Temperature.Read);
            B03bState(proof,beta,rhs);
            float reported=DynamicApplyChoke(p,beta,rhs,h,dt,toSolver,k,change=>{
                B03bLiveCheckOperator(beta,rhs);
                proof.Write(change);B03bState(proof,beta,rhs);
            });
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
        private void B03bCandidateWriteFinal(BinaryWriter proof,MemoryStream proofBuffer,
            float[] beta,float[] rhs,float[] read,double[] exact,DuctNetwork net)
        {
            // Capture restored terminal epoch and actual Record, not a hypothetical update.
            B03bState(proof,beta,rhs);B03bFloats(proof,read);B03bDoubles(proof,exact);
            B03bDoubles(proof,net.Fs);proof.Write(net.Recorded);
            B03bDoubles(proof,net.FRecorded);B03bDoubles(proof,net.PortEvalUnits);
            proof.Write((byte)255);proof.Flush();
            DynamicNeed(proofBuffer.Length<=128L*1024*1024,"candidate proof cap");
        }
        private void B03bCandidatePublish(string path,string proofPath,string root,int iterations,
            DynamicGuardedSolve.Result answer,int evalCount,string coarse,string skip,bool weighted,
            GuardedPortBlock.Input input,GuardedPortBlock.Result nominalReference,List<string> updates,
            string terminal,DuctNetwork net,MemoryStream proofBuffer)
        {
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
            GuardedWriteEvidence(path,b.ToString());
        }
        private static void B03bCandidateDeleteAcceptance(string path,string proofPath)
        {
            if(File.Exists(path))File.Delete(path);if(File.Exists(path+".tmp"))File.Delete(path+".tmp");
            if(File.Exists(proofPath))File.Delete(proofPath);if(File.Exists(proofPath+".tmp"))File.Delete(proofPath+".tmp");
        }
        private void B03bCandidateReject(string path,string root,Exception ex,bool weighted,
            GuardedPortBlock.Input input,string fault,bool injected,bool commitStarted,bool wasRecorded,
            bool restored,DuctNetwork net,List<string> updates)
        {
            var b=new StringBuilder("{\"schema\":\"ao.dynamic-guarded-port.v1\",\"status\":\"rejected\",\"reason\":");MatrixTraceString(b,ex.GetType().Name+": "+ex.Message);
            if(weighted)b.Append(",\"jacobiWeight\":").Append(((double)input.JacobiWeight).ToString("R",CultureInfo.InvariantCulture));
            b.Append(",\"fault\":");MatrixTraceString(b,fault);
            b.Append(",\"runId\":");MatrixTraceString(b,Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
            b.Append(",\"assemblyMvid\":");MatrixTraceString(b,typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            b.Append(",\"injected\":").Append(DynamicBool(injected));b.Append(",\"commitStarted\":").Append(DynamicBool(commitStarted))
                .Append(",\"recordedBeforeRollback\":").Append(DynamicBool(wasRecorded)).Append(",\"restored\":").Append(DynamicBool(restored))
                .Append(",\"recorded\":").Append(DynamicBool(net.Recorded)).Append(",\"updates\":[").Append(string.Join(",",updates)).Append("]}");
            GuardedWriteEvidence(path,b.ToString());
        }

        // Candidate-only boundary proof. Same field encoding as observation v2,
        // but a distinct magic and event cadence. No full-cycle authorization.
        private void B03bCandidateWriteInitial(BinaryWriter w,string root,GuardedPortBlock.Input a,
            float h,float dt,float toSolver,float k,float[] beta,float[] rhs,DuctNetwork net,Action<long,long> layoutSpan=null)
        {
            B03bLiveCheckSample(net,a.Pressure,a.InitialFlow,0,0);
            DynamicNeed(Size==62500 && Width==250 && Height==250 && enclosureOf!=null
                && enclosureHole!=null && enclosureOf.Length==Size && enclosureHole.Length==Size,"candidate geometry");
            w.Write(0x42303344);w.Write(a.JacobiWeight==1f?2:3);
            w.Write(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            w.Write(Path.GetFileName(root.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
            w.Write("RhsOnly");long layoutStart=w.BaseStream.Position;w.Write(Width);w.Write(Height);w.Write(a.Sweeps);
            w.Write(airMoverConnectivityStamp);w.Write(enclosureStamp);
            w.Write(h);w.Write(dt);w.Write(1f/toSolver);w.Write(k);w.Write(AmbientSurfacePressurePa);w.Write(OpeningDischargeCoefficient);
            w.Write(net.PaPerUnit);w.Write(net.FPerQ);
            foreach(int c in a.Ports)w.Write(c);
            for(int i=0;i<2;i++)for(int j=0;j<2;j++)w.Write(a.Y[i,j]);
            B03bDoubles(w,a.F0);B03bFloats(w,a.Mask);B03bFloats(w,RoofMask);B03bInts(w,enclosureOf);
            foreach(bool hole in enclosureHole)w.Write(hole);
            B03bFloats(w,a.Alpha);B03bFloats(w,a.Pn);B03bFloats(w,chokeBaseX);B03bFloats(w,chokeBaseZ);B03bFloats(w,chokeBaseSky);
            // Wire v3 identifies the weighted candidate; v2 controls retain exact layout.
            if(a.JacobiWeight!=1f)w.Write(a.JacobiWeight);
            w.Write(a.CoarseGroups==null?0:a.CoarseGroups.Length);
            if(a.CoarseGroups!=null)foreach(int[] group in a.CoarseGroups)B03bInts(w,group);
            layoutSpan?.Invoke(layoutStart,w.BaseStream.Position);
            B03bState(w,beta,rhs);B03bFloats(w,a.Pressure);B03bDoubles(w,a.InitialFlow);
        }
    }
}
