#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using AtmosphereOverhaul.Buildings;
using AtmosphereOverhaul.Debugging;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private const int BatteryCutAfter = 50;
        private const int BatteryRestoreAfter = 60;
        private const float TrialStoredEnergy = 200f;
        private readonly List<string> trialBatteryRows = new List<string>();
        private CompDuctFan trialBatteryFan;
        private CompPowerTrader trialBatteryLoad;
        private CompFlickable trialBatterySwitch;
        private CompPowerBattery trialBattery;
        private PowerNet trialPowerNet;
        private int trialBatteryLastTick = -1;
        private bool trialBatteryEngaged, trialBatteryLostPower, trialBatteryRestarted;

        private void InstallTrialBattery(RegressionFixture f)
        {
            B07bNeed(BatteryReplay && HeldCoastReplay && ReferenceEquals(autoFixture, f) && f.IndependentLayout
                && fixtureOrigin == new IntVec3(66, 0, 4) && Find.CurrentMap == map && Find.Maps.Count == 1
                && Find.TickManager.Paused && trialBattery == null && map.powerNetManager.AllNetsListForReading.Count == 0
                && B07bRequest("BASE_SHA256").Equals("40DD11459A9A81966D7E90536EFF1A004F70EA6559FC825F82BF5FEBF92A8FA9",
                    StringComparison.OrdinalIgnoreCase), "battery trial fixture identity");

            IntVec3 fanCell = FixturePosition(f.Fan);
            var fan = fanCell.GetThingList(map).OfType<ThingWithComps>().Single(t => t.def.defName == "AO_DuctFan");
            trialBatteryFan = fan.GetComp<CompDuctFan>();
            trialBatteryLoad = fan.GetComp<CompPowerTrader>();
            trialBatterySwitch = fan.GetComp<CompFlickable>();
            B07bNeed(trialBatteryFan != null && trialBatteryLoad != null && trialBatterySwitch?.SwitchIsOn == true
                && trialBatteryFan.TrialRequestedSpeed == 0f && trialBatteryLoad.PowerNet == null
                && map.listerThings.AllThings.OfType<ThingWithComps>().All(t => t == fan || t.GetComp<CompPower>() == null),
                "battery trial requires a single unwired fan");

            var def = DefDatabase<ThingDef>.GetNamed("Battery");
            var roof = DefDatabase<RoofDef>.GetNamed("RoofConstructed");
            var position = FixturePosition(new RegressionFixture.Cell(29, 10));
            var rotation = Rot4.East;
            var footprint = new HashSet<IntVec3>(f.Footprint().Select(FixturePosition));
            var cells = GenAdj.OccupiedRect(position, rotation, def.size);
            B07bNeed(def.size.x == 1 && def.size.z == 2 && Math.Abs(position.x - fanCell.x) <= 6
                && Math.Abs(position.z - fanCell.z) <= 6
                && GenSpawn.CanSpawnAt(def, position, map, rotation, canWipeEdifices: false), "battery trial placement");
            foreach (IntVec3 cell in cells)
                B07bNeed(cell.InBounds(map) && !footprint.Contains(cell) && cell.GetThingList(map).Count == 0
                    && !cell.Roofed(map) && RoofCollapseUtility.WithinRangeOfRoofHolder(cell, map),
                    "battery trial requires clear exterior cells with existing roof support");

            var building = (ThingWithComps)ThingMaker.MakeThing(def);
            trialBattery = building.GetComp<CompPowerBattery>();
            B07bNeed(trialBattery != null && trialBattery.Props.efficiency == .5f
                && trialBattery.Props.storedEnergyMax > TrialStoredEnergy && trialBattery.StoredEnergy == 0f,
                "battery trial source definition");
            // The cells were checked above. Spawn directly so no placement wipe runs.
            building.Position = position;
            building.Rotation = rotation;
            building.SpawnSetup(map, false);
            foreach (IntVec3 cell in cells) map.roofGrid.SetRoof(cell, roof);
            trialBattery.AddEnergy(TrialStoredEnergy / trialBattery.Props.efficiency);
            trialBatteryFan.SetTrialRatedSpeed();

            // Resolve the vanilla queued connection while paused. Only the normal
            // game tick may turn the consumer on or off.
            map.powerNetManager.UpdatePowerNetsAndConnections_First();
            trialPowerNet = trialBattery.PowerNet;
            RequireTrialBatteryLink();
            B07bNeed(trialBattery.StoredEnergy == TrialStoredEnergy, "battery trial initial charge");
            trialBatteryRows.Add("cycle,gameTick,fanId,batteryId,batteryX,batteryZ,powerNet,linkIntact,storedEnergyBefore,storedEnergyAfter,powerOn,switchOn,requestedSpeed,effectiveSpeed,drawWatts,intervention");
        }

        private void RequireTrialBatteryLink()
        {
            B07bNeed(trialBattery?.parent.Spawned == true && trialBattery.parent.Map == map
                && trialBatteryFan?.parent.Spawned == true && trialBatteryFan.parent.Map == map
                && trialPowerNet != null && trialPowerNet.Map == map && trialBattery.PowerNet == trialPowerNet
                && trialBatteryLoad.PowerNet == trialPowerNet && trialBatteryLoad.connectParent == trialBattery
                && map.powerNetManager.AllNetsListForReading.Count == 1 && map.powerNetManager.AllNetsListForReading[0] == trialPowerNet
                && trialPowerNet.transmitters.Count == 1 && trialPowerNet.transmitters[0] == trialBattery
                && trialPowerNet.batteryComps.Count == 1 && trialPowerNet.batteryComps[0] == trialBattery
                && trialPowerNet.connectors.Count == 1 && trialPowerNet.connectors[0] == trialBatteryLoad
                && trialPowerNet.powerComps.Count == 1 && trialPowerNet.powerComps[0] == trialBatteryLoad
                && trialBattery.parent.OccupiedRect().All(cell => cell.Roofed(map))
                && !trialBattery.parent.IsBrokenDown() && !trialBattery.StunnedByEMP,
                "battery trial electrical link changed");
        }

        private void ApplyBatterySupply(int completed)
        {
            B07bNeed(BatteryReplay && HeldCoastReplay && regressionRun?.Gate != null && regressionRun.MapOwner == "EndpointFan"
                && OrdinaryScheduler && !ductTopologyDirty && ductNetwork != null && ductNetwork == fixtureFanNetwork
                && ductFanComps.Length == 1 && ductFanComps[0] == trialBatteryFan
                && ductGrilleComps.Length == 4 && ductGrilleComps.All(grille => grille.EffectiveOpening == 1f)
                && completed == trialBatteryRows.Count - 1 && completed < 150, "battery trial launch scope");
            RequireTrialBatteryLink();

            int tick = Find.TickManager.TicksGame;
            int interval = AtmosphereOverhaulSettings.SimulationIntervalTicks;
            bool powerOn = trialBatteryLoad.PowerOn;
            float effectiveSpeed = trialBatteryFan.EffectiveSpeed;
            float draw = powerOn ? -trialBatteryLoad.PowerOutput : 0f;
            float before = trialBattery.StoredEnergy;
            B07bNeed(interval == 6 && (trialBatteryLastTick < 0 || tick == trialBatteryLastTick + interval)
                && trialBatterySwitch.SwitchIsOn && trialBatteryFan.TrialRequestedSpeed == 1f
                && effectiveSpeed == (powerOn ? 1f : 0f)
                && !float.IsNaN(draw) && !float.IsInfinity(draw) && draw >= 0f
                && 0f <= before && before <= TrialStoredEnergy, "battery trial launch readback");

            string intervention = "None";
            if (completed < BatteryCutAfter)
            {
                B07bNeed(before > 5f && (!trialBatteryEngaged || powerOn), "battery trial startup supply");
                trialBatteryEngaged |= powerOn;
            }
            else if (completed == BatteryCutAfter)
            {
                B07bNeed(trialBatteryEngaged && powerOn && before > 5f, "battery trial must engage before cut");
                trialBattery.DrawPower(before);
                B07bNeed(trialBattery.StoredEnergy == 0f, "battery trial cut did not exhaust the source");
                intervention = "Cut";
            }
            else if (completed < BatteryRestoreAfter)
            {
                B07bNeed(before == 0f && (!trialBatteryLostPower || !powerOn)
                    && (trialBatteryLostPower || (completed - BatteryCutAfter) * interval <= 26),
                    "battery trial failed to sustain the outage");
                trialBatteryLostPower |= !powerOn;
            }
            else if (completed == BatteryRestoreAfter)
            {
                B07bNeed(trialBatteryLostPower && !powerOn && before == 0f, "battery trial must lose power before recharge");
                trialBattery.AddEnergy(TrialStoredEnergy / trialBattery.Props.efficiency);
                B07bNeed(trialBattery.StoredEnergy == TrialStoredEnergy, "battery trial recharge amount");
                intervention = "Restore";
            }
            else
            {
                B07bNeed(before > 5f && (!trialBatteryRestarted || powerOn)
                    && (trialBatteryRestarted || (completed - BatteryRestoreAfter) * interval <= 206),
                    "battery trial failed to sustain the restart");
                trialBatteryRestarted |= powerOn;
            }

            B07bNeed(trialBatteryLoad.PowerOn == powerOn, "battery trial changed consumer power outside the net tick");
            fixtureFanCommand = powerOn ? 100 : 0;
            // PowerNet has no numeric ID. 1 denotes the exact object pinned at
            // installation and checked along with its single source and load.
            var batteryPosition = trialBattery.parent.Position;
            trialBatteryRows.Add(string.Format(Inv,
                "{0},{1},{2},{3},{4},{5},1,True,{6:R},{7:R},{8},True,{9:R},{10:R},{11:R},{12}",
                completed + 1, tick, trialBatteryFan.parent.thingIDNumber, trialBattery.parent.thingIDNumber,
                batteryPosition.x, batteryPosition.z, before, trialBattery.StoredEnergy, powerOn,
                trialBatteryFan.TrialRequestedSpeed, effectiveSpeed, draw, intervention));
            trialBatteryLastTick = tick;
        }

        private void WriteTrialBattery(string resultDirectory)
        {
            RegressionEvidencePublication.ReplaceLines(Path.Combine(resultDirectory, "trial-battery.csv"), trialBatteryRows);
        }
    }
}
#endif
