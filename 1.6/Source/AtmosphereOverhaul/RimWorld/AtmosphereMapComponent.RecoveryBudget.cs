#if RW17
using AtmosphereOverhaul.Simulation;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Session-only. An edit whose rooms exceed a solver resource cap goes
        // to Legacy with the edit, like a map above the device limits, instead
        // of stopping Recovery at the next launch.
        private string recoverySupportCause;

        // Preflight only: true when the prospective geometry fits. Never
        // changes the map; other refusals still throw.
        private bool SupportWithinBudget(LocalAtmosphereEngine geometry, DuctNetwork graph,
            AffineCycleAdmission.DeviceCommands commands)
        {
            try { geometry.RequireBoundedSupportBudget(graph, boundedMapKind, settings, commands); return true; }
            catch (GuardedPortBlock.ResourceLimitException limit) when (RecoveryFallbackEligible)
            {
                recoverySupportCause = $"duct rooms above the solver budget ({limit.Kind} {limit.Actual} > {limit.Limit})";
                NoteArrivedForcing();
                return false;
            }
        }
    }
}
#endif
