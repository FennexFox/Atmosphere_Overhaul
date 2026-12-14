#if AO_B10_RECOVERY
using System;
using System.Collections.Generic;
using System.Linq;
using AtmosphereOverhaul.Buildings;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private RecoveryVentHistory ventHistory;
        private LocalAtmosphereEngine.WallLeakPairs projectedVentWall;
        private bool PendingVents => ventHistory != null && ventHistory.Changes.Count != 0;

        // Observed is the last sealed end. A signal *after* sealing that
        // end on this same game tick belongs to the following interval.
        internal bool RecordRecoveryVent(CompAirVent vent)
        {
            if (recovery == null || recoveryVentRefresh) return false;
            try
            {
                if (recovery.MainThread != Environment.CurrentManagedThreadId || !vent.parent.Spawned ||
                    vent.parent.Map != map || ordinaryCycleFailure != null)
                    throw new InvalidOperationException("Unowned vent command.");
                if (ventHistory == null) ventHistory = new RecoveryVentHistory();
                var parent = vent.parent;
                int cell = map.cellIndices.CellToIndex(parent.Position);
                float limit = vent.IsOpen ? vent.SpeedLimit : 0f;
                ventHistory.Record(CurrentGameTick, recovery.Observed, parent.thingIDNumber, cell,
                    parent.Rotation.FacingCell.x != 0, limit);
                projectedVentWall = null;
            }
            catch (Exception failure) { LatchOrdinaryCycleFailure(failure); }
            return true;
        }

        // A vanilla single-cell door has binary air passability. Do not
        // project custom barriers or ignore arbitrary invalidations.
        private bool OrdinaryDoor(global::RimWorld.Building_Door door, int cell)
        {
            return (uint)cell < map.edificeGrid.InnerArray.Length && door != null &&
                door.GetType() == typeof(global::RimWorld.Building_Door) &&
                door.Spawned && door.Map == map && door.def.size.x == 1 && door.def.size.z == 1 &&
                door.def.Fillage == FillCategory.Full && !door.def.HasComp(typeof(CompAirVent)) &&
                !BuildingAtmosphereExtension.For(door.def).airPassable && map.edificeGrid.InnerArray[cell] == door &&
                map.cellIndices.CellToIndex(door.Position) == cell &&
                MapObstacleMaskBuilder.AirCanMoveThrough(door) == door.Open;
        }

        internal bool RecordRecoveryDoor(global::RimWorld.Building_Door door, bool before)
        {
            if (recovery == null || recoveryVentRefresh) return false;
            try
            {
                if (recovery.MainThread != Environment.CurrentManagedThreadId || ordinaryCycleFailure != null)
                    return false;
                int cell = map.cellIndices.CellToIndex(door.Position);
                if (!OrdinaryDoor(door, cell)) return false;
                if (door.Open == before) return true;
                // A newly placed door can open before construction reaches the
                // engine. Its unobserved initial state has no served baseline.
                if (masksDirty && engine.ObstacleMask[cell] != (before ? 1f : 0f) &&
                    (!PendingVents || !ventHistory.Changes.Any(e => e.Cell == cell)))
                    return false;
                if (ventHistory == null) ventHistory = new RecoveryVentHistory();
                ventHistory.Record(CurrentGameTick, recovery.Observed, door.thingIDNumber, cell,
                    false, door.Open ? 1f : 0f, before);
                projectedVentWall = null;
            }
            catch (Exception failure) { LatchOrdinaryCycleFailure(failure); }
            return true;
        }

        private void ValidateLiveOpenings(RecoveryVentHistory history, bool loading = false)
        {
            var owners = MapObstacleMaskBuilder.AllVentCandidates(map)
                .ToDictionary(b => b.thingIDNumber, b => b.GetComp<CompAirVent>());
            void Validate(int id, int cell, bool x, float limit)
            {
                if (!owners.TryGetValue(id, out var vent) || vent == null || !vent.parent.Spawned ||
                    vent.parent.Map != map || map.cellIndices.CellToIndex(vent.parent.Position) != cell ||
                    (vent.parent.Rotation.FacingCell.x != 0) != x || !IsFinite(limit) ||
                    limit < 0 || limit > vent.MaxSpeedLimit)
                    throw new InvalidOperationException("Replaced vent receiver.");
            }
            var last = new Dictionary<int, float>();
            foreach (var s in history.Open)
            {
                Validate(s.Id, s.Cell, s.X, s.Limit);
                last.Add(s.Id, s.Limit);
            }
            var doors = new Dictionary<int, (global::RimWorld.Building_Door door, bool open)>();
            foreach (var e in history.Changes)
            {
                if (e.DoorBefore.HasValue)
                {
                    var door = map.edificeGrid.InnerArray[e.Cell] as global::RimWorld.Building_Door;
                    if (!OrdinaryDoor(door, e.Cell) || door.thingIDNumber != e.Id ||
                        (!loading && !doors.ContainsKey(e.Id) &&
                            engine.ObstacleMask[e.Cell] != (e.DoorBefore.Value ? 1f : 0f)))
                        throw new InvalidOperationException("Changed recovery door owner or baseline.");
                    doors[e.Id] = (door, e.Limit > 0f);
                    continue;
                }
                Validate(e.Id, e.Cell, e.X, e.Limit);
                last[e.Id] = e.Limit;
            }
            foreach (var pair in last)
            {
                var vent = owners[pair.Key];
                if ((vent.IsOpen ? vent.SpeedLimit : 0f) != pair.Value)
                    throw new InvalidOperationException("Changed live vent command.");
            }
            foreach (var pair in doors.Values)
                if (pair.door.Open != pair.open)
                    throw new InvalidOperationException("Changed live door command.");
        }

        private float ServedLimit(int cell, bool x)
        {
            var vents = engine.Vents;
            int index = vents == null ? -1 : Array.IndexOf(vents.Cell, cell);
            if (index < 0) return 0;
            if (vents.AxisX[index] != x) throw new InvalidOperationException("Changed vent axis.");
            return vents.Limit[index];
        }

        // At a real map refresh an empty former door cell has no command
        // recipient. Never attach that history to a replacement or a vent.
        private bool ForgetRemovedDoors()
        {
            return masksDirty && PendingVents && ventHistory.Changes.RemoveAll(e =>
                e.DoorBefore.HasValue && map.edificeGrid.InnerArray[e.Cell] == null) != 0;
        }

        // Rebuilding for another building must not apply a newer door or
        // vent command before the interval that owns it.
        private Dictionary<int, float> ServedOpeningLimits()
        {
            if (!PendingVents) return null;
            ValidateLiveOpenings(ventHistory);
            var limits = new Dictionary<int, float>();
            foreach (var command in ventHistory.Changes)
                if (!limits.ContainsKey(command.Id))
                    limits.Add(command.Id, command.DoorBefore.HasValue
                        ? engine.ObstacleMask[command.Cell] : ServedLimit(command.Cell, command.X));
            return limits;
        }

        // Only edits allocate a projected mask. Older sealed wall tables
        // remain immutable even while the live vent has a newer command.
        private LocalAtmosphereEngine.WallLeakPairs WallAtCut()
        {
            if (!PendingVents) return engine.WallLeak;
            if (projectedVentWall == null)
            {
                var mask = MapObstacleMaskBuilder.PreviewRecoveryMask(map);
                projectedVentWall = WallLeakBuilder.Build(map, engine, mask);
            }
            return projectedVentWall;
        }

        private string WithVentHistory(string interval, int tick)
        {
            var v = engine.Vents;
            if (v == null && !PendingVents) return interval;
            var snapshot = new RecoveryVentHistory();
            if (PendingVents) snapshot.Changes.AddRange(ventHistory.Changes);
            if (v != null)
            {
                var owners = MapObstacleMaskBuilder.AllVentCandidates(map)
                    .ToLookup(b => map.cellIndices.CellToIndex(b.Position));
                for (int i = 0; i < v.Count; i++)
                {
                    var owner = owners[v.Cell[i]].Single();
                    snapshot.Open.Add((owner.thingIDNumber, v.Cell[i], v.AxisX[i], v.Limit[i],
                        v.Conductance[2*i], v.Conductance[2*i+1]));
                }
            }
            ValidateLiveOpenings(snapshot);
            return snapshot.Wrap(interval, engine.Size, tick, recovery.Committed, recovery.Observed);
        }

        // Select the served mask *before* reconciliation or ambient seeding.
        // The live CompAirVent retains the newest player command.
        private void PrepareSavedVents()
        {
            if (!PendingVents && ventHistory.Open.Count == 0) return;
            ValidateLiveOpenings(ventHistory, loading: true);
            var limits = new Dictionary<int, float>();
            foreach (var command in ventHistory.Changes)
                limits.TryAdd(command.Id, command.DoorBefore == true ? 1f : 0f);
            foreach (var open in ventHistory.Open) limits[open.Id] = open.Limit;
            maskBuilder.ServedVents = limits;
        }

        private void RestoreSavedVents()
        {
            var v = engine.Vents;
            // Bare R2 never carried live conductance. Do not silently
            // substitute a new .01 for an unknown evolved pressure face.
            if ((v?.Count ?? 0) != ventHistory.Open.Count)
                throw new InvalidOperationException("Incomplete served vent history.");
            foreach (var s in ventHistory.Open)
            {
                int i = Array.IndexOf(v.Cell, s.Cell);
                if (i < 0 || v.Limit[i] != s.Limit || v.AxisX[i] != s.X)
                    throw new InvalidOperationException("Changed served vent.");
                v.Conductance[2*i] = s.Left;
                v.Conductance[2*i+1] = s.Right;
            }
            ventHistory.Open.Clear();
        }
    }
}
#endif
