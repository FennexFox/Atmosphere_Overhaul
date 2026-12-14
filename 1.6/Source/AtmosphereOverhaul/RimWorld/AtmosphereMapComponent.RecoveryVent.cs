#if AO_B10_RECOVERY
using System;
using System.Linq;
using System.Text;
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
        private const string ResetHeader =
            "tick,committed,observed,queued,cell,opening,activeSurvivors,ambient,mask,pressure,temperature,vapor,mist,oxygen,residual,leak,expansion,inactiveMask,inactiveP,inactiveT,inactiveV,inactiveMist,inactiveOxygen,inactiveResidual,inactiveLeak,inactiveExpansion\n";
        private StringBuilder recoveryVentRows;
        private StringBuilder recoveryResetRows;

        private int recoveryDirtyTick = -1;
        private StringBuilder recoveryMapRows;

        private void ArmRecoveryObservers()
        {
            if (recovery == null || recovery.Rows != null)
                throw new InvalidOperationException("Unexpected recovery receipt owner.");
            recovery.Rows = new StringBuilder(NormalRecovery.RowHeader);
            recoveryVentRows = new StringBuilder(ResetHeader);
            recoveryResetRows = new StringBuilder(ResetHeader);
            recoveryMapRows = new StringBuilder("notified,refresh,observed,collecting,changed,survivors\n");
        }

        // Called only when idle or from collection after a verified worker.
        // A dirty notification need not imply that any fluid cell changed.
        private void RefreshRecoveryMap(bool collecting)
        {
            var r = recovery;
            var head = r.Inputs.Count == 0 ? null : r.Inputs.Peek();
            if (System.Threading.Thread.CurrentThread.ManagedThreadId != r.MainThread ||
                !masksDirty || recoveryVentRefresh || !System.Threading.Monitor.IsEntered(engineLock) ||
                r.Active != collecting || r.Environment.Count != r.Inputs.Count ||
                !AffineCycleFence.CanRefreshInputs(r.Committed, r.Observed, r.Inputs.Count, r.Active,
                    head?.Claimed == true, head?.End ?? 0, recoveryDirtyTick, CurrentGameTick) ||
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
                var mask = MapObstacleMaskBuilder.PreviewRecoveryMask(map);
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
                try { RefreshCachedMapDataUnsafe(); }
                finally { recoveryVentRefresh = false; }
                if (!mask.SequenceEqual(engine.ObstacleMask) || !BoundedReceiversIntact() ||
                    gasManager.Ducts != ductNetwork || masksDirty)
                    throw new InvalidOperationException("Recovery map differs from preflight.");
                verifyGive();
                verifyTake();
                RefreshWallLeak();
                int survivors = 0;
                if (recoveryMapRows != null)
                {
                    for (int i = 0; i < mask.Length; i++)
                        if (mask[i] > 0 && previousObstacleMask[i] > 0) survivors++;
                    recoveryMapRows.AppendLine($"{recoveryDirtyTick},{CurrentGameTick},{r.Observed},{(collecting ? 1 : 0)},{changed.Count},{survivors}");
                }
                for (int n = 0; n < changed.Count; n++)
                    RecordReset(recoveryResetRows, changed[n], mask[changed[n]] > 0, survivors, before[n]);
                r.Generation++;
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
                if (cut.Claimed != collecting || cut.Generation != recovery.Generation ||
                    cut.Cells.Any(v => v.cell == cell) || cut.Rates.Any(v => v.cell == cell) ||
                    Array.IndexOf(cut.PointCells, cell) >= 0) return true;
            if (continuousSources.Values.Any(s => s.CellIndex == cell) ||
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

        // The world command is issued on its first eligible input cut. Only
        // legacy initialization of the changed cell is allowed. The graph,
        // original delivery cells and all queued source targets must survive.
        private void EditRecoveryVent(int cell, bool opening, Action edit)
        {
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                CheckRecoveryDomain();
                var r = recovery;
                if (boundedMapKind != AffineCycleAdmission.MapKind.StoppedFan || r.Active ||
                    simulationTask != null || boundedDuctCycle != null || gasManager.HasPendingDuctGas ||
                    gasManager.B07bPendingTask != null || recoveryVentRefresh ||
                    (uint)cell >= engine.Size || (engine.ObstacleMask[cell] > 0) == opening ||
                    ductNetwork.Grilles.Any(g => g.Port == cell) || ReceivesOffer(cell))
                    throw new InvalidOperationException("Unsafe recovery vent transfer.");
                var verifyGive = WatchRecoveryCarry(ductNetwork.GasGiveCarry);
                var verifyTake = WatchRecoveryCarry(ductNetwork.GasTakeCarry);
                var before = Enumerable.Range(0, engine.Size).Select(ReadRecoveryCell).ToArray();
                recoveryVentRefresh = true;
                try { edit(); }
                finally { recoveryVentRefresh = false; }
                CheckRecoveryDomain();
                if ((engine.ObstacleMask[cell] > 0) != opening || ReceivesOffer(cell))
                    throw new InvalidOperationException("Changed vent target or input.");
                verifyGive();
                verifyTake();
                int survivors = 0;
                for (int i = 0; i < before.Length; i++)
                {
                    if (i == cell) continue;
                    if (engine.ObstacleMask[i] != before[i].mask ||
                        (before[i].mask > 0 && !before[i].Equals(ReadRecoveryCell(i))))
                        throw new InvalidOperationException("Changed surviving recovery cell " + i);
                    if (before[i].mask > 0) survivors++;
                }
                // These raw offers are still owned by the same cells. The
                // operator and wall conductances follow the actual edit.
                r.Generation++;
                foreach (var cut in r.Inputs) cut.Generation = r.Generation;
                foreach (var sample in r.Environment) sample.Wall = engine.WallLeak;
                RecordReset(recoveryVentRows, cell, opening, survivors, before[cell]);
            }
        }
    }
}
#endif
