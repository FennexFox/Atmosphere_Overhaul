#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;
using System.Linq;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Isolated fixed-generation experiment. Capture only producer-owned data.
        // Field-dependent operations wait for the preceding gas and local result.
        private sealed class IntervalOffers
        {
            internal int End, Generation;
            internal bool Claimed;
            internal readonly List<(int cell, float heat, float water, float oxygen,
                float mist, float weight, float mix)> Cells =
                new List<(int, float, float, float, float, float, float)>();
            internal readonly List<(int cell, float heat, float water)> Rates =
                new List<(int, float, float)>();
            internal int[] PointCells;
            internal float[] PointVolumes;
            internal List<OxygenOperation> OxygenOperations;
        }

        // Fraction zero denotes a genuine signed addition. A replacement
        // always has a positive fraction, even for oxygen-free gas.
        private readonly struct OxygenOperation
        {
            internal readonly int Cell;
            internal readonly float Value, Fraction;

            internal OxygenOperation(int cell, float value, float fraction)
            {
                Cell = cell;
                Value = value;
                Fraction = fraction;
            }
        }

        // The ambient base is still worker-owned. Exclude terms that could
        // overflow even a finite base before transferring ownership.
        private static bool CanReserveTerm(float value) => IsFinite(float.MaxValue + Math.Abs(value));

#if AO_B10_RECOVERY
        internal bool CanAcceptRecoveryOffer(int cell)
        {
            if (recovery == null) return true;
            if (recovery.MainThread != Environment.CurrentManagedThreadId || ordinaryCycleFailure != null ||
                !IntervalCellOpen(cell)) return false;
            // A cut cannot carry a source on a cell awaiting a mask reset.
            return ventHistory == null || !ventHistory.Changes.Any(e => e.Cell == cell && e.DoorBefore.HasValue);
        }

        private void RequireFirstRecoveryInputs(int origin, int tick)
        {
            RequireOxygenReceivers(firstCutOxygen);
            if (tick != CurrentGameTick ||
                !ReserveOffers(new Queue<IntervalOffers>(), 1, origin, 0, previewOnly: true))
                throw new InvalidOperationException("Unsupported first recovery inputs.");
        }
