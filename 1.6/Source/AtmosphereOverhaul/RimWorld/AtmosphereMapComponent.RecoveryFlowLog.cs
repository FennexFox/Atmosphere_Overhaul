#if AO_B10_RECOVERY || AO_PRESSURE_DIAG
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using AtmosphereOverhaul.Simulation;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private RecoveryFlowLog recoveryFlowLog;
#if !AO_B10_RECOVERY
        // TR-0005 Legacy comparison build (-p:PressureDiag=true): the same
        // samples after each Legacy synchronization. No behavior change.
        partial void NoteRecoveryFlow();
        private const string FlowOwner = "Legacy";
#else
        private const string FlowOwner = "Recovery";
#endif

        partial void NoteRecoveryFlow()
        {
            try
            {
                DuctNetwork net = ductNetwork;
                if (net == null || engine == null || net.GrilleQ == null) return;
                var grilles = net.Grilles;
                var ids = new int[grilles.Length];
                for (int g = 0; g < ids.Length; g++) ids[g] = grilles[g].Id;
                float[] t = engine.Temperature.Read, vx = engine.VelocityX.Read, vz = engine.VelocityZ.Read;
                int width = engine.Width;
                var c = CultureInfo.InvariantCulture;
                string Port(int g)
                {
                    var s = grilles[g];
                    int cell = s.Floor ? s.Port : s.Port - s.NormalZ * width - s.NormalX;
                    if ((uint)cell >= (uint)t.Length) return "port n/a";
                    float speed = (float)Math.Sqrt(vx[cell] * vx[cell] + vz[cell] * vz[cell]);
                    return string.Format(c, "{0} {1} T={2:0.0} p={3:0} wind={4:0.00} open={5}",
                        s.Floor ? "floor" : "wall", cell, t[cell], engine.StoredPressureAt(cell), speed, net.GrilleIsOpen(g) ? 1 : 0);
                }
                NoteDoorChanges();
#if AO_B10_RECOVERY
                string unguarded = UnguardedWatch(net);
#else
                const string unguarded = "";
#endif
                string Extra()
                {
                    var text = new StringBuilder("fans");
                    for (int f = 0; f < net.Fans.Length; f++)
                    {
                        Thing fan = ductFanComps != null && f < ductFanComps.Length ? ductFanComps[f]?.parent : null;
                        var flick = fan?.TryGetComp<CompFlickable>();
                        var power = fan?.TryGetComp<CompPowerTrader>();
                        text.AppendFormat(c, " f{0} speed={1:0.##} switch={2} power={3};", net.Fans[f].Id, net.FanSpeed[f],
                            flick == null ? "n/a" : flick.SwitchIsOn ? "on" : "off", power == null ? "n/a" : power.PowerOn ? "on" : "off");
                    }
                    if (net.Fans.Length == 0) text.Append(" none;");
                    text.Append(" pressure top");
                    foreach (var (cell, pa) in TopPressure(3))
                        text.AppendFormat(c, " ({0},{1}) {2:0}Pa T={3:0.0} wind={4:0.00};", cell % width, cell / width, pa, t[cell],
                            Math.Sqrt(vx[cell] * vx[cell] + vz[cell] * vz[cell]));
                    text.Append(unguarded);
                    text.Append(" doors ").Append(doorEvents.Length == 0 ? "no change" : doorEvents.ToString().TrimEnd(';', ' '));
                    doorEvents.Clear();
                    return text.ToString();
                }
                string lines = (recoveryFlowLog ?? (recoveryFlowLog = new RecoveryFlowLog())).Note(CurrentGameTick, ids, net.GrilleQ, Port, Extra);
                if (lines != null)
                    foreach (string line in lines.Split('\n'))
                        Log.Message($"[AtmosphereOverhaul] {FlowOwner} map {map.uniqueID} " + line);
                if (roomSampleCalls++ % RecoveryFlowLog.SampleCuts == 0)
                    Log.Message($"[AtmosphereOverhaul] {FlowOwner} map {map.uniqueID} " + RoomsLine(net, t));
            }
            catch (Exception e)
            {
                Log.WarningOnce("[AtmosphereOverhaul] Recovery flow diagnostics failed: " + e.Message, 0x7A0F105);
            }
        }

#if AO_B10_RECOVERY
        // TR-0007a: pressure outside the screened duct-coupled domain is not a
        // quarantine reason. Report its peak in each sample and warn once per
        // excursion above the envelope. Read-only.
        private bool unguardedOverLimit;
        private string UnguardedWatch(DuctNetwork net)
        {
            var c = CultureInfo.InvariantCulture;
            // Like the other samples: no engine lock, so a running cut is never stalled.
            int cell = engine.UnguardedPressurePeak(net, out double pa);
            if (cell < 0) return " unguarded n/a;";
            int width = engine.Width;
            var at = new IntVec3(cell % width, 0, cell / width);
            Room room = at.InBounds(map) ? at.GetRoom(map) : null;
            string where = string.Format(c, "({0},{1}) room {2}", at.x, at.z, room == null ? "n/a" : room.ID.ToString(c));
            bool over = Math.Abs(pa) > GuardedPortBlock.MaxPa;
            if (over && !unguardedOverLimit)
                Log.Warning(string.Format(c, "[AtmosphereOverhaul] Recovery map {0} at {1}: pressure {2:0} Pa at {3} is above the {4:0} Pa envelope outside the duct-coupled domain; not a quarantine reason (TR-0007a).",
                    map.uniqueID, CurrentGameTick, pa, where, GuardedPortBlock.MaxPa));
            unguardedOverLimit = over;
            return string.Format(c, " unguarded max|p|={0:0}Pa at {1};", pa, where);
        }
