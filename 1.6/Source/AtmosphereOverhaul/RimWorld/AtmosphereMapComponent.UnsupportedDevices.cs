#if RW17
using System.Collections.Generic;
using AtmosphereOverhaul.Buildings;
using AtmosphereOverhaul.Simulation;
using HarmonyLib;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // On a map where GeneralDuct
    // Recovery runs, is requested or is restoring, the player cannot place,
    // install or reinstall an AO device that Recovery does not support yet.
    // Devices that already stand on the map keep the existing admission
    // refusal. Remove a device from this list when its stage passes.
    internal static class RecoveryUnsupportedDevices
    {
        internal static readonly HashSet<string> DefNames = new HashSet<string>
        {
            // Stage 4: shafts, jets and the ground channel.
            "AO_VentilationShaft", "AO_Turbojet", "AO_HeatedFloorMat",
        };

        // Only the AO-owned Odyssey patch has a verified pump contract.
        internal static bool Unsupported(BuildableDef def)
        {
            var thing = def as ThingDef;
            if (thing == null) return false;
            if (DefNames.Contains(thing.defName)) return true;
            return thing.HasComp(typeof(CompGasPump)) &&
                (thing.defName != "OxygenPump" || !ModsConfig.OdysseyActive ||
                 ModsConfig.IsActive("vanillaexpanded.gravship") || thing.tickerType != TickerType.Normal);
        }

        // A roof cowl registers its own floor grille and uses a port.
        internal static bool IsGrille(BuildableDef def) =>
            def?.defName == "AO_RoofVentCowl" || def?.defName == "AO_FloorVentGrille" || def?.defName == "AO_WallVentGrille";
        internal static string PendingRefusal(IDictionary<string, int> counts)
        {
            if (counts == null || counts.Count == 0) return null;
            var parts = new List<string>();
            foreach (var pair in counts) parts.Add(pair.Value == 1 ? pair.Key : pair.Key + " x" + pair.Value);
            return "Unsupported devices are waiting to be built or installed: " + string.Join(", ", parts) +
                ". Cancel them, or build them while the map stays on Legacy.";
        }

        internal static string PlacementRefusal(BuildableDef def, IntVec3 center, Map map, Thing ignore, Thing candidate)
        {
            bool grille = IsGrille(def);
            if (map == null || (!grille && !Unsupported(def))) return null;
            var component = map.GetComponent<AtmosphereMapComponent>();
            if (component == null || !component.RecoveryOwnsDucts) return null;
            if (grille) return component.GrilleRefusal(center, ignore, candidate);
            return "AO_RecoveryUnsupportedDevice".Translate(def.LabelCap).Resolve();
        }
    }

    public sealed partial class AtmosphereMapComponent
    {
        // The graph counts all grilles, including closed and disconnected ports.
        // Reserve a slot for the proposed placement. Rechecking a blueprint or
        // moving a grille must not count the same object twice.
        internal string GrilleRefusal(IntVec3? center, Thing ignore, Thing candidate)
        {
            bool Edge(IntVec3 c) => c.x <= 0 || c.z <= 0 || c.x >= map.Size.x - 1 || c.z >= map.Size.z - 1;
            if (center.HasValue && Edge(center.Value)) return "AO_RecoveryGrilleEdge".Translate().Resolve();
            int count = center.HasValue ? 1 : 0;
            foreach (var grille in ductGrilles)
            {
                var owner = grille.parent;
                if (owner != ignore && owner != candidate && owner.Spawned && owner.Map == map) count++;
            }
            foreach (var group in new[] { ThingRequestGroup.Blueprint, ThingRequestGroup.BuildingFrame })
                foreach (Thing thing in map.listerThings.ThingsInGroup(group))
                {
                    if (thing == ignore || thing == candidate ||
                        !RecoveryUnsupportedDevices.IsGrille(thing.def.entityDefToBuild)) continue;
                    if (Edge(thing.Position)) return "AO_RecoveryGrilleEdge".Translate().Resolve();
                    count++;
                }
            return count > GuardedPortBlock.MaxPorts
                ? "AO_RecoveryGrilleLimit".Translate(GuardedPortBlock.MaxPorts).Resolve() : null;
        }

        // Unsupported devices still waiting as blueprints, frames
        // or install blueprints. Null when there are none.
        private string PendingUnsupportedConstruction()
        {
            var counts = new SortedDictionary<string, int>();
            foreach (var group in new[] { ThingRequestGroup.Blueprint, ThingRequestGroup.BuildingFrame })
                foreach (Thing thing in map.listerThings.ThingsInGroup(group))
                {
                    var def = thing.def.entityDefToBuild;
                    if (def == null || !RecoveryUnsupportedDevices.Unsupported(def)) continue;
                    string label = def.label ?? def.defName;
                    counts.TryGetValue(label, out int n);
                    counts[label] = n + 1;
                }
            return RecoveryUnsupportedDevices.PendingRefusal(counts) ?? GrilleRefusal(null, null, null);
        }

        // GeneralDuct Recovery runs, waits for its first boundary or restores.
        internal bool RecoveryOwnsDucts =>
            (recovery != null && boundedMapKind == AffineCycleAdmission.MapKind.GeneralDuct) ||
            requestedRecovery?.Kind == AffineCycleAdmission.MapKind.GeneralDuct || recoveryLoadPending ||
            // The saved marker survives explicit disable, even after Legacy takes over.
            (recoveryReentry != null && AtmosphereOverhaulSettings.DuctRecovery);
    }
}

namespace AtmosphereOverhaul.Patches
{
    // Build, copy and install designators all ask this before a blueprint exists.
    [HarmonyPatch(typeof(GenConstruct), nameof(GenConstruct.CanPlaceBlueprintAt))]
    public static class RecoveryUnsupportedPlacementPatch
    {
        public static void Postfix(ref AcceptanceReport __result, BuildableDef entDef, IntVec3 center, Map map,
            Thing thingToIgnore, Thing thing)
        {
            if (!__result.Accepted) return;
            string refusal = AtmosphereOverhaul.RimWorld.RecoveryUnsupportedDevices.PlacementRefusal(entDef, center, map, thingToIgnore, thing);
            if (refusal != null) __result = new AcceptanceReport(refusal);
        }
    }
}
#endif
