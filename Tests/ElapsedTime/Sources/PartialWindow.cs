using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;

partial class Cases
{
    int nextContinuousSourceId = 1;
    readonly int partialMapId;
    Cases(int mapId = 7, int width = 2, int height = 1)
    {
        partialMapId = mapId;
        engine = new Engine(width, height);
        pendingTemperatureDeltas = new float[engine.Size];
        pendingMoistureDeltas = new float[engine.Size];
    }
    int partialAnchor => committedTick;
    bool PartialOwnerReady() => !sealedTick.HasValue && reserved.Count == 0 && gas == null;
    float[] incomingMistDeltas, incomingGroundTemperatureDeltas, incomingVelocityXDeltas, incomingVelocityZDeltas,
        incomingPressureDeltas, incomingOxygenDeltas, incomingExplosionVelocityX, incomingExplosionVelocityZ,
        incomingExplosionPressureResidue, incomingMixWeight, incomingMixHeat;

    static AtmosphereSourceRates WindowRates(float heat, float water) =>
        new AtmosphereSourceRates { TemperaturePerTick = heat, MoisturePerTick = water };

    static Cases WindowStart(int mapId = 7)
    {
        var result = new Cases(mapId, width: 4) {
            incomingTemperatureDeltas = new float[4], incomingMoistureDeltas = new float[4]
        };
        result.engine.ObstacleMask[2] = 0f;
        Find.TickManager.TicksGame = 0;
        Find.TickManager.Paused = false;
        Check(result.RegisterContinuousSource(new Thing { Map = result.map, thingIDNumber = 101 },
            "moving-rate", 1, WindowRates(.13f, .07f)) == 1);
        Check(result.RegisterContinuousSource(new Thing { Map = result.map, thingIDNumber = 102 },
            "steady-rate", 1, WindowRates(-.017f, .021f)) == 2);
        Check(result.TryPair(0, .42f, -.16f) && result.Seal(6, interval: PartialInterval));
        result.Deliver();
        return result;
    }

    void WindowInputs(int first, int last)
    {
        Find.TickManager.Paused = false;
        for (int tick = first; tick <= last; tick++)
        {
            Find.TickManager.TicksGame = tick;
            Check(TryPair(tick % 2, .19f - tick * .04f, .017f * tick));
            if (tick == 9)
                Check(UpdateContinuousSource(continuousSources[1].Owner, 1, null, WindowRates(-.27f, .031f)));
        }
    }

    static void SameCommittedFields(Cases reference, Cases restored)
    {
        Check(reference.committedTick == restored.committedTick &&
            reference.engine.heat.Select(Bits).SequenceEqual(restored.engine.heat.Select(Bits)) &&
            reference.engine.water.Select(Bits).SequenceEqual(restored.engine.water.Select(Bits)) &&
            reference.pendingTemperatureDeltas.Select(Bits).SequenceEqual(restored.pendingTemperatureDeltas.Select(Bits)) &&
            reference.pendingMoistureDeltas.Select(Bits).SequenceEqual(restored.pendingMoistureDeltas.Select(Bits)) &&
            reference.continuousSources.Values.Select(s => (s.LastAppliedTick, s.PatchLastAppliedTick, s.LastApplicationDeltaTicks))
                .SequenceEqual(restored.continuousSources.Values.Select(s =>
                    (s.LastAppliedTick, s.PatchLastAppliedTick, s.LastApplicationDeltaTicks))));
    }

    static void CheckPartialWindows()
    {
        CheckPartialWindows(compact: false);
        CheckPartialWindows(compact: true);
        CheckCompactPartialMap();
    }

