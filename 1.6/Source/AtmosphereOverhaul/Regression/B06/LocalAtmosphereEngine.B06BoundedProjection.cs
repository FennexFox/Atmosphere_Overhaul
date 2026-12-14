using System;
using System.Collections.Generic;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private void B06RequireBoundedSchedule(AffineDynamicSolve.Result answer)
        {
#if AO_B10_BOUNDED
            var solve=answer.Solve;
            B04Need(B06BoundedRequested && solve.Schedule==DynamicGuardedSolve.InteriorSchedule
                && solve.Windows.Count==B06BoundedWindowEnds.Length && solve.Transitions.Count==6 && solve.Final.Sweeps==24,
                "B06 bounded schedule contract");
            bool direct=solve.Windows[0].BoundedNonzeros>0;
            int previousEnd=0, builds=0, peakNonzeros=0, peakRows=0, micSteps=0, micCapped=0, micReuses=0;
            long epoch=1, previousEpoch=0, boundedWork=0;
            bool atmosphereChanged=false;
            for(int i=0;i<solve.Windows.Count;i++)
            {
                var w=solve.Windows[i];
                int end=B06BoundedWindowEnds[i], sweeps=end-previousEnd;
                bool rebuild=epoch!=previousEpoch;
                if(rebuild) builds++;
                B04Need(w.FirstSweep==previousEnd+1 && w.LastSweep==end && w.Epoch==epoch && w.FactorEpoch==epoch
                    && w.Solve.Frames.Count==sweeps && w.FactorBuilds==builds,
                    "B06 bounded window cadence or stale factor");
                B04Need(w.BoundedNonzeros>=0 && (w.BoundedNonzeros>0)==direct
                    && w.BoundedBuilds==(direct?builds:0)
                    && (direct && rebuild?w.BoundedWork>=0:w.BoundedWork==0)
                    && w.MicCapped>=0 && w.MicCapped<=(direct?0:sweeps)
                    && w.MicSteps>=InteriorKrylov.MaxSteps*w.MicCapped
                    && w.MicSteps<=(direct?0:InteriorKrylov.MaxSteps*sweeps)
                    && w.MicReuses>=0 && w.MicReuses<=(direct?0:sweeps),"B06 bounded factor or iteration work");
                B04Need(w.Solve.Cells!=null && w.Solve.Cells.Length>0 && w.Solve.InitialResidual?.Length==3
                    && w.Solve.FinalResidual?.Length==3,"B06 bounded local block witness");
                foreach(var f in w.Solve.Frames)
                    B04Need(f.CoarseRows==null && f.Before?.Length==w.Solve.Cells.Length
                        && f.After?.Length==w.Solve.Cells.Length && f.Flow?.Length==2,"B06 bounded sweep witness");

                peakNonzeros=Math.Max(peakNonzeros,w.BoundedNonzeros);
                peakRows=Math.Max(peakRows,w.Solve.Cells.Length);
                boundedWork+=w.BoundedWork;
                micSteps+=w.MicSteps; micCapped+=w.MicCapped; micReuses+=w.MicReuses;
                previousEpoch=epoch; previousEnd=end;
                if(i>=solve.Transitions.Count) continue;
                var t=solve.Transitions[i];
                var allowed=DynamicOperatorEpoch.Change.Atmosphere | DynamicOperatorEpoch.Change.Rhs;
                B04Need(t.CompletedSweeps==end && t.BeforeEpoch==epoch && t.IsFinal==(i==5)
                    && (t.Change & ~allowed)==0
                    && t.AfterEpoch==epoch+(t.Change==DynamicOperatorEpoch.Change.None?0:1),"B06 bounded live update identity");
                atmosphereChanged|=(t.Change & DynamicOperatorEpoch.Change.Atmosphere)!=0;
                epoch=t.AfterEpoch;
            }
            B04Need(atmosphereChanged && solve.FinalEpoch==epoch && solve.FactorBuilds==builds
                && solve.BoundedBuilds==(direct?builds:0) && solve.BoundedNonzeros==peakNonzeros
                && solve.BoundedWork==boundedWork && solve.BoundedRows==(direct?peakRows:0) && solve.MicRows==(direct?0:peakRows) && solve.MicSteps==micSteps
                && solve.MicCapped==micCapped && solve.MicReuses==micReuses,"B06 bounded solve coverage or work totals");
#else
            throw new InvalidOperationException("B06 bounded projection unavailable in this build");
#endif
        }

