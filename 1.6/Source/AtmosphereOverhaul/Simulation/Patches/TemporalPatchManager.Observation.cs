using System;
using AtmosphereOverhaul.Debugging;

namespace AtmosphereOverhaul.Simulation.Patches
{
    public sealed partial class TemporalPatchManager
    {
        internal SimulationObservation RegressionObservation { get; set; }

        internal void ObserveRegression(string stage, string path, int tick,
            int elapsedTicks = 0, int cycle = 0, int sweeps = 0, bool snapshot = false)
        {
            var observer = RegressionObservation;
            if (observer == null) return;
            try
            {
                var topology = domain == null ? null : domain.Topology;
                int domainTick = domain == null ? -1 : domain.SimulationTick;
                int cells = topology == null ? 0 : topology.ActiveCells.Length;
                int region = topology == null ? 0 : topology.Region[observer.TargetCell];
                // Stable membership fingerprint, not a runtime component ID.
                ulong hash = 14695981039346656037UL;
                if (topology != null)
                {
                    foreach (int i in topology.ActiveCells)
                    {
                        unchecked
                        {
                            hash = (hash ^ (uint)i) * 1099511628211UL;
                            hash = (hash ^ topology.Region[i]) * 1099511628211UL;
                        }
                    }
                }
                int nonfinite = 0;
                double? maxPressure = null, maxWind = null, minTemp = null, maxTemp = null;
                var sample = snapshot && domain != null ? domain.Snapshot : null;
                if (sample != null && sample.SimulationTick == domainTick && sample.Topology == topology)
                {
                    for (int i = 0; i < cells; i++)
                    {
                        double p = sample.Pressure[i], t = sample.Temperature[i];
                        double vx = sample.VelocityX[i], vz = sample.VelocityZ[i];
                        if (!ObservationFinite(p) || !ObservationFinite(t) || !ObservationFinite(vx) || !ObservationFinite(vz))
                        { nonfinite++; continue; }
                        double v = Math.Sqrt(vx * vx + vz * vz);
                        maxPressure = Math.Max(maxPressure ?? 0d, Math.Abs(p));
                        maxWind = Math.Max(maxWind ?? 0d, v);
                        minTemp = Math.Min(minTemp ?? t, t);
                        maxTemp = Math.Max(maxTemp ?? t, t);
                    }
                }
                observer.Record(stage, path, tick, elapsedTicks, cycle, sweeps,
                    Active, UseGlobalSubcycling, domainTick, cells, region,
                    topology == null ? "" : hash.ToString("x16"), nonfinite,
                    maxPressure, maxWind, minTemp, maxTemp);
            }
            catch (Exception) { observer.NoteError(); }
        }

        private static bool ObservationFinite(double n) { return !double.IsNaN(n) && !double.IsInfinity(n); }
    }
}