    static void CheckPartialWindows(bool compact)
    {
        for (int offset = 1; offset < PartialInterval; offset++)
        {
            int tick = 6 + offset;
            var reference = WindowStart();
            reference.WindowInputs(7, tick);
            Check(reference.CapturePartialWindow(tick, compact) == null);
            Find.TickManager.Paused = true;
            byte[] payload = reference.CapturePartialWindow(tick, compact);
            Check(payload != null && BitConverter.ToInt32(payload, 0) == (compact ? CompactPartialMagic : PartialMagic) &&
                reference.CapturePartialWindow(tick, compact).SequenceEqual(payload));
            reference.WindowInputs(tick + 1, 12);
            Check(reference.Seal(12, interval: PartialInterval));
            reference.Deliver();

            var restored = WindowStart();
            if (tick >= 9) restored.continuousSources[1].RatesPerTick = WindowRates(-.27f, .031f);
            Find.TickManager.TicksGame = tick;
            Find.TickManager.Paused = true;
            byte[] fresh = restored.CapturePartialWindow(tick, compact);
            if (offset == 3) CheckPartialRefusals(restored, payload, tick, compact);
            Check(restored.CapturePartialWindow(tick, compact).SequenceEqual(fresh));
            Check(restored.RestorePartialWindow(payload, tick) && restored.CapturePartialWindow(tick, compact).SequenceEqual(payload));
            Check(restored.continuousSources[1].LastAppliedTick == (tick >= 9 ? 9 : 6));
            Check(!restored.RestorePartialWindow(payload, tick) && restored.CapturePartialWindow(tick, compact).SequenceEqual(payload));
            restored.WindowInputs(tick + 1, 12);
            Check(restored.Seal(12, interval: PartialInterval));
            restored.Deliver();
            SameCommittedFields(reference, restored);

            // No more one-shots. The next full window applies continuous rates once.
            Check(reference.Seal(18, interval: PartialInterval) && restored.Seal(18, interval: PartialInterval));
            reference.Deliver();
            restored.Deliver();
            SameCommittedFields(reference, restored);
        }

        var empty = WindowStart();
        Find.TickManager.TicksGame = 7;
        Find.TickManager.Paused = true;
        var zero = empty.CapturePartialWindow(7, compact);
        Check(zero != null && empty.RestorePartialWindow(zero, 7) && !empty.RestorePartialWindow(zero, 7));
        Console.WriteLine($"PASS five paused partial windows ({(compact ? "compact" : "dense")}), exact accepted temperature/moisture, rate-change cursors and no replay");
    }

    static void CheckCompactPartialMap()
    {
        const int tick = 403, width = 250, cell = 2346;
        Cases Start()
        {
            var map = new Cases(mapId: 0, width: width, height: width) { committedTick = tick - 1 };
            map.incomingTemperatureDeltas = new float[map.engine.Size];
            map.incomingMoistureDeltas = new float[map.engine.Size];
            // Exercise both mask bits on a full-size map and leave the source cell open.
            for (int i = 0; i < map.engine.Size; i += 7) map.engine.ObstacleMask[i] = 0f;
            Find.TickManager.TicksGame = tick;
            Find.TickManager.Paused = true;
            var owner = new Thing { Map = map.map, thingIDNumber = 42658, Position = (cell % width, cell / width) };
            Check(map.RegisterContinuousSource(owner, "b10-partial", cell, WindowRates(.03125f, .015625f)) == 1);
            return map;
        }

        var reference = Start();
        Check(reference.TryPair(cell, .125f, .03125f));
        byte[] dense = reference.CapturePartialWindow(tick);
        byte[] compact = reference.CapturePartialWindow(tick, compact: true);
        Check(dense.Length == 750113 && compact.Length == 7942);
        var fromDense = Start();
        var fromCompact = Start();
        // Reject a mismatched bit anywhere in the map even if its cell has no queued deltas.
        int lastCell = fromCompact.engine.Size - 1;
        float lastMask = fromCompact.engine.ObstacleMask[lastCell];
        fromCompact.engine.ObstacleMask[lastCell] = 1f - lastMask;
        Check(!fromCompact.RestorePartialWindow(compact, tick) && !fromCompact.partialRestored);
        fromCompact.engine.ObstacleMask[lastCell] = lastMask;
        Check(fromDense.RestorePartialWindow(dense, tick) && fromCompact.RestorePartialWindow(compact, tick));
        Check(fromDense.CapturePartialWindow(tick, compact: true).SequenceEqual(compact) &&
            fromCompact.CapturePartialWindow(tick).SequenceEqual(dense));

        // Signed zero is a distinct payload bit, even on an obstacle cell.
        reference.incomingTemperatureDeltas[0] = BitConverter.Int32BitsToSingle(int.MinValue);
        var signed = Start();
        Check(signed.RestorePartialWindow(reference.CapturePartialWindow(tick, compact: true), tick) &&
            Bits(signed.incomingTemperatureDeltas[0]) == int.MinValue);

        // Masks outside the bitset's exact domain and dense queues keep the original format.
        reference.engine.ObstacleMask[lastCell] = .5f;
        Check(reference.CapturePartialWindow(tick, compact: true).SequenceEqual(reference.CapturePartialWindow(tick)));
        Array.Fill(reference.engine.ObstacleMask, 1f);
        Array.Fill(reference.incomingTemperatureDeltas, .125f);
        Check(reference.CapturePartialWindow(tick, compact: true).SequenceEqual(reference.CapturePartialWindow(tick)));
        Console.WriteLine($"PASS 250x250 full-mask identity, signed-zero input and dense fallbacks; {dense.Length} bytes -> {compact.Length} bytes");
    }

