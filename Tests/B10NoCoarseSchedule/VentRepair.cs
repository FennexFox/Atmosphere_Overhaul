using System;
using System.Collections.Generic;
using System.Linq;

namespace AtmosphereOverhaul.Simulation;

// Test-only partial shares the represented row, resource, interval and raw residual guards.
// The preflight in VentReplay has already run the native-linked control on the same rows.
internal static partial class GuardedPortBlock
{
    internal static VentReplay.Arm VentRepair(Input a, int[] order, int[] enclosure)
    {
        RequireAffineResourceBudget(a);
        RequireAffineSeed(a, false);
        var packed = new VentPackedSweep(a, order);
        var p = (float[])a.Pressure.Clone();
        var working = (double[])a.InitialFlow.Clone();
        bool skew = order.Any(g => order.Any(h => a.Y[g,h] != a.Y[h,g]));
        var fine = NativeGroups(a, enclosure);
        var rooms = fine.GroupBy(g => enclosure[g[0]]).Select(part => part.SelectMany(g => g).ToArray()).ToArray();
        var roomInput = new Input {
            Width = a.Width, Height = a.Height, Pressure = p, CoarseGroups = rooms, Ports = a.Ports,
            Mask = a.Mask, X = a.X, Z = a.Z, Alpha = a.Alpha, Beta = a.Beta, Y = a.Y
        };
        var coarse = BuildCoarse(roomInput, skew);
        var frames = new List<object>();
        var old = new float[p.Length];
        for (int sweep = 1; sweep <= 24; sweep++)
        {
            double maxPa = 0, maxQ = 0;
            if (sweep == 1) Observe(a, p, ref maxPa, ref maxQ);
            packed.Sweep(p, working, ref maxPa, ref maxQ);
            var exact = Observe(a, p, ref maxPa, ref maxQ);
            var info = new Dictionary<string,object> { ["sweep"] = sweep, ["epoch"] = 1, ["coarse"] = sweep % 8 == 0 };
            if (sweep % 8 == 0)
            {
                Array.Copy(p, old, p.Length);
                var shift = AggregateShift(a, fine, p, exact);
                for (int i = 0; i < fine.Length; i++)
                    foreach (int c in fine[i]) p[c] += (float)shift[i];
                exact = Observe(a, p, ref maxPa, ref maxQ);
                CheckStoredResidual(a, fine, old, p, out _, out double agAfter, out double agLimit);
                info["aggregateResidualAfter"] = agAfter;
                info["aggregateResidualLimit"] = agLimit;
                if (!skew)
                {
                    var upper = StoredUpper(a, fine, old, p);
                    info["aggregateEnergyUpper"] = upper;
                    Need(Finite(upper) && upper <= 0, $"aggregate stored energy sweep {sweep}, upper={upper:R}, peakPa={maxPa:R}, peakQ={maxQ:R}");
                }

                // Reassemble from the actual stored pressures and the full affine response.
                // ApplyCoarse checks the accepted store using the raw Y, including its skew.
                Array.Copy(p, old, p.Length);
                var frame = new Frame { ResidualGuardUsed = skew, MaxPressurePa = maxPa, MaxFlowQ = maxQ };
                working = ApplyCoarse(a, coarse, p, exact, frame, true);
                maxPa = frame.MaxPressurePa;
                maxQ = frame.MaxFlowQ;
                CheckStoredResidual(a, rooms, old, p, out _, out double after, out double limit);
                info["coarseResidualAfter"] = after;
                info["coarseResidualLimit"] = limit;
                if (!skew)
                {
                    if (frame.CoarseSkippedEnergy)
                    {
                        info["coarseSkippedEnergyUpper"] = frame.CoarseSkippedEnergyUpper;
                        info["coarseUnchanged"] = old.SequenceEqual(p) && exact.SequenceEqual(working);
                    }
                    else info["coarseEnergyUpper"] = frame.CoarseEnergyUpper;
                }
            }
            info["maxPa"] = maxPa;
            info["maxQ"] = maxQ;
            frames.Add(info);
        }
        return new VentReplay.Arm(p, working, new { sweeps = 24, aggregatePasses = 72, enclosureSolves = 3 }, frames.ToArray());
    }

