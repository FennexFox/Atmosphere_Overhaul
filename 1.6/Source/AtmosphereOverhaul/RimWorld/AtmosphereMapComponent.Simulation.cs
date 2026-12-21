using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using AtmosphereOverhaul.Gases;
using AtmosphereOverhaul.Debugging;
using HarmonyLib;
using RimWorld;
using AtmosphereOverhaul.Simulation;
using AtmosphereOverhaul.Simulation.Global;
using AtmosphereOverhaul.Simulation.Patches;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private void RefreshWallLeak()
        {
            RefreshMaxStoredPressure();
            LocalAtmosphereEngine e = engine;
            if (e == null || e.ObstacleMask == null || map.edificeGrid == null) return;
            e.WallLeak = WallLeakBuilder.Build(map, e);
#if RW17
            projectedVentWall = null;
#endif
        }

        private void RunGlobalSubcyclingUnsafe(float sunPower, int synchronizationTick, int elapsedTicks)
        {
            int size = engine.Size;
            if (globalSubstepGroundTemperatureDeltas == null || globalSubstepGroundTemperatureDeltas.Length != size)
            {
                globalSubstepGroundTemperatureDeltas = new float[size];
                globalSubstepGroundMoistureDeltas = new float[size];
            }
            int cadence = settings.PatchSubstepTicks;
            int[] schedule = TemporalPatchSubstepSchedule.Build(elapsedTicks, cadence);
            for (int stepIndex = 0; stepIndex < schedule.Length; stepIndex++)
            {
                int stepTicks = schedule[stepIndex];
                LocalAtmosphereSettings substep = stepTicks == cadence
                    ? AtmosphereTuningManager.GetSettingsForInterval(stepTicks, synchronizationTick)
                    : AtmosphereTuningManager.GetSettingsForExactTail(stepTicks, synchronizationTick);
                substep.CoriolisParameter = settings.CoriolisParameter;
                substep.AmbientTemperatureCelsius = settings.AmbientTemperatureCelsius;
                substep.GroundSkinExcessCelsius = settings.GroundSkinExcessCelsius;
                substep.GroundSkinExcessValid = settings.GroundSkinExcessValid;
                substep.AmbientRelativeHumidity = settings.AmbientRelativeHumidity;
                substep.AmbientWindSpeed = settings.AmbientWindSpeed;
                substep.AmbientWindNorthSpeed = settings.AmbientWindNorthSpeed;
                Array.Clear(globalSubstepGroundTemperatureDeltas, 0, size);
                Array.Clear(globalSubstepGroundMoistureDeltas, 0, size);
                engine.ApplyGroundEnergy(globalSubstepGroundTemperatureDeltas,
                    globalSubstepGroundMoistureDeltas, substep, sunPower);
                engine.ApplyTemperatureDeltas(globalSubstepGroundTemperatureDeltas);
                engine.ApplyMoistureDeltas(globalSubstepGroundMoistureDeltas);
                float fraction = stepTicks / (float)elapsedTicks;
                engine.ApplyTemperatureDeltas(pendingTemperatureDeltas, fraction);
                engine.ApplyMoistureDeltas(pendingMoistureDeltas, fraction);
                engine.ApplyDivergenceDeltas(pendingDivergenceDeltas, fraction);
                engine.AdvanceProvisional(substep);
                ApplyAirMoversUnsafe(substep, fraction);
                LocalForcing.ShaftVolumeSources(engine, substep, preparedShafts, preparedShaftCount, elapsedTicks, fraction);
                ApplyJetTransportUnsafe(substep, fraction);
                PrepareDuctStepUnsafe(substep);
                engine.ProjectAndFinalize(substep);
                engine.ApplyWallLeakage(stepTicks);
                CompleteJetTransportUnsafe(substep);
                CompleteDuctStepUnsafe(substep);
            }
        }

        // Diagnostic summary hook, implemented in RecoverySummary (RW17).
        partial void NoteSummaryCycle();

        private void CompleteFinishedSimulation()
        {
            if (simulationTask == null || !simulationTask.IsCompleted)
            {
                return;
            }

            RequireOrdinaryWorkersHealthy();
            // A successful local worker may still be waiting for a gas handle
            // to be collected. Do not count the cycle before its duct drain.
            if (gasManager.HasPendingDuctGas && gasManager.PendingGasTask != null) return;
            if (simulationException != null)
            {
                Log.Error("[AtmosphereOverhaul] Local atmosphere simulation failed: " + simulationException);
            }

#if RW17
#if RW17
            if (recovery != null) RequireRecoveryWorker();
#endif
            boundedDuctCycle?.RequireQueued(ductNetwork,gasManager.Ducts,
                gasManager.PendingGasTask==null && map.gasGrid!=null &&
                (boundedMapGraph==null || BoundedReceiversIntact()));
#endif
            PruneApiRegions();
            lock (engineLock)
            {
                if (masksDirty)
                {
#if RW17
                    if (recovery != null) RefreshRecoveryMap(true);
                    else
#endif
                        RefreshCachedMapDataUnsafe();
                    engine.PublishSnapshot();
                }

                if (ApplyApiRegionHoldsUnsafe()) engine.PublishSnapshot();
            }

#if RW17
            if (boundedMapGraph != null && boundedDuctCycle != null &&
                (completedAirMoverTransfers.Count != 0 && boundedMapKind != AffineCycleAdmission.MapKind.GeneralDuct || gasManager.PauseHasMoverTransfers ||
                 masksDirty || !BoundedReceiversIntact()))
                throw new InvalidOperationException("Conflicting bounded drain owner.");
#endif
            gasManager.NotifySnapshotPublished();
            CompleteAirMoverGasTransfers();
            CompleteDuctsMainThread();
#if RW17
            boundedDuctCycle?.Complete(ductNetwork,gasManager.Ducts);
            if (boundedMapGraph!=null && gasManager.PendingGasTask==null)
            {
                if (masksDirty || !BoundedReceiversIntact())
                    throw new InvalidOperationException("Changed receiver before bounded payment.");
                if (boundedDuctCycle == null)
                    gasManager.RepaySettledGives(boundedMapGraph,engine.ObstacleMask);
#if RW17
                if (recovery != null && boundedMapKind == AffineCycleAdmission.MapKind.GeneralDuct && boundedDeliveryLedger != null)
                    gasManager.RepayMapDeliveries(boundedDeliveryLedger,engine.ObstacleMask,general:true);
#endif
            }
#endif
            if (gasManager.HasPendingDuctGas)
                throw new InvalidOperationException("Ordinary duct drain did not consume pending queue.");
            gasManager.SetTemporalPatchSnapshot(temporalPatchManager.PublishedSnapshot);
            gasManager.AdvanceTemporalPatchGases(temporalPatchManager.PublishedSnapshot, settings, engine,
                temporalPatchManager.LastPublishedCadenceTicks);

            lock (roomTempCacheLock)
            {
                roomTempCache.Clear();
            }

#if RW17
            int recoveryFrom = recovery != null ? recovery.Committed : -1;
            NoteSummaryCycle();
            if (recovery != null) SettleRecovery();
#endif
            completedSteps++;
            bool cycleSucceeded = simulationException == null && !simulationTask.IsFaulted && !simulationTask.IsCanceled;
            if (cycleSucceeded)
                lastCompletedSimulationElapsedGameTicks = pendingSimulationElapsedGameTicks;
            int previousSynchronizedTick = lastSynchronizedSimulationTick;
            lastSynchronizedSimulationTick = lastSimulationLaunchTick;
#if RW17
            boundedDuctCycle=null;
#endif
            simulationTask = null;
            simulationException = null;
#if RW17
            // The published snapshot now includes every drained withdrawal.
            drainedWithdrawals.Clear();
#endif
            SetOverlayDrawersDirty();
#if RW17
            // A Recovery cut reports the interval it paid, which ends before its launch.
            if (recovery != null) RaiseStepApplied(recoveryFrom, recovery.Committed);
            else
#endif
            RaiseStepApplied(previousSynchronizedTick);
        }
    }
}
