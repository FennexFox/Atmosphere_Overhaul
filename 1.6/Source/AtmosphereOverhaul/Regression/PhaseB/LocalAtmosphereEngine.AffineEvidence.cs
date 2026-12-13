using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private static string B04Path(string stage,long ordinal)
            => Path.Combine(B04Root(),"result",(B06VentTrial?"b06-vent-":B06R10Trial?"b06-r10-":B06Trial?"b06-":B05Trial?"b05-":"b04-")+stage+"-"+ordinal.ToString("D4",System.Globalization.CultureInfo.InvariantCulture)+".json");
        private static StringBuilder B04Header(string schema,long ordinal)
        {
            var b = new StringBuilder(); b.Append("{\"schema\":"); MatrixTraceString(b,B06VentTrial?schema.Replace(".b04.",".b06.vent."):B06R10Trial?schema.Replace(".b04.",".b06.r10."):B06BoundedTrial?schema.Replace(".b04.",".b06.bounded."):B06ImmediateTrial?schema.Replace(".b04.",".b06.immediate."):B06Trial?schema.Replace(".b04.",".b06."):B05Trial?schema.Replace(".b04.",".b05."):schema);
            b.Append(",\"assemblyMvid\":"); MatrixTraceString(b,typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
            b.Append(",\"runId\":"); MatrixTraceString(b,Path.GetFileName(B04Root().TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)));
            b.Append(",\"arm\":"); MatrixTraceString(b,GuardedPortRequest(B05Trial||B06Trial?"SCENARIO":"B04_ARM"));
            if(B06VentTrial) b.Append(B06FanLongTrial?",\"protocol\":\"b06-vent-v3-fan-long\"":B06VentAggregateTrial?",\"protocol\":\"b06-vent-v2-aggregate\"":",\"protocol\":\"b06-vent-v1\"");
            else if(B09R01HighSeedTracerTrial) b.Append(",\"protocol\":\"b09-r01-v7-high-seed-tracer\"");
            else if(B09R01RecordTrial) b.Append(",\"protocol\":\"b09-r01-v5-record-envelope\"");
            else if(B09R01InitializationTrial) b.Append(",\"protocol\":\"b09-r01-v4-initial-coarse\"");
            else if(B08R01TransportTrial) b.Append(",\"protocol\":\"b08-r01-v3-first-transport\"");
            else if(B09R01HighSeedTrial) b.Append(",\"protocol\":\"b09-r01-v6-high-seed-detached\"");
            else if(B08R01DetachedTrial) b.Append(",\"protocol\":\"b08-r01-v2-detached\"");
            else if(B08R01Trial) b.Append(",\"protocol\":\"b08-r01-v1-admission\"");
            else if(B06R10Trial) b.Append(",\"protocol\":\"b06-r10-v2-aggregate\"");
            else if(B06BoundedTrial) b.Append(",\"protocol\":\"b06-v3-bounded-projection\"");
            else if(B06ImmediateTrial) b.Append(",\"protocol\":\"b06-v2-immediate-projection\"");
            else if(B06Trial) b.Append(",\"protocol\":\"b06-v1-projection\"");
            else if(B05Trial) b.Append(B05JetTrial?",\"protocol\":\"b05-v4-jet\"":B05PositiveTrial?",\"protocol\":\"b05-v3-source\"":B05ZeroTrial?",\"protocol\":\"b05-v2-zero\"":",\"protocol\":\"b05-v1\"");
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
        private static bool B04Selected(long n) => B06FanLongTrial ? n==1||n==50||n==51||n==100||n==101||n==150||n==151||n==250||n==251||n==350 : B05Trial ? n==1||n==20||n==40 : n==1||n==10||n==11||n==30||n==31||n==40;

        // Failure-only observation for R06 and isolated FanLong source/accounting.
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

        // Isolated B08 witness. This is the same active layout used by
        // AffineDynamicSolve.Run, at its actual prepared seed, not a prediction
        // from ordinary MatrixTrace or a transport-authorizing Record.
        private void B08WriteInitialAdmission(long ordinal,long generation,DuctNetwork net,
            DuctPreparationIdentity.Response response,GuardedPortBlock.Input input,double[] initialFlow,
            AffineRegressionSolvePolicy solvePolicy,float dt)
        {
            B04Need(solvePolicy.AdmissionWitness && ordinal==1 && !net.Recorded && dynamicPreparationReceipt==null,
                "B08 R01 witness outside initial preparation");
            var layout=AffinePortLayout.Build(response,Size);
            var p=(float[])input.Pressure.Clone(); var observed=(float[])p.Clone();
            var full=new double[layout.FullCount];
            for(int g=0;g<full.Length;g++)full[g]=double.NaN;
            net.EvaluateFlows(observed,full,null);
            var native=layout.ProjectFlows(full); var stored=layout.ProjectFlows(initialFlow);
            RequireDynamicPreparation(net);
            B04Need(GuardedSame(p,observed) && GuardedSame(p,Pressure.Read)
                && response.Matches(CaptureDynamicResponse(net)) && GuardedSame(initialFlow,net.Fs),
                "B08 R01 witness mutated preparation");
            var b=B04Header("ao.b04.admission.v1",ordinal).Append(",\"generation\":").Append(generation)
                .Append(",\"stage\":\"prepared_before_first_sweep\",\"width\":").Append(input.Width)
                .Append(",\"height\":").Append(input.Height).Append(",\"configuredSweeps\":").Append(input.Sweeps)
                .Append(",\"recorded\":false,\"transportAuthorized\":false");
            B04Number(b,"paPerUnit",layout.PaPerUnit); B04Number(b,"fPerQ",layout.FPerQ);
            B04Number(b,"dt",dt); B04Number(b,"pressureLimitPa",input.PressureLimitPa);
            B04Number(b,"flowLimitQ",input.FlowLimitQ); B04Number(b,"recordLimitQ",solvePolicy.RecordLimitQ);
            B04IntArray(b,"portCells",layout.Ports); B04IntArray(b,"activeGrilles",layout.ActiveGrilles);
            B04IntArray(b,"components",layout.Components); B04DoubleArray(b,"f0",layout.F0);
            int count=layout.Ports.Length;
            B04Vector(b,"y",count*count,j=>layout.Y[j/count,j%count]);
            B04DoubleArray(b,"nativeFlow",native); B04DoubleArray(b,"storedFlow",stored);
            B04FieldArray(b,"pressure",p);
            // B08-0006: represented first-epoch operands only. No detached
            // smoothing, dynamic coefficient updates, or transport authorization.
            B04Need(input.Omega!=null && input.CoarseGroups!=null && input.CoarseGroups.Length==13
                && input.AdditionalBlockCells==null && !input.DiscardPortStoreFloorTrial,
                "B08 frozen operator scope");
            b.Append(",\"operatorWitnessVersion\":1");
            B04FieldArray(b,"mask",input.Mask); B04FieldArray(b,"x",input.X); B04FieldArray(b,"z",input.Z);
            B04FieldArray(b,"alpha",input.Alpha); B04FieldArray(b,"beta",input.Beta);
            B04FieldArray(b,"pn",input.Pn); B04FieldArray(b,"rhs",input.Rhs); B04FieldArray(b,"omega",input.Omega);
            b.Append(",\"coarseGroups\":[");
            for(int g=0;g<input.CoarseGroups.Length;g++)
            {
                if(g>0)b.Append(','); int[] cells=input.CoarseGroups[g];
                MatrixTraceArray(b,cells.Length,i=>cells[i]);
            }
            b.Append(']');
            GuardedWriteEvidence(B04Path("admission",ordinal),b.Append('}').ToString());
        }

        // Numeric float32 identity, as in DynamicOperatorEpoch (signed zeros
        // compare equal). Hash entire little-endian row arrays, not just edits.
        private static string B05EpochDigest(float[] values)
        {
            B04Need(BitConverter.IsLittleEndian,"epoch audit byte order");
            var bytes=new byte[checked(values.Length*4)];
            Buffer.BlockCopy(values,0,bytes,0,bytes.Length);
            for(int i=0;i<values.Length;i++)
            {
                B04Need(!float.IsNaN(values[i]) && !float.IsInfinity(values[i]),"epoch audit nonfinite");
                if(values[i]==0f)bytes[i*4+3]=0;
            }
            using(var hash=System.Security.Cryptography.SHA256.Create())
                return BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
        }
        private static void B05EpochField(StringBuilder b,string name,float[] before,float[] after)
        {
            B04Need(before.Length==after.Length,"epoch audit shape");
            b.Append(",\"").Append(name).Append("\":{\"beforeSha256\":");
            MatrixTraceString(b,B05EpochDigest(before));
            b.Append(",\"afterSha256\":"); MatrixTraceString(b,B05EpochDigest(after));
            b.Append(",\"delta\":["); bool first=true;
            for(int i=0;i<before.Length;i++)if(before[i]!=after[i])
            {
                if(!first)b.Append(','); first=false;
                b.Append('[').Append(i).Append(','); MatrixTraceNumber(b,before[i]);
                b.Append(','); MatrixTraceNumber(b,after[i]); b.Append(']');
            }
            b.Append("]}");
        }
        private static string B05EpochAudit(DynamicGuardedSolve.Update u,float[] x,float[] z,float[] beta,
            float[] effectiveRhs,float[] baseBefore,float[] baseAfter)
        {
            var b=new StringBuilder("{\"sweep\":").Append(u.CompletedSweeps);
            B05EpochField(b,"x",u.X,x); B05EpochField(b,"z",u.Z,z);
            B05EpochField(b,"beta",u.Beta,beta); B05EpochField(b,"rhs",u.Rhs,effectiveRhs);
            B05EpochField(b,"baseRhs",baseBefore,baseAfter);
            return b.Append('}').ToString();
        }

        // Detached R01 result: never a Record receipt or handoff.
        private void B08WriteDetachedTerminal(long ordinal,long generation,DuctNetwork net,
            DuctPreparationIdentity.Response response,AffineDynamicSolve.Result answer,double[] exact,
            AffineRegressionSolvePolicy solvePolicy,float dt)
        {
            var f=answer.Solve.Final;
            var layout=AffinePortLayout.Build(response,Size);
            B04Need(solvePolicy.DetachedWitness && ordinal==1 && answer.Generation==generation
                && !net.Recorded && dynamicPreparationReceipt==null && f.FlowLimitQ==solvePolicy.ScratchLimitQ
                && f.PressureLimitPa==B05PressureLimitPa && solvePolicy.RecordLimitQ==B05RecordLimitQ
                && f.AdditionalBlockCells==null && !f.DiscardPortStoreFloorTrial
                && GuardedSame(layout.ProjectFlows(exact),f.InitialFlow),"B08 detached terminal scope");
            var b=B04Header("ao.b04.detached.v1",ordinal).Append(",\"generation\":").Append(generation)
                .Append(",\"stage\":\"solved_before_record\",\"width\":").Append(f.Width)
                .Append(",\"height\":").Append(f.Height).Append(",\"recorded\":false,\"transportAuthorized\":false")
                .Append(",\"finalEpoch\":").Append(answer.Solve.FinalEpoch);
            B04Number(b,"paPerUnit",layout.PaPerUnit); B04Number(b,"fPerQ",layout.FPerQ);
            B04Number(b,"dt",dt); B04Number(b,"pressureLimitPa",f.PressureLimitPa);
            B04Number(b,"flowLimitQ",f.FlowLimitQ); B04Number(b,"recordLimitQ",solvePolicy.RecordLimitQ);
            if(solvePolicy.HighSeedWitness)
            {
                var first=answer.Solve.Windows[0].Solve;
                B04Need(first.InitialCoarseApplied,"high seed initial coarse receipt");
                b.Append(",\"initialCoarseApplied\":true");
                B04Number(b,"seedLimitPa",4500d); B04Number(b,"seedLimitQ",400d);
                B04Number(b,"seedMaxPa",first.SeedMaxPa); B04Number(b,"seedMaxQ",first.SeedMaxQ);
                B04Number(b,"initialMaxPa",first.InitialMaxPa); B04Number(b,"initialMaxQ",first.InitialMaxQ);
                B04Number(b,"initialCoarseEnergyUpper",first.InitialCoarseEnergyUpper);
                b.Append(",\"initialCoarseResidualGuard\":").Append(first.InitialCoarseResidualGuard?"true":"false");
                if(first.InitialCoarseResidualGuard)
                {
                    B04Number(b,"initialCoarseResidualBefore",first.InitialCoarseResidualBefore);
                    B04Number(b,"initialCoarseResidualAfter",first.InitialCoarseResidualAfter);
                    B04Number(b,"initialCoarseResidualLimit",first.InitialCoarseResidualLimit);
                }
            }
            B04IntArray(b,"portCells",layout.Ports); B04IntArray(b,"activeGrilles",layout.ActiveGrilles);
            B04IntArray(b,"components",layout.Components); B04DoubleArray(b,"f0",layout.F0);
            int count=layout.Ports.Length;
            B04Vector(b,"y",count*count,j=>layout.Y[j/count,j%count]);
            B04DoubleArray(b,"exactFlow",layout.ProjectFlows(exact));
            B04FieldArray(b,"pressure",f.Pressure); B04FieldArray(b,"mask",f.Mask);
            B04FieldArray(b,"x",f.X); B04FieldArray(b,"z",f.Z); B04FieldArray(b,"alpha",f.Alpha);
            B04FieldArray(b,"beta",f.Beta); B04FieldArray(b,"pn",f.Pn); B04FieldArray(b,"rhs",f.Rhs);
            B04FieldArray(b,"omega",f.Omega);
            B04Vector(b,"updates",answer.Solve.Transitions.Count,i=>answer.Solve.Transitions[i].CompletedSweeps);
            B04Vector(b,"epochBefore",answer.Solve.Transitions.Count,i=>answer.Solve.Transitions[i].BeforeEpoch);
            B04Vector(b,"epochAfter",answer.Solve.Transitions.Count,i=>answer.Solve.Transitions[i].AfterEpoch);
            B04Vector(b,"epochChangeMask",answer.Solve.Transitions.Count,i=>(int)answer.Solve.Transitions[i].Change);
            b.Append(",\"frames\":["); int sweep=0;
            foreach(var w in answer.Solve.Windows) foreach(var frame in w.Solve.Frames)
            {
                if(sweep>0)b.Append(',');
                b.Append("{\"sweep\":").Append(++sweep).Append(",\"epoch\":").Append(w.Epoch)
                    .Append(",\"coarse\":").Append(frame.CoarseRows!=null?"true":"false")
                    .Append(",\"residualGuard\":").Append(frame.ResidualGuardUsed?"true":"false");
                B04Number(b,"maxPa",Math.Max(frame.MaxPressurePa,w.Solve.InitialMaxPa));
                B04Number(b,"maxQ",Math.Max(frame.MaxFlowQ,w.Solve.InitialMaxQ));
                B04Number(b,"blockEnergyUpper",frame.EnergyUpper);
                B04Need(!frame.BlockSkippedEnergy,"B08 detached unexpected block discard");
                if(frame.ResidualGuardUsed)
                {
                    B04Need(solvePolicy.HighSeedWitness,"detached residual guard scope");
                    B04Number(b,"blockResidualBefore",frame.BlockResidualBefore);
                    B04Number(b,"blockResidualAfter",frame.BlockResidualAfter);
                    B04Number(b,"blockResidualLimit",frame.BlockResidualLimit);
                }
                if(frame.CoarseRows!=null)
                {
                    b.Append(",\"jointRows\":").Append(frame.CoarseRows.Length);
                    B04Number(b,"coarseEnergyUpper",frame.CoarseEnergyUpper);
                    if(frame.ResidualGuardUsed)
                    {
                        B04Number(b,"coarseResidualBefore",frame.CoarseResidualBefore);
                        B04Number(b,"coarseResidualAfter",frame.CoarseResidualAfter);
                        B04Number(b,"coarseResidualLimit",frame.CoarseResidualLimit);
                    }
                    if(frame.CoarseSkippedEnergy)
                    {
                        B04Need(!frame.ResidualGuardUsed && frame.CoarseSkippedEnergyUpper>0 && double.IsNaN(frame.CoarseEnergyUpper),"B08 coarse skip certificate");
                        foreach(var row in frame.CoarseRows) B04Need(row[11]==row[12],"B08 coarse skip changed pressure");
                        foreach(double shift in frame.CoarseShift) B04Need(shift==0d,"B08 coarse skip changed shift");
                        B04Need(GuardedSame(frame.Flow,frame.CoarseFlow),"B08 coarse skip changed flow");
                        B04Number(b,"coarseSkippedEnergyUpper",frame.CoarseSkippedEnergyUpper);
                        b.Append(",\"coarseUnchanged\":true");
                    }
                }
                B04DoubleArray(b,"flow",frame.CoarseRows==null?frame.Flow:frame.CoarseFlow);
                b.Append('}');
            }
            B04Need(sweep==24,"B08 detached sweep count");
            b.Append(']');
            GuardedWriteEvidence(B04Path("detached",ordinal),b.Append('}').ToString());
        }

        private void B04WriteRecord(string path,long ordinal,long generation,DuctPreparationIdentity.Response s,
            CoupledCoarseSystem basis,AffineDynamicSolve.Result answer,DuctNetwork net,
            RestrictedAtmosphericSupport.Decision[] atmospheric,float[] physicalX,float[] physicalZ,
            List<float> nozzleRates,float terminalLaw,float[] baseRhs,List<float[]> jetRates,List<string> epochAudit,AffineRegressionSolvePolicy solvePolicy)
        {
            var b=B04Header("ao.b04.record.v1",ordinal).Append(",\"generation\":").Append(generation)
                .Append(",\"width\":").Append(Width).Append(",\"height\":").Append(Height).Append(",\"airStamp\":").Append(s.AirStamp)
                .Append(",\"finalEpoch\":").Append(answer.Solve.FinalEpoch).Append(",\"sweeps\":").Append(answer.Solve.Final.Sweeps).Append(",\"coarse\":")
                .Append(!B06BoundedRequested && (basis!=null || (atmospheric!=null && atmospheric.Length>0))?"true":"false");
            B04Number(b,"paPerUnit",s.PaPerUnit); B04Number(b,"fPerQ",s.FPerQ);
            if(solvePolicy.CanRecord)
            {
                B04Number(b,"pressureLimitPa",answer.Solve.Final.PressureLimitPa); B04Number(b,"flowLimitQ",answer.Solve.Final.FlowLimitQ);
                B04Number(b,"recordLimitQ",solvePolicy.RecordLimitQ); B04Number(b,"ambientPa",AmbientSurfacePressurePa);
                B04Number(b,"dt",net.LastDt);
                if(solvePolicy.CheckInitialCoarse)
                {
                    var first=answer.Solve.Windows[0].Solve;
                    b.Append(",\"initialCoarseApplied\":").Append(first.InitialCoarseApplied?"true":"false");
                    if(first.InitialCoarseApplied)
                    {
                        B04Number(b,"seedMaxPa",first.SeedMaxPa); B04Number(b,"seedMaxQ",first.SeedMaxQ);
                        B04Number(b,"initialCoarseEnergyUpper",first.InitialCoarseEnergyUpper);
                        B04Number(b,"initialCoarseMaxPa",first.InitialMaxPa); B04Number(b,"initialCoarseMaxQ",first.InitialMaxQ);
                        if(solvePolicy.HighSeedTracer)
                        {
                            B04Number(b,"seedLimitPa",4500d); B04Number(b,"seedLimitQ",400d);
                            b.Append(",\"initialCoarseResidualGuard\":").Append(first.InitialCoarseResidualGuard?"true":"false");
                            if(first.InitialCoarseResidualGuard)
                            {
                                B04Number(b,"initialCoarseResidualBefore",first.InitialCoarseResidualBefore);
                                B04Number(b,"initialCoarseResidualAfter",first.InitialCoarseResidualAfter);
                                B04Number(b,"initialCoarseResidualLimit",first.InitialCoarseResidualLimit);
                            }
                        }
                    }
                }
                if(B05NozzleTrial)
                {
                    B05AppendNozzleState(b);
                    if(B05JetTrial) B05WriteJetTerminal(b,jetRates,answer.Solve.Final.Pressure);
                    else if(B05PositiveTrial)
                    {
                        B04Vector(b,"nozzleRateUpdates",nozzleRates.Count,i=>nozzleRates[i]);
                        B04Number(b,"nozzleTerminalLaw",terminalLaw);
                        var pump=nozzlePumps[0];
                        B04Number(b,"nozzleLoadedInlet",NozzleLoadedInlet(pump,answer.Solve.Final.Pressure));
                        B04Number(b,"nozzleLoadedOutlet",answer.Solve.Final.Pressure[pump.Outlet]);
                        b.Append(",\"legacyDiagnosticNozzleExcluded\":true");
                    }
                }
                else if(B06R10Trial)
                {
                    b.Append(",\"skyCount\":").Append(net.Skies.Length).Append(",\"fanCount\":").Append(net.Fans.Length)
                        .Append(",\"nozzleCount\":").Append(nozzlePumps.Count);
                }
                else
                {
                    B04Number(b,"skyWindHeadPa",net.SkyWindHeadPa[0]);
                    b.Append(",\"skyId\":").Append(net.Skies[0].Id).Append(",\"skyGrille\":").Append(net.SkyGrille[0])
                        .Append(",\"skyKey\":").Append(net.SkyKey[0]).Append(",\"skyActive\":").Append(net.SkyActive(0)?"true":"false");
                }
            }
            if(B06Trial)
            { B04Number(b,"pressureLimitPa",2000d); B04Number(b,"flowLimitQ",.1d); B04Number(b,"ambientPa",AmbientSurfacePressurePa); }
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
            if(B06R10Trial || B06VentAggregateTrial)
            {
                // Actual detached solver basis; retain enclosure membership above
                // as the eligibility witness, not as the coarse partition.
                var coarseGroups=answer.Solve.Final.CoarseGroups;
                B04Need(coarseGroups!=null && coarseGroups.Length==(B06R10Trial?13:B06VentOpen(ordinal)?6:5),"final aggregate support");
                b.Append(",\"coarseGroups\":[");
                for(int g=0;g<coarseGroups.Length;g++)
                {
                    if(g>0)b.Append(',');
                    int[] cells=coarseGroups[g]; MatrixTraceArray(b,cells.Length,i=>cells[i]);
                }
                b.Append(']');
            }
            if(answer.Solve.Final.DiscardPortStoreFloorTrial)
            {
                B04Need(B06FanLongTrial && B04Field("B07B_PACING","PreTickV1") && answer.Solve.Final.AdditionalBlockCells==null,"port store-floor evidence scope");
                b.Append(",\"portStoreFloorDiscard\":true");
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
            b.Append(']');
            if(B05Trial || B06Trial)
            {
                B04Vector(b,"epochChangeMask",answer.Solve.Transitions.Count,i=>(int)answer.Solve.Transitions[i].Change);
                if(epochAudit!=null)
                {
                    B04Need(epochAudit.Count==answer.Solve.Transitions.Count,"epoch audit coverage");
                    b.Append(",\"epochAudit\":[").Append(string.Join(",",epochAudit)).Append(']');
                }
            }
            b.Append(",\"frames\":["); int sweep=0;
            foreach(var w in answer.Solve.Windows) foreach(var f in w.Solve.Frames) {
                if(sweep>0)b.Append(','); b.Append("{\"sweep\":").Append(++sweep).Append(",\"epoch\":").Append(w.Epoch)
                    .Append(",\"coarse\":").Append(f.CoarseRows!=null?"true":"false").Append(",\"residualGuard\":").Append(f.ResidualGuardUsed?"true":"false");
                B04Number(b,"maxPa",Math.Max(f.MaxPressurePa,w.Solve.InitialMaxPa)); B04Number(b,"maxQ",Math.Max(f.MaxFlowQ,w.Solve.InitialMaxQ));
                B04Number(b,"blockEnergyUpper",f.EnergyUpper);
                if(f.BlockSkippedEnergy)
                {
                    B04Need(((B05Trial && answer.Solve.Final.AdditionalBlockCells!=null) ||
                        (B06FanLongTrial && answer.Solve.Final.DiscardPortStoreFloorTrial)) && !f.ResidualGuardUsed
                        && f.EnergyUpper==0d && f.BlockSkippedEnergyUpper>0d
                        && f.BlockSkipResidualBefore<=f.BlockSkipResidualFloor && f.BlockSkipResidualTrial<=f.BlockSkipResidualFloor
                        && GuardedSame(f.Before,f.After),"eligible block skip classification");
                    B04Number(b,"blockSkippedEnergyUpper",f.BlockSkippedEnergyUpper);
                    B04Number(b,"blockSkipResidualBefore",f.BlockSkipResidualBefore);
                    B04Number(b,"blockSkipResidualTrial",f.BlockSkipResidualTrial);
                    B04Number(b,"blockSkipResidualFloor",f.BlockSkipResidualFloor);
                    b.Append(",\"blockUnchanged\":true");
                }
                if(f.ResidualGuardUsed) { if(solvePolicy.HighSeedTracer) B04Number(b,"blockResidualBefore",f.BlockResidualBefore); B04Number(b,"blockResidualAfter",f.BlockResidualAfter); B04Number(b,"blockResidualLimit",f.BlockResidualLimit); }
                if(f.CoarseRows!=null) {
                    if(atmospheric!=null) b.Append(",\"jointRows\":").Append(f.CoarseRows.Length);
                    if(B06VentAggregateTrial) b.Append(",\"jointGroups\":").Append(f.CoarseShift.Length);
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
                    if(f.ResidualGuardUsed) { if(solvePolicy.HighSeedTracer) B04Number(b,"coarseResidualBefore",f.CoarseResidualBefore); B04Number(b,"coarseResidualAfter",f.CoarseResidualAfter); B04Number(b,"coarseResidualLimit",f.CoarseResidualLimit); }
                }
                b.Append('}');
            }
            b.Append(']'); B04DoubleArray(b,"initialResidual",answer.Solve.Windows[0].Solve.InitialResidual);
            B04DoubleArray(b,"finalResidual",answer.Solve.Windows[answer.Solve.Windows.Count-1].Solve.FinalResidual);
            if(B04Selected(ordinal)) {
                var a=answer.Solve.Final; B04FieldArray(b,"pressure",a.Pressure); B04FieldArray(b,"mask",a.Mask);
                if(B05Trial || B06VentTrial) { B04IntArray(b,"airComponent",airMoverComponents); B04IntArray(b,"enclosure",enclosureOf); }
                B04FieldArray(b,"x",a.X); B04FieldArray(b,"z",a.Z); B04FieldArray(b,"alpha",a.Alpha);
                B04FieldArray(b,"beta",a.Beta); B04FieldArray(b,"pn",a.Pn); B04FieldArray(b,"rhs",a.Rhs); B04FieldArray(b,"omega",a.Omega);
                if(B05PositiveTrial || B05JetTrial)B04FieldArray(b,"baseRhs",baseRhs);
                if(atmospheric!=null)
                {
                    B04FieldArray(b,"roof",RoofMask); B04FieldArray(b,"physicalX",physicalX); B04FieldArray(b,"physicalZ",physicalZ);
                    B04FieldArray(b,"ventX",chokeBaseX); B04FieldArray(b,"ventZ",chokeBaseZ);
                }
            }
            GuardedWriteEvidence(path,b.Append('}').ToString());
        }

        internal bool B04HasPendingTransport => b04PendingNetwork != null;

        // Only retire the marker belonging to this network's current attempt.
        // Do not make an unrelated pending handoff disappear on mismatch.
        internal void B04RetireQueuedTransport(DuctNetwork net)
        {
            if (!ReferenceEquals(net, b04PendingNetwork)) return;
            b04PendingNetwork=null; b04PendingOrdinal=b04PendingGeneration=0;
        }

        // Called after actual FinishDucts, before exposing the gas batch to a
        // consumer. A completed run also requires successful queue publication.
        // This is handoff evidence, not a gas-consumption ledger.
        internal void B04CaptureQueuedTransport(DuctNetwork net,int substeps)
        {
            if(b04PendingNetwork==null)return;
            B04Need(ReferenceEquals(net,b04PendingNetwork) && dynamicPreparationLease==null && net.Recorded && !net.Prepared
                && substeps>0,"Finish receipt/queue mismatch");
            var b=B04Header("ao.b04.queued.v1",b04PendingOrdinal).Append(",\"generation\":").Append(b04PendingGeneration)
                .Append(",\"substeps\":").Append(substeps); B04Number(b,"dt",net.LastDt);
            B04DoubleArray(b,"grilleQ",net.GrilleQ); B04DoubleArray(b,"chainQ",net.ChainQ); B04DoubleArray(b,"nodeAmount",net.NodeAmount);
            if(B05NozzleTrial)
            {
                B04Need(net.Skies.Length==0,"unexpected finished sky terminal");
                B04DoubleArray(b,"skyQ",net.SkyQ);
            }
            else if(B06R10Trial)
            {
                B04Need(net.Skies.Length==0,"unexpected R10 finished sky terminal");
                B04DoubleArray(b,"skyQ",net.SkyQ);
            }
            else if(B05Trial)
            {
                B04Need(net.Skies.Length==1 && net.SkyActive(0),"missing finished sky terminal");
                B04DoubleArray(b,"skyQ",net.SkyQ);
                b.Append(",\"skyId\":").Append(net.Skies[0].Id).Append(",\"skyGrille\":").Append(net.SkyGrille[0]);
            }
            GuardedWriteEvidence(B04Path("queued",b04PendingOrdinal),b.Append('}').ToString());
        }
    }
}