#endif

        private bool ReserveOffers(Queue<IntervalOffers> queue, int limit, int anchor, int generation,
            bool previewOnly = false)
        {
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                int end = CurrentGameTick;
                if (queue.Count >= limit || anchor < 0 || end - anchor != PartialInterval ||
                    (queue.Count > 0 && (queue.Last().End != anchor || queue.Last().Generation != generation)))
                    return false;
                // A stock channel can be absent until the first producer uses it.
                // Never resize or discard an existing buffer on refusal.
                var operations = incomingOxygenOperations;
                bool replaceLegacy = false;
#if AO_B10_RECOVERY
                replaceLegacy = previewOnly && firstCutOxygen?.Count > 0;
                if (replaceLegacy) operations = firstCutOxygen;
#endif
                if (AdditiveRefusal(anchor, end, true, allowMissingBuffers: true,
                    replacingLegacyOxygen: replaceLegacy) != null) return false;
                var heat = incomingTemperatureDeltas ?? new float[engine.Size];
                var moisture = incomingMoistureDeltas ?? new float[engine.Size];
                var cut = new IntervalOffers { End = end, Generation = generation, OxygenOperations = operations };
                var additive = replaceLegacy ? null : incomingOxygenDeltas;
                for (int i = 0; i < engine.Size; ++i)
                {
                    float h = heat[i], w = moisture[i];
                    float o = additive?[i] ?? 0f, m = incomingMistDeltas?[i] ?? 0f;
                    float weight = incomingMixWeight?[i] ?? 0f, mix = incomingMixHeat?[i] ?? 0f;
                    if ((Bits(h) | Bits(w) | Bits(o) | Bits(m) | Bits(weight) | Bits(mix)) == 0) continue;
                    if (!CanReserveTerm(h) || !CanReserveTerm(w) || !CanReserveTerm(m)) return false;
                    cut.Cells.Add((i, h, w, o, m, weight, mix));
                }
                foreach (var src in continuousSources.Values)
                {
                    int dt = end - src.LastAppliedTick;
                    if (dt == 0) continue;
                    float h = src.RatesPerTick.TemperaturePerTick * dt;
                    float w = src.RatesPerTick.MoisturePerTick * dt;
                    if (!CanReserveTerm(h) || !CanReserveTerm(w)) return false;
                    cut.Rates.Add((src.CellIndex, h, w));
                }
                cut.PointCells = new int[pendingPointVolumes.Count];
                cut.PointVolumes = new float[cut.PointCells.Length];
                int n = 0;
                foreach (var pair in pendingPointVolumes)
                {
                    cut.PointCells[n] = pair.Key;
                    cut.PointVolumes[n++] = pair.Value;
                }

                // Fresh opt-in verifies the same complete cut without consuming
                // it. The normal launch still owns the only producer transfer.
                if (previewOnly) return true;
                // Allocate everything before advancing cursors or clearing any channel.
                queue.Enqueue(cut);
                incomingOxygenOperations = null;
                incomingTemperatureDeltas = heat;
                incomingMoistureDeltas = moisture;
                foreach (var item in cut.Cells)
                {
                    int i = item.cell;
                    incomingTemperatureDeltas[i] = incomingMoistureDeltas[i] = 0;
                    if (incomingOxygenDeltas != null) incomingOxygenDeltas[i] = 0;
                    if (incomingMistDeltas != null) incomingMistDeltas[i] = 0;
                    if (incomingMixWeight != null) incomingMixWeight[i] = incomingMixHeat[i] = 0;
                }
                pendingPointVolumes.Clear();
                foreach (var src in continuousSources.Values)
                {
                    if (src.LastAppliedTick == end) continue;
                    src.LastApplicationDeltaTicks = end - src.LastAppliedTick;
                    src.LastAppliedTick = src.PatchLastAppliedTick = end;
                }
                return true;
            }
        }

        // Caller owns the engine and has prepared outdoor deltas. Never touch
        // the next producer batch here. A claimed cut cannot be replayed.
        private void ApplyOffers(IntervalOffers cut, int committed, int generation)
        {
            if (cut.Claimed || cut.End - committed != PartialInterval || cut.Generation != generation ||
                pendingTemperatureDeltas?.Length != engine.Size || pendingMoistureDeltas?.Length != engine.Size)
                throw new InvalidOperationException("Wrong interval owner or receiver.");
            var mist = engine.Mist?.Read;
            RequireOxygenReceivers(cut.OxygenOperations);
            foreach (var item in cut.Cells)
                if (!ValidPoint(item.cell, item.heat) || (item.mist != 0 && mist?.Length != engine.Size) ||
                    (item.oxygen != 0 && engine.Oxygen?.Read?.Length != engine.Size))
                    throw new InvalidOperationException("Missing interval field.");
            foreach (var rate in cut.Rates)
                if (!ValidPoint(rate.cell, rate.heat)) throw new InvalidOperationException("Missing rate target.");
            for (int n = 0; n < cut.PointCells.Length; ++n)
                if (!ValidPoint(cut.PointCells[n], cut.PointVolumes[n]))
                    throw new InvalidOperationException("Missing point target.");

            if (cut.OxygenOperations != null) engine.EnsureOxygenResiduals();
            cut.Claimed = true;
            foreach (var item in cut.Cells)
            {
                int i = item.cell;
                if (item.heat != 0) pendingTemperatureDeltas[i] += item.heat;
                if (item.weight > 0)
                    engine.AddTemperatureDelta(i,
                        (item.mix / item.weight - engine.GetTemperature(i)) * Math.Min(1f, item.weight));
                if (item.water != 0) pendingMoistureDeltas[i] += item.water;
                if (item.mist != 0)
                {
                    float next = mist[i] + item.mist;
                    mist[i] = next < 0 ? 0 : next;
                }
                if (item.oxygen != 0) engine.AddOxygenPercent(i, item.oxygen);
            }
            ApplyOxygenOperations(cut.OxygenOperations);
            foreach (var rate in cut.Rates)
            {
                if (rate.heat != 0) pendingTemperatureDeltas[rate.cell] += rate.heat;
                if (rate.water != 0) pendingMoistureDeltas[rate.cell] += rate.water;
            }
            preparedPointCells = cut.PointCells;
            preparedPointVolumes = cut.PointVolumes;
        }
    }
}
#endif
