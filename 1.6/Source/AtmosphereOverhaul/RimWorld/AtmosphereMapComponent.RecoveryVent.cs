#if AO_B10_RECOVERY
using System;
using System.Linq;
using System.Text;
using Verse;
using AtmosphereOverhaul.Simulation;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        internal float RecoveryLeak(int cell) => wallLeakVolume?[cell] ?? 0f;
        internal float RecoveryExpansion(int cell) => thermalExpansion?[cell] ?? 0f;
    }
}

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private bool recoveryVentRefresh;
        private readonly System.Collections.Generic.HashSet<int> recoveryPipeCells = new System.Collections.Generic.HashSet<int>();
        private bool recoveryConnectionDirty => recoveryPipeCells.Count != 0;

        // Worker inputs and the pending gas batch belong to the previous
        // graph. Only rebuild after the original receivers have been paid.
        private void ReconcileRecoveryEdits()
        {
            if (!masksDirty && !recoveryConnectionDirty) return;
            if (recovery.Active || simulationTask != null || boundedDuctCycle != null ||
                gasManager.B07bPendingTask != null || gasManager.HasPendingDuctGas ||
                patchSimulationTask != null || boundedLaunchActive ||
                recovery.MainThread != Environment.CurrentManagedThreadId)
                throw new InvalidOperationException("Unsettled recovery edit.");

            lock (engineLock)
            {
                if (masksDirty) RefreshRecoveryMap(false);
                if (recoveryConnectionDirty)
                {
                    CheckRecoveryDomain();
                    var old = ductNetwork;
                    if (old != gasManager.Ducts || old.Prepared || preparedDucts != null && preparedDucts != old ||
                        boundedMapKind != AffineCycleAdmission.MapKind.StoppedFan || !StoppedFanCommandsIntact() ||
                        !ductGrilleComps.SequenceEqual(ductGrilles) || !ductFanComps.SequenceEqual(ductFans))
                        throw new InvalidOperationException("Changed recovery connection owner.");
                    var cells = new int[ductNodes.Count];
                    var layers = new byte[cells.Length];
                    for (int i = 0; i < cells.Length; i++)
                    {
                        var node = ductNodes[i];
                        var parent = node.parent;
                        if (!parent.Spawned || parent.Map != map || !parent.Position.InBounds(map))
                            throw new InvalidOperationException("Invalid registered recovery duct.");
                        cells[i] = parent.Position.z * old.Width + parent.Position.x;
                        layers[i] = node.Layer;
                    }
                    var next = old.StageStoppedConnection(cells, layers, cell =>
                    {
                        int donor = OpenSampleCell(cell);
                        if (donor < 0) return null;
                        return (engine.Temperature.Read[donor], engine.Moisture.Read[donor], engine.Oxygen.Read[donor]);
                    }, recoveryPipeCells);
                    if (next != old)
                    {
                        engine.RequireBoundedSupportBudget(next, boundedMapKind, settings);
                        next.AcceptBoundedMigrationFrom(old, BoundedReceiversIntact() && old == gasManager.Ducts);
                        preparedDucts = null;
                        gasManager.Ducts = ductNetwork = boundedMapGraph = next;
                    }
                    recoveryPipeCells.Clear();
                }
            }
            SetOverlayDrawersDirty();
        }
        private const string ResetHeader =
            "tick,committed,observed,queued,cell,opening,activeSurvivors,ambient,mask,pressure,temperature,vapor,mist,oxygen,residual,leak,expansion,inactiveMask,inactiveP,inactiveT,inactiveV,inactiveMist,inactiveOxygen,inactiveResidual,inactiveLeak,inactiveExpansion\n";
        private StringBuilder recoveryVentRows, recoveryDoorRows;
        private StringBuilder recoveryResetRows;

        private int recoveryDirtyTick = -1;
        private StringBuilder recoveryMapRows;

        private void ArmRecoveryObservers()
        {
            if (recovery == null || recovery.Rows != null)
                throw new InvalidOperationException("Unexpected recovery receipt owner.");
            recovery.Rows = new StringBuilder(NormalRecovery.RowHeader);
            recoveryVentRows = new StringBuilder(ResetHeader);
            recoveryDoorRows = new StringBuilder(ResetHeader);
            recoveryResetRows = new StringBuilder(ResetHeader);
            recoveryMapRows = new StringBuilder("notified,refresh,observed,collecting,changed,survivors\n");
        }

        // Called only when idle or from collection after a verified worker.
        // A dirty notification need not imply that any fluid cell changed.
        private void RefreshRecoveryMap(bool collecting)
        {
            var r = recovery;
            // Rebuild against the present world. Queued raw offers can follow
            // this change only when all their receiving cells survive.
            int end = r.Committed;
            foreach (var cut in r.Inputs)
            {
                if (cut.Claimed != (collecting && end == r.Committed) || cut.Generation != r.Generation ||
                    cut.End - end != PartialInterval)
                    throw new InvalidOperationException("Invalid recovery input ownership at edit.");
                end = cut.End;
            }
            if (System.Threading.Thread.CurrentThread.ManagedThreadId != r.MainThread ||
                !masksDirty || recoveryVentRefresh || maskBuilder.ServedVents != null || !System.Threading.Monitor.IsEntered(engineLock) ||
                r.Active != collecting || r.Environment.Count != r.Inputs.Count ||
                end != r.Observed || !AffineCycleFence.CanRefreshInputs(r.Committed, r.Observed,
                    r.Inputs.Count, r.Active, r.Inputs.Count > 0 && r.Inputs.Peek().Claimed,
                    r.Inputs.Count > 0 ? r.Inputs.Peek().End : 0, recoveryDirtyTick, CurrentGameTick, PartialInterval) ||
                !BoundedReceiversIntact() || gasManager.Ducts != ductNetwork ||
                gasManager.B07bPendingTask != null || gasManager.HasPendingDuctGas != collecting ||
                (boundedDuctCycle != null) != collecting || (simulationTask != null) != collecting ||
                patchSimulationTask != null || apiRegions.Count != 0 || pendingShipAir.Count != 0 ||
                vacuumSeedPending || legacyLoadSeedPending || staleAirSeedPending)
                throw new InvalidOperationException($"Unsafe refresh at {CurrentGameTick}, first notification {recoveryDirtyTick}, " +
                    $"observed={r.Observed}, active={r.Active}, queued={r.Inputs.Count}, gas={gasManager.B07bPendingTask != null}.");
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                var history = StageLiveOpeningHistory();
                bool removedOpening = history != ventHistory;
                var limits = ServedOpeningLimits(history);
                var mask = MapObstacleMaskBuilder.PreviewRecoveryMask(map, limits);
                if (mask.Length != engine.Size || ductNetwork.Grilles.Any(g =>
                    (uint)g.Port >= mask.Length || mask[g.Port] != 1f || engine.ObstacleMask[g.Port] != 1f))
                    throw new InvalidOperationException("Changed original recovery receiver.");
                var changed = new System.Collections.Generic.List<int>();
                for (int i = 0; i < mask.Length; i++)
                {
                    if (mask[i] == engine.ObstacleMask[i]) continue;
                    if (ReceivesOffer(i, collecting))
                        throw new InvalidOperationException("Changed recovery source cell " + i);
                    changed.Add(i);
                }
                var before = changed.Select(ReadRecoveryCell).ToArray();
                var verifyGive = WatchRecoveryCarry(ductNetwork.GasGiveCarry);
                var verifyTake = WatchRecoveryCarry(ductNetwork.GasTakeCarry);
                recoveryVentRefresh = true;
                maskBuilder.ServedVents = limits;
                try { RefreshCachedMapDataUnsafe(); }
                finally { maskBuilder.ServedVents = null; recoveryVentRefresh = false; }
                if (!mask.SequenceEqual(engine.ObstacleMask) || !BoundedReceiversIntact() ||
                    gasManager.Ducts != ductNetwork || masksDirty)
                    throw new InvalidOperationException("Recovery map differs from preflight.");
                verifyGive();
                verifyTake();
                RefreshWallLeak();
                if (changed.Count != 0 || removedOpening)
                {
                    var wall = engine.WallLeak;
                    r.RebindWalls(start =>
                    {
                        if (limits == null) return wall;
                        bool rebuild = false;
                        foreach (var command in history.Changes)
                            if (command.After == start)
                            {
                                limits[command.Id] = command.Limit;
                                rebuild = true;
                            }
                        if (rebuild) wall = WallLeakBuilder.Build(map, engine,
                            MapObstacleMaskBuilder.PreviewRecoveryMask(map, limits));
                        return wall;
                    });
                }
                int survivors = 0;
                if (recoveryMapRows != null)
                {
                    for (int i = 0; i < mask.Length; i++)
                        if (mask[i] > 0 && previousObstacleMask[i] > 0) survivors++;
                    recoveryMapRows.AppendLine($"{recoveryDirtyTick},{CurrentGameTick},{r.Observed},{(collecting ? 1 : 0)},{changed.Count},{survivors}");
                }
                for (int n = 0; n < changed.Count; n++)
                    RecordReset(recoveryResetRows, changed[n], mask[changed[n]] > 0, survivors, before[n]);
                ventHistory = history;
                r.Generation++;
                foreach (var cut in r.Inputs) cut.Generation = r.Generation;
                recoveryDirtyTick = -1;
            }
        }

        private void RecordReset(StringBuilder rows, int cell, bool opening, int survivors,
            (float mask, float p, float t, float v, float mist, byte oxygen,
             float residual, float leak, float expansion) prior)
        {
            var r = recovery;
            var after = ReadRecoveryCell(cell);
            var reset = opening ? after : prior;
            var inactive = opening ? prior : after;
            if (!IsFinite(reset.p) || !IsFinite(reset.t) || !IsFinite(reset.v) || !IsFinite(reset.mist) ||
                !IsFinite(reset.residual) || !IsFinite(reset.leak) || !IsFinite(reset.expansion) ||
                !IsFinite(inactive.p) || !IsFinite(inactive.t) || !IsFinite(inactive.v) || !IsFinite(inactive.mist) ||
                !IsFinite(inactive.residual) || !IsFinite(inactive.leak) || !IsFinite(inactive.expansion))
                throw new InvalidOperationException("Nonfinite recovery vent reset.");
            if (rows == null) return;
            rows.AppendFormat(System.Globalization.CultureInfo.InvariantCulture,
                "{0},{1},{2},{3},{4},{5},{6},{7:R},{8:R},{9:R},{10:R},{11:R},{12:R},{13},{14:R},{15:R},{16:R}," +
                "{17:R},{18:R},{19:R},{20:R},{21:R},{22},{23:R},{24:R},{25:R}\n",
                CurrentGameTick, r.Committed, r.Observed, r.Inputs.Count, cell, opening ? 1 : 0, survivors,
                engine.AmbientSurfacePressurePa, reset.mask, reset.p, reset.t, reset.v, reset.mist, reset.oxygen,
                reset.residual, reset.leak, reset.expansion, inactive.mask, inactive.p, inactive.t, inactive.v,
                inactive.mist, inactive.oxygen, inactive.residual, inactive.leak, inactive.expansion);
        }

        private bool ReceivesOffer(int cell, bool collecting = false)
        {
            foreach (var cut in recovery.Inputs)
                if (cut.Claimed != (collecting && cut == recovery.Inputs.Peek()) || cut.Generation != recovery.Generation ||
                    cut.Cells.Any(v => v.cell == cell) || cut.Rates.Any(v => v.cell == cell) ||
                    cut.OxygenOperations?.Any(op => op.Cell == cell) == true ||
                    Array.IndexOf(cut.PointCells, cell) >= 0) return true;
            if (incomingOxygenOperations?.Any(op => op.Cell == cell) == true ||
                continuousSources.Values.Any(s => s.CellIndex == cell) ||
                pendingPointVolumes.ContainsKey(cell)) return true;
            foreach (var values in new[] { incomingTemperatureDeltas, incomingMoistureDeltas,
                incomingMistDeltas, incomingMixWeight, incomingMixHeat, incomingOxygenDeltas,
                incomingPressureDeltas, incomingGroundTemperatureDeltas, incomingVelocityXDeltas,
                incomingVelocityZDeltas, incomingExplosionVelocityX, incomingExplosionVelocityZ,
                incomingExplosionPressureResidue })
                if (values != null && (values.Length != engine.Size || values[cell] != 0)) return true;
            return false;
        }

        private (float mask, float p, float t, float v, float mist, byte oxygen,
            float residual, float leak, float expansion) ReadRecoveryCell(int i) =>
            (engine.ObstacleMask[i], engine.StoredPressurePa[i], engine.Temperature.Read[i],
             engine.Moisture.Read[i], engine.Mist.Read[i], engine.Oxygen.Read[i],
             engine.PausedOxygenResidual(i), engine.RecoveryLeak(i), engine.RecoveryExpansion(i));

        private static Action WatchRecoveryCarry(System.Collections.Generic.Dictionary<string, double[]> carry)
        {
            var saved = carry.ToDictionary(pair => pair.Key, pair => (double[])pair.Value.Clone());
            return () =>
            {
                if (carry.Count != saved.Count || saved.Any(p => !carry.TryGetValue(p.Key, out var values) ||
                    !values.SequenceEqual(p.Value) || !Array.TrueForAll(values, double.IsFinite)))
                    throw new InvalidOperationException("Recovery vent changed a gas balance.");
            };
        }

        // Consume only the changes immediately following paid work. Other
        // vents may already have newer commands on the world map.
        private void ServeRecoveryVents()
        {
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                CheckRecoveryDomain();
                var r = recovery;
                if (r.Active || simulationTask != null || boundedDuctCycle != null || gasManager.HasPendingDuctGas ||
                    gasManager.B07bPendingTask != null || recoveryVentRefresh || apiRegions.Count != 0 ||
                    pendingShipAir.Count != 0 || ventHistory.Changes[0].After != r.Committed)
                    throw new InvalidOperationException("Unsafe recovery vent boundary.");
                var limits = ServedOpeningLimits(ventHistory);
                var edited = new System.Collections.Generic.HashSet<int>();
                foreach (var command in ventHistory.Changes)
                {
                    if (command.After == r.Committed)
                    {
                        if (ductNetwork.Grilles.Any(g => g.Port == command.Cell) || !edited.Add(command.Cell))
                            throw new InvalidOperationException("Changed delivery or duplicate vent cell.");
                        limits[command.Id] = command.Limit;
                    }
                }
                var mask = MapObstacleMaskBuilder.PreviewRecoveryMask(map, limits);
                for (int i = 0; i < mask.Length; i++)
                    if (mask[i] != engine.ObstacleMask[i] && (!edited.Contains(i) || ReceivesOffer(i)))
                        throw new InvalidOperationException("Unowned mask change or vent input at " + i);
                var verifyGive = WatchRecoveryCarry(ductNetwork.GasGiveCarry);
                var verifyTake = WatchRecoveryCarry(ductNetwork.GasTakeCarry);
                var before = Enumerable.Range(0, engine.Size).Select(ReadRecoveryCell).ToArray();
                recoveryVentRefresh = true;
                maskBuilder.ServedVents = limits;
                try
                {
                    gasManager.NotifyMapDataDirty();
                    RefreshCachedMapDataUnsafe();
                    RefreshWallLeak();
                    engine.EnsureAirMoverConnectivity();
                }
                finally { maskBuilder.ServedVents = null; recoveryVentRefresh = false; }
                CheckRecoveryDomain();
                verifyGive();
                verifyTake();
                int survivors = 0;
                for (int i = 0; i < before.Length; i++)
                {
                    if (engine.ObstacleMask[i] != mask[i])
                        throw new InvalidOperationException("Vent rebuild differed from preview.");
                    if (mask[i] <= 0 || before[i].mask <= 0) continue;
                    if (!before[i].Equals(ReadRecoveryCell(i)))
                        throw new InvalidOperationException("Changed surviving recovery cell " + i);
                    survivors++;
                }
                foreach (var command in ventHistory.Changes)
                {
                    if (command.After != r.Committed) break;
                    int cell = command.Cell;
                    float served = command.DoorBefore.HasValue ? mask[cell] : ServedLimit(cell, command.X);
                    if (served != command.Limit)
                        throw new InvalidOperationException("Opening command was not installed.");
                    if (before[cell].mask != mask[cell])
                        RecordReset(command.DoorBefore.HasValue ? recoveryDoorRows : recoveryVentRows,
                            cell, mask[cell] > 0, survivors, before[cell]);
                }
                // Only raw inputs on proven survivors remain. Each wall table
                // already belongs to its own observation and is never retimed.
                r.Generation++;
                foreach (var cut in r.Inputs) cut.Generation = r.Generation;
                ventHistory.Changes.RemoveAll(e => e.After == r.Committed);
                SetOverlayDrawersDirty();
            }
        }
    }
}
#endif
