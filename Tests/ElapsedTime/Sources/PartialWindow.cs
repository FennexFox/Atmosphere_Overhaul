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
    Cases(int mapId = 7) { partialMapId = mapId; }
    int partialAnchor => committedTick;
    bool PartialOwnerReady() => !sealedTick.HasValue;
    float[] incomingMistDeltas, incomingGroundTemperatureDeltas, incomingVelocityXDeltas, incomingVelocityZDeltas,
        incomingPressureDeltas, incomingOxygenDeltas, incomingExplosionVelocityX, incomingExplosionVelocityZ,
        incomingExplosionPressureResidue, incomingMixWeight, incomingMixHeat;

    static AtmosphereSourceRates WindowRates(float heat, float water) =>
        new AtmosphereSourceRates { TemperaturePerTick = heat, MoisturePerTick = water };

    static Cases WindowStart(int mapId = 7)
    {
        var result = new Cases(mapId) {
            incomingTemperatureDeltas = new float[2], incomingMoistureDeltas = new float[2]
        };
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
        for (int offset = 1; offset < PartialInterval; offset++)
        {
            int tick = 6 + offset;
            var reference = WindowStart();
            reference.WindowInputs(7, tick);
            Check(reference.CapturePartialWindow(tick) == null);
            Find.TickManager.Paused = true;
            byte[] payload = reference.CapturePartialWindow(tick);
            Check(payload != null && reference.CapturePartialWindow(tick).SequenceEqual(payload));
            reference.WindowInputs(tick + 1, 12);
            Check(reference.Seal(12, interval: PartialInterval));
            reference.Deliver();

            var restored = WindowStart();
            if (tick >= 9) restored.continuousSources[1].RatesPerTick = WindowRates(-.27f, .031f);
            Find.TickManager.TicksGame = tick;
            Find.TickManager.Paused = true;
            byte[] fresh = restored.CapturePartialWindow(tick);
            if (offset == 3) CheckPartialRefusals(restored, payload, tick);
            Check(restored.CapturePartialWindow(tick).SequenceEqual(fresh));
            Check(restored.RestorePartialWindow(payload, tick) && restored.CapturePartialWindow(tick).SequenceEqual(payload));
            Check(restored.continuousSources[1].LastAppliedTick == (tick >= 9 ? 9 : 6));
            Check(!restored.RestorePartialWindow(payload, tick) && restored.CapturePartialWindow(tick).SequenceEqual(payload));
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
        var zero = empty.CapturePartialWindow(7);
        Check(zero != null && empty.RestorePartialWindow(zero, 7) && !empty.RestorePartialWindow(zero, 7));
        Console.WriteLine("PASS five paused partial windows, exact accepted temperature/moisture, rate-change cursors and no replay");
    }

    static void CheckPartialRefusals(Cases target, byte[] valid, int tick)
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
        Refuse(valid.Take(valid.Length - 1).ToArray(), tick);
        Refuse(valid, tick + 1);

        byte[] body = valid.Take(valid.Length - DigestBytes).ToArray();
        Refuse(SealPayload(body.Take(body.Length - 1).ToArray()), tick);
        byte[] Changed(int position, int value)
        {
            byte[] copy = (byte[])body.Clone();
            using (var stream = new MemoryStream(copy))
            using (var writer = new BinaryWriter(stream))
            {
                stream.Position = position;
                writer.Write(value);
            }
            return SealPayload(copy);
        }

        int firstSource = (7 + 3 * target.engine.Size) * sizeof(int);
        int secondSource;
        using (var stream = new MemoryStream(body))
        using (var reader = new BinaryReader(stream, PartialEncoding))
        {
            stream.Position = firstSource + 10 * sizeof(int);
            Check(ReadSourceKey(reader, "moving-rate"));
            secondSource = (int)stream.Position;
        }
        Refuse(Changed(7 * sizeof(int), Bits(.5f)), tick);
        Refuse(Changed(firstSource + 10 * sizeof(int), 129), tick);
        Refuse(Changed(firstSource + 10 * sizeof(int), 0x00FF000B), tick);
        Refuse(Changed(sizeof(int), 8), tick);
        Refuse(Changed(5 * sizeof(int), 5), tick);
        Refuse(Changed(8 * sizeof(int), Bits(float.NaN)), tick);
        Refuse(Changed(firstSource + sizeof(int), 103), tick);
        Refuse(Changed(firstSource + 2 * sizeof(int), 0), tick);
        Refuse(Changed(firstSource + 3 * sizeof(int), 0), tick);
        Refuse(Changed(firstSource + 5 * sizeof(int), Bits(.27f)), tick);
        Refuse(Changed(firstSource + 7 * sizeof(int), tick + 1), tick);
        Refuse(Changed(secondSource, 1), tick);
        var blocked = new float[2];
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
