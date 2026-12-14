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
        private readonly StringBuilder recoveryVentRows = new StringBuilder(
            "tick,committed,observed,queued,cell,opening,activeSurvivors,ambient,mask,pressure,temperature,vapor,mist,oxygen,residual,leak,expansion,inactiveMask,inactiveP,inactiveT,inactiveV,inactiveMist,inactiveOxygen,inactiveResidual,inactiveLeak,inactiveExpansion\n");

        private bool ReceivesOffer(int cell)
        {
            foreach (var cut in recovery.Inputs)
                if (cut.Claimed || cut.Generation != recovery.Generation ||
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
                var after = ReadRecoveryCell(cell);
                var reset = opening ? after : before[cell];
                var inactive = opening ? before[cell] : after;
                foreach (var state in new[] { reset, inactive })
                    if (!IsFinite(state.p) || !IsFinite(state.t) || !IsFinite(state.v) || !IsFinite(state.mist) ||
                        !IsFinite(state.residual) || !IsFinite(state.leak) || !IsFinite(state.expansion))
                        throw new InvalidOperationException("Nonfinite recovery vent reset.");
                recoveryVentRows.AppendFormat(System.Globalization.CultureInfo.InvariantCulture,
                    "{0},{1},{2},{3},{4},{5},{6},{7:R},{8:R},{9:R},{10:R},{11:R},{12:R},{13},{14:R},{15:R},{16:R}," +
                    "{17:R},{18:R},{19:R},{20:R},{21:R},{22},{23:R},{24:R},{25:R}\n",
                    CurrentGameTick, r.Committed, r.Observed, r.Inputs.Count, cell, opening ? 1 : 0, survivors,
                    engine.AmbientSurfacePressurePa, reset.mask, reset.p, reset.t, reset.v, reset.mist, reset.oxygen,
                    reset.residual, reset.leak, reset.expansion, inactive.mask, inactive.p, inactive.t, inactive.v,
                    inactive.mist, inactive.oxygen, inactive.residual, inactive.leak, inactive.expansion);
            }
        }
    }
}
#endif
