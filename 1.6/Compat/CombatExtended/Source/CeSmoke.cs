using System.Collections.Generic;
using AtmosphereOverhaul.Gases;
using AtmosphereOverhaul.RimWorld;
using CombatExtended;
using CombatExtended.AI;
using HarmonyLib;
using RimWorld;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.CE
{
        [HarmonyPatch(typeof(Fire), "Tick")]
    internal static class Fire_Tick_BlackSmoke
    {
        public const float SmokePerInterval = 1800f;

        public static void Postfix(Fire __instance)
        {
            if (!__instance.Spawned || !__instance.IsHashIntervalTick(60) || Controller.settings == null || !Controller.settings.SmokeEffects)
                return;
            if (CeGasDefOf.AO_BlackSmoke == null || !CeCompat.HasAtmosphere(__instance.Map)) return;
            AtmosphereInterface.AddGas(__instance.Map, CeGasDefOf.AO_BlackSmoke, __instance.Position, SmokePerInterval);
        }
    }

        public class GasWorker_CeBlackSmoke : AtmosphereGasWorker
    {
        private const float MaxDensity = 12800f;
        private const float InhalationPerSec = 0.045f;
        private const float BugConfuseDensity = MaxDensity * 0.15f;
        private const int DangerEvery = 2;

        private static readonly AccessTools.FieldRef<Smoke, float> SmokeDensity = AccessTools.FieldRefAccess<Smoke, float>("density");
        private static readonly List<Thing> takeOver = new List<Thing>();
        private int calls;

        public override int TickInterval => 50;

        public override void TickRareEffects(AtmosphereGasWorkerContext context, AtmosphereGasState gasState)
        {
            Map map = context.Map;
            if (map == null || Controller.settings == null) return;
            TakeOverCeSmoke(map);
            if (!Controller.settings.SmokeEffects) return;

            IReadOnlyList<Pawn> pawns = map.mapPawns.AllPawnsSpawned;
            for (int i = 0; i < pawns.Count; i++)
            {
                Pawn pawn = pawns[i];
                float density;
                if (!AtmosphereInterface.TryGetGas(map, gasState.Def, pawn.Position, out density) || density <= gasState.Def.activeThreshold)
                    continue;
                ApplyHediffs(pawn, density);
            }

            if (++calls % DangerEvery != 0) return;
            DangerTracker danger = map.GetDangerTracker();
            int interval = TickInterval * DangerEvery;
            AtmosphereInterface.ForEachGasCell(map, gasState.Def, delegate(IntVec3 cell, float density)
            {
                danger?.Notify_SmokeAt(cell, density / MaxDensity);

                if (density > 300f && Rand.Chance(interval * Mathf.Max(0.001f, density * 1e-5f) / MaxDensity))
                    FilthMaker.TryMakeFilth(cell, map, ThingDefOf.Filth_Ash);
            });
        }

        private static void TakeOverCeSmoke(Map map)
        {
            if (CE_ThingDefOf.Gas_BlackSmoke == null) return;
            List<Thing> things = map.listerThings.ThingsOfDef(CE_ThingDefOf.Gas_BlackSmoke);
            if (things.Count == 0) return;
            takeOver.Clear();
            takeOver.AddRange(things);
            for (int i = 0; i < takeOver.Count; i++)
            {
                Thing thing = takeOver[i];
                if (thing is Smoke smoke && thing.Spawned)
                    AtmosphereInterface.AddGas(map, CeGasDefOf.AO_BlackSmoke, thing.Position, SmokeDensity(smoke));
                if (!thing.Destroyed) thing.Destroy();
            }
            takeOver.Clear();
        }

                private static void ApplyHediffs(Pawn pawn, float density)
        {
            float target = Mathf.Pow(density / 10000f, 1.25f);
            float rate = InhalationPerSec * density / MaxDensity;
            if (pawn.RaceProps.FleshType == FleshTypeDefOf.Insectoid)
            {
                if (density > BugConfuseDensity && CE_MentalStateDefOf.WanderConfused != null)
                    pawn.mindState.mentalStateHandler.TryStartMentalState(CE_MentalStateDefOf.WanderConfused);
                return;
            }
            if (pawn.RaceProps.Humanlike && !pawn.IsSubhuman)
                pawn.TryGetComp<CompTacticalManager>()?.GetTacticalComp<CompGasMask>()?.Notify_ShouldEquipGasMask();
            float sensitivity = pawn.GetStatValue(CE_StatDefOf.SmokeSensitivity);
            float breathing = Mathf.Max(0.01f, PawnCapacityUtility.CalculateCapacityLevel(pawn.health.hediffSet, PawnCapacityDefOf.Breathing));
            float severity = pawn.health.hediffSet.GetFirstHediffOfDef(CE_HediffDefOf.SmokeInhalation)?.Severity ?? 0f;
            float goal = Mathf.Min(1.5f, sensitivity / breathing * target);
            float gap = goal - severity;
            if (gap <= 0f) return;
            float amount = rate * sensitivity / breathing * Mathf.Pow(gap, 1.5f);
            if (pawn.Downed) amount /= 100f;
            if (!pawn.Awake())
            {
                amount /= 2f;
                if (severity > 0.1f) RestUtility.WakeUp(pawn);
            }
            if (amount > 0f) HealthUtility.AdjustSeverity(pawn, CE_HediffDefOf.SmokeInhalation, amount);
        }
    }
}
