using System.Reflection;
using AtmosphereOverhaul.RimWorld;
using HarmonyLib;
using Verse;

namespace AtmosphereOverhaul.Patches
{
    // Combat Extended's suppression comp searches the map around its pawn. A pawn that
    // the wind carries is held by a WindBorneThing and has no map, so the search threw.
    // CE is resolved by name, so AO loads the same without it.
    internal static class CombatExtendedCompat
    {
        public static void Apply(Harmony harmony)
        {
            try
            {
                System.Type comp = AccessTools.TypeByName("CombatExtended.CompSuppressable");
                if (comp == null) return;
                MethodInfo tick = AccessTools.DeclaredMethod(comp, "CompTickInterval", new[] { typeof(int) });
                if (tick == null)
                {
                    Log.Warning("[AtmosphereOverhaul] Combat Extended has no CompSuppressable.CompTickInterval; wind-borne pawns are not exempted from suppression.");
                    return;
                }
                harmony.Patch(tick, prefix: new HarmonyMethod(typeof(CombatExtendedCompat), nameof(SkipWhileWindBorne)));
            }
            catch (System.Exception ex)
            {
                Log.Warning("[AtmosphereOverhaul] Could not patch Combat Extended suppression for wind-borne pawns: " + ex.Message);
            }
        }

        private static bool SkipWhileWindBorne(ThingComp __instance)
        {
            return !(__instance.parent is Pawn pawn && pawn.ParentHolder is WindBorneThing);
        }
    }
}
