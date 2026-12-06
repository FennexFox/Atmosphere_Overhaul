using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace AtmosphereOverhaul.Debugging
{
    // Opt-in, bounded, run-local evidence. No simulation state or global settings
    // are owned here. Callers must capture from completed state under engineLock.
    internal sealed class SimulationObservation
    {
        internal const int Capacity = 4096;
        private readonly object gate = new object();
        private readonly List<string> events = new List<string>();
        private int dropped, errors;
        internal readonly int TargetCell;
        internal SimulationObservation(int targetCell) { TargetCell = targetCell; }

        internal void NoteError() { lock (gate) errors++; }

        // Strings are internal stage/path constants; geometry is a hex fingerprint.
        // A physical tick is a simulated-time label, not a completion wall-clock.
        internal void Record(string stage, string path, int tick, int elapsedTicks,
            int cycle, int sweeps, bool active, bool fallback, int domainTick,
            int cells, int targetRegion, string geometry, int nonfinite,
            double? maxAbsPressureRaw, double? maxWind, double? minTemp, double? maxTemp)
        {
            lock (gate)
            {
                if (events.Count == Capacity) { dropped++; return; }
                events.Add(string.Format(CultureInfo.InvariantCulture,
                    "{{\"sequence\":{0},\"stage\":\"{1}\",\"path\":\"{2}\",\"physicalTick\":{3},\"elapsedTicks\":{4},"
                    + "\"cycle\":{5},\"sweeps\":{6},\"active\":{7},\"globalFallback\":{8},\"domainTick\":{9},"
                    + "\"activeCells\":{10},\"targetRegion\":{11},\"geometry\":\"{12}\",\"nonfinite\":{13},"
                    + "\"maxAbsPressureRaw\":{14},\"maxWindMps\":{15},\"minTempC\":{16},\"maxTempC\":{17}}}",
                    events.Count + 1, stage, path, tick, elapsedTicks, cycle, sweeps,
                    active ? "true" : "false", fallback ? "true" : "false", domainTick,
                    cells, targetRegion, geometry, nonfinite, Number(maxAbsPressureRaw),
                    Number(maxWind), Number(minTemp), Number(maxTemp)));
            }
        }

        private static string Number(double? n)
        {
            return n.HasValue && !double.IsNaN(n.Value) && !double.IsInfinity(n.Value)
                ? n.Value.ToString("R", CultureInfo.InvariantCulture) : "null";
        }

        internal string Export(int mapId, int width, int height, string mvid)
        {
            lock (gate)
            {
                return string.Format(CultureInfo.InvariantCulture,
                    "{{\"schema\":\"ao.simulation-observation.v1\",\"mapId\":{0},\"width\":{1},\"height\":{2},"
                    + "\"assemblyMvid\":\"{3}\",\"targetCell\":{4},\"capacity\":{5},\"dropped\":{6},\"errors\":{7},\"events\":[{8}]}}",
                    mapId, width, height, mvid, TargetCell, Capacity, dropped, errors,
                    string.Join(",", events));
            }
        }
    }
}
