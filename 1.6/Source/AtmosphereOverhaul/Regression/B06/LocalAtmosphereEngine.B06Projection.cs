using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private static bool B06Trial => B04Field("B06_PROJECTION","v1");
        private bool B06Requested => B06Trial && B03bLiveOwned && ActiveCoupledDiagnosticsIdentity!=null;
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
        private static string B06BinaryPath(long ordinal) => Path.ChangeExtension(B04Path("choke",ordinal),".bin");
        private static void B06DeleteWitness(long ordinal)
        {
            foreach(string path in new[]{B06BinaryPath(ordinal),B04Path("windows",ordinal)})
            { if(File.Exists(path))File.Delete(path); if(File.Exists(path+".tmp"))File.Delete(path+".tmp"); }
        }
        private void B06WriteWitness(long ordinal,AffineDynamicSolve.Result answer,DuctNetwork net,MemoryStream raw,List<string> updates,string terminal)
        {
            B04Need(updates.Count==6 && !string.IsNullOrEmpty(terminal),"B06 witness coverage");
            var b=B04Header("ao.b04.windows.v1",ordinal).Append(",\"generation\":").Append(answer.Generation)
                .Append(",\"updates\":[").Append(string.Join(",",updates)).Append("],\"terminalProbe\":").Append(terminal)
                .Append(",\"windows\":[");
            foreach(var w in answer.Solve.Windows)
            {
                if(w.FirstSweep!=1)b.Append(','); b.Append("{\"first\":").Append(w.FirstSweep).Append(",\"last\":").Append(w.LastSweep).Append(",\"epoch\":").Append(w.Epoch);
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
            b.Append("]}"); string path=B06BinaryPath(ordinal);
            using(var stream=new FileStream(path+".tmp",FileMode.CreateNew,FileAccess.Write)) { raw.Position=0; raw.CopyTo(stream); }
            File.Move(path+".tmp",path); GuardedWriteEvidence(B04Path("windows",ordinal),b.ToString());
        }
        private void B06StopAfterRecord()
        {
            B04Need(b06RecordComplete && Ducts!=null && Ducts.Prepared && Ducts.Recorded && dynamicPreparationReceipt!=null
                && b04PendingNetwork==null && LastSolveSweeps==24 && !B04Field("B03B_TRANSPORT","1"),"B06 stop without Record receipt");
            var b=B04Header("ao.b04.stop.v1",1).Append(",\"stage\":\"afterAffineRecordBeforeGradient\",\"sweeps\":24,\"recorded\":true,\"transportAuthorized\":false}");
            GuardedWriteEvidence(B04Path("stop",1),b.ToString());
            // Existing one-shot quarantine clears the preparation/receipt and skips publish/transport.
            throw new B03bLiveProjectionStop();
        }
    }
}
