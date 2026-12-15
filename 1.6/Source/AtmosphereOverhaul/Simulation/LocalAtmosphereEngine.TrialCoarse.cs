#if AO_B10_BOUNDED
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Trial diagnostic only. Mirrors the enclosure selection in
        // RequireBoundedSupportBudget but never throws at a cap, never rebuilds
        // caches and never changes admission. Call under the engine lock after
        // an admission attempt has prepared the enclosure partition.
        internal string DescribeCoarseSupport(DuctNetwork net, bool general)
        {
            if (enclosureOf == null || enclosureOf.Length != Size || aggregateOf == null || aggregateOf.Length != Size)
                return "coarse=unavailable (no enclosure partition)";
            var rows = new List<(int Id, bool Duct, int Cells, int Groups, bool Partial)>();
            int ductGroups = 0, ductCells = 0, sealedGroups = 0, sealedCells = 0, skippedOpen = 0, skippedLarge = 0;
            for (int e = 1; e < enclosureCount.Count; e++)
            {
                int port = -1;
                if (net?.Grilles != null)
                    foreach (var grille in net.Grilles)
                        if ((uint)grille.Port < (uint)Size && enclosureOf[grille.Port] == e &&
                            (!general || ObstacleMask[grille.Port] > 0f))
                        { port = grille.Port; break; }
                int count = enclosureCount[e], start = enclosureStart[e];
                bool partial = false;
                if (port >= 0)
                {
                    if (enclosureBoundaryCount[e] != 0)
                    {
                        if (BoundedReachesEdge(port)) { skippedOpen++; continue; }
                        for (int k = 0; k < enclosureBoundaryCount[e]; k++)
                            if (ObstacleMask[boundaryNeighbour[enclosureBoundaryStart[e] + k]] > 0f) { partial = true; break; }
                    }
                }
                else
                {
                    if (enclosureBoundaryCount[e] != 0) { skippedOpen++; continue; }
                    if (count > RestrictedAtmosphericSupport.MaxCells) { skippedLarge++; continue; }
                    bool roofed = true;
                    for (int k = 0; k < count; k++)
                        if (enclosureHole[enclosureCells[start + k]]) { roofed = false; break; }
                    if (!roofed) { skippedOpen++; continue; }
                }
                int groups = 0;
                for (int k = 0; k < count; k++)
                {
                    int c = enclosureCells[start + k];
                    if (aggregateCells[aggregateStart[aggregateOf[c]]] == c) groups++;
                }
                if (port >= 0) { ductGroups += groups; ductCells += count; }
                else { sealedGroups += groups; sealedCells += count; }
                rows.Add((e, port >= 0, count, groups, partial));
            }
            var b = new StringBuilder();
            b.Append("coarse total groups/cells=").Append(ductGroups + sealedGroups).Append('/').Append(ductCells + sealedCells)
                .Append(" (caps ").Append(GuardedPortBlock.MaxCoarseGroups).Append('/').Append(GuardedPortBlock.MaxCoarseCells).Append(")")
                .Append(", grille enclosures=").Append(rows.Count(r => r.Duct)).Append(" groups/cells=").Append(ductGroups).Append('/').Append(ductCells)
                .Append(", grille-less sealed enclosures=").Append(rows.Count(r => !r.Duct)).Append(" groups/cells=").Append(sealedGroups).Append('/').Append(sealedCells)
                .Append(", skipped open/large=").Append(skippedOpen).Append('/').Append(skippedLarge)
                .Append("; largest:");
            foreach (var r in rows.OrderByDescending(r => r.Groups).ThenByDescending(r => r.Cells).Take(6))
            {
                int first = enclosureCells[enclosureStart[r.Id]];
                b.Append(' ').Append(r.Duct ? "grille" : "sealed").Append("#").Append(r.Id)
                    .Append("@(").Append(first % Width).Append(',').Append(first / Width).Append(")")
                    .Append(" cells=").Append(r.Cells).Append(" groups=").Append(r.Groups);
                if (r.Partial) b.Append(" partial");
                b.Append(';');
            }
            return b.ToString();
        }
    }
}
#endif
