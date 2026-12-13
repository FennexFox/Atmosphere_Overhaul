#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // The isolated owner supplies the verified map and last represented tick.
        private int partialMapId => map.uniqueID;
        private int partialAnchor = -1;
        private bool PartialOwnerReady() => terminalCheckpoint == this && ordinaryCycleFailure == null &&
            !boundedLaunchActive && !masksDirty && !ductTopologyDirty && !explosionSimulationRequested &&
            !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling &&
            simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null &&
            !gasManager.HasPendingDuctGas && !gasManager.PauseHasMoverTransfers && completedAirMoverTransfers.Count == 0 &&
            CurrentBoundedDomain() == Simulation.AffineCycleAdmission.MapKind.FullFan;

        const int PartialInterval = 6, PartialMagic = 0x31534F41, DigestBytes = 32, MaxKeyBytes = 128;
        static readonly Encoding PartialEncoding = new UTF8Encoding(false, true);
        bool partialRestored;

        static int Bits(float value) => BitConverter.SingleToInt32Bits(value);

        static bool ValidSourceKey(string key)
        {
            if (string.IsNullOrEmpty(key)) return false;
            try { return PartialEncoding.GetByteCount(key) <= MaxKeyBytes; }
            catch (EncoderFallbackException) { return false; }
        }

        bool PartialReady(int tick)
        {
            if (!Find.TickManager.Paused || tick != CurrentGameTick || partialAnchor < 0 ||
                tick <= partialAnchor || tick - partialAnchor >= PartialInterval || !PartialOwnerReady() ||
                incomingTemperatureDeltas?.Length != engine.Size || incomingMoistureDeltas?.Length != engine.Size ||
                engine.ObstacleMask?.Length != engine.Size || continuousSources.Count > 1024) return false;
            foreach (var other in new[] { incomingMistDeltas, incomingGroundTemperatureDeltas,
                incomingVelocityXDeltas, incomingVelocityZDeltas, incomingPressureDeltas, incomingOxygenDeltas,
                incomingExplosionVelocityX, incomingExplosionVelocityZ, incomingExplosionPressureResidue,
                incomingMixWeight, incomingMixHeat })
                if (other != null && (other.Length != engine.Size || other.Any(v => v != 0f))) return false;
            for (int i = 0; i < engine.Size; i++)
            {
                float t = incomingTemperatureDeltas[i], m = incomingMoistureDeltas[i];
                if (!IsFinite(t) || !IsFinite(m) || !IsFinite(engine.ObstacleMask[i]) ||
                    ((t != 0 || m != 0) && engine.ObstacleMask[i] <= 0)) return false;
            }

            var owners = new Dictionary<int, Thing>();
            var keys = new HashSet<(int, string)>();
            foreach (var entry in continuousSources)
            {
                var source = entry.Value;
                if (source == null) return false;
                var owner = source.Owner;
                int cell = source.CellIndex;
                if (owner == null || owner.Destroyed || !owner.Spawned || owner.Map != map ||
                    !AreSourceRatesFinite(source.RatesPerTick) || source.LastAppliedTick < partialAnchor ||
                    source.LastAppliedTick > tick || (uint)cell >= engine.Size || engine.ObstacleMask[cell] <= 0 ||
                    (long)owner.Position.x + source.OwnerOffsetX != cell % engine.Width ||
                    (long)owner.Position.z + source.OwnerOffsetZ != cell / engine.Width ||
                    (source.LastAppliedTick > partialAnchor &&
                        source.LastApplicationDeltaTicks > source.LastAppliedTick - partialAnchor)) return false;
                var rates = source.RatesPerTick;
                if (entry.Key <= 0 || source.Id != entry.Key || owner.thingIDNumber <= 0 ||
                    !ValidSourceKey(source.SourceKey) ||
                    !keys.Add((owner.thingIDNumber, source.SourceKey)) ||
                    (owners.TryGetValue(owner.thingIDNumber, out var prior) && prior != owner) ||
                    source.PatchLastAppliedTick != source.LastAppliedTick || source.LastApplicationDeltaTicks < 0 ||
                    source.LastApplicationDeltaTicks > PartialInterval || rates.GroundTemperaturePerTick != 0f ||
                    rates.MistPerTick != 0f || rates.WindPerTick.x != 0f || rates.WindPerTick.y != 0f ||
                    rates.PressurePerTick != 0f || rates.OxygenPercentPerTick != 0f || rates.MaintainTargetWind ||
                    rates.TargetWind.x != 0f || rates.TargetWind.y != 0f || rates.TargetWindBlendPerTick != 0f) return false;
                owners[owner.thingIDNumber] = owner;
            }
            return true;
        }

        static bool ReadSourceKey(BinaryReader reader, string expected)
        {
            int length = reader.ReadUInt16();
            return length > 0 && length <= MaxKeyBytes && length <= reader.BaseStream.Length - reader.BaseStream.Position &&
                PartialEncoding.GetString(reader.ReadBytes(length)) == expected;
        }

        static byte[] SealPayload(byte[] body) => body.Concat(SHA256.HashData(body)).ToArray();

        // Both locks stay held while the paused map's accepted inputs are copied.
        // The map's committed fields, graph and other producers belong to its outer save owner.
        byte[] CapturePartialWindow(int tick)
        {
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                if (!PartialReady(tick)) return null;
                using (var stream = new MemoryStream())
                using (var writer = new BinaryWriter(stream, PartialEncoding))
                {
                    foreach (int value in new[] { PartialMagic, partialMapId, engine.Width, engine.Height,
                        tick, partialAnchor, continuousSources.Count }) writer.Write(value);
                    for (int i = 0; i < engine.Size; i++)
                    {
                        writer.Write(Bits(engine.ObstacleMask[i]));
                        writer.Write(Bits(incomingTemperatureDeltas[i]));
                        writer.Write(Bits(incomingMoistureDeltas[i]));
                    }
                    // Preserve registry order since float additions to a shared cell are ordered.
                    foreach (var source in continuousSources.Values)
                    {
                        foreach (int value in new[] { source.Id, source.Owner.thingIDNumber, source.CellIndex,
                            source.OwnerOffsetX, source.OwnerOffsetZ, Bits(source.RatesPerTick.TemperaturePerTick),
                            Bits(source.RatesPerTick.MoisturePerTick), source.LastAppliedTick,
                            source.PatchLastAppliedTick, source.LastApplicationDeltaTicks }) writer.Write(value);
                        byte[] key = PartialEncoding.GetBytes(source.SourceKey);
                        writer.Write((ushort)key.Length);
                        writer.Write(key);
                    }
                    return SealPayload(stream.ToArray());
                }
            }
        }

        bool RestorePartialWindow(byte[] payload, int tick)
        {
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                if (partialRestored || !PartialReady(tick) || payload == null || payload.Length < DigestBytes ||
                    payload.Length > 7L * sizeof(int) + engine.Size * 3L * sizeof(int) +
                        continuousSources.Count * (10L * sizeof(int) + MaxKeyBytes + 2) + DigestBytes ||
                    incomingTemperatureDeltas.Any(v => Bits(v) != 0) || incomingMoistureDeltas.Any(v => Bits(v) != 0))
                    return false;

                byte[] snapshot = (byte[])payload.Clone();
                int bodySize = snapshot.Length - DigestBytes;
                if (!SHA256.HashData(snapshot.AsSpan(0, bodySize)).AsSpan().SequenceEqual(snapshot.AsSpan(bodySize)))
                    return false;
                var temperature = new float[engine.Size];
                var moisture = new float[engine.Size];
                var cursors = new List<(ContinuousSource Source, int Tick, int Delta)>();
                try
                {
                    using (var stream = new MemoryStream(snapshot, 0, bodySize, false))
                    using (var reader = new BinaryReader(stream, PartialEncoding))
                    {
                        if (reader.ReadInt32() != PartialMagic || reader.ReadInt32() != partialMapId ||
                            reader.ReadInt32() != engine.Width || reader.ReadInt32() != engine.Height ||
                            reader.ReadInt32() != tick || reader.ReadInt32() != partialAnchor ||
                            reader.ReadInt32() != continuousSources.Count) return false;
                        for (int i = 0; i < engine.Size; i++)
                        {
                            if (reader.ReadInt32() != Bits(engine.ObstacleMask[i])) return false;
                            float t = BitConverter.Int32BitsToSingle(reader.ReadInt32());
                            float m = BitConverter.Int32BitsToSingle(reader.ReadInt32());
                            if (!IsFinite(t) || !IsFinite(m) || ((t != 0f || m != 0f) && engine.ObstacleMask[i] <= 0))
                                return false;
                            temperature[i] = t;
                            moisture[i] = m;
                        }
                        foreach (var source in continuousSources.Values)
                        {
                            if (reader.ReadInt32() != source.Id || reader.ReadInt32() != source.Owner.thingIDNumber ||
                                reader.ReadInt32() != source.CellIndex || reader.ReadInt32() != source.OwnerOffsetX ||
                                reader.ReadInt32() != source.OwnerOffsetZ ||
                                reader.ReadInt32() != Bits(source.RatesPerTick.TemperaturePerTick) ||
                                reader.ReadInt32() != Bits(source.RatesPerTick.MoisturePerTick)) return false;
                            int last = reader.ReadInt32(), patch = reader.ReadInt32(), delta = reader.ReadInt32();
                            if (last < partialAnchor || last > tick || patch != last || delta < 0 || delta > PartialInterval ||
                                (last > partialAnchor && delta > last - partialAnchor) ||
                                (source.LastAppliedTick != partialAnchor && source.LastAppliedTick != last) ||
                                !ReadSourceKey(reader, source.SourceKey)) return false;
                            cursors.Add((source, last, delta));
                        }
                        if (stream.Position != bodySize) return false;
                    }
                }
                catch (Exception error) when (error is IOException || error is FormatException || error is DecoderFallbackException)
                {
                    return false;
                }

                incomingTemperatureDeltas = temperature;
                incomingMoistureDeltas = moisture;
                foreach (var cursor in cursors)
                {
                    cursor.Source.LastAppliedTick = cursor.Source.PatchLastAppliedTick = cursor.Tick;
                    cursor.Source.LastApplicationDeltaTicks = cursor.Delta;
                }
                partialRestored = true;
                return true;
            }
        }
    }
}
#endif
