#if AO_B10_GMRES
using System;
using AtmosphereOverhaul.Simulation.Patches;

namespace AtmosphereOverhaul.Simulation
{
    // Single map-thread publisher and reader. No worker may access this copy.
    // TemporalPatchDomain already clones the patch arrays on publication.
    internal sealed class CompletedMistView
    {
        internal float[] Mist { get; private set; }
        internal TemporalPatchSnapshot Patch { get; private set; }
        internal int Tick { get; private set; } = -1;
        internal float Threshold { get; private set; }
        internal float Release { get; private set; }

        internal void Publish(float[] coarse, TemporalPatchSnapshot patch, int tick, float threshold, float release)
        {
            if (coarse == null || coarse.Length == 0 || tick < Tick ||
                (Mist != null && Mist.Length != coarse.Length))
                throw new InvalidOperationException("Invalid completed mist publication.");
            if (Mist == null) Mist = new float[coarse.Length];
            Array.Copy(coarse, Mist, coarse.Length);
            Patch = patch;
            Threshold = threshold;
            Release = release;
            Tick = tick;
        }
    }
}
#endif
