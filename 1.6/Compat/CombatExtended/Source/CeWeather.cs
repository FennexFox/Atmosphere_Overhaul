using AtmosphereOverhaul.RimWorld;
using CombatExtended;
using HarmonyLib;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.CE
{
        internal static class CeWind
    {
        public const float MaxBeaufort = 9f;

        public static float Beaufort(float metersPerSecond)
        {
            if (metersPerSecond <= 0f) return 0f;
            return Mathf.Min(MaxBeaufort, Mathf.Pow(metersPerSecond / 0.836f, 2f / 3f));
        }
    }

    [HarmonyPatch(typeof(WeatherTracker), nameof(WeatherTracker.GetWindStrengthAt))]
    internal static class WeatherTracker_GetWindStrengthAt_LocalWind
    {
        public static bool Prefix(WeatherTracker __instance, IntVec3 cell, ref float __result)
        {
            Vector2 wind;
            if (!CeCompat.HasAtmosphere(__instance.map) || !AtmosphereInterface.TryGetWind(__instance.map, cell, out wind)) return true;
            __result = CeWind.Beaufort(wind.magnitude);
            return false;
        }
    }

    [HarmonyPatch(typeof(WeatherTracker), "WindStrength", MethodType.Getter)]
    internal static class WeatherTracker_WindStrength_AmbientWind
    {
        public static bool Prefix(WeatherTracker __instance, ref float __result)
        {
            Vector2 wind;
            if (!CeCompat.HasAtmosphere(__instance.map) || !AtmosphereInterface.TryGetAmbientWind(__instance.map, out wind)) return true;
            __result = CeWind.Beaufort(wind.magnitude);
            return false;
        }
    }

        [HarmonyPatch(typeof(WeatherTracker), nameof(WeatherTracker.MapComponentTick))]
    internal static class WeatherTracker_MapComponentTick_AmbientDirection
    {
        private static readonly AccessTools.FieldRef<WeatherTracker, float> Direction =
            AccessTools.FieldRefAccess<WeatherTracker, float>("_windDirection");
        private static readonly AccessTools.FieldRef<WeatherTracker, float> DirectionTarget =
            AccessTools.FieldRefAccess<WeatherTracker, float>("_windDirectionTarget");

        public static void Postfix(WeatherTracker __instance)
        {
            if (GenTicks.TicksGame % 250 != 0) return;
            Vector2 wind;
            if (!CeCompat.HasAtmosphere(__instance.map) || !AtmosphereInterface.TryGetAmbientWind(__instance.map, out wind)
                || wind.sqrMagnitude < 1e-6f) return;
            float angle = Mathf.Atan2(wind.x, wind.y) * Mathf.Rad2Deg;
            if (angle < 0f) angle += 360f;
            Direction(__instance) = angle;
            DirectionTarget(__instance) = angle;
        }
    }

        [HarmonyPatch(typeof(WeatherTracker), "WindDirectionText", MethodType.Getter)]
    internal static class WeatherTracker_WindDirectionText_From
    {
        public static bool Prefix(WeatherTracker __instance, ref string __result)
        {
            Vector2 wind;
            if (!CeCompat.HasAtmosphere(__instance.map) || !AtmosphereInterface.TryGetAmbientWind(__instance.map, out wind)) return true;
            if (Mathf.FloorToInt(CeWind.Beaufort(wind.magnitude)) == 0) { __result = ""; return false; }
            float heading = Mathf.Atan2(wind.x, wind.y) * Mathf.Rad2Deg;
            if (heading < 0f) heading += 360f;
            __result = ", " + Patches.CompassLabels.Get((Mathf.RoundToInt(heading / 45f) + 4) % Patches.CompassLabels.Count);
            return false;
        }
    }

        [HarmonyPatch(typeof(StatWorker_Flammability), "GetPrecipitationFactorFor")]
    internal static class StatWorker_Flammability_LocalHumidity
    {
        private static readonly SimpleCurve HumidityCurve =
            (SimpleCurve)AccessTools.Field(typeof(StatWorker_Flammability), "HumidityCurve").GetValue(null);

        public static bool Prefix(Thing plant, ref float __result)
        {
            Map map = plant != null ? plant.MapHeld : null;
            float rh;
            if (HumidityCurve == null || !CeCompat.HasAtmosphere(map)
                || !AtmosphereInterface.TryGetRelativeHumidity(map, plant.PositionHeld, out rh)) return true;
            __result = HumidityCurve.Evaluate(Mathf.Clamp01(rh));
            return false;
        }
    }
}
