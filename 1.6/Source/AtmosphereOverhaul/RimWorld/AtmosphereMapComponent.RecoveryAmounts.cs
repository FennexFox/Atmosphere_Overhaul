#if AO_B10_RECOVERY && AO_B10_RECOVERY_AMOUNTS
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using System.Threading;
using AtmosphereOverhaul.Simulation;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        internal float RecoveryPointValue(int cell) => externalDivergence[cell];
    }
}

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private struct RecoveryAmountCell
        {
            internal float Heat, Water, Mist, OxygenResidual;
            internal float TemperatureRead, TemperatureWrite, TemperatureSnapshot;
            internal byte Oxygen;
        }

        private sealed class RecoveryAmountPreview
        {
            internal readonly Dictionary<int, RecoveryAmountCell> Cells =
                new Dictionary<int, RecoveryAmountCell>();
            internal IntervalOffers Cut;
            internal int End, Launch;
            internal int Heat, Water, Oxygen, Mist, Mix, Rates, RateHeat, RateWater;
            internal (int cell, float volume)[] Points;
        }

        private RecoveryAmountPreview recoveryAmountPreview;
        private (int cell, float volume)[] recoveryPointReceipt;
        private bool recoveryPointsApplied;
        private StringBuilder recoveryNotifications = new StringBuilder();
        private bool CollectAmountEvidence => regressionOwner == this && regressionRun?.Service != null;

        internal void RecoveryDoorNotification(global::RimWorld.Building_Door door, bool before)
        {
            if (recovery == null || !CollectAmountEvidence) return;
            recoveryNotifications.AppendLine($"{CurrentGameTick} door {door.thingIDNumber} {door.Position} {before}->{door.Open}");
        }

        private void RecordRecoveryInvalidation()
        {
            if (recovery == null || recoveryVentRefresh || !CollectAmountEvidence) return;
            recoveryNotifications.AppendLine($"{CurrentGameTick} observed {recovery.Observed} committed {recovery.Committed} active {recovery.Active}");
            recoveryNotifications.AppendLine(Environment.StackTrace);
        }

        private float[] expectedPointValues;

        private void PreviewRecoveryPoints(int[] cells, float[] volumes, float fraction, float denominator)
        {
            var expected = recoveryPointReceipt;
            if (recoveryPointsApplied || expected == null || cells.Length != expected.Length ||
                volumes.Length != expected.Length || fraction != 1f || !IsFinite(denominator) || denominator <= 0f)
                throw new InvalidOperationException("Missing or duplicate recovery point batch.");
            expectedPointValues = new float[expected.Length];
            if (expected.Length == 0) recoveryPointsApplied = true;
            for (int i = 0; i < expected.Length; i++)
            {
                int cell = expected[i].cell;
                float volume = expected[i].volume;
                if (cells[i] != cell || Bits(volumes[i]) != Bits(volume) || engine.ObstacleMask[cell] <= 0)
                    throw new InvalidOperationException("Changed recovery point input.");
                float absolute = Math.Max(1000f, engine.AmbientSurfacePressurePa + engine.StoredPressureAt(cell));
                float ledger = volume * absolute / AtmosphereColorUtility.StandardPressurePascals;
                float value = engine.RecoveryPointValue(cell);
                if (volume != 0f) value += ledger / denominator / engine.ObstacleMask[cell];
                expectedPointValues[i] = value;
            }
        }

        private void VerifyRecoveryPoints()
        {
            for (int i = 0; i < expectedPointValues.Length; i++)
            {
                int cell = recoveryPointReceipt[i].cell;
                float value = expectedPointValues[i];
                if (!IsFinite(value) || Bits(value) != Bits(engine.RecoveryPointValue(cell)))
                    throw new InvalidOperationException("Changed recovery point delivery at " + cell);
            }
            recoveryPointsApplied = true;
        }
        private StringBuilder recoveryAmountRows = NewAmountRows();
        private static StringBuilder NewAmountRows() => new StringBuilder(
            "end,launch,cells,heat,water,oxygen,mist,mix,rates,rateHeat,rateWater,points,expected,received\n");

        private void ResetAmountEvidence()
        {
            recoveryNotifications = new StringBuilder();
            recoveryAmountRows = NewAmountRows();
        }

        private string RecoveryAmountRows() => recoveryAmountRows.ToString();

        // Read the actual receivers after outdoor preparation, before claiming the cut.
        private void PreviewRecoveryAmounts(IntervalOffers cut)
        {
            if (recoveryAmountPreview != null || cut == null || cut.Claimed || recovery == null ||
                Thread.CurrentThread.ManagedThreadId != recovery.MainThread || !Monitor.IsEntered(engineLock) ||
                pendingTemperatureDeltas?.Length != engine.Size || pendingMoistureDeltas?.Length != engine.Size ||
                engine.Temperature?.Read?.Length != engine.Size || engine.Temperature.Write?.Length != engine.Size ||
                engine.Temperature.Snapshot?.Length != engine.Size || engine.Mist?.Read?.Length != engine.Size ||
                !engine.PausedOxygenShape() || cut.PointCells == null ||
                cut.PointVolumes?.Length != cut.PointCells.Length)
                throw new InvalidOperationException("Invalid recovery amount preview owner or receiver.");

            var preview = new RecoveryAmountPreview {
                Cut = cut, End = cut.End, Launch = CurrentGameTick, Rates = cut.Rates.Count,
                Points = new (int, float)[cut.PointCells.Length]
            };
            foreach (var item in cut.Cells)
            {
                int cell = item.cell;
                var expected = ReadRecoveryAmountCell(cell);
                if (!IsFinite(item.heat) || !IsFinite(item.water) || !IsFinite(item.oxygen) ||
                    !IsFinite(item.mist) || !IsFinite(item.weight) || !IsFinite(item.mix) ||
                    item.weight < 0f || (item.weight == 0f && item.mix != 0f))
                    throw new InvalidOperationException("Invalid recovery impulse at " + cell);

                if (item.heat != 0f) { expected.Heat += item.heat; preview.Heat++; }
                if (item.water != 0f) { expected.Water += item.water; preview.Water++; }
                if (item.weight > 0f)
                {
                    float target = item.mix / item.weight;
                    float delta = (target - expected.TemperatureRead) * Math.Min(item.weight, 1f);
                    float next = expected.TemperatureRead + delta;
                    if (!IsFinite(next))
                        throw new InvalidOperationException("Invalid recovery mix result at " + cell);
                    float minimum = LocalAtmosphereSettings.Default.MinimumTemperatureCelsius;
                    next = next < minimum ? minimum : next;
                    expected.TemperatureRead = expected.TemperatureWrite = expected.TemperatureSnapshot = next;
                    preview.Mix++;
                }
                if (item.mist != 0f)
                {
                    float next = expected.Mist + item.mist;
                    if (!IsFinite(next))
                        throw new InvalidOperationException("Invalid recovery mist result at " + cell);
                    expected.Mist = next < 0f ? 0f : next;
                    preview.Mist++;
                }
                if (item.oxygen != 0f)
                {
                    float next = expected.Oxygen + expected.OxygenResidual + item.oxygen;
                    next = next < 0f ? 0f : next > 100f ? 100f : next;
                    expected.Oxygen = (byte)Math.Round(next, MidpointRounding.ToEven);
                    expected.OxygenResidual = next - expected.Oxygen;
                    preview.Oxygen++;
                }
                RequireFiniteRecoveryDeltas(cell, expected);
                preview.Cells.Add(cell, expected);
            }
            if (cut.OxygenOperations != null)
            {
                var oxygenCells = new HashSet<int>();
                foreach (var item in cut.Cells)
                    if (item.oxygen != 0f) oxygenCells.Add(item.cell);
                foreach (var op in cut.OxygenOperations)
                {
                    if (!ValidOxygenOperation(op))
                        throw new InvalidOperationException("Invalid recovery oxygen operation.");
                    if (!preview.Cells.TryGetValue(op.Cell, out var expected))
                        expected = ReadRecoveryAmountCell(op.Cell);
                    float current = expected.Oxygen + expected.OxygenResidual;
                    float next = op.Fraction == 0f ? current + op.Value :
                        op.Fraction == 1f ? op.Value : current + (op.Value - current) * op.Fraction;
                    next = Math.Clamp(next, 0f, 100f);
                    expected.Oxygen = (byte)Math.Round(next, MidpointRounding.ToEven);
                    expected.OxygenResidual = next - expected.Oxygen;
                    preview.Cells[op.Cell] = expected;
                    oxygenCells.Add(op.Cell);
                }
                preview.Oxygen = oxygenCells.Count;
            }
            foreach (var rate in cut.Rates)
            {
                if (!preview.Cells.TryGetValue(rate.cell, out var expected))
                    expected = ReadRecoveryAmountCell(rate.cell);
                if (rate.heat != 0f) { expected.Heat += rate.heat; preview.RateHeat++; }
                if (rate.water != 0f) { expected.Water += rate.water; preview.RateWater++; }
                RequireFiniteRecoveryDeltas(rate.cell, expected);
                preview.Cells[rate.cell] = expected;
            }
            if (cut.RateOxygen != null)
                foreach (var rate in cut.RateOxygen)
                {
                    if (!IsFinite(rate.oxygen)) throw new InvalidOperationException("Invalid recovery source oxygen at " + rate.cell);
                    if (!preview.Cells.TryGetValue(rate.cell, out var expected))
                        expected = ReadRecoveryAmountCell(rate.cell);
                    float next = expected.Oxygen + expected.OxygenResidual + rate.oxygen;
                    next = next < 0f ? 0f : next > 100f ? 100f : next;
                    expected.Oxygen = (byte)Math.Round(next, MidpointRounding.ToEven);
                    expected.OxygenResidual = next - expected.Oxygen;
                    preview.Cells[rate.cell] = expected;
                }
            var pointCells = new HashSet<int>();
            for (int i = 0; i < preview.Points.Length; i++)
            {
                int cell = cut.PointCells[i];
                float volume = cut.PointVolumes[i];
                if (!ValidPoint(cell, volume) || !IsFinite(engine.ObstacleMask[cell]) || !pointCells.Add(cell))
                    throw new InvalidOperationException("Invalid recovery point at " + cell);
                preview.Points[i] = (cell, volume);
            }
            recoveryAmountPreview = preview;
        }

        private RecoveryAmountCell ReadRecoveryAmountCell(int cell)
        {
            if (!ValidPoint(cell, 0f) || !IsFinite(engine.ObstacleMask[cell]))
                throw new InvalidOperationException("Invalid recovery amount cell " + cell);
            var value = new RecoveryAmountCell {
                Heat = pendingTemperatureDeltas[cell], Water = pendingMoistureDeltas[cell],
                TemperatureRead = engine.Temperature.Read[cell], TemperatureWrite = engine.Temperature.Write[cell],
                TemperatureSnapshot = engine.Temperature.Snapshot[cell], Mist = engine.Mist.Read[cell],
                Oxygen = engine.Oxygen.Read[cell], OxygenResidual = engine.PausedOxygenResidual(cell)
            };
            RequireFiniteRecoveryDeltas(cell, value);
            if (!IsFinite(value.TemperatureRead) || !IsFinite(value.TemperatureWrite) ||
                !IsFinite(value.TemperatureSnapshot) || !IsFinite(value.Mist) ||
                value.Oxygen > 100 || !IsFinite(value.OxygenResidual) || Math.Abs(value.OxygenResidual) > .5f)
                throw new InvalidOperationException("Invalid recovery amount receiver at " + cell);
            return value;
        }

        private static void RequireFiniteRecoveryDeltas(int cell, RecoveryAmountCell expected)
        {
            if (!IsFinite(expected.Heat) || !IsFinite(expected.Water))
                throw new InvalidOperationException("Nonfinite recovery heat or water at " + cell);
        }

        private void VerifyRecoveryAmounts(IntervalOffers cut)
        {
            var preview = recoveryAmountPreview;
            if (preview == null || !ReferenceEquals(preview.Cut, cut) || !cut.Claimed ||
                !Monitor.IsEntered(engineLock) || !engine.PausedOxygenShape() ||
                preview.End != cut.End || preview.Launch != CurrentGameTick ||
                preparedPointCells?.Length != preview.Points.Length || preparedPointVolumes?.Length != preview.Points.Length)
                throw new InvalidOperationException("Missing recovery amount receipt.");

            ulong expectedBits = 14695981039346656037UL, receivedBits = expectedBits;
            foreach (var entry in preview.Cells)
            {
                int cell = entry.Key;
                var expected = entry.Value;
                var received = ReadRecoveryAmountCell(cell);
                CheckRecoveryAmountBits("cell", cell, cell, cell, ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("heat", cell, Bits(expected.Heat), Bits(received.Heat), ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("water", cell, Bits(expected.Water), Bits(received.Water), ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("temperature read", cell, Bits(expected.TemperatureRead), Bits(received.TemperatureRead), ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("temperature write", cell, Bits(expected.TemperatureWrite), Bits(received.TemperatureWrite), ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("temperature snapshot", cell, Bits(expected.TemperatureSnapshot), Bits(received.TemperatureSnapshot), ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("mist", cell, Bits(expected.Mist), Bits(received.Mist), ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("oxygen byte", cell, expected.Oxygen, received.Oxygen, ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("oxygen residual", cell, Bits(expected.OxygenResidual), Bits(received.OxygenResidual), ref expectedBits, ref receivedBits);
            }
            for (int i = 0; i < preview.Points.Length; i++)
            {
                var expected = preview.Points[i];
                CheckRecoveryAmountBits("point cell", i, expected.cell, preparedPointCells[i], ref expectedBits, ref receivedBits);
                CheckRecoveryAmountBits("point volume", i, Bits(expected.volume), Bits(preparedPointVolumes[i]), ref expectedBits, ref receivedBits);
            }
            if (CollectAmountEvidence) recoveryAmountRows.AppendFormat(CultureInfo.InvariantCulture,
                "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12:X16},{13:X16}\n",
                preview.End, preview.Launch, preview.Cells.Count, preview.Heat, preview.Water, preview.Oxygen,
                preview.Mist, preview.Mix, preview.Rates, preview.RateHeat, preview.RateWater, preview.Points.Length,
                expectedBits, receivedBits);
            recoveryPointReceipt = preview.Points;
            recoveryPointsApplied = false;
            recoveryAmountPreview = null;
        }

        private static void CheckRecoveryAmountBits(string channel, int index, int expected, int received,
            ref ulong expectedBits, ref ulong receivedBits)
        {
            if (expected != received)
                throw new InvalidOperationException(
                    $"Recovery {channel} at {index} expected {expected:X8}, received {received:X8}.");
            unchecked
            {
                expectedBits = (expectedBits ^ (uint)expected) * 1099511628211UL;
                receivedBits = (receivedBits ^ (uint)received) * 1099511628211UL;
            }
        }
    }
}
#endif
