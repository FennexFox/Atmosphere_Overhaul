#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Isolated restored-map measurement. No solver trace, timing gate or worker I/O.
        private ResumeSeries resumeSeries;
        private class ServiceClock
        {
            internal readonly int Limit;
            internal ServiceClock(int limit) { Limit=limit; }
            internal int Count, Launch, Prior;
            internal bool Pending;
            internal long Start, WorkerStart, WorkerEnd, Bytes;

            internal void Begin(int tick,bool pending,bool explosion,long start)
            {
                B07bNeed(!explosion && Start==0 && tick>Prior && Count<Limit,"service clock launch");
                Launch=tick;
                Pending=pending;
                WorkerStart=WorkerEnd=0;
                Start=start;
            }

            internal void StartWorker()
            {
                Bytes=GC.GetAllocatedBytesForCurrentThread();
                WorkerStart=Stopwatch.GetTimestamp();
            }

            internal void EndWorker()
            {
                WorkerEnd=Stopwatch.GetTimestamp();
                Bytes=GC.GetAllocatedBytesForCurrentThread()-Bytes;
            }
        }

        private sealed class ResumeSeries : ServiceClock
        {
            internal ResumeSeries(int anchor) : base(40) { Prior=anchor; }
            internal readonly StringBuilder Rows=new StringBuilder(
                "step,launch,sync,elapsed,represented,pending,frequency,start,workerStart,workerEnd,finish,bytes,sweeps,dt,sourceLast,sourceTicks,q0,q1,q2,q3,g0,g1,g2,g3\n");
        }

        private static float SeriesTarget => IndependentCheckpoint ? 0f : 1f;

        private void RequireSeriesCommand()
        {
            B07bCheckPacingSettings();
            B07bNeed(terminalCheckpoint==this && resumeIdentity!=null && !explosionSimulationRequested &&
                boundedMapGraph==ductNetwork && ductFanComps.Length==1 && ductFanComps[0].EffectiveSpeed==SeriesTarget &&
                ductGrilleComps.Length==4 && Array.TrueForAll(ductGrilleComps,g=>g.EffectiveOpening==1f) &&
                engine.ActiveRegressionSolveTrace==null && regressionRun==null && regressionOwner==null,
                "resume series command");
        }

        private void FinishResumeSample()
        {
            var sample=resumeSeries;
            long finish=Stopwatch.GetTimestamp();
            int now=Find.TickManager.TicksGame;
            RequireSeriesCommand();
            B07bNeed(sample.Count+1==completedSteps && lastSimulationLaunchTick==sample.Launch &&
                lastSynchronizedSimulationTick==sample.Launch && now>=sample.Launch && now-checkpointTick<=960 &&
                lastCompletedSimulationElapsedGameTicks==sample.Launch-sample.Prior &&
                0<sample.Start && sample.Start<=sample.WorkerStart && sample.WorkerStart<sample.WorkerEnd &&
                sample.WorkerEnd<=finish && sample.Bytes>=0, "resume series clock");
            B07bNeed(terminalCheckpoint==this && OrdinaryScheduler && regressionRun==null && regressionOwner==null &&
                engine.ActiveRegressionSolveTrace==null && engine.LastSolveSweeps==24 &&
                engine.LastIndependentSchedule==DynamicGuardedSolve.NumericalSchedule.BoundedInterior &&
                boundedMapKind==AffineCycleAdmission.MapKind.OpenFan && boundedMapGraph==ductNetwork &&
                BoundedReceiversIntact() && boundedDuctCycle==null && !ductNetwork.Prepared && ductNetwork.Recorded &&
                simulationTask==null && patchSimulationTask==null && gasManager.B07bPendingTask==null &&
                !gasManager.HasPendingDuctGas && ductNetwork.PendingGas.Count==0 && ductNetwork.FanSpeed[0]==SeriesTarget &&
                Math.Abs(ductNetwork.LastDt-.2)<1e-7 && boundedDeliveryLedger.Capture()==EmptyIndependentLedger,
                "resume series ownership");
            if (IndependentCheckpoint) CheckStoppedBranch(ductNetwork);
            else B07bNeed(ductNetwork.HasFanMomentum && ductNetwork.Grilles[1].Port==CheckpointCell &&
                ductNetwork.RegressionFanSpin(0)>0 && ductNetwork.RegressionFanSpin(0)<=1,
                "resume powered fan or original receiver");
            var source=continuousSources[trialSource];
            B07bNeed(source.LastAppliedTick==sample.Launch && source.PatchLastAppliedTick==sample.Launch &&
                source.LastApplicationDeltaTicks==sample.Launch-(sample.Count==0 ? checkpointTick : sample.Prior),
                "resume series source");
            var q=ductNetwork.GrilleQ;
            var give=ductNetwork.GasGiveCarry[BoundedDelivery.Species];
            sample.Rows.AppendFormat(Inv,
                "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12},{13:R},{14},{15},{16:R},{17:R},{18:R},{19:R},{20:R},{21:R},{22:R},{23:R}\n",
                completedSteps,sample.Launch,now,lastCompletedSimulationElapsedGameTicks,
                lastCompletedSimulationElapsedGameTicks,sample.Pending?1:0,
                Stopwatch.Frequency,sample.Start,sample.WorkerStart,sample.WorkerEnd,finish,sample.Bytes,
                engine.LastSolveSweeps,ductNetwork.LastDt,source.LastAppliedTick,source.LastApplicationDeltaTicks,
                q[0],q[1],q[2],q[3],give[0],give[1],give[2],give[3]);
            sample.Prior=sample.Launch;
            sample.Start=0;
            sample.Count++;
        }

        private bool FinishResumeSeries()
        {
            if (resumeSeries.Count<resumeSeries.Limit) return false;
            Find.TickManager.Pause();
            string balances=boundedDeliveryLedger.PreviewCollection(map.uniqueID,ductNetwork,true);
            B07bNeed(balances!=null && boundedDeliveryLedger.Collect(map.uniqueID,ductNetwork,true) &&
                ductNetwork.GasGiveCarry.Count==0 && boundedDeliveryLedger.Capture()==balances,
                "resume series terminal collection");
            File.WriteAllText(Path.Combine(autoRegressionRoot,"result","b10-resume-series.csv"),resumeSeries.Rows.ToString());
            PublishDeliveryReceipt(Path.Combine(autoRegressionRoot,"b10-series-ledger.txt"),new[]{balances});
            PublishDeliveryReceipt(Path.Combine(autoRegressionRoot,"b10-reloaded.txt"),resumeIdentity);
            resumeIdentity=null;
            return true;
        }
    }
}
#endif
