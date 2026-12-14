#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using RimWorld;
using Verse;
using AtmosphereOverhaul.Debugging;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {

        private struct PlayDamageBuilding
        {
            internal Building Thing;
            internal int Cell, ThingId, InitialHp, Hp;
            internal string DefName;
            internal bool Spawned, Destroyed, Door, DoorOpen;
        }

        private struct PlayDamageRoof
        {
            internal int Cell;
            internal RoofDef Roof;
            internal string DefName;
        }

        private struct PlayDamageTick
        {
            internal int Tick, Buildings, LiveBuildings, DestroyedBuildings;
            internal int BuildingChanges, DestructionChanges, DoorChanges;
            internal long Hp, HpLost;
            internal int BuildingProbeCount, RoofProbeCount, ConstructedRoofs, RoofChanges;
            internal float BuildingLoadMax, BuildingLoadMean, RoofRiskMax, RoofRiskMean;
        }

        private struct PlayDamageChange
        {
            internal int Tick, Cell, ThingId, OldHp, NewHp;
            internal byte Kind, OldSpawned, NewSpawned, OldDestroyed, NewDestroyed, OldDoorOpen, NewDoorOpen;
            internal string DefName, OldRoof, NewRoof;
        }

        private PlayDamageBuilding[] playDamageBuildings;
        private PlayDamageRoof[] playDamageRoofs;
        private PlayDamageTick[] playDamageTicks;
        private PlayDamageChange[] playDamageChanges;
        private int playDamageTickCount, playDamageChangeCount, playDamageDroppedChanges;
        private int playDamageStartTick, playDamageLastTick;
        private string playDamageFixture;
        private int playDamageGeometry, playDamageOriginX, playDamageOriginZ;
        private bool playDamageActive;

        // Called at the first frame-clock launch. This only reads the fixture and map.
        private void BeginPlayDamage()
        {
            ClearPlayDamage();
            RegressionRun run = regressionRun;
            RegressionFixture fixture = autoFixture;
            if (run == null || !run.FrameClock || fixture == null || map == null || Find.TickManager == null
                || fixtureScenario != "Default"
                || !((fixture.Name == "B" && fixture.GeometryVersion == 4)
                    || (fixture.IndependentLayout && fixture.GeometryVersion == 5))
                || !fixture.Partitioned)
                return;

            // Include delayed updates up to the isolated run's wall timeout at Normal.
            playDamageTicks = new PlayDamageTick[run.Service!=null ? 20480 : run.Coast ? 16384 : 2048];
            playDamageChanges = new PlayDamageChange[4096];
            playDamageFixture = fixture.Name;
            playDamageGeometry = fixture.GeometryVersion;
            playDamageOriginX = fixtureOrigin.x;
            playDamageOriginZ = fixtureOrigin.z;
            playDamageStartTick = Find.TickManager.TicksGame;
            playDamageLastTick = playDamageStartTick;

            var buildings = new List<PlayDamageBuilding>();
            var thingIds = new HashSet<int>();
            foreach (RegressionFixture.Cell c in fixture.Footprint())
            {
                IntVec3 cell = new IntVec3(fixtureOrigin.x + c.X, 0, fixtureOrigin.z + c.Z);
                List<Thing> things = cell.GetThingList(map);
                for (int i = 0; i < things.Count; i++)
                {
                    Building building = things[i] as Building;
                    if (building == null || !building.def.useHitPoints || !thingIds.Add(building.thingIDNumber)) continue;
                    if (building.def.building != null && building.def.building.isNaturalRock) continue;
                    bool door = building is Building_Door;
                    buildings.Add(new PlayDamageBuilding
                    {
                        Thing = building,
                        Cell = map.cellIndices.CellToIndex(building.Position),
                        ThingId = building.thingIDNumber,
                        InitialHp = building.Destroyed ? 0 : building.HitPoints,
                        Hp = building.Destroyed ? 0 : building.HitPoints,
                        DefName = building.def.defName,
                        Spawned = building.Spawned,
                        Destroyed = building.Destroyed,
                        Door = door,
                        DoorOpen = door && ((Building_Door)building).Open
                    });
                }
            }
            playDamageBuildings = buildings.ToArray();

            var roofs = new List<PlayDamageRoof>();
            var roofCells = new HashSet<int>();
            foreach (RegressionFixture.Cell c in fixture.Air)
                AddPlayDamageRoof(fixtureOrigin.x + c.X, fixtureOrigin.z + c.Z, roofCells, roofs);
            foreach (RegressionFixture.Cell c in fixture.Walls)
                AddPlayDamageRoof(fixtureOrigin.x + c.X, fixtureOrigin.z + c.Z, roofCells, roofs);
            playDamageRoofs = roofs.ToArray();

            playDamageActive = true;
            for (int i = 0; i < playDamageBuildings.Length; i++)
                AppendPlayDamageChange(new PlayDamageChange
                {
                    Tick = playDamageStartTick,
                    Cell = playDamageBuildings[i].Cell,
                    ThingId = playDamageBuildings[i].ThingId,
                    OldHp = -1,
                    NewHp = playDamageBuildings[i].Hp,
                    Kind = 0,
                    OldSpawned = byte.MaxValue,
                    NewSpawned = playDamageBuildings[i].Spawned ? (byte)1 : (byte)0,
                    OldDestroyed = byte.MaxValue,
                    NewDestroyed = playDamageBuildings[i].Destroyed ? (byte)1 : (byte)0,
                    OldDoorOpen = byte.MaxValue,
                    NewDoorOpen = playDamageBuildings[i].Door ? (playDamageBuildings[i].DoorOpen ? (byte)1 : (byte)0) : byte.MaxValue,
                    DefName = playDamageBuildings[i].DefName
                });
            for (int i = 0; i < playDamageRoofs.Length; i++)
                AppendPlayDamageChange(new PlayDamageChange
                {
                    Tick = playDamageStartTick,
                    Cell = playDamageRoofs[i].Cell,
                    OldHp = -1,
                    NewHp = -1,
                    Kind = 1,
                    OldSpawned = byte.MaxValue,
                    NewSpawned = byte.MaxValue,
                    OldDestroyed = byte.MaxValue,
                    NewDestroyed = byte.MaxValue,
                    OldDoorOpen = byte.MaxValue,
                    NewDoorOpen = byte.MaxValue,
                    OldRoof = "",
                    NewRoof = playDamageRoofs[i].DefName
                });
        }

        private void AddPlayDamageRoof(int x, int z, HashSet<int> seen, List<PlayDamageRoof> roofs)
        {
            if ((uint)x >= (uint)map.Size.x || (uint)z >= (uint)map.Size.z) return;
            int cell = map.cellIndices.CellToIndex(new IntVec3(x, 0, z));
            if (!seen.Add(cell)) return;
            RoofDef roof = map.roofGrid.RoofAt(cell);
            if (roof == null || roof.isNatural) return;
            roofs.Add(new PlayDamageRoof { Cell = cell, Roof = roof, DefName = roof.defName });
        }

        // Called immediately after WindTransport.Tick. No collection growth or formatting occurs here.
        private void ObservePlayDamage()
        {
            if (!playDamageActive || regressionRun == null || !regressionRun.FrameClock || map == null || Find.TickManager == null) return;
            int tick = Find.TickManager.TicksGame;
            if (tick == playDamageLastTick) return;
            playDamageLastTick = tick;

            int changedBuildings = 0, destroyedChanges = 0, doorChanges = 0;
            int liveBuildings = 0, destroyedBuildings = 0;
            long hp = 0;
            long hpLoss = 0;
            int interval = Math.Max(1, settings.WindDamageCheckIntervalTicks);
            float wallLoadSum = 0f, wallLoadMax = 0f;
            int wallLoadCount = 0;
            for (int i = 0; i < playDamageBuildings.Length; i++)
            {
                PlayDamageBuilding state = playDamageBuildings[i];
                Building building = state.Thing;
                bool spawned = building.Spawned;
                bool destroyed = building.Destroyed;
                int nextHp = destroyed ? 0 : building.HitPoints;
                bool doorOpen = state.Door && ((Building_Door)building).Open;
                if (spawned) liveBuildings++;
                if (destroyed) destroyedBuildings++;
                hp += nextHp;
                hpLoss += Math.Max(0, state.InitialHp - nextHp);

                byte mask = 0;
                if (nextHp != state.Hp) mask |= 1;
                if (spawned != state.Spawned) mask |= 2;
                if (destroyed != state.Destroyed) mask |= 4;
                if (state.Door && doorOpen != state.DoorOpen) mask |= 8;
                if (mask != 0)
                {
                    changedBuildings++;
                    if ((mask & 4) != 0) destroyedChanges++;
                    if ((mask & 8) != 0) doorChanges++;
                    AppendPlayDamageChange(new PlayDamageChange
                    {
                        Tick = tick,
                        Cell = state.Cell,
                        ThingId = state.ThingId,
                        OldHp = state.Hp,
                        NewHp = nextHp,
                        Kind = 2,
                        OldSpawned = state.Spawned ? (byte)1 : (byte)0,
                        NewSpawned = spawned ? (byte)1 : (byte)0,
                        OldDestroyed = state.Destroyed ? (byte)1 : (byte)0,
                        NewDestroyed = destroyed ? (byte)1 : (byte)0,
                        OldDoorOpen = state.Door ? (state.DoorOpen ? (byte)1 : (byte)0) : byte.MaxValue,
                        NewDoorOpen = state.Door ? (doorOpen ? (byte)1 : (byte)0) : byte.MaxValue,
                        DefName = state.DefName
                    });
                    state.Hp = nextHp;
                    state.Spawned = spawned;
                    state.Destroyed = destroyed;
                    state.DoorOpen = doorOpen;
                    playDamageBuildings[i] = state;
                }

                float load = windLoad.LoadAt(state.Cell, tick, interval);
                if (IsFinite(load) && load >= 0f)
                {
                    wallLoadCount++;
                    wallLoadSum += load;
                    if (load > wallLoadMax) wallLoadMax = load;
                }
            }

            int roofChanges = 0, constructedRoofs = 0, roofRiskCount = 0;
            float roofRiskSum = 0f, roofRiskMax = 0f;
            for (int i = 0; i < playDamageRoofs.Length; i++)
            {
                PlayDamageRoof state = playDamageRoofs[i];
                RoofDef current = map.roofGrid.RoofAt(state.Cell);
                if (current != null && !current.isNatural) constructedRoofs++;
                if (!ReferenceEquals(current, state.Roof))
                {
                    roofChanges++;
                    AppendPlayDamageChange(new PlayDamageChange
                    {
                        Tick = tick,
                        Cell = state.Cell,
                        OldHp = -1,
                        NewHp = -1,
                        Kind = 3,
                        OldSpawned = byte.MaxValue,
                        NewSpawned = byte.MaxValue,
                        OldDestroyed = byte.MaxValue,
                        NewDestroyed = byte.MaxValue,
                        OldDoorOpen = byte.MaxValue,
                        NewDoorOpen = byte.MaxValue,
                        OldRoof = state.DefName,
                        NewRoof = current == null ? "" : current.defName
                    });
                    state.Roof = current;
                    state.DefName = current == null ? "" : current.defName;
                    playDamageRoofs[i] = state;
                }

                float risk = windRoofs.RiskAt(map, state.Cell, tick, interval);
                if (IsFinite(risk) && risk >= 0f)
                {
                    roofRiskCount++;
                    roofRiskSum += risk;
                    if (risk > roofRiskMax) roofRiskMax = risk;
                }
            }

            if (playDamageTickCount < playDamageTicks.Length)
            {
                playDamageTicks[playDamageTickCount++] = new PlayDamageTick
                {
                    Tick = tick,
                    Buildings = playDamageBuildings.Length,
                    LiveBuildings = liveBuildings,
                    DestroyedBuildings = destroyedBuildings,
                    BuildingChanges = changedBuildings,
                    DestructionChanges = destroyedChanges,
                    DoorChanges = doorChanges,
                    Hp = hp,
                    HpLost = hpLoss,
                    BuildingProbeCount = wallLoadCount,
                    BuildingLoadMax = wallLoadMax,
                    BuildingLoadMean = wallLoadCount == 0 ? 0f : wallLoadSum / wallLoadCount,
                    ConstructedRoofs = constructedRoofs,
                    RoofChanges = roofChanges,
                    RoofProbeCount = roofRiskCount,
                    RoofRiskMax = roofRiskMax,
                    RoofRiskMean = roofRiskCount == 0 ? 0f : roofRiskSum / roofRiskCount
                };
            }
        }

        private void AppendPlayDamageChange(PlayDamageChange change)
        {
            if (playDamageChangeCount < playDamageChanges.Length) playDamageChanges[playDamageChangeCount++] = change;
            else playDamageDroppedChanges++;
        }

        private void PublishPlayDamage(string directory, bool completed)
        {
            if (!playDamageActive) { ClearPlayDamage(); return; }
            try
            {
                if (string.IsNullOrEmpty(directory)) return;
                Directory.CreateDirectory(directory);
                string metaPath = Path.Combine(directory, "b10-play-damage-meta.csv");
                // Publish an incomplete marker before writing data so failures cannot
                // leave a completed receipt from an earlier attempt in this directory.
                WritePlayDamageMeta(metaPath, false);
                WritePlayDamageTicks(Path.Combine(directory, "b10-play-damage-ticks.csv"));
                WritePlayDamageChanges(Path.Combine(directory, "b10-play-damage-changes.csv"));
                if (completed)
                {
                    B07bNeed(playDamageDroppedChanges == 0 && playDamageTickCount > 0 &&
                        playDamageTickCount == playDamageLastTick - playDamageStartTick,
                        "incomplete structural observations");
                    WritePlayDamageMeta(metaPath, true);
                }
            }
            catch
            {
                // Keep partial CSV evidence explicitly incomplete if export or validation fails.
                try
                {
                    if (!string.IsNullOrEmpty(directory))
                        WritePlayDamageMeta(Path.Combine(directory, "b10-play-damage-meta.csv"), false);
                }
                catch { /* Preserve the original export or validation failure. */ }
                throw;
            }
            finally { ClearPlayDamage(); }
        }

        private void WritePlayDamageMeta(string path, bool completed)
        {
            var b = new StringBuilder(4096);
            b.AppendLine("key,value");
            PlayMeta(b, "schema", "ao.b10-play-damage.v1");
            PlayMeta(b, "completed", completed ? "1" : "0");
            PlayMeta(b, "fixture", playDamageFixture);
            PlayMeta(b, "geometryVersion", playDamageGeometry.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "originX", playDamageOriginX.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "originZ", playDamageOriginZ.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "startTick", playDamageStartTick.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "endTick", playDamageLastTick.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "trackedBuildings", (playDamageBuildings == null ? 0 : playDamageBuildings.Length).ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "trackedConstructedRoofsAtStart", (playDamageRoofs == null ? 0 : playDamageRoofs.Length).ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "observedTicks", playDamageTickCount.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "recordedChanges", playDamageChangeCount.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "droppedChanges", playDamageDroppedChanges.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "probeSemantics", "Nonnegative manager readouts only. Zero does not establish a recent check or eligible member.");
            PlayMeta(b, "windDamageEnabled", F(settings.WindDamageEnabled));
            PlayMeta(b, "windDamageCheckIntervalTicks", settings.WindDamageCheckIntervalTicks.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "windDamageMinCapacity", F(settings.WindDamageMinCapacity));
            PlayMeta(b, "windDamageStormStartSweeps", settings.WindDamageStormStartSweeps.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "windDamageShareBeta", F(settings.WindDamageShareBeta));
            PlayMeta(b, "windDamageDoorShare", F(settings.WindDamageDoorShare));
            PlayMeta(b, "windDamageCapacityExponent", F(settings.WindDamageCapacityExponent));
            PlayMeta(b, "windDamageChunkMin", F(settings.WindDamageChunkMin));
            PlayMeta(b, "windDamageChunkMax", F(settings.WindDamageChunkMax));
            PlayMeta(b, "windDamageRatePerHour", F(settings.WindDamageRatePerHour));
            PlayMeta(b, "windDamageGustLoad", F(settings.WindDamageGustLoad));
            PlayMeta(b, "windDamageGustFactor", F(settings.WindDamageGustFactor));
            PlayMeta(b, "windDamageGlancingFactor", F(settings.WindDamageGlancingFactor));
            PlayMeta(b, "windDamageBaseSpeed", F(settings.WindDamageBaseSpeed));
            PlayMeta(b, "windDamageSpeedPerHitPoint", F(settings.WindDamageSpeedPerHitPoint));
            PlayMeta(b, "windDamageWallPressureScale", F(settings.WindDamageWallPressureScale));
            PlayMeta(b, "wallWindScale", F(AtmosphereOverhaulSettings.WallWindScale));
            PlayMeta(b, "wallPressureScale", F(AtmosphereOverhaulSettings.WallPressureScale));
            PlayMeta(b, "windDamageMaxEventsPerCheck", settings.WindDamageMaxEventsPerCheck.ToString(CultureInfo.InvariantCulture));
            PlayMeta(b, "windDamageRoofsEnabled", F(settings.WindDamageRoofsEnabled));
            PlayMeta(b, "roofWindDamage", AtmosphereOverhaulSettings.RoofWindDamage ? "1" : "0");
            PlayMeta(b, "roofPressureDamage", AtmosphereOverhaulSettings.RoofPressureDamage ? "1" : "0");
            PlayMeta(b, "roofWindScale", F(AtmosphereOverhaulSettings.RoofWindScale));
            PlayMeta(b, "roofPressureScale", F(AtmosphereOverhaulSettings.RoofPressureScale));
            PlayMeta(b, "windDamageRoofRatingSpeed", F(settings.WindDamageRoofRatingSpeed));
            PlayMeta(b, "windDamageRoofUnderCoefficient", F(settings.WindDamageRoofUnderCoefficient));
            PlayMeta(b, "windDamageRoofEdgeCoefficient", F(settings.WindDamageRoofEdgeCoefficient));
            PlayMeta(b, "windDamageRoofCornerCoefficient", F(settings.WindDamageRoofCornerCoefficient));
            PlayMeta(b, "windDamageRoofMinSupport", F(settings.WindDamageRoofMinSupport));
            PlayMeta(b, "windDamageRoofDeadLoadPa", F(settings.WindDamageRoofDeadLoadPa));
            PlayMeta(b, "windDamageRoofRatePerHour", F(settings.WindDamageRoofRatePerHour));
            PlayMeta(b, "windDamageRoofPressureScale", F(settings.WindDamageRoofPressureScale));
            PlayMeta(b, "windDamageRoofGustFactor", F(settings.WindDamageRoofGustFactor));
            PlayMeta(b, "windDamageMaxRoofEventsPerCheck", settings.WindDamageMaxRoofEventsPerCheck.ToString(CultureInfo.InvariantCulture));
            File.WriteAllText(path, b.ToString(), Encoding.UTF8);
        }

        private void WritePlayDamageTicks(string path)
        {
            using (var output = new StreamWriter(path, false, Encoding.UTF8))
            {
                output.WriteLine("tick,trackedBuildings,liveBuildings,destroyedBuildings,hpRemaining,hpLost,buildingChanges,destructionChanges,doorChanges,wallLoadProbeCount,wallLoadMax,wallLoadMean,trackedRoofsRemaining,roofChanges,roofRiskProbeCount,roofRiskMax,roofRiskMean");
                for (int i = 0; i < playDamageTickCount; i++)
                {
                    PlayDamageTick t = playDamageTicks[i];
                    output.WriteLine(string.Format(CultureInfo.InvariantCulture,
                        "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10:R},{11:R},{12},{13},{14},{15:R},{16:R}",
                        t.Tick, t.Buildings, t.LiveBuildings, t.DestroyedBuildings, t.Hp, t.HpLost, t.BuildingChanges,
                        t.DestructionChanges, t.DoorChanges, t.BuildingProbeCount, t.BuildingLoadMax, t.BuildingLoadMean,
                        t.ConstructedRoofs, t.RoofChanges, t.RoofProbeCount, t.RoofRiskMax, t.RoofRiskMean));
                }
            }
        }

        private void WritePlayDamageChanges(string path)
        {
            using (var output = new StreamWriter(path, false, Encoding.UTF8))
            {
                output.WriteLine("tick,kind,cellIndex,x,z,thingId,defName,oldHp,newHp,oldSpawned,newSpawned,oldDestroyed,newDestroyed,oldDoorOpen,newDoorOpen,oldRoof,newRoof");
                for (int i = 0; i < playDamageChangeCount; i++)
                {
                    PlayDamageChange c = playDamageChanges[i];
                    IntVec3 cell = map.cellIndices.IndexToCell(c.Cell);
                    output.WriteLine(string.Format(CultureInfo.InvariantCulture,
                        "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12},{13},{14},{15},{16}",
                        c.Tick, ChangeKind(c.Kind), c.Cell, cell.x, cell.z, c.ThingId, c.DefName ?? "", c.OldHp, c.NewHp,
                        CsvBool(c.OldSpawned), CsvBool(c.NewSpawned), CsvBool(c.OldDestroyed), CsvBool(c.NewDestroyed),
                        CsvBool(c.OldDoorOpen), CsvBool(c.NewDoorOpen), c.OldRoof ?? "", c.NewRoof ?? ""));
                }
            }
        }

        private static void PlayMeta(StringBuilder b, string key, string value)
        {
            b.Append(key).Append(',').Append(value ?? "").Append('\n');
        }

        private static string ChangeKind(byte kind)
        {
            switch (kind)
            {
                case 0: return "building_initial";
                case 1: return "roof_initial";
                case 2: return "building_change";
                default: return "roof_change";
            }
        }

        private static string CsvBool(byte value) { return value == byte.MaxValue ? "" : value == 0 ? "0" : "1"; }

        private static string F(float value) { return value.ToString("R", CultureInfo.InvariantCulture); }

        private void ClearPlayDamage()
        {
            playDamageActive = false;
            playDamageTicks = null;
            playDamageChanges = null;
            playDamageBuildings = null;
            playDamageRoofs = null;
            playDamageTickCount = 0;
            playDamageChangeCount = 0;
            playDamageDroppedChanges = 0;
            playDamageFixture = null;
            playDamageGeometry = playDamageOriginX = playDamageOriginZ = 0;
            playDamageStartTick = playDamageLastTick = 0;
        }
    }
}
#endif