#if AO_B10_BOUNDED
        private static readonly int[] B06BoundedWindowEnds={4,8,12,16,20,23,24};

        private static string B06BoundedWitness(long ordinal,AffineDynamicSolve.Result answer,List<string> updates,
            string terminal,string initialization)
        {
            B04Need(!string.IsNullOrEmpty(initialization),"B06 bounded seed receipt absent");
            var solve=answer.Solve;
            var b=B04Header("ao.b04.windows.v1",ordinal).Append(",\"generation\":").Append(answer.Generation)
                .Append(",\"updates\":[").Append(string.Join(",",updates)).Append("],\"terminalProbe\":").Append(terminal)
                .Append(",\"initialization\":").Append(initialization);
            B04IntArray(b,"scheduleReferenceSlots",B06BoundedWindowEnds);
            b.Append(",\"windows\":[");
            for(int i=0;i<solve.Windows.Count;i++)
            {
                if(i>0)b.Append(',');
                var w=solve.Windows[i];
                b.Append("{\"first\":").Append(w.FirstSweep).Append(",\"last\":").Append(w.LastSweep)
                    .Append(",\"epoch\":").Append(w.Epoch).Append(",\"factorEpoch\":").Append(w.FactorEpoch)
                    .Append(",\"method\":\"").Append(w.BoundedNonzeros>0?"direct":"mic").Append('"')
                    .Append(",\"factorBuilds\":").Append(w.FactorBuilds).Append(",\"boundedBuilds\":").Append(w.BoundedBuilds)
                    .Append(",\"boundedNonzeros\":").Append(w.BoundedNonzeros).Append(",\"boundedWork\":").Append(w.BoundedWork)
                    .Append(",\"micSteps\":").Append(w.MicSteps).Append(",\"micCapped\":").Append(w.MicCapped)
                    .Append(",\"micReuses\":").Append(w.MicReuses);
                B04IntArray(b,"cells",w.Solve.Cells);
                B04DoubleArray(b,"initialResidual",w.Solve.InitialResidual);
                B04DoubleArray(b,"finalResidual",w.Solve.FinalResidual);
                b.Append(",\"frames\":[");
                for(int j=0;j<w.Solve.Frames.Count;j++)
                {
                    if(j>0)b.Append(',');
                    var f=w.Solve.Frames[j];
                    b.Append("{\"sweep\":").Append(w.FirstSweep+j)
                        .Append(",\"coordinate\":").Append(f.InteriorCoordinate?"true":"false")
                        .Append(",\"residualGuard\":").Append(f.ResidualGuardUsed?"true":"false");
                    B04DoubleArray(b,"before",f.Before); B04DoubleArray(b,"after",f.After);
                    B04DoubleArray(b,"flow",f.Flow);
                    B04Number(b,"maxPa",f.MaxPressurePa); B04Number(b,"maxQ",f.MaxFlowQ);
                    B04Number(b,"energyUpper",f.EnergyUpper);
                    if(f.ResidualGuardUsed)
                    {
                        B04Number(b,"residualBefore",f.BlockResidualBefore);
                        B04Number(b,"residualAfter",f.BlockResidualAfter);
                        B04Number(b,"residualLimit",f.BlockResidualLimit);
                    }
                    b.Append('}');
                }
                b.Append("]}");
            }
            return b.Append("],\"work\":{\"factorBuilds\":").Append(solve.FactorBuilds)
                .Append(",\"boundedBuilds\":").Append(solve.BoundedBuilds)
                .Append(",\"boundedNonzeros\":").Append(solve.BoundedNonzeros).Append(",\"boundedWork\":").Append(solve.BoundedWork)
                .Append(",\"micSteps\":").Append(solve.MicSteps).Append(",\"micCapped\":").Append(solve.MicCapped)
                .Append(",\"micReuses\":").Append(solve.MicReuses).Append(",\"micRows\":").Append(solve.MicRows)
                .Append(",\"windows\":").Append(solve.Windows.Count).Append(",\"callbacks\":").Append(solve.Transitions.Count)
                .Append(",\"sweeps\":").Append(solve.Final.Sweeps).Append(",\"coarseCorrections\":0}}").ToString();
        }
#endif
    }
}
