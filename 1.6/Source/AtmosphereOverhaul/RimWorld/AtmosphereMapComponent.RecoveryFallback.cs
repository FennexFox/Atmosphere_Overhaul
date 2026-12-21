#if RW17
using System;
using System.Collections.Generic;
using AtmosphereOverhaul.Simulation;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // External events that GeneralDuct Recovery
    // cannot carry yet (other mods' air
    // movers, step listeners or unsupported inputs) no longer quarantine the
    // map. Recovery holds the event, keeps paying its own queue and, at the
    // first settled boundary (queue empty, no worker, no lag), hands the map to
    // Legacy, which applies the held event. After a calm period the map asks
    // for Recovery again; the usual boundary wait and entry check
    // apply. Other maps keep the strict refusal.
    public sealed partial class AtmosphereMapComponent
    {
        internal const int RecoveryHandoffTicks = 600;     // 10 s at 1x to find a settled boundary
        internal const int RecoveryReentryQuietTicks = 2500; // one in-game hour without a cause
        // A speed change disturbs nothing physical, and Legacy cools Tiia's
        // small ducted rooms while it waits (S6-3), so return after ten cuts at 1x.
        internal const int RecoverySpeedReentryTicks = 60;

        private string recoveryFallback;       // cause while Recovery still owns the map
        private int recoveryFallbackTick = -1;
        // Blast inputs that arrive during a handoff wait for Legacy.
        private bool heldExplosion => RecoveryForcingsHeld;
        private bool recoveryBlast;            // an explosion that no cut has taken yet
        private List<int> savedBlastCells;     // not null: the save had an open explosion
        private int savedBlastUsed = -1, savedBlastCalm, savedBlastFlow = -1; private bool savedBlastFirst; // a blast, tornado or beam that had not settled
        private List<float> savedBlastX, savedBlastZ, savedBlastPressure;
        private string recoveryReentry;        // cause after the handoff, until Recovery runs again
        private int oversizeLegacyAnchor = -1; // committed tick until the first Legacy launch
        private int recoveryQuietSince = -1;
        // The hold may take longer than 600 ticks when Recovery
        // drains slowly (fell behind, or faster game speed); only a hold
        // without progress fails.
        private int recoveryFallbackCommitted = -1, recoveryFallbackProgressTick = -1;
        // Repeated "fell behind" handoffs in a session double the calm wait.
        private int recoveryBehindHandoffs;

        private bool RecoveryFallbackEligible =>
            recovery != null && boundedMapKind == AffineCycleAdmission.MapKind.GeneralDuct;

        // Held external forcings are tolerated only while a handoff is pending.
        // A saved handoff holds them again while its checkpoint installs.
        private bool RecoveryForcingsHeld => (recovery != null || recoveryLoadPending) && recoveryFallback != null;

        // Recovery is 1x only. A faster game
        // speed hands the map to Legacy; re-entry waits for 1x and calm.
        internal const string RecoverySpeedCause = "game speed above 1x";
        internal const string RecoveryBehindCause = "Recovery fell behind the game";
        internal const string RecoveryDisabledCause = "Duct Recovery setting is off";
        private static bool RecoverySpeedAbove1x =>
            Find.TickManager != null && Find.TickManager.CurTimeSpeed > TimeSpeed.Normal;

        private string RecoveryForcingCause()
        {
            if (!AtmosphereOverhaulSettings.DuctRecovery) return RecoveryDisabledCause;
            if (RecoverySpeedAbove1x) return RecoverySpeedCause;
            string size = DuctSizeCause();
            if (size != null) return size;
            // Recovery computes a tornado or an orbital beam, but does not start during one.
            bool starting = recovery == null && !recoveryLoadPending;
            if (starting && vortexSources.Count != 0) return "tornado";
            if (starting && beamSources.Count != 0) return "orbital beam";
            return UnsupportedInputCause();
        }

        // The placement limit does not see a landing gravship or a thing spawned by
        // another mod. Recovery cannot build a graph of this size, Legacy can.
        private string DuctSizeCause() =>
            ductGrilles.Count > GuardedPortBlock.MaxPorts ? $"more than {GuardedPortBlock.MaxPorts} grilles and cowls" :
            ductNodes.Count > 1024 || ductFans.Count > 1024 ? "more than 1024 ducts or fans" : recoverySupportCause;

        // The waiting cuts and the edit cannot run in Recovery any more.
        private bool RecoveryOversize => RecoveryFallbackEligible && DuctSizeCause() != null;

        // A worker adds the gas its jets moved to the transfer list, and the
        // main thread pays it when it completes that worker's cut. A cut can
        // span several ticks, so the list may be filled while a worker exists.
        private bool MoverTransfersInCycle => completedAirMoverTransfers.Count == 0 ||
            simulationTask != null && boundedMapKind == AffineCycleAdmission.MapKind.GeneralDuct;

        private bool OwnedByJet(RegisteredAirMover mover)
        {
            foreach (var jet in installedJets)
                if (jet.parent == mover.Owner) return true;
            return false;
        }

        // Diagnostic summary hook, implemented in RecoverySummary (RW17).
        partial void NoteSummaryHandoff(string cause);

        private void NoteRecoveryFallback(string cause)
        {
            if (!RecoveryFallbackEligible || recoveryFallback != null) return;
            recoveryFallback = cause;
            recoveryFallbackTick = CurrentGameTick;
            recoveryFallbackCommitted = recovery.Committed;
            recoveryFallbackProgressTick = CurrentGameTick;
            Log.Message($"[AtmosphereOverhaul] Recovery handoff to Legacy requested on map {map.uniqueID} at {CurrentGameTick}: {cause}; " +
                $"queue {recovery.Inputs.Count}, committed {recovery.Committed}.");
        }

        // An event that arrived since the last check starts the handoff.
        private void NoteArrivedForcing()
        {
            if (recoveryFallback != null || !RecoveryFallbackEligible) return;
            string forcing = RecoveryForcingCause();
            if (forcing != null) NoteRecoveryFallback(forcing);
        }

        // Main thread, before the Recovery tick work. The next cut takes the
        // explosion inputs from the live buffers. During a handoff they stay there.
        private void TakeRecoveryExplosion()
        {
            if (!explosionSimulationRequested || !RecoveryFallbackEligible) return;
            recoveryBlast = true;
            explosionSimulationRequested = false;
        }

        // Settled exit boundary: Recovery stopped observing new intervals at
        // the request; every observed interval is paid, nothing is claimed or
        // running. The next Legacy launch pays the span since the last
        // committed tick from the live inputs, as after a speed change.
        // Returns true when Legacy owns the map.
        private bool TryReleaseRecovery(int tick)
        {
            if (recovery == null || recoveryFallback == null) return false;
            var r = recovery;
            // Too large a duct map cannot drain its queue. Legacy then takes the
            // waiting inputs back, and the edit with them.
            bool oversize = RecoveryOversize;
            bool settled = !r.Active && admittingSample == null &&
                (oversize || r.Inputs.Count == 0 && r.Environment.Count == 0) &&
                simulationTask == null && patchSimulationTask == null && gasManager.PendingGasTask == null &&
                !gasManager.HasPendingDuctGas && !boundedLaunchActive && boundedWindInputs == null &&
                boundedDuctCycle == null && (boundedDeliveryLedger == null || boundedDeliveryLedger.CanPreviewGeneral) &&
                !ductTopologyDirty && (oversize || !masksDirty && !recoveryConnectionDirty) &&
                lastSynchronizedSimulationTick == lastSimulationLaunchTick &&
                lastCompletedSimulationElapsedGameTicks == PartialInterval &&
                (tick > r.Committed || oversize && tick == r.Committed);
            if (r.Committed != recoveryFallbackCommitted || recoveryFallbackProgressTick < 0)
            {
                recoveryFallbackCommitted = r.Committed;
                recoveryFallbackProgressTick = tick;
            }
            if (!settled)
            {
                if (tick - recoveryFallbackProgressTick > RecoveryHandoffTicks)
                    throw new InvalidOperationException(
                        $"Recovery handoff to Legacy ({recoveryFallback}) made no progress for {RecoveryHandoffTicks} ticks (pending since {recoveryFallbackTick}): " +
                        $"queue {r.Inputs.Count}, active {r.Active}, committed {r.Committed}, sync {lastSynchronizedSimulationTick}, " +
                        $"launch {lastSimulationLaunchTick}, elapsed {lastCompletedSimulationElapsedGameTicks}, admitting {admittingSample != null}, " +
                        $"tasks {simulationTask != null}/{patchSimulationTask != null}/{gasManager.PendingGasTask != null}, " +
                        $"pendingGas {gasManager.HasPendingDuctGas}, launching {boundedLaunchActive}, wind {boundedWindInputs != null}, " +
                        $"cycle {boundedDuctCycle != null}, ledger {boundedDeliveryLedger != null}, graph {ductTopologyDirty}.");
                return false;
            }
            string cause = recoveryFallback;
            int returned = r.Inputs.Count;
            if (oversize) ReturnRecoveryInputs();
            // The map's settled delivery debt (gas owed to cells after duct
            // edits) has no Legacy owner: it is deposited into its cells now.
            // What a cell cannot hold is logged and dropped.
            string debt = "none", dropped = "none";
            if (boundedDeliveryLedger != null)
            {
                debt = boundedDeliveryLedger.OwedSummary();
                gasManager.DepositHandoffDeliveries(boundedDeliveryLedger,
                    masksDirty ? MapObstacleMaskBuilder.PreviewRecoveryMask(map) : engine.ObstacleMask);
                dropped = boundedDeliveryLedger.OwedSummary();
            }
            lock (engineLock)
            {
                recovery = null;
                // A lagging owner launched its last cut after the cut's end;
                // the field is synchronized at the committed tick, so Legacy's
                // first launch pays the whole span from there.
                lastSimulationLaunchTick = lastSynchronizedSimulationTick = r.Committed;
                oversizeLegacyAnchor = oversize ? r.Committed : -1;
                // Edits after the last cut are in the live map; Legacy reads
                // it directly (masks rebuild if dirty, graph rebuild below).
                ventHistory = null;
                recoveryPipeCells.Clear();
                recoveryDeviceDirty = false;
                recoveryDirtyTick = -1;
                boundedMapGraph = null;
                boundedMapKind = AffineCycleAdmission.MapKind.Off;
                boundedCloseGrilleId = null;
                boundedGasGrid = null;
                boundedDeliveryLedger = null;
                // Legacy rebuilds its registered graph at the next launch and
                // transfers duct state by cell and grille, as after any edit.
                ductTopologyDirty = true;
                recoveryFallback = null;
                recoverySupportCause = null;
                recoveryFallbackTick = -1;
                recoveryFallbackCommitted = recoveryFallbackProgressTick = -1;
                if (recoveryBlast) explosionSimulationRequested = true;
                recoveryBlast = false;
                // Legacy's mask before the hull air below. A returned cut may have
                // owned an earlier door or vent change.
                if (oversize) RefreshCachedMapDataUnsafe();
            }
            ApplyPendingShipAir();
            recoveryReentry = cause;
            recoveryQuietSince = tick;
            if (cause == RecoveryBehindCause) recoveryBehindHandoffs++;
            NoteSummaryHandoff(cause);
            Log.Message($"[AtmosphereOverhaul] Recovery handed map {map.uniqueID} to Legacy at {tick} ({cause}); committed {r.Committed}, delivery debt {debt} deposited, left {dropped}, cuts returned {returned}.");
            NoteRecoveryHandoff(cause);
            return true;
        }

        // Player notices (RecoveryNotices.cs).
        partial void NoteRecoveryHandoff(string cause);
        partial void NoteRecoveryReentry(string cause);

        // Puts the inputs of every waiting cut back into the live buffers, for the
        // Legacy launch that pays the whole span. No cut has started, so nothing
        // is paid twice. Air mover steps return as well. Not returned: the push of
        // target wind, whose source keeps running, and the sampled environment
        // (shafts, tornadoes, beams, weather), which Legacy samples again at its launch. Legacy does not save
        // its live buffers, so a save before that launch loses these inputs.
        private void ReturnRecoveryInputs()
        {
            var r = recovery;
            foreach (var cut in r.Inputs)
                if (cut.Claimed || cut.Generation != r.Generation)
                    throw new InvalidOperationException("Claimed recovery input at the handoff.");
            lock (incomingDeltasLock)
            {
                int size = engine.Size;
                List<OxygenOperation> operations = null;
                foreach (var cut in r.Inputs)
                {
                    EnsureBufferLocked(ref incomingTemperatureDeltas, size);
                    EnsureBufferLocked(ref incomingMoistureDeltas, size);
                    foreach (var item in cut.Cells)
                    {
                        incomingTemperatureDeltas[item.cell] += item.heat;
                        incomingMoistureDeltas[item.cell] += item.water;
                        if (item.oxygen != 0f) ReturnTerm(ref incomingOxygenDeltas, item.cell, item.oxygen);
                        if (item.mist != 0f) ReturnTerm(ref incomingMistDeltas, item.cell, item.mist);
                        if (item.weight != 0f || item.mix != 0f)
                        {
                            ReturnTerm(ref incomingMixWeight, item.cell, item.weight);
                            ReturnTerm(ref incomingMixHeat, item.cell, item.mix);
                        }
                        // Water already taken by a cooler stays owed in a save.
                        if (!(item.water < 0f) && !(item.mist < 0f)) continue;
                        queuedCondensate.TryGetValue(item.cell, out var owed);
                        queuedCondensate[item.cell] = (owed.vapor + Math.Max(0f, -item.water), owed.mist + Math.Max(0f, -item.mist));
                    }
                    foreach (var rate in cut.Rates)
                    {
                        incomingTemperatureDeltas[rate.cell] += rate.heat;
                        incomingMoistureDeltas[rate.cell] += rate.water;
                    }
                    if (cut.Velocity != null)
                        foreach (var item in cut.Velocity)
                        {
                            ReturnTerm(ref incomingVelocityXDeltas, item.cell, item.vx);
                            ReturnTerm(ref incomingVelocityZDeltas, item.cell, item.vz);
                        }
                    if (cut.Ground != null)
                        foreach (var item in cut.Ground) ReturnTerm(ref incomingGroundTemperatureDeltas, item.cell, item.heat);
                    if (cut.Blast != null)
                        foreach (var item in cut.Blast)
                        {
                            ReturnTerm(ref incomingExplosionVelocityX, item.cell, item.vx);
                            ReturnTerm(ref incomingExplosionVelocityZ, item.cell, item.vz);
                            ReturnTerm(ref incomingExplosionPressureResidue, item.cell, item.pressure);
                        }
                    recoveryBlast |= cut.Explosion;
                    for (int n = 0; n < cut.PointCells.Length; n++)
                    {
                        pendingPointVolumes.TryGetValue(cut.PointCells[n], out float volume);
                        pendingPointVolumes[cut.PointCells[n]] = volume + cut.PointVolumes[n];
                    }
                    if (cut.OxygenOperations != null)
                        (operations ?? (operations = new List<OxygenOperation>())).AddRange(cut.OxygenOperations);
                    // A cut adds source oxygen after its mixing, so it follows as additions.
                    if (cut.RateOxygen != null)
                        foreach (var rate in cut.RateOxygen)
                            if (rate.oxygen != 0f)
                                (operations ?? (operations = new List<OxygenOperation>())).Add(new OxygenOperation(rate.cell, rate.oxygen, 0f));
                }
                // Oldest first, then what arrived after the last cut.
                if (operations != null)
                {
                    if (incomingOxygenOperations != null) operations.AddRange(incomingOxygenOperations);
                    incomingOxygenOperations = operations;
                }
            }
            // Captured mover steps cannot be sampled again. Legacy runs them first, oldest cut first.
            var steps = new List<AirMoverStep>();
            foreach (var sample in r.Environment) steps.AddRange(sample.Movers);
            pendingAirMovers.InsertRange(0, steps);
            r.Inputs.Clear();
            r.Environment.Clear();
        }

        private void ReturnTerm(ref float[] buffer, int cell, float value)
        {
            EnsureBufferLocked(ref buffer, engine.Size);
            buffer[cell] += value;
        }

        private int RecoveryReentryWait => recoveryReentry == RecoverySpeedCause ? RecoverySpeedReentryTicks :
            recoveryBehindHandoffs <= 1 ? RecoveryReentryQuietTicks :
            RecoveryReentryQuietTicks << System.Math.Min(recoveryBehindHandoffs - 1, 4);

        // Legacy simulation ticks after a handoff: ask again once calm.
        private void TickRecoveryReentry(int tick)
        {
            if (recoveryReentry == null || recovery != null || requestedRecovery.HasValue || recoveryLoadPending) return;

            string forcing = RecoveryForcingCause();
            if (forcing != null)
            {
                // The short wait is for speed alone: another blocker that holds
                // the map on Legacy (a tornado, for example) takes over the
                // cause, so its quiet hour applies.
                if (forcing != RecoverySpeedCause && forcing != RecoveryDisabledCause) recoveryReentry = forcing;
                recoveryQuietSince = tick;
                return;
            }
            if (tick - recoveryQuietSince < RecoveryReentryWait) return;
            // Kept until Recovery runs: a refused request (for example after
            // the speed went up again) restarts the calm wait.
            string cause = recoveryReentry;
            recoveryQuietSince = tick;
            RequestMapRecovery(AffineCycleAdmission.MapKind.GeneralDuct);
            if (!requestedRecovery.HasValue) return;
            autoRecoveryIssued = $"re-entry after {cause} at {tick}";
            NoteRecoveryReentry(cause);
        }

        // Saved so a reload neither loses a pending handoff nor skips the
        // calm wait. Open explosion inputs are saved separately below.
        private void ExposeRecoveryFallback()
        {
            Scribe_Values.Look(ref recoveryFallback, "aoRecoveryFallback");
            Scribe_Values.Look(ref recoveryFallbackTick, "aoRecoveryFallbackTick", -1);
            Scribe_Values.Look(ref recoveryReentry, "aoRecoveryReentry");
            Scribe_Values.Look(ref recoveryQuietSince, "aoRecoveryQuietSince", -1);
            Scribe_Values.Look(ref recoveryFallbackCommitted, "aoRecoveryFallbackCommitted", -1);
            Scribe_Values.Look(ref recoveryFallbackProgressTick, "aoRecoveryFallbackProgressTick", -1);
            ExposeOversizeLegacyAnchor();
            // Event relief progress written by builds before the limits were
            // removed. Read and ignored; the defaults are never written.
            if (Scribe.mode == LoadSaveMode.Saving)
            {
                savedBlastUsed = savedBlastFlow = -1;
                savedBlastCalm = 0;
                savedBlastFirst = false;
            }
            Scribe_Values.Look(ref savedBlastUsed, "aoRecoveryBlastUsed", -1);
            Scribe_Values.Look(ref savedBlastCalm, "aoRecoveryBlastCalm");
            Scribe_Values.Look(ref savedBlastFlow, "aoRecoveryBlastFlow", -1);
            Scribe_Values.Look(ref savedBlastFirst, "aoRecoveryBlastFirst");
        }

        private void ExposeOversizeLegacyAnchor()
        {
            Scribe_Values.Look(ref oversizeLegacyAnchor, "aoOversizeLegacyAnchor", -1);
            if (Scribe.mode == LoadSaveMode.PostLoadInit &&
                (oversizeLegacyAnchor <= 0 || oversizeLegacyAnchor > CurrentGameTick ||
                 recoveryLoadPending || recoveryFallback != null || recoveryReentry == null))
                oversizeLegacyAnchor = -1;
        }

        // Blast wind and pressure that no cut has taken yet, or that wait for
        // Legacy, are outside the Recovery checkpoint. It already carries blast heat.
        // A moving acoustic wave is not saved, as in Legacy.
        private void ExposeHeldExplosion()
        {
            if (Scribe.mode == LoadSaveMode.Saving)
            {
                if (recovery == null) return;
                savedBlastCells = new List<int>();
                savedBlastX = new List<float>();
                savedBlastZ = new List<float>();
                savedBlastPressure = new List<float>();
                lock (incomingDeltasLock)
                    for (int i = 0; i < engine.Size; i++)
                    {
                        float x = incomingExplosionVelocityX?[i] ?? 0f;
                        float z = incomingExplosionVelocityZ?[i] ?? 0f;
                        float pressure = incomingExplosionPressureResidue?[i] ?? 0f;
                        if (x == 0f && z == 0f && pressure == 0f) continue;
                        savedBlastCells.Add(i);
                        savedBlastX.Add(x);
                        savedBlastZ.Add(z);
                        savedBlastPressure.Add(pressure);
                    }
                if (!recoveryBlast && savedBlastCells.Count == 0) { ClearSavedExplosion(); return; }
            }
            else if (Scribe.mode != LoadSaveMode.LoadingVars) return;
            Scribe_Collections.Look(ref savedBlastCells, "aoHeldBlastCells", LookMode.Value);
            Scribe_Collections.Look(ref savedBlastX, "aoHeldBlastX", LookMode.Value);
            Scribe_Collections.Look(ref savedBlastZ, "aoHeldBlastZ", LookMode.Value);
            Scribe_Collections.Look(ref savedBlastPressure, "aoHeldBlastPressure", LookMode.Value);
            if (Scribe.mode == LoadSaveMode.Saving) ClearSavedExplosion();
        }

        private void ClearSavedExplosion()
        {
            savedBlastCells = null;
            savedBlastX = savedBlastZ = savedBlastPressure = null;
        }

        // Before the checkpoint installs, so its input checks see the blast.
        // The next cut or the handoff then takes it once, as without a reload.
        private void RestoreHeldExplosion(bool recoveryPending)
        {
            var cells = savedBlastCells;
            var xs = savedBlastX;
            var zs = savedBlastZ;
            var pressures = savedBlastPressure;
            ClearSavedExplosion();
            if (cells == null) return;
            bool valid = recoveryPending &&
                xs?.Count == cells.Count && zs?.Count == cells.Count && pressures?.Count == cells.Count;
            for (int i = 0; valid && i < cells.Count; i++)
                valid = (uint)cells[i] < (uint)engine.Size && (i == 0 || cells[i] > cells[i - 1]) &&
                    IsFinite(xs[i]) && IsFinite(zs[i]) && IsFinite(pressures[i]);
            if (!valid)
            {
                Log.Warning("[AtmosphereOverhaul] Ignored a damaged explosion record.");
                return;
            }
            lock (incomingDeltasLock)
            {
                EnsureBufferLocked(ref incomingExplosionVelocityX, engine.Size);
                EnsureBufferLocked(ref incomingExplosionVelocityZ, engine.Size);
                EnsureBufferLocked(ref incomingExplosionPressureResidue, engine.Size);
                for (int i = 0; i < cells.Count; i++)
                {
                    incomingExplosionVelocityX[cells[i]] = xs[i];
                    incomingExplosionVelocityZ[cells[i]] = zs[i];
                    incomingExplosionPressureResidue[cells[i]] = pressures[i];
                }
                recoveryBlast = true;
            }
        }
    }
}
#endif