#endif

        // TR-0006: one line per sample with every roofed, map-edge-free room of
        // at most RoomSampleMaxCells cells that holds no grille port. Keyed by
        // the room's lowest cell (x,z) so Legacy and Recovery runs match even
        // if room ids differ. Same format in both builds. Read-only.
        private const int RoomSampleMaxCells = 400;
        private int roomSampleCalls;
        private string RoomsLine(DuctNetwork net, float[] t)
        {
            var c = CultureInfo.InvariantCulture;
            int width = engine.Width;
            var portRooms = new HashSet<Room>();
            foreach (var g in net.Grilles)
                foreach (int cell in new[] { g.Port, g.Floor ? g.Port : g.Port - g.NormalZ * width - g.NormalX })
                {
                    var at = new IntVec3(cell % width, 0, cell / width);
                    var room = at.InBounds(map) ? at.GetRoom(map) : null;
                    if (room != null) portRooms.Add(room);
                }
            var text = new StringBuilder("rooms at ").Append(CurrentGameTick.ToString(c)).Append(':');
            var rooms = new List<(int key, string line)>();
            foreach (Room room in map.regionGrid.AllRooms)
            {
                if (room == null || room.TouchesMapEdge || room.OpenRoofCount != 0 || room.CellCount > RoomSampleMaxCells
                    || portRooms.Contains(room)) continue;
                int key = int.MaxValue, n = 0;
                double tSum = 0; float pMin = float.MaxValue, pMax = float.MinValue;
                foreach (IntVec3 cell in room.Cells)
                {
                    int i = cell.z * width + cell.x;
                    if ((uint)i >= (uint)t.Length || engine.ObstacleMask[i] <= 0f) continue;
                    key = Math.Min(key, i);
                    float pa = engine.StoredPressureAt(i);
                    pMin = Math.Min(pMin, pa); pMax = Math.Max(pMax, pa); tSum += t[i]; n++;
                }
                if (n == 0) continue;
                rooms.Add((key, string.Format(c, " ({0},{1}) n{2} T{3:0.0} p{4:0}/{5:0};", key % width, key / width, n, tSum / n, pMin, pMax)));
            }
            rooms.Sort((a, b) => a.key.CompareTo(b.key));
            foreach (var r in rooms) text.Append(r.line);
            return text.ToString();
        }

        private (int cell, float pa)[] TopPressure(int count)
        {
            var top = new (int cell, float pa)[count];
            for (int i = 0; i < count; i++) top[i] = (-1, -1f);
            for (int i = 0; i < engine.Size; i++)
            {
                float pa = engine.StoredPressureAt(i);
                float abs = Math.Abs(pa);
                if (!(abs > Math.Abs(top[count - 1].pa)) && top[count - 1].cell >= 0) continue;
                int k = count - 1;
                while (k > 0 && (top[k - 1].cell < 0 || abs > Math.Abs(top[k - 1].pa))) { top[k] = top[k - 1]; k--; }
                top[k] = (i, pa);
            }
            return Array.FindAll(top, e => e.cell >= 0);
        }

        // Door state per settled cut; short openings between cuts are missed.
        private Dictionary<int, bool> doorOpen;
        private readonly StringBuilder doorEvents = new StringBuilder();
        private void NoteDoorChanges()
        {
            var now = new Dictionary<int, bool>();
            foreach (Building b in map.listerBuildings.allBuildingsColonist)
                if (b is Building_Door door) now[door.thingIDNumber] = door.Open;
            if (doorOpen != null)
                foreach (var pair in now)
                    if (doorOpen.TryGetValue(pair.Key, out bool was) && was != pair.Value)
                    {
                        Thing d = map.listerBuildings.allBuildingsColonist.Find(x => x.thingIDNumber == pair.Key);
                        doorEvents.AppendFormat(CultureInfo.InvariantCulture, "{0}@({1},{2}) {3} at {4}; ", pair.Key,
                            d?.Position.x, d?.Position.z, pair.Value ? "open" : "closed", CurrentGameTick);
                        if (doorEvents.Length > 2000) { doorEvents.Append("..."); break; }
                    }
            doorOpen = now;
        }

#if AO_B10_RECOVERY
        partial void NoteRecoveryOrigin(string origin)
        {
            recoveryFlowLog = null;
            doorOpen = null;
            doorEvents.Clear();
            Log.Message($"[AtmosphereOverhaul] Recovery map {map.uniqueID} at {CurrentGameTick}: {origin}.");
        }
#endif
    }
}
#endif
