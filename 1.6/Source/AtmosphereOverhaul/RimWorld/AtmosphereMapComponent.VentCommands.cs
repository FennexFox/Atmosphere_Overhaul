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
                    vent.parent.Map != map || masksDirty || ordinaryCycleFailure != null)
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

        private Dictionary<int, CompAirVent> LiveVents(RecoveryVentHistory history)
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
            foreach (var e in history.Changes)
            {
                Validate(e.Id, e.Cell, e.X, e.Limit);
                last[e.Id] = e.Limit;
            }
            foreach (var pair in last)
            {
                var vent = owners[pair.Key];
                if ((vent.IsOpen ? vent.SpeedLimit : 0f) != pair.Value)
                    throw new InvalidOperationException("Changed live vent command.");
            }
            return owners;
        }

        private float ServedLimit(int cell, bool x)
        {
            var vents = engine.Vents;
            int index = vents == null ? -1 : Array.IndexOf(vents.Cell, cell);
            if (index < 0) return 0;
            if (vents.AxisX[index] != x) throw new InvalidOperationException("Changed vent axis.");
            return vents.Limit[index];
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
            LiveVents(snapshot);
            return snapshot.Wrap(interval, engine.Size, tick, recovery.Committed, recovery.Observed);
        }

        // Select the served mask *before* reconciliation or ambient seeding.
        // The live CompAirVent retains the newest player command.
        private void PrepareSavedVents()
        {
            if (!PendingVents && ventHistory.Open.Count == 0) return;
            LiveVents(ventHistory);
            var limits = new Dictionary<int, float>();
            foreach (var command in ventHistory.Changes) limits[command.Id] = 0f;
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