    static void CheckPartialRefusals(Cases target, byte[] valid, int tick, bool compact)
    {
        void Refuse(byte[] payload, int at)
        {
            byte[] before = target.CapturePartialWindow(tick);
            Check(before != null && !target.RestorePartialWindow(payload, at) &&
                before.SequenceEqual(target.CapturePartialWindow(tick)));
        }

        byte[] corrupt = (byte[])valid.Clone();
        corrupt[7 * sizeof(int) + 4] ^= 1;
        Refuse(corrupt, tick);
        Refuse(null, tick);
        Refuse(valid.Take(valid.Length - 1).ToArray(), tick);
        Refuse(valid, tick + 1);

        byte[] body = valid.Take(valid.Length - DigestBytes).ToArray();
        Refuse(SealPayload(body.Take(body.Length - 1).ToArray()), tick);
        Refuse(SealPayload(body.Concat(new byte[] { 0 }).ToArray()), tick);
        byte[] Changed(int position, int value, bool oneByte = false)
        {
            byte[] copy = (byte[])body.Clone();
            using (var stream = new MemoryStream(copy))
            using (var writer = new BinaryWriter(stream))
            {
                stream.Position = position;
                if (oneByte) writer.Write((byte)value);
                else writer.Write(value);
            }
            return SealPayload(copy);
        }

        const int cellStart = 7 * sizeof(int);
        int countStart = cellStart + target.PartialMaskByteCount;
        int firstCell = compact ? countStart + sizeof(int) : cellStart;
        int firstSource = firstCell + PartialCellBytes * (compact ? BitConverter.ToInt32(body, countStart) : target.engine.Size);
        int secondSource;
        using (var stream = new MemoryStream(body))
        using (var reader = new BinaryReader(stream, PartialEncoding))
        {
            stream.Position = firstSource + 10 * sizeof(int);
            Check(ReadSourceKey(reader, "moving-rate"));
            secondSource = (int)stream.Position;
        }
        if (compact)
        {
            Refuse(Changed(cellStart, body[cellStart] ^ (1 << 2), oneByte: true), tick);
            Refuse(Changed(cellStart, body[cellStart] | (1 << 7), oneByte: true), tick);
            Refuse(Changed(countStart, -1), tick);
            Refuse(Changed(countStart, target.engine.Size + 1), tick);
            Refuse(Changed(firstCell, target.engine.Size), tick);
            Refuse(Changed(firstCell + PartialCellBytes, BitConverter.ToInt32(body, firstCell)), tick);
            Refuse(Changed(firstCell + PartialCellBytes, 2), tick);
            byte[] withEmptyRecord = (byte[])body.Clone();
            Array.Clear(withEmptyRecord, firstCell + sizeof(int), 2 * sizeof(int));
            Refuse(SealPayload(withEmptyRecord), tick);
        }
        else Refuse(Changed(cellStart, Bits(.5f)), tick);
        Refuse(Changed(firstSource + 10 * sizeof(int), 129), tick);
        Refuse(Changed(firstSource + 10 * sizeof(int), 0x00FF000B), tick);
        Refuse(Changed(sizeof(int), 8), tick);
        Refuse(Changed(5 * sizeof(int), 5), tick);
        Refuse(Changed(firstCell + sizeof(int), Bits(float.NaN)), tick);
        Refuse(Changed(firstSource + sizeof(int), 103), tick);
        Refuse(Changed(firstSource + 2 * sizeof(int), 0), tick);
        Refuse(Changed(firstSource + 3 * sizeof(int), 0), tick);
        Refuse(Changed(firstSource + 5 * sizeof(int), Bits(.27f)), tick);
        Refuse(Changed(firstSource + 7 * sizeof(int), tick + 1), tick);
        Refuse(Changed(secondSource, 1), tick);
        var blocked = new float[target.engine.Size];
        target.incomingMistDeltas = target.incomingGroundTemperatureDeltas = target.incomingVelocityXDeltas =
            target.incomingVelocityZDeltas = target.incomingPressureDeltas = target.incomingOxygenDeltas =
            target.incomingExplosionVelocityX = target.incomingExplosionVelocityZ =
            target.incomingExplosionPressureResidue = target.incomingMixWeight = target.incomingMixHeat = blocked;
        blocked[1] = 1;
        Check(target.CapturePartialWindow(tick) == null && !target.RestorePartialWindow(valid, tick) && blocked[1] == 1);
        blocked[1] = 0;
        Check(target.TryPair(0, .125f, .25f));
        Refuse(valid, tick);
        target.incomingTemperatureDeltas[0] = target.incomingMoistureDeltas[0] = 0f;
    }
}
