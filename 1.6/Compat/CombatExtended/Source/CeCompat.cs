using System;
using System.Reflection;
using AtmosphereOverhaul.Gases;
using AtmosphereOverhaul.Pawns;
using AtmosphereOverhaul.RimWorld;
using CombatExtended;
using HarmonyLib;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.CE
{

    [StaticConstructorOnStartup]
    public static class CeCompat
    {
        public static readonly Harmony Harmony = new Harmony("acutus.AtmosphereOverhaul.CE");

        static CeCompat()
        {
            try
            {

                Type ceFireTick = AccessTools.TypeByName("CombatExtended.HarmonyCE.Harmony_Fire_Tick");
                MethodInfo cePostfix = ceFireTick != null ? AccessTools.Method(ceFireTick, "Postfix") : null;
                if (cePostfix != null) Harmony.Unpatch(AccessTools.Method(typeof(Fire), "Tick"), cePostfix);
                else Log.Warning("[AtmosphereOverhaul] Combat Extended: fire smoke postfix not found; CE's own smoke may also spawn.");
                Harmony.PatchAll(typeof(CeCompat).Assembly);
                if (CE_StatDefOf.SmokeSensitivity != null)
                {
                    StatPart part = new StatPart_BreathingSupplySmoke { parentStat = CE_StatDefOf.SmokeSensitivity };
                    if (CE_StatDefOf.SmokeSensitivity.parts == null) CE_StatDefOf.SmokeSensitivity.parts = new System.Collections.Generic.List<StatPart>();
                    CE_StatDefOf.SmokeSensitivity.parts.Add(part);
                }
                Log.Message("[AtmosphereOverhaul] Combat Extended compatibility active: black smoke on the local air, CE wind and fire humidity "
                    + "from the local air.");
            }
            catch (Exception e)
            {
                Log.Error("[AtmosphereOverhaul] Combat Extended compatibility failed to start: " + e);
            }
        }

                public static bool HasAtmosphere(Map map)
        {
            AtmosphereMapComponent c = map != null ? map.GetComponent<AtmosphereMapComponent>() : null;
            return c != null && c.HasEngine;
        }
    }

    [DefOf]
    public static class CeGasDefOf
    {
        public static AtmosphereGasDef AO_BlackSmoke;

        static CeGasDefOf()
        {
            DefOfHelper.EnsureInitializedInCtor(typeof(CeGasDefOf));
        }
    }

        public class StatPart_BreathingSupplySmoke : StatPart
    {
        public override void TransformValue(StatRequest req, ref float val)
        {
            if (req.Thing is Pawn pawn && BreathingGear.SupplyingNow(pawn)) val = 0f;
        }

        public override string ExplanationPart(StatRequest req)
        {
            return req.Thing is Pawn pawn && BreathingGear.SupplyingNow(pawn)
                ? "AO_StatPart_BreathingSupplySmoke".Translate().Resolve() : null;
        }
    }
}