    // Rebuild the seed order and within-group breadth-first traversal of BuildAggregates.
    private static int[][] NativeGroups(Input a, int[] enclosure)
    {
        bool Passage(int i)
        {
            bool l = a.X[i-1] > 0, r = a.X[i] > 0, d = a.Z[i-a.Width] > 0, u = a.Z[i] > 0;
            return l && r && !d && !u || d && u && !l && !r;
        }
        var seen = new bool[enclosure.Length];
        var groups = new List<int[]>();
        for (int i = 0; i < enclosure.Length; i++)
        {
            if (enclosure[i] == 0 || seen[i]) continue;
            seen[i] = true;
            var cells = new List<int> { i };
            if (!Passage(i))
            for (int head = 0; head < cells.Count; head++)
            for (int k = 0; k < 4; k++)
            {
                int c = cells[head], j = Neighbour(c, a.Width, k);
                if (Face(a,c,k) <= 0 || seen[j] || enclosure[j] != enclosure[i] || Passage(j)) continue;
                cells.Add(j);
                seen[j] = true;
            }
            Need(a.CoarseGroups.Any(g => g.Length == cells.Count && cells.ToHashSet().SetEquals(g)),
                "native aggregate differs from refined partition");
            groups.Add(cells.ToArray());
        }
        Need(groups.Count == a.CoarseGroups.Length, "incomplete native support");
        return groups.ToArray();
    }

    // Same 24 Gauss-Seidel passes as DeflateEnclosures, solving the small
    // ported subset together. Retain the native face-form first stage.
    private static double[] AggregateShift(Input a, int[][] groups, float[] p, double[] exact)
    {
        var id = new int[p.Length];
        Array.Fill(id, -1);
        int n = groups.Length;
        var r = new double[n];
        var b = new double[n,n];
        var shift = new double[n];
        for (int g = 0; g < n; g++)
            foreach (int i in groups[g]) id[i] = g;
        for (int g = 0; g < n; g++)
        {
            foreach (int i in groups[g])
            {
                r[g] += a.Rhs[i] + (double)a.Alpha[i] * ((double)a.Pn[i] - p[i]) - (double)a.Beta[i]*p[i];
                b[g,g] += a.Alpha[i] + a.Beta[i];
            }
            foreach (int i in groups[g])
            for (int k = 0; k < 4; k++)
            {
                int j = Neighbour(i, a.Width, k);
                double f = Face(a,i,k);
                if (f <= 0 || id[j] == g) continue;
                r[g] -= f * ((double)p[i] - p[j]);
                b[g,g] += f;
                if (id[j] >= 0) b[g,id[j]] -= f;
            }
        }
        var ports = a.Ports.Select(c => id[c]).ToArray();
        var block = ports.Where(g => g >= 0).Distinct().ToArray();
        var free = Enumerable.Range(0,n).Except(block).ToArray();
        for (int i = 0; i < ports.Length; i++)
        {
            int g = ports[i];
            if (g < 0) continue;
            r[g] -= exact[i];
            for (int j = 0; j < ports.Length; j++)
                if (ports[j] >= 0) b[g,ports[j]] += a.Y[i,j];
        }
        int m = block.Length;
        var matrix = new double[m,m];
        for (int i = 0; i < m; i++)
        for (int j = 0; j < m; j++) matrix[i,j] = b[block[i],block[j]];
        // Only the factor is symmetrized. The residual uses the raw response.
        SymmetricPreconditioner(matrix);
        var factor = Factor(matrix);
        var rhs = new double[m];
        for (int step = 0; step < 24; step++)
        {
            foreach (int g in free)
            {
                double sum = r[g];
                for (int j = 0; j < n; j++) if (j != g) sum -= b[g,j]*shift[j];
                Need(b[g,g] > 0, "invalid aggregate diagonal");
                shift[g] = sum/b[g,g];
            }
            for (int i = 0; i < m; i++)
            {
                int g = block[i];
                rhs[i] = r[g];
                foreach (int j in free) rhs[i] -= b[g,j]*shift[j];
            }
            var x = SolveFactor(factor,rhs);
            for (int i = 0; i < m; i++) shift[block[i]] = x[i];
        }
        return shift;
    }

    // Interval upper bound on d' (B (p + d/2) - b) for symmetric inputs.
    private static double StoredUpper(Input a, int[][] groups, float[] old, float[] p)
    {
        I Mid(int i) => I.Mul(new I(.5), I.Add(new I(p[i]),new I(old[i])));
        var energy = new I(0);
        foreach (var group in groups)
        foreach (int i in group)
        {
            if (old[i] == p[i]) continue;
            var v = I.Add(I.Mul(new I(Diag(a,i)), Mid(i)), new I(-a.Rhs[i]));
            v = I.Add(v, I.Mul(new I(-a.Alpha[i]), new I(a.Pn[i])));
            for (int k = 0; k < 4; k++)
                v = I.Add(v, I.Mul(new I(-Face(a,i,k)), Mid(Neighbour(i,a.Width,k))));
            for (int g = 0; g < a.Ports.Length; g++)
            {
                if (a.Ports[g] != i) continue;
                v = I.Add(v, new I(a.F0[g]));
                for (int h = 0; h < a.Ports.Length; h++)
                    v = I.Add(v, I.Mul(new I(a.Y[g,h]), Mid(a.Ports[h])));
            }
            energy = I.Add(energy, I.Mul(v, I.Add(new I(p[i]), new I(-old[i]))));
        }
        return energy.Hi;
    }
}
