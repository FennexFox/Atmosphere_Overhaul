using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using AtmosphereOverhaul.RimWorld;
using AtmosphereOverhaul.Debugging;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private static bool B06Trial => B04Field("B06_PROJECTION","v1");
        private bool B06Requested => B06Trial && B03bLiveOwned && ActiveCoupledDiagnosticsIdentity!=null;
        private static bool B06ImmediateTrial => B06Trial && B04Field("B10_SCHEDULE","ImmediateGmres");
        private bool B06ImmediateRequested => B06ImmediateTrial && B03bLiveOwned && ActiveCoupledDiagnosticsIdentity!=null;
#if AO_B10_BOUNDED
        private static bool B06BoundedTrial => B06Trial && B04Field("B10_SCHEDULE","BoundedInterior");
#else
        private const bool B06BoundedTrial=false;
#endif
        private bool B06BoundedRequested => B06BoundedTrial && B03bLiveOwned && ActiveCoupledDiagnosticsIdentity!=null;
        private int B06WitnessMagic => B06BoundedRequested?0x42303633:B06ImmediateRequested?0x42303632:0x42303631;
        private bool b06RecordComplete;
        private void B06Validate(int iterations,LocalAtmosphereSettings settings,ExperimentalDuctSolverMode mode)
        {
            B04Need(B06Requested && !b06RecordComplete && !B04Requested && !B05Trial && !DynamicGuardedRequested
                && AmbientSurfacePressurePa==2000f && iterations==24 && settings.CompressibleSolver>=.5f
                && UseEnclosureDeflation && ChokeEvery==4 && DeflationEvery==8 && !ExperimentalMultiAggregateBasis
                && !FrozenPostSmoothActive && mode==ExperimentalDuctSolverMode.RhsOnly && nozzlePumps.Count==0
                && B04Field("OPERATION","run") && B04Field("FIXTURE","C") && B04Field("SCENARIO","Default")
                && B04Field("SOLVER","RhsOnly") && B04Field("PROFILE","Off") && B04Field("WARMUP","0") && B04Field("MEASURE","1")
                && B04Field("DUCT_PRESSURE_PA","1") && B04Field("LOBE_PRESSURE_DIFFERENCE_PA","1600")
                && B04Field("ROOM_WIDTH","12") && B04Field("ROOM_HEIGHT","12") && B04Field("CORRIDOR_LENGTH","9") && B04Field("CORRIDOR_WIDTH","1")
                && B04Field("NATIVE_PROBE","None") && B04Field("STIFFNESS_DIVISOR","0") && B04Field("JACOBI_SWEEPS","0")
                && Width==250 && Height==250 && !string.IsNullOrEmpty(B04Root()) && File.Exists(Path.Combine(B04Root(),"ao-regression.marker"))
                && string.Equals(GuardedPortRequest("BASE_SHA256"),"66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d",StringComparison.OrdinalIgnoreCase),"B06 isolated projection scope");
            string schedule=GuardedPortRequest("B10_SCHEDULE");
            B04Need(B06BoundedRequested ? schedule=="BoundedInterior" :
                B06ImmediateRequested ? schedule=="ImmediateGmres" : string.IsNullOrEmpty(schedule) || schedule=="Off",
                "B06 projection schedule pairing");
            if(B06BoundedRequested)
            {
                B04Need(B04Field("B10_CYCLE_FAULT","None") && B04Field("B07_TIMING","Off")
                    && B04Field("B07B_PACING","Off") && B04Field("B07B_ACCOUNTING","Off"),"B06 bounded projection scope");
                foreach(string flag in new[]{"B10_MIC_INTERVAL","B10_MIC_TIMING","B10_SPEED","B10_PORT_FLOOR","B10_COMPLETED_MIST","B10_IMMEDIATE_FAULT"})
                    B04Need(string.IsNullOrEmpty(GuardedPortRequest(flag)),"B06 bounded conflicting request "+flag);
            }
            foreach(string flag in new[]{"B03B_LIVE","B03B_OBSERVE","B03B_MANUFACTURED","B03B_TRANSPORT","B03B_WEIGHTED_JACOBI","DYNAMIC_PORT","DYNAMIC_PORT_COARSE","MATRIX_TRACE","FROZEN_PRESSURE","FROZEN_COUPLED","FROZEN_POST_SMOOTH","FROZEN_TERMINAL_PROJECTION","ATMOSPHERIC_CORRECTION","VENT_TRANSITION","MULTI_AGGREGATE","TEMPORAL_PROBE","E4_TIMING","C_BASE_SWEEP","GUARDED_PORT"})
                B04Need(B04Field(flag,"0"),"B06 conflicting flag "+flag);
            foreach(string flag in new[]{"B04_AFFINE","B04_ARM","B04_FAULT","B04_CONTROL_ROWS","B04_FIXED_OMEGA","B04_SOURCE_ENVELOPE","B04_ENVELOPE_DIAG","B05_AFFINE","B05_CONTROL_ROWS","B05_JET_FAULT","DYNAMIC_PORT_PROTOCOL"})
                B04Need(string.IsNullOrEmpty(GuardedPortRequest(flag)),"B06 conflicting protocol "+flag);
            B04Need(B04Field("DYNAMIC_PORT_FAULT","None") && B04Field("GUARDED_PORT_FAULT","None")
                && B04Field("FAN_SCHEDULE","0:0") && B04Field("VENT_SCHEDULE","0:0") && B04Field("DOOR_SCHEDULE","0:0")
                && B04Field("GRILLE_SCHEDULE","0:1") && B04Field("DUCT_SCHEDULE","0:1") && B04Field("GRILLE_PORT","insideA"),"B06 passive schedule");
        }
        private void B06RequirePassive(DuctNetwork net)
        {
            B04Need(net.Grilles.Length==2 && net.ComponentCount==1 && net.Skies.Length==0 && nozzlePumps.Count==0
                && net.Grilles[0].Port==2578 && net.Grilles[1].Port==2585 && net.F0s.Length==2
                && net.F0s[0]==0d && net.F0s[1]==0d,"B06 passive C response");
            for(int f=0;f<net.Fans.Length;f++)B04Need(net.FanSpeed[f]==0 && net.RegressionFanSpin(f)==0,"B06 active fan");
            for(int g=0;g<net.Grilles.Length;g++)B04Need(net.GrilleIsOpen(g) && net.Grilles[g].Floor && net.GrilleComponent[g]==0,"B06 grille");
        }
        private static string B06ImmediateSeedReceipt(GuardedPortBlock.Result seed,float[] pressureIn,double[] flowIn,string update,string bindingSha256,int changeMask)
        {
            B04Need(seed!=null && seed.Frames.Count==4 && seed.Pressure!=null && seed.Flow!=null,"B06 Immediate seed receipt");
            var b=new StringBuilder("{\"source\":\"0009-live-reconstruction\",\"first\":1,\"last\":4,\"epoch\":1");
            B04FieldArray(b,"pressureIn",pressureIn); B04FieldArray(b,"pressureOut",seed.Pressure);
            B04DoubleArray(b,"flowIn",flowIn); B04DoubleArray(b,"flowOut",seed.Flow);
            B04DoubleArray(b,"initialResidual",seed.InitialResidual); B04DoubleArray(b,"finalResidual",seed.FinalResidual);
            b.Append(",\"rows\":[");
            for(int i=0;i<seed.Rows.Length;i++) { if(i>0)b.Append(','); MatrixTraceArray(b,seed.Rows[i].Length,j=>seed.Rows[i][j]); }
            b.Append("],\"frames\":[");
            for(int i=0;i<seed.Frames.Count;i++)
            {
                if(i>0)b.Append(','); var f=seed.Frames[i]; b.Append("{\"sweep\":").Append(i+1);
                B04DoubleArray(b,"before",f.Before); B04DoubleArray(b,"after",f.After);
                B04DoubleArray(b,"neighbours",f.Neighbours); B04DoubleArray(b,"flow",f.Flow);
                B04Number(b,"maxPa",f.MaxPressurePa); B04Number(b,"maxQ",f.MaxFlowQ); B04Number(b,"energyUpper",f.EnergyUpper);
                b.Append(",\"residualGuard\":").Append(f.ResidualGuardUsed?"true":"false").Append('}');
            }
            b.Append("],\"update\":").Append(update).Append(",\"bindingSha256\":\"").Append(bindingSha256)
                .Append("\",\"changeMask\":").Append(changeMask).Append('}');
            return b.ToString();
        }
        private static string B06HashBytes(byte[] bytes,int offset,int count)
        {
            using(var sha=System.Security.Cryptography.SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(bytes,offset,count)).Replace("-","").ToLowerInvariant();
        }
        private string B06HashCurrentSeed(float[] pressure,double[] flow,float[] beta,float[] rhs)
        {
            using(var memory=new MemoryStream()) using(var writer=new BinaryWriter(memory))
            {
                B03bFloats(writer,pressure); B03bDoubles(writer,flow); B03bState(writer,beta,rhs);
                writer.Flush(); return B06HashBytes(memory.ToArray(),0,(int)memory.Length);
            }
        }
        private void B06RequirePinnedImmediateSeed(MemoryStream proof,long layoutStart,long layoutEnd,float[] omega,
            float[] pressure,double[] flow,float[] beta,float[] rhs)
        {
            B04Need((B06ImmediateRequested || B06BoundedRequested) && proof!=null && layoutStart>=0 && layoutEnd>layoutStart,"B06 pinned span");
            var bytes=proof.ToArray();
            B04Need(layoutEnd<=bytes.Length && B06HashBytes(bytes,(int)layoutStart,(int)(layoutEnd-layoutStart))
                =="5015d217f11f63c9cd7d084e7824666387bfd94db12924d5fbe889e292e8c8e2","B06 fixed operator/support differs from 0009");
            B04Need(DynamicArrayHash(omega)=="9db1900cc201180342394f182a89a7520ebe9324edf2dd545ae719d33e8fdf73","B06 omega differs from 0009");
            B04Need(B06HashCurrentSeed(pressure,flow,beta,rhs)=="6d491b8907bed21aa2050bf73bf5ea716890810c4165e84d254d58431df1c315",
                "B06 live seed differs from 0009");
        }
        private static string B06BinaryPath(long ordinal) => Path.ChangeExtension(B04Path("choke",ordinal),".bin");
        private void B06WriteWitness(long ordinal,AffineDynamicSolve.Result answer,DuctNetwork net,MemoryStream raw,List<string> updates,string terminal,RegressionEvidencePublication publication,string initialization=null)
        {
            B04Need(updates.Count==6 && !string.IsNullOrEmpty(terminal),"B06 witness coverage");
#if AO_B10_BOUNDED
            if(B06BoundedRequested)
            {
                if (B06EpochTransport)
                {
                    B04Need(ordinal==1 && answer.Solve.FinalEpoch==7 && answer.Solve.FactorBuilds==7 &&
                        !epochProofVerified && raw.Length==42122356, "bounded epoch projection count");
                    string digest=B03bTransportHash(raw.ToArray(),true,false,true);
                    B04Need(digest==EpochTransportDigest, "bounded projection differs from 237: "+digest);
                    epochProofVerified=true;
                }
                B06PublishWitness(ordinal,raw,B06BoundedWitness(ordinal,answer,updates,terminal,initialization),publication);
                return;
            }
#endif
            var b=B04Header("ao.b04.windows.v1",ordinal).Append(",\"generation\":").Append(answer.Generation)
                .Append(",\"updates\":[").Append(string.Join(",",updates)).Append("],\"terminalProbe\":").Append(terminal)
                .Append(",\"windows\":[");
            foreach(var w in answer.Solve.Windows)
            {
                if(w.FirstSweep!=1)b.Append(','); b.Append("{\"first\":").Append(w.FirstSweep).Append(",\"last\":").Append(w.LastSweep).Append(",\"epoch\":").Append(w.Epoch);
                if(B06ImmediateRequested)
                {
                    b.Append(",\"referenceEnd\":").Append(new[]{4,8,12,16,20,23,24}[answer.Solve.Windows.IndexOf(w)]);
                    b.Append(",\"factorEpoch\":").Append(w.Epoch).Append(",\"factorBuilds\":").Append(w.FactorBuilds)
                        .Append(",\"krylovSteps\":").Append(w.KrylovSteps);
                    B04FieldArray(b,"entryPressure",w.EntryPressure); B04DoubleArray(b,"entryFlow",w.EntryFlow);
                    B04FieldArray(b,"projectedPressure",w.ProjectedPressure); B04DoubleArray(b,"projectedFlow",w.ProjectedFlow);
                }
                B04DoubleArray(b,"initialResidual",w.Solve.InitialResidual); B04DoubleArray(b,"finalResidual",w.Solve.FinalResidual);
                b.Append(",\"rows\":["); for(int i=0;i<w.Solve.Rows.Length;i++){if(i!=0)b.Append(','); var row=w.Solve.Rows[i]; MatrixTraceArray(b,row.Length,j=>row[j]);} b.Append(']');
                b.Append(",\"frames\":[");
                for(int i=0;i<w.Solve.Frames.Count;i++)
                {
                    if(i!=0)b.Append(','); var frame=w.Solve.Frames[i]; b.Append("{\"sweep\":").Append(w.FirstSweep+i);
                    B04DoubleArray(b,"before",frame.Before); B04DoubleArray(b,"after",frame.After);
                    B04DoubleArray(b,"neighbours",frame.Neighbours); B04DoubleArray(b,"flow",frame.Flow);
                    B04Number(b,"maxPa",frame.MaxPressurePa); B04Number(b,"maxQ",frame.MaxFlowQ);
                    B04Number(b,"energyUpper",frame.EnergyUpper);
                    b.Append(",\"residualGuard\":").Append(frame.ResidualGuardUsed?"true":"false");
                    if(frame.CoarseRows!=null)
                    {
                        b.Append(",\"coarseSkipped\":").Append(frame.CoarseSkippedEnergy?"true":"false");
                        b.Append(",\"coarseRows\":["); for(int j=0;j<frame.CoarseRows.Length;j++){if(j!=0)b.Append(','); var row=frame.CoarseRows[j]; MatrixTraceArray(b,row.Length,k=>row[k]);} b.Append(']');
                        B04Number(b,"coarseEnergyUpper",frame.CoarseEnergyUpper);
                        B04DoubleArray(b,"coarseShift",frame.CoarseShift); B04DoubleArray(b,"coarseFlow",frame.CoarseFlow); B04DoubleArray(b,"coarsePorts",frame.CoarsePorts);
                    }
                    b.Append('}');
                }
                b.Append("]}");
            }
            b.Append(']');
            if(B06ImmediateRequested)
            {
                B04Need(!string.IsNullOrEmpty(initialization),"B06 Immediate seed receipt absent");
                b.Append(",\"scheduleReferenceSlots\":[4,8,12,16,20,23,24],\"initialization\":").Append(initialization);
#if AO_B10_GMRES
                b.Append(",\"work\":{\"factorBuilds\":").Append(answer.Solve.FactorBuilds)
                    .Append(",\"krylovSteps\":").Append(answer.Solve.KrylovSteps)
                    .Append(",\"fullProducts\":").Append(answer.Solve.FullProducts)
                    .Append(",\"gridSolves\":").Append(answer.Solve.GridSolves)
                    .Append(",\"projectionProducts\":").Append(answer.Solve.ProjectionProducts).Append('}');
#endif
            }
            B06PublishWitness(ordinal,raw,b.Append('}').ToString(),publication);
        }
        private static void B06PublishWitness(long ordinal,MemoryStream raw,string json,RegressionEvidencePublication publication)
        {
            string path=B06BinaryPath(ordinal);
            publication.WriteNew(path,stream=> { raw.Position=0; raw.CopyTo(stream); });
            publication.WriteNew(B04Path("windows",ordinal),stream=>
            {
                byte[] bytes=new UTF8Encoding(false).GetBytes(json);
                stream.Write(bytes,0,bytes.Length);
            });
        }
