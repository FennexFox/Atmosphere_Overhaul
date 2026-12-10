using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using AtmosphereOverhaul.RimWorld;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // B07a: bounded regression observer only. Never select a solver or change
        // the numerical/transport state. Existing receipts remain enabled.
        // B07b-0007: observer armed only by authenticated paced Legacy R12Jet.
        // Record the visible loaded pressure and actual pump Rate, not a new solve.
        private string b07bLegacyJetRatePath;
        private StringBuilder b07bLegacyJetRateRows;
        private int b07bLegacyJetRateCycle;
        internal void B07bEnableLegacyJetRateAudit(string directory)
        {
            if (b07bLegacyJetRatePath != null || b07bLegacyJetRateCycle != 0)
                throw new InvalidOperationException("B07b legacy rate audit already armed");
            string path = Path.Combine(directory, "b07b-legacy-rate.csv");
            File.WriteAllText(path,
                "cycle,stage,sweep,path,index,inlet,outlet,requested,head,sweptPerPa,ambientPa,paPerUnit,loadedInlet,loadedOutlet,rate\n");
            b07bLegacyJetRatePath = path;
        }
        internal void B07bStopLegacyJetRateAudit()
        {
            b07bLegacyJetRatePath = null;
            b07bLegacyJetRateRows = null;
            b07bLegacyJetRateCycle = 0;
        }
        private void B07bLegacyJetRateBegin(int iterations, LocalAtmosphereSolverPath path)
        {
            if (b07bLegacyJetRatePath == null) return;
            if (iterations != 24 || nozzlePumps.Count != 36 || b07bLegacyJetRateRows != null || ++b07bLegacyJetRateCycle > 40)
                throw new InvalidOperationException("B07b legacy rate audit shape");
            b07bLegacyJetRateRows = new StringBuilder();
            B07bLegacyJetRateCapture("entry", 0, path);
        }
        private void B07bLegacyJetRateCapture(string stage, int sweep, LocalAtmosphereSolverPath path)
        {
            if (b07bLegacyJetRateRows == null) return;
            if (nozzlePumps.Count != 36)
                throw new InvalidOperationException("B07b legacy rate audit pump count changed");
            float[] pressure = Pressure.Read;
            for (int j = 0; j < nozzlePumps.Count; j++)
            {
                var pump = nozzlePumps[j];
                if (pump.PinInlet || pump.PinOutlet || pump.InletCells == null || pump.InletWeights == null)
                    throw new InvalidOperationException("B07b legacy rate audit endpoint shape");
                b07bLegacyJetRateRows.AppendFormat(CultureInfo.InvariantCulture,
                    "{0},{1},{2},{3},{4},{5},{6},{7:R},{8:R},{9:R},{10:R},{11:R},{12:R},{13:R},{14:R}\n",
                    b07bLegacyJetRateCycle, stage, sweep, path, j, pump.Inlet, pump.Outlet,
                    pump.Requested, pump.Head, pump.SweptPerPa, nozzleAmbientPa, nozzlePaPerUnit,
                    NozzleLoadedInlet(pump, pressure), pressure[pump.Outlet], pump.Rate);
            }
        }
        private void B07bLegacyJetRateEnd(LocalAtmosphereSolverPath path)
        {
            if (b07bLegacyJetRatePath == null) return;
            if (b07bLegacyJetRateRows == null)
                throw new InvalidOperationException("B07b legacy rate audit missing entry");
            B07bLegacyJetRateCapture("terminal", 24, path);
            File.AppendAllText(b07bLegacyJetRatePath, b07bLegacyJetRateRows.ToString());
            b07bLegacyJetRateRows = null;
            if (b07bLegacyJetRateCycle == 40) b07bLegacyJetRatePath = null;
        }

        private static readonly string B07TimingMode = Environment.GetEnvironmentVariable("AO_REGRESSION_B07_TIMING");
        private sealed class B07Sample
        {
            internal long Start, DispatchStart, DispatchEnd, End, Epoch, EpochAudit;
            internal int Sweeps;
            internal string Path;
            internal long[] Marks, CoreTicks;
            internal int[] CoreCounts;
            internal long[] EvaluationTicks;
            internal int[] EvaluationCounts;
        }
        private B07Sample b07Current;
        private List<B07Sample> b07Samples;
        private string b07Root, b07CaptureId;
        internal string B07TimingCaptureId => b07CaptureId;
        private bool b07ObserverFailed;
        private static bool B07Field(string key,string value) => Environment.GetEnvironmentVariable("AO_REGRESSION_"+key)==value;
        private void B07BeginTiming()
        {
            if(B07TimingMode!="Summary" && B07TimingMode!="Detailed") return;
            b07Current=null;
            if(b07ObserverFailed || (ActiveRegressionSolveTrace==null && ActiveCoupledDiagnosticsIdentity==null)) return;
            if(b07Samples!=null && b07Samples.Count>=40) return;
            // Independent of the numerical admission. Unsupported requests produce
            // no timing file and are rejected by the external observer validator.
            if(b07Samples==null)
            {
                string root=Environment.GetEnvironmentVariable("AO_REGRESSION_ROOT");
                bool affine=B07Field("SOLVER","RhsOnly") && B07Field("B05_AFFINE","v6-r10-aggregate") && B07Field("MATRIX_TRACE","0");
                bool control=(B07Field("SOLVER","Legacy") || B07Field("SOLVER","CoupledCoarse")) && B07Field("MATRIX_TRACE","1");
                if(!B07Field("OPERATION","run") || !B07Field("FIXTURE","C") || !B07Field("SCENARIO","R10") ||
                   !B07Field("PROFILE","Off") || !B07Field("MEASURE","40") || !B07Field("WARMUP","0") ||
                   !B07Field("TEMPORAL_PROBE","0") || !B07Field("E4_TIMING","0") || !B07Field("B06_AGGREGATE_OVERFLOW","0") ||
                   !B07Field("ROOM_WIDTH","12") || !B07Field("ROOM_HEIGHT","12") || !B07Field("CORRIDOR_LENGTH","9") || !B07Field("CORRIDOR_WIDTH","1") ||
                   !B07Field("DUCT_PRESSURE_PA","200") || !B07Field("LOBE_PRESSURE_DIFFERENCE_PA","200") ||
                   !string.Equals(Environment.GetEnvironmentVariable("AO_REGRESSION_BASE_SHA256"),"66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d",StringComparison.OrdinalIgnoreCase) ||
                   !(affine || control) || (B07TimingMode=="Detailed" && !affine) || string.IsNullOrEmpty(root) ||
                   !File.Exists(System.IO.Path.Combine(root,"ao-regression.marker"))) return;
                b07Root=root;
                b07CaptureId=Guid.NewGuid().ToString("N");
                b07Samples=new List<B07Sample>(40);
            }
            b07Current=new B07Sample { Marks=B07TimingMode=="Detailed"?new long[8]:null, Start=Stopwatch.GetTimestamp() };
            if(b07Current.Marks!=null)
            {
                b07Current.CoreTicks=new long[11]; b07Current.CoreCounts=new int[11];
                b07Current.EvaluationTicks=new long[6]; b07Current.EvaluationCounts=new int[6];
            }
        }
        private void B07DispatchStart() { if(b07Current!=null)b07Current.DispatchStart=Stopwatch.GetTimestamp(); }
        private void B07DispatchEnd() { if(b07Current!=null)b07Current.DispatchEnd=Stopwatch.GetTimestamp(); }
        private void B07Mark(int index) { if(b07Current!=null && b07Current.Marks!=null)b07Current.Marks[index]=Stopwatch.GetTimestamp(); }
        private long B07DetailStamp() => b07Current!=null && b07Current.Marks!=null ? Stopwatch.GetTimestamp() : 0L;
        private void B07DetailElapsed(long start,bool audit)
        {
            if(start==0 || b07Current==null) return;
            long elapsed=Stopwatch.GetTimestamp()-start;
            if(audit)b07Current.EpochAudit+=elapsed;else b07Current.Epoch+=elapsed;
        }
        private Action<int,long> B07CoreObserver()
        {
            var s=b07Current;
            if(s==null || s.CoreTicks==null)return null;
            return (stage,ticks)=> { s.CoreTicks[stage]+=ticks; s.CoreCounts[stage]++; };
        }
        private Action<int,long> B07EvaluationObserver()
        {
            var s=b07Current;
            if(s==null || s.EvaluationTicks==null)return null;
            return (stage,ticks)=> { s.EvaluationTicks[stage]+=ticks; s.EvaluationCounts[stage]++; };
        }
        private static void B07Number(StringBuilder b,long n) { b.Append(',').Append(n.ToString(CultureInfo.InvariantCulture)); }
        private void B07EndTiming(LocalAtmosphereSolverPath path)
        {
            var sample=b07Current;
            if(sample==null)return;
            sample.End=Stopwatch.GetTimestamp(); b07Current=null;
            sample.Path=path.ToString();sample.Sweeps=LastSolveSweeps;
            b07Samples.Add(sample);
            if(b07Samples.Count!=40)return;
            // Serialize once after the last measured pressure solve. The final
            // flush is excluded from solve timers but may affect final cadence.
            // Observer failure does not change solver or transaction disposition.
            try
            {
                var b=new StringBuilder();
                b.Append("ao.b07.r10-timing.v2,").Append(B07TimingMode).Append(',')
                    .Append(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                B07Number(b,Stopwatch.Frequency); b.Append(',').Append(b07CaptureId);b.Append('\n');
                b.Append("solve,path,sweeps,total,setup,dispatch,finish,admission,lease,assembly,affineRun,terminal,record,evidence,complete,dispatchRemainder,epoch,epochAudit\n");
                for(int i=0;i<b07Samples.Count;i++)
                {
                    var s=b07Samples[i]; b.Append((i+1).ToString(CultureInfo.InvariantCulture)).Append(',').Append(s.Path);
                    B07Number(b,s.Sweeps); B07Number(b,s.End-s.Start); B07Number(b,s.DispatchStart-s.Start);
                    B07Number(b,s.DispatchEnd-s.DispatchStart); B07Number(b,s.End-s.DispatchEnd);
                    long prior=s.DispatchStart;
                    for(int j=0;j<8;j++)
                    {
                        long current=s.Marks==null?prior:s.Marks[j];
                        B07Number(b,current-prior);prior=current;
                    }
                    B07Number(b,s.DispatchEnd-prior); B07Number(b,s.Epoch);B07Number(b,s.EpochAudit);b.Append('\n');
                }
                string file=System.IO.Path.Combine(b07Root,"b07-timing.csv");
                File.WriteAllText(file+".tmp",b.ToString());File.Move(file+".tmp",file);
                if(B07TimingMode=="Detailed")
                {
                    b.Clear(); b.Append("ao.b07.r10-core.v2,").Append(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                    B07Number(b,Stopwatch.Frequency); b.Append(',').Append(b07CaptureId); b.Append('\n');
                    b.Append("solve,stage,count,ticks\n");
                    for(int i=0;i<b07Samples.Count;i++)
                    {
                        var s=b07Samples[i];
                        for(int j=0;j<11;j++)
                        {
                            b.Append((i+1).ToString(CultureInfo.InvariantCulture)); B07Number(b,j);
                            B07Number(b,s.CoreCounts[j]); B07Number(b,s.CoreTicks[j]); b.Append('\n');
                        }
                    }
                    file=System.IO.Path.Combine(b07Root,"b07-core.csv");
                    File.WriteAllText(file+".tmp",b.ToString());File.Move(file+".tmp",file);
                    b.Clear(); b.Append("ao.b07.r10-evaluation.v2,").Append(typeof(LocalAtmosphereEngine).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                    B07Number(b,Stopwatch.Frequency); b.Append(',').Append(b07CaptureId); b.Append('\n');
                    b.Append("solve,stage,count,ticks\n");
                    for(int i=0;i<b07Samples.Count;i++)
                    {
                        var s=b07Samples[i];
                        for(int j=0;j<6;j++)
                        {
                            b.Append((i+1).ToString(CultureInfo.InvariantCulture)); B07Number(b,j);
                            B07Number(b,s.EvaluationCounts[j]); B07Number(b,s.EvaluationTicks[j]); b.Append('\n');
                        }
                    }
                    file=System.IO.Path.Combine(b07Root,"b07-evaluation.csv");
                    File.WriteAllText(file+".tmp",b.ToString());File.Move(file+".tmp",file);
                }
            }
            catch(Exception) { b07ObserverFailed=true; }
        }
    }
}
