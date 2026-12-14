#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Diagnostics;
using System.Text;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private ServiceClock ActiveServiceClock => (ServiceClock)resumeSeries ?? regressionRun?.Service;

        // Scripted main-thread commands and samples. Keep the solver and source
        // observers off. Read the real queue only after the ordinary fence.
        private sealed class PoweredService : ServiceClock
        {
            internal PoweredService(int count) : base(count) { }
            internal readonly StringBuilder Rows = new StringBuilder(
                "step,launch,sync,elapsed,represented,pending,frequency,start,workerStart,workerEnd,finish,bytes,sweeps,dt,substeps,q0,q1,q2,q3,c0,c1,c2,c3\n");
            internal DuctGasStep Batch;
            internal int Admissions;

            internal void Admitted(string stage, AffineCycleAdmission.TopologyDecision decision)
            {
                if (decision.SelectedRoute!=AffineCycleAdmission.Route.AffineCandidate) return;
                B07bNeed(Admissions<2 && stage==(Admissions==0 ? "registry" : "graph") &&
                    decision.Reason==AffineCycleAdmission.TopologyReason.FanCandidate, "powered map admission");
                Admissions++;
            }

            internal void RecordQueue(DuctGasStep batch)
            {
                B07bNeed(Batch==null && batch!=null && Start>0, "powered service queue");
                Batch=batch;
            }
        }

        private void ArmPoweredService(RegressionRun run)
        {
            string mode=B07bRequest("B10_POWERED_SERVICE");
            bool stopped=mode=="StoppedFan" && run.ElapsedVent && run.FrameClock &&
                run.MapOwner=="StoppedFan" && run.Window.MeasureTarget==(ExtendedStoppedReplay ? 150 : 40) && !b10PoweredFan;
            bool powered=mode=="1" && b10PoweredFan && !run.ElapsedVent &&
                (run.Coast && run.FrameClock && run.MapOwner=="EndpointFan" && run.Window.MeasureTarget==150 ||
                 run.StagedFan && !run.FrameClock && run.MapOwner=="StagedFan" && run.Window.MeasureTarget==350);
            B07bNeed((stopped || powered) && b10OrdinaryFault=="None" && b10FanCandidate &&
                run.DirectAffine && run.InteriorMic && !run.MicTimingOnly &&
                run.Gate==null && !RequireSixTickClock && !regressionTemporalProbe && !run.PauseProbe &&
                !b10DeliveryRequested && !b07bAuditEnabled && !b10SelectedAccounting && !b10JetCandidate &&
                run.Window.WarmupTarget==0 && (B07bRequest("B10_SAVE")=="" ||
                    PendingTrial && powered && run.Coast && B07bRequest("B10_SAVE")=="Capture") && B07bRequest("B10_SPEED")=="" &&
                run.Profile==LocalAtmosphereProfileMode.Off && resumeSeries==null,
                "unexpected powered service request");
            // The authenticated StagedFan fixture has no separate clock request.
            // Collect the same main-thread frames and damage on all service arms.
            run.FrameClock=true;
            run.Service=new PoweredService(run.Window.MeasureTarget);
#if AO_B10_RECOVERY
            pendingCapture = PendingTrial && B07bRequest("B10_SAVE")=="Capture";
#endif
        }

        private void CheckPoweredService(LocalAtmosphereEngine.AffineDispatch dispatch)
        {
            B07bCheckPacingSettings();
            var run=regressionRun;
            var sample=run.Service;
            B07bNeed(B10OrdinaryFaultOwned && OrdinaryScheduler && !RequireSixTickClock &&
                Find.TickManager.CurTimeSpeed==TimeSpeed.Normal && run.Gate==null &&
                run.Window.MeasuredCompleted==sample.Count && sample.Admissions==2 && sample.Batch==null &&
                !B10BathroomWitness && engine.ActiveRegressionSolveTrace==null && run.LegacyTrace==null &&
                engine.ActiveCoupledDiagnosticsIdentity==null && dispatch!=null && !dispatch.ObserveRegression &&
                dispatch.Backend==LocalAtmosphereEngine.AffineBackend.BoundedInterior &&
                dispatch.MapOwner==boundedMapKind && boundedDuctCycle!=null &&
                (run.ElapsedVent ? boundedMapKind==AffineCycleAdmission.MapKind.StoppedFan &&
                     !dispatch.Powered.Active && StoppedFanCommandsIntact() : dispatch.Powered.Active) &&
                boundedMapGraph==ductNetwork && ductNetwork.Grilles.Length==4 &&
#if AO_B10_RECOVERY
                (LaunchSample?.FanAtCut ?? ductFanComps[0].EffectiveSpeed)==fixtureFanCommand/100f,
#else
                ductFanComps[0].EffectiveSpeed==fixtureFanCommand/100f,
#endif
                "powered service before drain");
        }

        private void FinishPoweredService(RegressionRun run)
        {
            long finish=Stopwatch.GetTimestamp();
            int sync=Find.TickManager.TicksGame;
            var t=run.Service;
            var batch=t.Batch;
            int launchGap=t.Launch-t.Prior;
#if AO_B10_RECOVERY
            int represented=lastCompletedSimulationElapsedGameTicks;
            B07bNeed(recovery != null && represented==PartialInterval, "recovery service duration");
#else
            const int represented=6;
            B07bNeed(lastCompletedSimulationElapsedGameTicks==launchGap, "service launch spacing");
#endif
            B07bNeed(OrdinaryScheduler && Find.TickManager.CurTimeSpeed==TimeSpeed.Normal &&
                t.Count==run.Window.MeasuredCompleted && t.Launch==lastSynchronizedSimulationTick &&
                t.Launch==lastSimulationLaunchTick && sync>=t.Launch &&
                0<t.Start && t.Start<=t.WorkerStart && t.WorkerStart<t.WorkerEnd && t.WorkerEnd<=finish &&
                t.Bytes>=0 && engine.LastSolveSweeps==24 && engine.ActiveRegressionSolveTrace==null &&
                engine.LastIndependentSchedule==DynamicGuardedSolve.NumericalSchedule.BoundedInterior &&
                boundedDuctCycle==null && boundedMapGraph==ductNetwork && BoundedReceiversIntact() &&
                batch!=null && ductNetwork.GasAmountRef==batch.Amount && batch.Substeps>0 &&
                Math.Abs(batch.Dt-.2)<1e-7 && simulationTask==null && patchSimulationTask==null &&
                gasManager.B07bPendingTask==null && !gasManager.HasPendingDuctGas &&
                ductNetwork.PendingGas.Count==0, "powered service collection");
            var q=batch.GrilleQ;
            var g=ductNetwork.Grilles;
            t.Rows.AppendFormat(Inv,
                "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12},{13:R},{14},{15:R},{16:R},{17:R},{18:R},{19},{20},{21},{22}\n",
                t.Count+1,t.Launch,sync,launchGap,represented,t.Pending?1:0,
                Stopwatch.Frequency,t.Start,t.WorkerStart,t.WorkerEnd,finish,t.Bytes,
                engine.LastSolveSweeps,batch.Dt,batch.Substeps,q[0],q[1],q[2],q[3],
                g[0].Port,g[1].Port,g[2].Port,g[3].Port);
            t.Batch=null;
            t.Prior=t.Launch;
            t.Start=0;
            t.Admissions=0;
            t.Count++;
        }
    }
}
#endif
