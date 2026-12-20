#if RW17
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using AtmosphereOverhaul.Simulation;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // The graph and open tail are checked independently. Bind their
        // exact bytes to this preview so a different attempt cannot supply
        // a compatible-looking section. No engine state is installed here.
        private const int EnvironmentMagic = 0x32454f41, DeviceEnvironmentMagic = 0x33454f41,
            GeneralEnvironmentMagic = 0x34454f41, ShaftEnvironmentMagic = 0x35454f41, JetEnvironmentMagic = 0x36454f41,
            TornadoEnvironmentMagic = 0x37454f41, BeamEnvironmentMagic = 0x38454f41, MoverEnvironmentMagic = 0x39454f41;

        // Freeze a settled map while the ordinary save action owns the clock.
        // No producer cursors, pending offers or credits move into the writer.
        private (string Delivery, string History, string Interval) PreviewSettledRecovery(
            NormalRecovery state, int tick, int canopyTick, float[] canopy, LocalAtmosphereEngine.WallLeakPairs wall,
            DuctNetwork graph, AffineCycleAdmission.MapKind kind, int? closeId, DuctDeliveries ledger)
        {
            if (state == null || state.Active || state.MainThread != Environment.CurrentManagedThreadId ||
                !Find.TickManager.Paused || CurrentGameTick != tick || state.CompletedAt > tick ||
                state.Committed <= 0 || state.Observed > tick || !OpenWindowFits(state.Observed, tick))
                throw new InvalidOperationException("Unsettled recovery save clock.");

            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                string refusal = AdditiveRefusal(state.Observed, tick, true);
                if (refusal != null) throw new InvalidOperationException("Recovery inputs: " + refusal);
                var tail = EncodePartialWindow(tick, state.Observed, true, true, true);
                var data = graph.PreviewBoundedCheckpoint(partialMapId, tick, true,
                    ledger ?? new DuctDeliveries(partialMapId, engine.Width, engine.Height),
                    general: kind == AffineCycleAdmission.MapKind.GeneralDuct);
                string interval = PreviewRecoveryInterval(state, tick, canopyTick, canopy, wall, graph, kind,
                    closeId, tail, data.Delivery, data.History);
                if (interval == null) throw new InvalidOperationException("Invalid recovery interval or receiver.");
                return (data.Delivery, data.History, interval);
            }
        }

        // Version the opt-in interval value. Preserve the existing graph and
        // delivery fields and require them to be from this exact checkpoint.
        private string PreviewRecoveryInterval(NormalRecovery state, int tick, int canopyTick, float[] canopy,
            LocalAtmosphereEngine.WallLeakPairs wall, DuctNetwork graph, AffineCycleAdmission.MapKind kind,
            int? closeId, byte[] tail, string delivery, string history)
        {
            if (tail == null || string.IsNullOrEmpty(delivery) || string.IsNullOrEmpty(history)) return null;
            byte[] offers = PackPendingOffers(state.Inputs, NormalRecovery.Limit, state.Committed, state.Observed, state.Generation);
            if (offers == null) return null;
            var binding = PartialEncoding.GetBytes(delivery + "\n" + history);
            byte[] samples = PackEnvironment(state, tick, canopyTick, canopy, wall, graph, kind,
                closeId, offers, tail, binding);
            if (samples == null || ReadEnvironment(samples, tick, graph, kind, closeId, offers, tail, binding) == null)
                return null;
            return "R2|" + Convert.ToBase64String(offers) + "|" + Convert.ToBase64String(tail) +
                "|" + Convert.ToBase64String(samples);
        }

        private PendingEnvironment PreviewRestoredInterval(string interval, int tick, DuctNetwork graph,
            AffineCycleAdmission.MapKind kind, int? closeId, string delivery, string history, bool readOwner = false)
        {
            if (string.IsNullOrEmpty(interval) || !interval.StartsWith("R2|", StringComparison.Ordinal) ||
                string.IsNullOrEmpty(delivery) || string.IsNullOrEmpty(history)) return null;
            int first = interval.IndexOf('|', 3);
            int second = first < 0 ? -1 : interval.IndexOf('|', first + 1);
            long maxOffers = PendingOffersByteLimit(NormalRecovery.Limit);
            long maxSamples = EnvironmentByteLimit(graph);
            if (first <= 3 || second <= first + 1 || second == interval.Length - 1 ||
                first - 3 > 4 * ((maxOffers + 2) / 3) || second - first - 1 > 4 * ((750113 + 2) / 3) ||
                interval.Length - second - 1 > 4 * ((maxSamples + 2) / 3)) return null;
            try
            {
                var offers = Convert.FromBase64String(interval.Substring(3, first - 3));
                var tail = Convert.FromBase64String(interval.Substring(first + 1, second - first - 1));
                var samples = Convert.FromBase64String(interval.Substring(second + 1));
                var result = ReadEnvironment(samples, tick, graph, kind, closeId, offers, tail,
                    PartialEncoding.GetBytes(delivery + "\n" + history), readOwner);
                if (result != null) result.Tail = tail;
                return result;
            }
            catch (FormatException) { return null; }
        }

        // Bind the independently sealed open window to the last captured
        // cut. Full producer checks are still required at restore.
        private bool FollowsObserved(byte[] tail, int tick, int observed)
        {
            if (tail.Length < 80 || tail.Length > 750113 || BitConverter.ToInt32(tail, 0) != ResidualMagic)
                return false;
            int length = BitConverter.ToInt32(tail, 4);
            if (length < 32 + PartialMaskByteCount + DigestBytes || length > tail.Length - 80 ||
                !SHA256.HashData(tail.AsSpan(0, tail.Length - DigestBytes)).AsSpan()
                    .SequenceEqual(tail.AsSpan(tail.Length - DigestBytes)) ||
                !SHA256.HashData(tail.AsSpan(8, length - DigestBytes)).AsSpan()
                    .SequenceEqual(tail.AsSpan(8 + length - DigestBytes, DigestBytes))) return false;
            int magic = BitConverter.ToInt32(tail, 8);
            if (!IsCompactPartialMagic(magic))
                return false;
            using (var r = new BinaryReader(new MemoryStream(tail, 12, length - 4, false)))
            {
                foreach (int expected in new[] { partialMapId, engine.Width, engine.Height, tick, observed })
                    if (r.ReadInt32() != expected) return false;
                if ((uint)r.ReadInt32() > 1024) return false;
                for (int i = 0; i < PartialMaskByteCount; i++)
                    if (r.ReadByte() != PartialMaskBits(i * 8)) return false;
            }
            return true;
        }

        // The graph and ledger are fresh detached owners. A rejected tail
        // discards them together. No input is changed until all receivers
        // have been joined and the complete tail has validated.
        private string pendingRestoreRefusal;

        private bool RestorePendingInputs(PendingEnvironment record, int tick, DuctNetwork detached,
            DuctDeliveries ledger, string delivery, string history)
        {
            // Diagnostic only: name the first refused check. The
            // checks, their order and the result are unchanged.
            bool Refuse(string reason) { pendingRestoreRefusal = reason; return false; }
            pendingRestoreRefusal = null;
            bool general = record?.Kind == AffineCycleAdmission.MapKind.GeneralDuct;
            if (record == null) return Refuse("no pending record");
            if (partialRestored) return Refuse("partial window already restored");
            if (record.State.Observed != partialAnchor) return Refuse($"observed {record.State.Observed} != anchor {partialAnchor}");
            if (ledger == null) return Refuse("no delivery ledger");
            if (detached == null) return Refuse("no detached graph");
            if (!engine.CanReceiveProjection()) return Refuse("engine cannot receive the projection");
            if (ledger.Capture() != delivery) return Refuse("delivery ledger differs from the saved checkpoint");
            if (detached.CaptureBoundedHistory(partialMapId, tick, true, general) != history)
                return Refuse("graph history differs from the saved checkpoint");
            string empty = new DuctDeliveries(partialMapId, engine.Width, engine.Height).Capture();
            if (general)
            {
                if (!ledger.KeepGeneralDebt(partialMapId, detached, true, history, tick)) return Refuse("general debt refused");
            }
            else if (delivery != empty && !ledger.ReturnToSurvivors(partialMapId, detached, true, history, tick))
                return Refuse("return to survivors refused");
            if (!general && ledger.Capture() != empty) return Refuse("ledger not empty after return");
            if (detached.PreviewBoundedCheckpoint(partialMapId, tick, true, ledger, general) != (delivery, history))
                return Refuse("checkpoint preview differs from the saved checkpoint");
            if (!RestorePartialWindow(record.Tail, tick, true, includeBoundary: true))
                return Refuse("partial window restore refused" + (partialWindowRefusal != null ? ": " + partialWindowRefusal : ""));
            engine.InstallPendingProjection(record.Projection);
            return true;
        }

        private static bool ValidRecoveryCommand(AffineCycleAdmission.MapKind kind, int? closeId,
            AffineCycleAdmission.PoweredLayout layout, int count, float target)
        {
            if (kind == AffineCycleAdmission.MapKind.EndpointFan)
                return layout.ValidEndpoint(count, target, closeId ?? 0);
            return layout.ValidStaged(count, target) && (kind == AffineCycleAdmission.MapKind.StagedFan ||
                kind == AffineCycleAdmission.MapKind.StoppedFan && target == 0);
        }

        private static int[] PendingDeviceIdentity(DuctNetwork graph, AffineCycleAdmission.MapKind kind,
            int? closeId)
        {
            if (kind == AffineCycleAdmission.MapKind.GeneralDuct)
            {
                // The graph history owns the physical rows and directed
                // paths. Bind the same ordered full device identity here.
                // This is storage eligibility only, not a solve certificate.
                if (graph == null || closeId.HasValue || !graph.GeneralBoundedHardware())
                    throw new InvalidDataException("Invalid general pending devices.");
                var general = new List<int> { (int)kind, 0, graph.Fans.Length, graph.Grilles.Length };
                foreach (var f in graph.Fans)
                {
                    general.Add(f.Hidden ? -f.Id : f.Id); general.Add(f.Cell); general.Add(f.DirX); general.Add(f.DirZ);
                }
                foreach (var g in graph.Grilles)
                {
                    general.Add(g.Hidden ? -g.Id : g.Id); general.Add(g.Port); general.Add(g.Duct);
                    general.Add(g.NormalX); general.Add(g.NormalZ);
                }
                // Maps without a cowl keep the earlier byte layout.
                if (graph.Skies.Length != 0)
                {
                    general.Add(graph.Skies.Length);
                    foreach (var s in graph.Skies) general.Add(s.Id);
                }
                return general.ToArray();
            }
            if ((kind != AffineCycleAdmission.MapKind.EndpointFan && kind != AffineCycleAdmission.MapKind.StagedFan &&
                kind != AffineCycleAdmission.MapKind.StoppedFan) || graph == null || graph.Grilles.Length != 4 || graph.Fans.Length != 1 ||
                graph.Skies.Length != 0 || (graph.ComponentCount != 1 &&
                    !(kind == AffineCycleAdmission.MapKind.StoppedFan && graph.StoppedComponentCount > 0)) ||
                (kind == AffineCycleAdmission.MapKind.EndpointFan) != closeId.HasValue)
                throw new InvalidDataException("Invalid pending devices.");
            var fan = graph.Fans[0];
            var words = new List<int> { (int)kind, closeId ?? 0, fan.Id, fan.Cell, fan.DirX, fan.DirZ };
            if (fan.Hidden) throw new InvalidDataException("Unexpected fan layer.");
            foreach (var g in graph.Grilles)
            {
                if (!g.Floor || g.Hidden) throw new InvalidDataException("Unexpected grille layer.");
                words.Add(g.Id); words.Add(g.Port); words.Add(g.Duct);
            }
            return words.ToArray();
        }

        private long EnvironmentByteLimit(DuctNetwork graph) =>
            260L + 12L * engine.Size + (NormalRecovery.Limit + 1L) * (64L + 36L * engine.Size) +
            NormalRecovery.Limit * (8L + 8L * ((long)(graph?.Fans.Length ?? 0) + (graph?.Grilles.Length ?? 0))) +
            8L + 16L * (graph?.Fans.Length ?? 0) + 20L * (graph?.Grilles.Length ?? 0) +
            (NormalRecovery.Limit + 1L) * (4L + 8L * (graph?.Skies.Length ?? 0)) +
            NormalRecovery.Limit * (4L + 12L * MaxShafts) + NormalRecovery.Limit * (4L + (long)MoverStepBytes * MaxJetSteps) +
            NormalRecovery.Limit * (4L + (long)VortexBytes * MaxVortices) + NormalRecovery.Limit * (4L + (long)BeamBytes * MaxBeams);

        // Footprints cannot overlap.
        private int MaxShafts => engine.Size / (LocalForcing.ShaftSize * LocalForcing.ShaftSize);

        private bool ValidShaft(ShaftForcing s) => s.X0 >= 0 && s.Z0 >= 0 &&
            s.X0 <= engine.Width - LocalForcing.ShaftSize && s.Z0 <= engine.Height - LocalForcing.ShaftSize &&
            IsFinite(s.Speed) && s.Speed >= 0f;

        // One jet submits 39 steps, or 39 for each tick while its exhaust
        // settings change.
        // A step of another mod's mover adds its exhaust flag.
        private const int MaxJetSteps = 1 << 16, JetStepBytes = 16 * sizeof(int), MoverStepBytes = JetStepBytes + sizeof(int);

        private bool ValidMover(AirMoverStep s, bool flagged) => s != null && (flagged || s.Settings.ConditionExhaust) && s.Settings.Valid &&
            (uint)s.Inlet < (uint)engine.Size && (uint)s.Outlet < (uint)engine.Size && s.Inlet != s.Outlet &&
            IsFinite(s.ElapsedTicks) && s.ElapsedTicks > 0f;

        private const int MaxVortices = 1024, VortexBytes = 11 * sizeof(float);

        private static bool ValidVortex(VortexForcing v)
        {
            foreach (float value in VortexValues(v)) if (!IsFinite(value)) return false;
            return v.Strength > 0f && v.CoreRadius >= 0f && v.RingRadius >= 0f && v.SinkRadius >= 0f;
        }

        private static float[] VortexValues(VortexForcing v) => new[] { v.X, v.Z, v.CoreRadius, v.RingRadius, v.SinkRadius,
            v.MaxWind, v.InflowPeak, v.InflowPeakRadius, v.OuterDropPa, v.Strength, v.Spin };

        private static VortexForcing ReadVortex(BinaryReader r) => new VortexForcing
        {
            X = r.ReadSingle(), Z = r.ReadSingle(), CoreRadius = r.ReadSingle(), RingRadius = r.ReadSingle(), SinkRadius = r.ReadSingle(),
            MaxWind = r.ReadSingle(), InflowPeak = r.ReadSingle(), InflowPeakRadius = r.ReadSingle(), OuterDropPa = r.ReadSingle(),
            Strength = r.ReadSingle(), Spin = r.ReadSingle()
        };

        private const int MaxBeams = 1024, BeamBytes = 8 * sizeof(float) + 2 * sizeof(int);

        private static bool ValidBeam(BeamForcing b)
        {
            foreach (float value in BeamValues(b)) if (!IsFinite(value)) return false;
            return b.CoreRadius >= 0f && b.BurnRadius >= 0f && b.AgeTicks >= 0 && b.OnsetTicks >= 0;
        }

        private static float[] BeamValues(BeamForcing b) => new[] { b.X, b.Z, b.CoreRadius, b.BurnRadius,
            b.CoreCelsius, b.EdgeCelsius, b.GroundCelsius, b.UpdraftWind };

        private static BeamForcing ReadBeam(BinaryReader r) => new BeamForcing
        {
            X = r.ReadSingle(), Z = r.ReadSingle(), CoreRadius = r.ReadSingle(), BurnRadius = r.ReadSingle(),
            CoreCelsius = r.ReadSingle(), EdgeCelsius = r.ReadSingle(), GroundCelsius = r.ReadSingle(), UpdraftWind = r.ReadSingle(),
            AgeTicks = r.ReadInt32(), OnsetTicks = r.ReadInt32()
        };

        private static void WriteMover(BinaryWriter w, AirMoverStep s, bool flagged)
        {
            var c = s.Settings;
            if (flagged) w.Write(c.ConditionExhaust ? 1 : 0);
            w.Write(s.Inlet); w.Write(s.Outlet);
            foreach (float value in new[] { s.ElapsedTicks, c.CubicMetresPerTick, c.AirColumnHeightMetres,
                c.InletDirection.x, c.InletDirection.y, c.OutletDirection.x, c.OutletDirection.y, c.MaxPressureRisePascals,
                c.ExhaustSpeed, c.ExhaustTemperatureFloor, c.ExhaustPressureRatio, c.InletPressureRatio,
                c.ExhaustOxygenPercent, c.WaterKgPerTick }) w.Write(value);
        }

        private static AirMoverStep ReadMover(BinaryReader r, bool flagged)
        {
            int exhaust = flagged ? r.ReadInt32() : 1;
            var s = ReadMoverStep(r);
            s.Settings.ConditionExhaust = exhaust == 1;
            return exhaust == 0 || exhaust == 1 ? s : null;
        }

        private static AirMoverStep ReadMoverStep(BinaryReader r) => new AirMoverStep
        {
            Inlet = r.ReadInt32(), Outlet = r.ReadInt32(), ElapsedTicks = r.ReadSingle(),
            Settings = new AtmosphereAirMoverSettings
            {
                CubicMetresPerTick = r.ReadSingle(), AirColumnHeightMetres = r.ReadSingle(),
                InletDirection = new Vector2 { x = r.ReadSingle(), y = r.ReadSingle() },
                OutletDirection = new Vector2 { x = r.ReadSingle(), y = r.ReadSingle() },
                MaxPressureRisePascals = r.ReadSingle(),
                ExhaustSpeed = r.ReadSingle(), ExhaustTemperatureFloor = r.ReadSingle(),
                ExhaustPressureRatio = r.ReadSingle(), InletPressureRatio = r.ReadSingle(),
                ExhaustOxygenPercent = r.ReadSingle(), WaterKgPerTick = r.ReadSingle()
            }
        };

        private byte[] PackEnvironment(NormalRecovery state, int tick, int activeCanopyTick, float[] canopy,
            LocalAtmosphereEngine.WallLeakPairs wall, DuctNetwork graph, AffineCycleAdmission.MapKind kind,
            int? closeId, byte[] offers, byte[] tail, byte[] graphHistory)
        {
            bool general = kind == AffineCycleAdmission.MapKind.GeneralDuct;
            if (state.Active || state.Inputs.Count != state.Environment.Count || state.Inputs.Any(c => c.Claimed) ||
                state.Inputs.Count > NormalRecovery.Limit || canopy?.Length != engine.Size ||
                general && state.LegacyDeviceEncoding) return null;
            // Queues without another mod's mover, a beam, a tornado, a jet or an open shaft keep the format older builds read.
            bool movers = state.Environment.Any(s => s.Movers.Any(m => m != null && !m.Settings.ConditionExhaust));
            bool beams = movers || state.Environment.Any(s => s.Beams.Length != 0);
            if (beams && (!general || state.Environment.Any(s => s.Beams.Length > MaxBeams || !s.Beams.All(ValidBeam)))) return null;
            bool tornado = beams || state.Environment.Any(s => s.Vortices.Length != 0);
            if (tornado && (!general || state.Environment.Any(s => s.Vortices.Length > MaxVortices || !s.Vortices.All(ValidVortex)))) return null;
            bool jets = tornado || state.Environment.Any(s => s.Movers.Length != 0);
            if (jets && (!general || state.Environment.Any(s => s.Movers.Length > MaxJetSteps || !s.Movers.All(m => ValidMover(m, movers))))) return null;
            bool shafts = jets || state.Environment.Any(s => s.Shafts.Length != 0);
            if (shafts && (!general || state.Environment.Any(s => s.Shafts.Length > MaxShafts || !s.Shafts.All(ValidShaft)))) return null;
            using (var stream = new MemoryStream())
            using (var w = new BinaryWriter(stream, PartialEncoding))
            {
                foreach (int value in new[] { movers ? MoverEnvironmentMagic : beams ? BeamEnvironmentMagic : tornado ? TornadoEnvironmentMagic : jets ? JetEnvironmentMagic : shafts ? ShaftEnvironmentMagic : general ? GeneralEnvironmentMagic :
                    state.LegacyDeviceEncoding ? EnvironmentMagic : DeviceEnvironmentMagic,
                    tick, state.Committed, state.Observed,
                    state.Launch, state.CompletedAt, state.Generation, activeCanopyTick, state.LastCanopy }) w.Write(value);
                foreach (var part in new[] { offers, tail, graphHistory }) w.Write(SHA256.HashData(part));
                foreach (int value in PendingDeviceIdentity(graph, kind, closeId)) w.Write(value);
                if (!engine.WritePendingProjection(w)) return null;
                foreach (float value in canopy) w.Write(value);
                LocalAtmosphereEngine.WallLeakPairs prior = null;
                void Table(LocalAtmosphereEngine.WallLeakPairs table)
                {
                    if (table == null) { w.Write(-1); prior = null; return; }
                    if (ReferenceEquals(prior, table)) { w.Write(-2); return; }
                    prior = table;
                    w.Write(table.Count);
                    for (int i = 0; i < table.Count; i++)
                    {
                        w.Write(table.A[i]); w.Write(table.B[i]);
                        w.Write(table.AirConductance[i]); w.Write(table.HeatConductance[i]);
                    }
                }
                Table(wall);
                var fanIds = graph.Fans.Select(f => f.Id).ToArray();
                var grilleIds = graph.Grilles.Select(g => g.Id).ToArray();
                var skyIds = graph.Skies.Select(s => s.Id).ToArray();
                using (var positions = state.Inputs.GetEnumerator())
                foreach (var s in state.Environment)
                {
                    if (!positions.MoveNext() || s.Commands == null ||
                        !s.Commands.MatchesDevices(fanIds, grilleIds, skyIds) ||
                        !general && !s.Layout.MatchesDevices(graph.Fans[0].Id, graph.Grilles[0].Id,
                        graph.Grilles[1].Id, graph.Grilles[2].Id, graph.Grilles[3].Id)) return null;
                    w.Write(positions.Current.End);
                    w.Write(s.Temperature); w.Write(s.Humidity); w.Write(s.Pressure); w.Write(s.Sun);
                    w.Write(s.Wind.x); w.Write(s.Wind.y);
                    w.Write(s.Skin.HasValue);
                    if (s.Skin.HasValue) w.Write(s.Skin.Value);
                    if (state.LegacyDeviceEncoding) { w.Write(s.FanAtCut); w.Write(s.Layout.OpenMask); }
                    else s.Commands.Write(w, fanIds, grilleIds, skyIds);
                    if (shafts)
                    {
                        w.Write(s.Shafts.Length);
                        foreach (var shaft in s.Shafts) { w.Write(shaft.X0); w.Write(shaft.Z0); w.Write(shaft.Speed); }
                    }
                    if (jets)
                    {
                        w.Write(s.Movers.Length);
                        foreach (var mover in s.Movers) WriteMover(w, mover, movers);
                    }
                    if (tornado)
                    {
                        w.Write(s.Vortices.Length);
                        foreach (var v in s.Vortices) foreach (float value in VortexValues(v)) w.Write(value);
                    }
                    if (beams)
                    {
                        w.Write(s.Beams.Length);
                        foreach (var b in s.Beams)
                        {
                            foreach (float value in BeamValues(b)) w.Write(value);
                            w.Write(b.AgeTicks); w.Write(b.OnsetTicks);
                        }
                    }
                    Table(s.Wall);
                    w.Write(s.Canopy != null);
                    if (s.Canopy != null)
                    {
                        if (s.Canopy.Length != engine.Size) return null;
                        foreach (float value in s.Canopy) w.Write(value);
                    }
                }
                return SealPayload(stream.ToArray());
            }
        }

        private sealed class PendingEnvironment
        {
            internal NormalRecovery State;
            internal AffineCycleAdmission.MapKind Kind;
            internal int? CloseId;
            internal byte[] Tail;
            internal (float[] wall, float[] heat) Projection;
            internal float[] Canopy;
            internal int CanopyTick;
            internal LocalAtmosphereEngine.WallLeakPairs Wall;
        }

        private PendingEnvironment ReadEnvironment(byte[] bytes, int tick, DuctNetwork graph,
            AffineCycleAdmission.MapKind kind, int? closeId, byte[] offers, byte[] tail, byte[] graphHistory, bool readOwner = false)
        {
            if (graph == null || bytes == null || bytes.Length <= DigestBytes || offers == null || tail == null || graphHistory == null ||
                bytes.Length > EnvironmentByteLimit(graph)) return null;
            int size = bytes.Length - DigestBytes;
            if (!SHA256.HashData(bytes.AsSpan(0, size)).AsSpan().SequenceEqual(bytes.AsSpan(size))) return null;
            try
            {
                using (var stream = new MemoryStream(bytes, 0, size, false))
                using (var r = new BinaryReader(stream, PartialEncoding))
                {
                    int magic = r.ReadInt32();
                    if ((magic != EnvironmentMagic && magic != DeviceEnvironmentMagic && magic != GeneralEnvironmentMagic &&
                        magic != ShaftEnvironmentMagic && magic != JetEnvironmentMagic && magic != TornadoEnvironmentMagic && magic != BeamEnvironmentMagic && magic != MoverEnvironmentMagic) ||
                        r.ReadInt32() != tick) return null;
                    var state = new NormalRecovery { Committed = r.ReadInt32(), Observed = r.ReadInt32(),
                        Launch = r.ReadInt32(), CompletedAt = r.ReadInt32(), Generation = r.ReadInt32(),
                        LegacyDeviceEncoding = magic == EnvironmentMagic };
                    int active = r.ReadInt32(), last = r.ReadInt32();
                    if (state.Committed <= 0 || state.Committed > state.Launch || state.Launch > state.CompletedAt ||
                        state.CompletedAt > tick || state.Observed > tick || !OpenWindowFits(state.Observed, tick) ||
                        active <= 0 || active > state.Committed || state.Committed - active >= PlantStatsRebuildIntervalTicks ||
                        (state.Committed - active) % PartialInterval != 0 || !FollowsObserved(tail, tick, state.Observed))
                        return null;
                    foreach (var part in new[] { offers, tail, graphHistory })
                        if (!r.ReadBytes(DigestBytes).SequenceEqual(SHA256.HashData(part))) return null;
                    if (readOwner)
                    {
                        long start = stream.Position;
                        kind = (AffineCycleAdmission.MapKind)r.ReadInt32();
                        int id = r.ReadInt32();
                        closeId = id == 0 ? (int?)null : id;
                        if (closeId.HasValue && (id < 1 || graph.Grilles.Count(g => g.Id == id) != 1)) return null;
                        stream.Position = start;
                    }
                    bool general = kind == AffineCycleAdmission.MapKind.GeneralDuct;
                    bool movers = magic == MoverEnvironmentMagic, beams = movers || magic == BeamEnvironmentMagic, tornado = beams || magic == TornadoEnvironmentMagic, jets = tornado || magic == JetEnvironmentMagic, shafts = jets || magic == ShaftEnvironmentMagic;
                    if (general != (magic == GeneralEnvironmentMagic || shafts)) return null;
                    foreach (int expected in PendingDeviceIdentity(graph, kind, closeId))
                        if (r.ReadInt32() != expected) return null;
                    var queue = ReadPendingOffers(offers, NormalRecovery.Limit, state.Committed, state.Observed, state.Generation);
                    if (queue == null) return null;
                    float Finite()
                    {
                        float value = r.ReadSingle();
                        if (!IsFinite(value)) throw new InvalidDataException();
                        return value;
                    }
                    bool Flag()
                    {
                        int value = r.ReadByte();
                        if (value > 1) throw new InvalidDataException();
                        return value == 1;
                    }
                    float[] Shade()
                    {
                        if (4L * engine.Size > size - stream.Position) throw new InvalidDataException();
                        var values = new float[engine.Size];
                        for (int i = 0; i < values.Length; i++)
                        {
                            float v = Finite();
                            if (v < 0 || v > 1) throw new InvalidDataException();
                            values[i] = v;
                        }
                        return values;
                    }
                    LocalAtmosphereEngine.WallLeakPairs prior = null;
                    var wallMask = engine.ObstacleMask;
                    LocalAtmosphereEngine.WallLeakPairs Table()
                    {
                        int n = r.ReadInt32();
                        if (n == -1) return prior = null;
                        if (n == -2 && prior != null) return prior;
                        if (n < 0 || n > 2L * engine.Size || 16L * n > size - stream.Position)
                            throw new InvalidDataException();
                        var table = new LocalAtmosphereEngine.WallLeakPairs {
                            Count = n, A = new int[n], B = new int[n], AirConductance = new float[n],
                            HeatConductance = new float[n] };
                        for (int i = 0; i < n; i++)
                        {
                            int a = r.ReadInt32(), b = r.ReadInt32();
                            float air = Finite(), heat = Finite();
                            if ((uint)a >= wallMask.Length || (uint)b >= wallMask.Length ||
                                !(wallMask[a] > 0f) || !(wallMask[b] > 0f) || b <= a || air < 0 || heat < 0 ||
                                air + heat <= 0 || OxygenBorder(a) || OxygenBorder(b) ||
                                i > 0 && (a < table.A[i-1] || a == table.A[i-1] && b <= table.B[i-1]))
                                throw new InvalidDataException();
                            int stride = a / engine.Width == b / engine.Width ? 1 : engine.Width;
                            if ((b - a) % stride != 0 || b - a < 2 * stride ||
                                b - a > (WallLeakBuilder.MaxWallCells + 1) * stride) throw new InvalidDataException();
                            for (int cell = a + stride; cell < b; cell += stride)
                                if (wallMask[cell] > 0) throw new InvalidDataException();
                            table.A[i] = a; table.B[i] = b;
                            table.AirConductance[i] = air; table.HeatConductance[i] = heat;
                        }
                        return prior = table;
                    }
                    var result = new PendingEnvironment { State = state, CanopyTick = active, Kind = kind, CloseId = closeId,
                        Projection = engine.ReadPendingProjection(r), Canopy = Shade(), Wall = Table() };
                    var ids = graph.Grilles.Select(g => g.Id).ToArray();
                    var fanIds = graph.Fans.Select(f => f.Id).ToArray();
                    var skyIds = graph.Skies.Select(s => s.Id).ToArray();
                    state.LastCanopy = active;
                    foreach (var cut in queue)
                    {
                        if (r.ReadInt32() != cut.End) return null;
                        var s = new RecoverySample { Temperature = Finite(), Humidity = Finite(),
                            Pressure = Finite(), Sun = Finite(), Wind = new Vector2 { x = Finite(), y = Finite() } };
                        if (Flag()) s.Skin = Finite();
                        if (state.LegacyDeviceEncoding)
                        {
                            float target = Finite();
                            int mask = r.ReadInt32();
                            if (mask <= 0 || mask > 15) return null;
                            s.Commands = new AffineCycleAdmission.PoweredLayout(graph.Fans[0].Id, ids, mask).ToDeviceCommands(target);
                        }
                        else s.Commands = AffineCycleAdmission.DeviceCommands.Read(r, fanIds, ids, skyIds);
                        if (shafts)
                        {
                            int n = r.ReadInt32();
                            if (n < 0 || n > MaxShafts) return null;
                            s.Shafts = new ShaftForcing[n];
                            for (int i = 0; i < n; i++)
                            {
                                s.Shafts[i] = new ShaftForcing { X0 = r.ReadInt32(), Z0 = r.ReadInt32(), Speed = Finite() };
                                if (!ValidShaft(s.Shafts[i])) return null;
                            }
                        }
                        if (jets)
                        {
                            int n = r.ReadInt32();
                            if (n < 0 || n > MaxJetSteps || (long)(movers ? MoverStepBytes : JetStepBytes) * n > size - stream.Position) return null;
                            s.Movers = new AirMoverStep[n];
                            for (int i = 0; i < n; i++)
                                if (!ValidMover(s.Movers[i] = ReadMover(r, movers), movers)) return null;
                        }
                        if (tornado)
                        {
                            int n = r.ReadInt32();
                            if (n < 0 || n > MaxVortices || (long)VortexBytes * n > size - stream.Position) return null;
                            s.Vortices = new VortexForcing[n];
                            for (int i = 0; i < n; i++)
                                if (!ValidVortex(s.Vortices[i] = ReadVortex(r))) return null;
                        }
                        if (beams)
                        {
                            int n = r.ReadInt32();
                            if (n < 0 || n > MaxBeams || (long)BeamBytes * n > size - stream.Position) return null;
                            s.Beams = new BeamForcing[n];
                            for (int i = 0; i < n; i++)
                                if (!ValidBeam(s.Beams[i] = ReadBeam(r))) return null;
                        }
                        int count = ids.Count(id => s.Commands.OpeningFor(id) > 0);
                        if (!s.Commands.MatchesDevices(fanIds, ids, skyIds) ||
                            !general && !ValidRecoveryCommand(kind, closeId, s.Layout, count, s.FanAtCut)) return null;
#if RW17
                        if (PendingVents)
                        {
                            foreach (var command in ventHistory.Changes)
                            {
                                if (command.After != cut.End - PartialInterval) continue;
                                if (wallMask == engine.ObstacleMask) wallMask = (float[])wallMask.Clone();
                                var edifice = map.edificeGrid.InnerArray[command.Cell];
                                wallMask[command.Cell] = command.Limit > 0 || (edifice?.thingIDNumber != command.Id &&
                                    MapObstacleMaskBuilder.AirCanMoveThrough(edifice)) ? 1f : 0f;
                                prior = null;
                            }
                        }
#endif
                        s.Wall = Table();
                        if (Flag() != (cut.End - state.LastCanopy >= PlantStatsRebuildIntervalTicks)) return null;
                        if (cut.End - state.LastCanopy >= PlantStatsRebuildIntervalTicks)
                        {
                            s.Canopy = Shade();
                            state.LastCanopy = cut.End;
                        }
                        state.Environment.Enqueue(s);
                        state.Inputs.Enqueue(cut);
                    }
                    return stream.Position == size && state.LastCanopy == last ? result : null;
                }
            }
            catch (Exception error) when (error is IOException || error is InvalidDataException ||
                error is ArgumentException || error is InvalidOperationException) { return null; }
        }
    }
}
#endif
