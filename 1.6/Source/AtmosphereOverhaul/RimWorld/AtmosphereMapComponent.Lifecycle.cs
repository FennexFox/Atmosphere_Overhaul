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
        // Vanilla writes its gas grid before the map components. Settle any
        // ordinary duct transfers before either side of a transfer is saved.
        [HarmonyPatch(typeof(Map), nameof(Map.ExposeData))]
        private static class OrdinaryMapSave
        {
            private static void Prefix(Map __instance)
            {
                if (Scribe.mode != LoadSaveMode.Saving) return;
                var owner = __instance.GetComponent<AtmosphereMapComponent>();
                if (owner == null) return;
#if RW17
                if (owner.recovery != null) return;
#endif
                owner.SettleOrdinaryWorkersForSave();
            }
        }

        private void SettleOrdinaryWorkersForSave()
        {
            RequireOrdinarySaveEntry();
            try
            {
                RequireOrdinaryWorkersHealthy();
                patchSimulationTask?.GetAwaiter().GetResult();
                CompleteFinishedPatchSimulation();
                if (simulationTask != null)
                {
                    simulationTask.GetAwaiter().GetResult();
                    RequireOrdinaryWorkersHealthy();
                    var gasTask = gasManager.PendingGasTask;
                    if (gasManager.HasPendingDuctGas && gasTask != null)
                    {
                        gasTask.GetAwaiter().GetResult();
                        RequireOrdinaryWorkersHealthy();
                        gasManager.CompleteScheduledBatchIfReady(true, allowDuctDrain: false);
                    }
                    CompleteFinishedSimulation();
                    if (simulationTask != null)
                        throw new InvalidOperationException("Cannot serialize uncollected local atmosphere state.");
                }
                RequireOrdinaryWorkersHealthy();
            }
            catch (Exception ex) { LatchOrdinaryCycleFailure(ex); throw; }
        }

        public override void ExposeData()
        {
#if RW17
            if (Scribe.mode == LoadSaveMode.Saving && recovery != null && stockSave == null)
                throw new InvalidOperationException("Cannot save the isolated Normal recovery.");
#endif
            // Isolated paced runs must not use the save path to wait, collect,
            // or serialize an in-flight/failed cycle. Ordinary guard is separate.
            bool ordinarySave = Scribe.mode == LoadSaveMode.Saving;
            if (Scribe.mode == LoadSaveMode.Saving) RequireOrdinarySaveEntry();
            if (ordinarySave)
            {
                RequireOrdinarySaveBoundary();
                if (patchSimulationTask != null || simulationTask != null)
                    throw new InvalidOperationException("Cannot serialize uncollected atmosphere workers.");
            }
            base.ExposeData();
            if (Scribe.mode == LoadSaveMode.LoadingVars) loadedFromSave = true;
            float ambientWindEast = ambientWind.x;
            float ambientWindNorth = ambientWind.y;
            Scribe_Values.Look(ref ambientWindEast, "ambientWindSpeed", 0f);
            Scribe_Values.Look(ref ambientWindNorth, "ambientWindNorthSpeed", 0f);
            Scribe_Values.Look(ref tornadoDueTick, "tornadoDueTick", -1);
#if RW17
            ExposeRecoveryFallback();
            ExposeStepPreparingTick();
#endif
            ambientWind = new Vector2(ambientWindEast, ambientWindNorth);
            if (Scribe.mode == LoadSaveMode.Saving)
            {
                lock (continuousSourcesLock)
                    continuousSourcesForScribe = new List<ContinuousSource>(continuousSources.Values);
            }
            Scribe_Collections.Look(ref continuousSourcesForScribe, "atmosphereContinuousSources", LookMode.Deep);
            if (Scribe.mode == LoadSaveMode.PostLoadInit)
            {
                lock (continuousSourcesLock)
                {
                    continuousSources.Clear();
                    nextContinuousSourceId = 1;
                    if (continuousSourcesForScribe != null)
                    {
                        for (int i = 0; i < continuousSourcesForScribe.Count; i++)
                        {
                            ContinuousSource source = continuousSourcesForScribe[i];
                            if (source == null || source.Id <= 0 || source.Owner == null
                                || string.IsNullOrEmpty(source.SourceKey) || !AreSourceRatesFinite(source.RatesPerTick)
                                || source.Owner.Destroyed) continue;
                            continuousSources[source.Id] = source;
                            nextContinuousSourceId = Math.Max(nextContinuousSourceId, source.Id + 1);
                        }
                    }
                    continuousSourcesForScribe = null;
                }
            }
            if (ordinarySave) RequireOrdinarySaveBoundary();
            gasManager.ExposeData();
            ExposeAirMovers();
            ExposeDucts();
            temporalPatchManager.ExposeData();

            float[] temperatureField  = engine != null ? engine.Temperature.Read  : null;
            float[] moistureField     = engine != null ? engine.Moisture.Read     : null;
            float[] mistField         = engine != null ? engine.Mist.Read         : null;
            float[] groundTempField   = engine != null ? engine.GroundTemperature : null;
            AtmosphereScribeUtility.LookFieldInt16(ref savedTemperatureBytes,
                temperatureField, "engineTemperature", -100f, 120f);
            AtmosphereScribeUtility.LookFieldInt16(ref savedMoistureBytes,
                moistureField, "engineMoisture", 0f, 20f);
            AtmosphereScribeUtility.LookFieldInt16(ref savedMistBytes,
                mistField, "engineMist", 0f, LocalAtmosphereSettings.DefaultMaxMistDensity);
            AtmosphereScribeUtility.LookFieldInt16(ref savedGroundTemperatureBytes,
                groundTempField, "engineGroundTemp", -100f, 150f);
            AtmosphereScribeUtility.LookFieldByte(ref savedOxygenBytes,
                engine != null && engine.Oxygen != null ? engine.Oxygen.Read : null,
                "engineOxygenPercent");

            AtmosphereScribeUtility.LookFieldInt16(ref savedSealedPressureBytes,
                engine != null ? engine.SealedPressurePa : null, "engineSealedRoomPressure", -101325f, 303975f);
            AtmosphereScribeUtility.LookFieldInt16(ref savedPressureOddityBytes,
                engine != null ? engine.PressureOddityPa : null, "enginePressureOddity", -303975f, 303975f);

            AtmosphereScribeUtility.LookFieldInt16(ref savedCompressibleBytes,
                engine != null ? engine.StoredPressurePa : null, "engineCompressiblePressure", -303975f, 303975f);
#if RW17
            ExposeCondensation();
            ExposeHeldExplosion();
            ExposeDeliveryCheckpoint();
#if RW17
            if (Scribe.mode == LoadSaveMode.Saving) stockSave?.Write(this);
#endif
#endif
        }

        public override void FinalizeInit()
        {
            lock (engineLock)
            {
                RefreshRuntimeSettings();
                EnsureEngine();

#if RW17
#if RW17
                if (recoveryLoadPending)
                    ventHistory = RecoveryVentHistory.Unwrap(ref intervalSaved, engine.Size, CurrentGameTick);
#endif
                bool checkpointFields=BindSavedAirFields();
#endif
                RestoreEngineSnapshot();
                InitializeAmbientFieldsIfNeeded();
#if RW17
                float[] restoredTemperature=checkpointFields ? (float[])engine.Temperature.Read.Clone() : null;
#endif
#if RW17
                try
                {
                    if (recoveryLoadPending) PrepareSavedVents();
                    RefreshCachedMapDataUnsafe();
                }
                finally { maskBuilder.ServedVents = null; }
                if (recoveryLoadPending) RestoreSavedVents();
#else
                RefreshCachedMapDataUnsafe();
#endif
#if RW17
                if (checkpointFields) CheckSavedAirFields(restoredTemperature);
                RestoreCondensation(recoveryLoadPending);
                RestoreHeldExplosion(recoveryLoadPending);
                RestoreBeams();
#endif
                temporalPatchManager.RestoreAfterMapReady(engine, settings);
                engine.PublishSnapshot();
                SetOverlayDrawersDirty();
#if RW17
                if (recoveryLoadPending && checkpointFields) ScheduleRecoveryLoad();
#endif
            }
#if RW17
            // Request only; nothing is claimed until a Normal boundary.
            try { AutoRequestRecovery(map.IsPlayerHome, "map init"); }
            catch (Exception failure) { Log.Warning("[AtmosphereOverhaul] Automatic Recovery request skipped: " + failure.Message); }
#endif
        }

        public override void MapGenerated()
        {
            lock (engineLock)
            {
                RefreshRuntimeSettings();
                EnsureEngine();
                InitializeAmbientFieldsIfNeeded();
                RefreshCachedMapDataUnsafe();
                engine.PublishSnapshot();
                SetOverlayDrawersDirty();
            }
        }

        // Read exception fields only after observing task completion. A live
        // task is neither failed nor safe to replace. The owner retains its
        // handle on rejection; no cleanup or drain is attempted here.
        private void RequireOrdinaryWorkersHealthy()
        {
            if (ordinaryCycleFailure != null)
                throw new InvalidOperationException("Atmosphere cycle quarantined.", ordinaryCycleFailure);
            if (simulationTask != null && simulationTask.IsCompleted)
                AffineCycleFence.RequireSettledSuccess(simulationTask, simulationException);
            if (patchSimulationTask != null && patchSimulationTask.IsCompleted)
                AffineCycleFence.RequireSettledSuccess(patchSimulationTask, patchSimulationException);
            var gas = gasManager.PendingGasTask;
            if (gas != null && gas.IsCompleted) AffineCycleFence.RequireSettledSuccess(gas, null);
        }

        private void LatchOrdinaryCycleFailure(Exception failure)
        {
            if (ordinaryCycleFailure == null)
            {
                ordinaryCycleFailure = failure;
                Log.Error("[AtmosphereOverhaul] Atmosphere cycle quarantined; state may be partial. Reload a known-good save; do not retry this cycle. " + failure);
#if RW17
                if (recoveryLoadPending || recovery != null && boundedMapKind == AffineCycleAdmission.MapKind.GeneralDuct)
                {
                    Find.TickManager?.Pause();
                    ReportRecoveryFailure();
                    return;
                }
#endif
            }
            Find.TickManager?.Pause();
        }

        private void RequireOrdinarySaveEntry()
        {
#if RW17
            if (boundedLaunchActive)
                throw new InvalidOperationException("Cannot serialize an atmosphere launch during source preparation.");
#endif
            if (ordinaryCycleFailure != null)
                throw new InvalidOperationException("Cannot serialize quarantined atmosphere state.", ordinaryCycleFailure);
        }

        private void RequireOrdinarySaveBoundary()
        {
            try { RequireOrdinaryWorkersHealthy(); }
            catch (Exception ex) { LatchOrdinaryCycleFailure(ex); throw; }
        }

        // Diagnostic summary hook, implemented in RecoverySummary (RW17).
        partial void TickRecoverySummary(int tick);

        public override void MapComponentTick()
        {
#if RW17
            if (boundedLaunchActive) return;
#endif
#if RW17
            if (recoveryLoadPending && ordinaryCycleFailure == null)
                LatchOrdinaryCycleFailure(new InvalidOperationException("Unfinished recovery load before tick."));
#endif
            if (ordinaryCycleFailure != null) { Find.TickManager?.Pause(); return; }
            EnsureEngine();
            // Either gas drain can throw after a partial storage mutation:
            // CompleteScheduledBatchIfReady and CompleteFinishedSimulation.
            // Failures latch without retrying partially applied work.
            try
            {
                CollectFinishedTasks();
            }
            catch (Exception ex) { LatchOrdinaryCycleFailure(ex); return; }

            int simulationIntervalTicks = AtmosphereOverhaulSettings.SimulationIntervalTicks;
            int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            bool simulationTick = map.IsHashIntervalTick(simulationIntervalTicks);
            if (simulationTick && (patchSimulationTask != null || (simulationTask != null && simulationTask.IsCompleted)))
                coarseSimulationPending = true;
            TickAcousticLayer(currentTick);
            try { TickTemporalPatch(currentTick, simulationTick); }
            catch (Exception ex) { LatchOrdinaryCycleFailure(ex); return; }
            if (map.IsHashIntervalTick(250)) RefreshWallLeak();

            if (map.IsHashIntervalTick(settings.MistPawnEffectIntervalTicks))
            {
                ApplyWaterMistPawnEffects();
            }

            windRoofs.TickEffects(map, currentTick);
            plantSway.Tick(map, engine, settings, currentTick);
            windLoad.Tick(map, engine, temporalPatchManager, windField, settings, currentTick);
            windPassables.Tick(map, engine, temporalPatchManager, windField, settings, currentTick);
            windRoofs.Tick(map, engine, temporalPatchManager, windField, settings, currentTick);
            windTransport.Tick(map, engine, temporalPatchManager, windField, settings, currentTick);
            TickLocalForcings();
#if RW17
            if (recovery != null)
            {
                // Hold external events for a handoff to Legacy.
                try
                {
                    // Recovery runs again; the re-entry wait is over.
                    if (recoveryReentry != null && recoveryFallback == null) recoveryReentry = null;
                    TakeRecoveryExplosion();
                    NoteArrivedForcing();
                    TryReleaseRecovery(currentTick);
                }
                catch (Exception ex) { LatchOrdinaryCycleFailure(ex); return; }
            }
            if (recovery != null)
            {
                try
                {
                    // Speed controls how often the game advances. The same
                    // six-tick intervals remain owed across a speed change.
                    if (ductTopologyDirty || explosionSimulationRequested ||
                        simulationIntervalTicks != PartialInterval)
                        throw new InvalidOperationException(
                            $"Recovery at {currentTick}: mask={masksDirty}, graph={ductTopologyDirty}, explosion={explosionSimulationRequested}, " +
                            $"interval={simulationIntervalTicks}, speed={Find.TickManager.CurTimeSpeed}, observed={recovery.Observed}, " +
                            $"active={recovery.Active}, count={recovery.Inputs.Count}, firstDirty={recoveryDirtyTick}.");
                    if (!recovery.Active && (masksDirty || recoveryConnectionDirty))
                    {
                        if (gasManager.PendingGasTask != null)
                        {
                            if (simulationTick) ObserveRecovery(currentTick);
                            return;
                        }
                        // Recovery cannot take this edit. The handoff releases the map.
                        if (RecoveryOversize) return;
                        ReconcileRecoveryEdits();
                        // The edit exceeded the solver budget. The handoff releases the map.
                        if (RecoveryOversize) return;
                    }
                    if (!recovery.Active) SeedRecoveryShipAir();
                    if (simulationTick)
                    {
                        if (recovery.Inputs.Count != 0) ObserveRecovery(currentTick);
                        // A preparation listener can exceed the graph limits after the release check.
                        if (RecoveryOversize) return;
                    }
                    if (!recovery.Active && recovery.Inputs.Count > 0) coarseSimulationPending = true;
                    // An edit collected with the last cut can exceed the budget. Launch nothing.
                    if (RecoveryOversize) return;
                }
                catch (Exception ex) { LatchOrdinaryCycleFailure(ex); return; }
            }
#endif

            // A task may finish after the synchronization at the top of this
            // tick. Every scheduler must consume it before replacing its handle.
            if ((simulationTick || coarseSimulationPending || explosionSimulationRequested)
                && AffineCycleFence.LocalHandlesConsumed(simulationTask, patchSimulationTask)
#if RW17
                // A draining Recovery owner launches only observed cuts.
                && !(recovery != null && recoveryFallback != null && recovery.Inputs.Count == 0)
#endif
                )
            {
                RefreshRuntimeSettings(out int scaledInterval, out int scaledTick);
                if (masksDirty)
                {
#if RW17
                    if (recovery != null)
                    {
                        try
                        {
                            lock (engineLock) RefreshRecoveryMap(false);
                            SetOverlayDrawersDirty();
                        }
                        catch (Exception ex) { LatchOrdinaryCycleFailure(ex); return; }
                    }
                    else
#endif
                        RebuildObstacleMask();
                }
#if RW17
                TickRecoverySummary(currentTick);
                if (simulationTick && recovery == null) TickRecoveryReentry(currentTick);
                if (simulationTick && requestedRecovery.HasValue) ConsumeMapRecoveryRequest();
                if (PendingVents && ventHistory.Changes[0].After <= recovery.Committed)
                {
                    try
                    {
                        if (gasManager.PendingGasTask != null)
                        {
                            if (simulationTick && recovery.Inputs.Count == 0) ObserveRecovery(currentTick);
                            coarseSimulationPending = true;
                            return;
                        }
                        lock (engineLock) ServeRecoveryVents();
                    }
                    catch (Exception ex) { LatchOrdinaryCycleFailure(ex); return; }
                }
#endif
                try
                {
#if RW17
                    // A handoff that a listener started launches nothing; Legacy pays the interval.
                    if (recovery != null && !StageRecoveryDevices(currentTick, simulationTick)) return;
#endif
                    LocalAtmosphereEngine.AffineDispatch affineDispatch = null;
                    bool inactiveSelection=false;
                    DuctNetwork inactiveGraph=null;
#if RW17
                    if (boundedMapGraph!=null)
                    {
                        if (!SelectBoundedMap(ref affineDispatch,out inactiveSelection,out inactiveGraph,
                            out var admission,out string sourceStage))
                            throw new InvalidOperationException("Unsupported bounded map at "+sourceStage+": "+admission.Reason);
                    }
                    if (boundedDuctCycle!=null)
                        throw new InvalidOperationException("Uncollected bounded transport at launch.");
                    bool boundedWorker=affineDispatch?.Backend==LocalAtmosphereEngine.AffineBackend.BoundedInterior;
                    var ownerAtEntry=boundedMapKind;
                    boundedLaunchActive=boundedWorker || boundedMapGraph!=null;
                    if (boundedLaunchActive)
                    {
                        if (boundedWorker ? !affineDispatch.IndependentPassive || affineDispatch.MapOwner!=ownerAtEntry
                            : !inactiveSelection)
                            throw new InvalidOperationException("Missing bounded dispatch owner.");
                        if (scaledInterval!=simulationIntervalTicks || scaledTick!=currentTick)
                            throw new InvalidOperationException("Bounded runtime scaling disagrees with the scheduled interval or tick.");
                        RequireBoundedLaunchOwner(ownerAtEntry,simulationIntervalTicks,currentTick);
                    }
#endif
                    // Subscribers can change the graph or commands. Validate again before draining inputs.
#if RW17
                    // Recovery raises it when it observes a cut.
                    if (recovery == null)
#endif
                    RaiseStepPreparing(Find.TickManager != null ? Find.TickManager.TicksGame : 0);
#if RW17
                    if (boundedLaunchActive) RequireBoundedLaunchOwner(ownerAtEntry,simulationIntervalTicks,currentTick);
#endif
                    if (affineDispatch?.IndependentPassive==true)
                    {
                        engine.ValidateAffineDispatch(affineDispatch);
                        if (!MatchesIndependentGraph(affineDispatch))
                            throw new InvalidOperationException("Independent commands changed before source consumption.");
#if RW17
                        if (boundedWorker)
                        {
                            if (ownerAtEntry!=AffineCycleAdmission.MapKind.Off)
                            {
                                if (masksDirty) throw new InvalidOperationException("Bounded masks changed before source consumption.");
                                engine.RequireBoundedSupportBudget(affineDispatch.Graph,ownerAtEntry,settings,affineDispatch.GeneralCommands);
                            }
                            boundedDuctCycle=new BoundedDuctCycle(affineDispatch.Graph);
                        }
#endif
                    }
                    if (inactiveSelection && (ductTopologyDirty || !ReferenceEquals(inactiveGraph,ductNetwork)
                        || AssessAffineTopology(true,true,false,false,false,false,null).Reason!=AffineCycleAdmission.TopologyReason.NoCoupling))
                        throw new InvalidOperationException("Inactive selection changed before source consumption.");
#if RW17
                    if (recovery != null)
                    {
                        if (recovery.Inputs.Count == 0) ObserveRecovery(currentTick);
                        BeginRecovery(currentTick);
                    }
#endif
                    PrepareTemperatureSources();
                    explosionSimulationRequested = false;
                    coarseSimulationPending = false;
                    lastSimulationLaunchTick = currentTick;
                    StartSimulationTask(affineDispatch,inactiveSelection,inactiveGraph);
                }
                catch (Exception ex)
                {
                    LatchOrdinaryCycleFailure(ex);
                    return;
                }
#if RW17
                finally { boundedLaunchActive=false; }
#endif
            }

#if RW17
            if (recovery != null && lastSimulationLaunchTick == currentTick) simulationTick = true;
#endif
            if (!simulationTick && currentTick >= gasManager.NextDispatchTick)
            {
                try
                {
                    gasManager.SetTemporalPatchSnapshot(temporalPatchManager.PublishedSnapshot);
                    if (UseLockFreePath)
                    {
                        gasManager.TickGasScheduler(engine, settings, simulationIntervalTicks, currentTick, simulationTick);
                    }
                    else
                    {
                        lock (engineLock)
                        {
                            gasManager.TickGasScheduler(engine, settings, simulationIntervalTicks, currentTick, simulationTick);
                        }
                    }
                }
                catch (Exception ex) { LatchOrdinaryCycleFailure(ex); return; }
            }
        }

        private void CollectFinishedTasks()
        {
            RequireOrdinaryWorkersHealthy();
            // Ordinary duct queues belong to successful local collection, not
            // independent scheduled-gas/air-mover collection (even if local is busy).
            gasManager.CompleteScheduledBatchIfReady(true, allowDuctDrain: false);
            gasManager.TickWorkers(engine);
            CompleteFinishedPatchSimulation();
            CompleteFinishedSimulation();
        }

        public override void MapComponentUpdate()
        {
            if (ordinaryCycleFailure != null)
            {
                Find.TickManager?.Pause();
                return;
            }
        }

        public override void MapComponentDraw()
        {
            EnsureEngine();
            DrawActiveAtmosphereOverlays();
        }

        public override void MapRemoved()
        {
            GasRenderBudgetManager.ClearMap(map);

            AtmosphereOverhaul.Patches.AtmosphereComponentCache.Invalidate(map);
            AtmosphereOverhaul.Plants.SoilWaterMapComponent.Forget(map);
            AtmosphereOverhaul.Pawns.DrinkSpots.Forget(map);
            gasManager.WaitForRunningTask(250);
            if (simulationTask != null)
            {
                try
                {
                    simulationTask.Wait(250);
                }
                catch (Exception ex)
                {
                    Log.Warning("[AtmosphereOverhaul] Local atmosphere task ended during map removal: " + ex);
                }
            }
            if (patchSimulationTask != null)
            {
                try { patchSimulationTask.Wait(250); }
                catch (Exception ex) { Log.Warning("[AtmosphereOverhaul] Temporal patch task ended during map removal: " + ex); }
            }
        }
    }
}