#if AO_B10_BOUNDED
        // The same one-shot C replay used for the B06 projection. The full
        // live proof must match 237 except for the two per-launch identities.
        private const string EpochTransportDigest="87b6e51dcdc4fdc5e2eba1d589e45fe320793f1a1442c4b4098d6bdccda26240";
        internal bool B06EpochTransport { get; private set; }
        private bool epochProofVerified;

        internal void ArmB06EpochTransport()
        {
            B04Need(B06BoundedTrial && !B06EpochTransport && !b06RecordComplete && !B03bTransportAuthorized &&
                B04Field("B10_EPOCH_TRANSPORT","1") && B04Field("B03B_TRANSPORT","0"),"epoch continuation scope");
            foreach (string flag in new[]{"B10_MAP_OWNER","B10_SAVE","B10_RESUME","B10_PARTIAL",
                "B10_DELIVERY","B10_FRAME_CLOCK","B10_PAUSE","B10_MATCHED_R10"})
                B04Need(string.IsNullOrEmpty(GuardedPortRequest(flag)),"conflicting epoch transport request "+flag);
            B06EpochTransport=true;
        }

        private void AuthorizeEpochTransport()
        {
            B04Need(B06BoundedRequested && epochProofVerified && epochTransportReceipt==null && !B03bTransportAuthorized &&
                B04Field("B10_EPOCH_TRANSPORT","1") && B04Field("B03B_TRANSPORT","0") &&
                LastSolveSweeps==24 && GuardedSame(Ducts.FRecorded,Ducts.Fs),"epoch transport ownership");
            B06RequirePassive(Ducts);
            B03bLiveCheckSample(Ducts,Pressure.Read,Ducts.FRecorded,3,24);
            for(int g=0;g<Ducts.Grilles.Length;g++)
                B04Need(Ducts.PortEvalUnits[g]==Pressure.Read[Ducts.Grilles[g].Port],"epoch transport port pressure");
            GuardedWriteEvidence(Path.Combine(B03bTransportDirectory,"b03b-transport-authorized.json"),
                "{\"schema\":\"ao.b10-epoch-transport-authorized.v1\",\"runId\":\""+Directory.GetParent(B03bTransportDirectory).Name
                +"\",\"assemblyMvid\":\""+typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D")
                +"\",\"solver\":\"RhsOnly\",\"projectionSha256\":\""+EpochTransportDigest+"\",\"sweeps\":24,\"transportAuthorized\":true}");
            epochTransportReceipt=dynamicPreparationReceipt;
            B03bTransportAuthorized=true;
        }
#endif
        private void B06StopAfterRecord()
        {
            int sweeps=B06ImmediateRequested?7:24;
            B04Need(b06RecordComplete && Ducts!=null && Ducts.Prepared && Ducts.Recorded && dynamicPreparationReceipt!=null
                && b04PendingNetwork==null && LastSolveSweeps==sweeps && !B04Field("B03B_TRANSPORT","1"),"B06 stop without Record receipt");
#if AO_B10_BOUNDED
            if(B06EpochTransport) { AuthorizeEpochTransport(); return; }
#endif
            var b=B04Header("ao.b04.stop.v1",1).Append(",\"stage\":\"afterAffineRecordBeforeGradient\",\"sweeps\":").Append(sweeps).Append(",\"recorded\":true,\"transportAuthorized\":false}");
            GuardedWriteEvidence(B04Path("stop",1),b.ToString());
            // Existing one-shot quarantine clears the preparation/receipt and skips publish/transport.
            throw new B03bLiveProjectionStop();
        }
    }
}
