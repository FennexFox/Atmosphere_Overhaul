using System;
using System.Collections.Generic;

namespace AtmosphereOverhaul.Simulation
{
    // Observational extraction of the actual native row inputs. No solver writes.
    // Source-linked by Tests/FrozenPressure. All weights are the effective faces
    // used by the sweep, not nominal room geometry.
    internal static class FrozenPressureRows
    {
        internal const int MaxCells = 4096, MaxPorts = 64;
        internal const int Columns = 20;

        internal static HashSet<int> CheckSupport(int width, int height, int[] cells,
            float[] mask, float[] roof, float[] fx, float[] fz, int[] ports)
        {
            int size = checked(width * height);
            if (width < 3 || height < 3 || cells == null || cells.Length == 0 || cells.Length > MaxCells
                || ports == null || ports.Length > MaxPorts) throw new InvalidOperationException("Frozen capture bounds.");
            CheckLengths(size, mask, roof, fx, fz);
            var support = new HashSet<int>();
            int previous = -1;
            foreach (int i in cells)
            {
                if (i <= previous || i < 0 || i >= size || i % width == 0 || i % width == width - 1
                    || i / width == 0 || i / width == height - 1 || !Finite(mask[i]) || mask[i] <= 0f
                    || !Finite(roof[i]) || roof[i] <= 0.5f)
                    throw new InvalidOperationException("Frozen support is not canonical interior roofed air.");
                support.Add(i); previous = i;
            }
            foreach (int port in ports)
                if (port < 0 || port >= size || support.Contains(port))
                    throw new InvalidOperationException("Frozen support touches a grille or invalid port.");
            var reached = new HashSet<int>(); var queue = new Queue<int>();
            queue.Enqueue(cells[0]); reached.Add(cells[0]);
            while (queue.Count != 0)
            {
                int i = queue.Dequeue();
                int[] ns = { i - 1, i + 1, i - width, i + width };
                float[] ws = { fx[i - 1], fx[i], fz[i - width], fz[i] };
                for (int d = 0; d < 4; d++)
                {
                    if (!Finite(ws[d]) || ws[d] < 0f) throw new InvalidOperationException("Invalid face weight.");
                    if (ws[d] == 0f) continue;
                    if (!support.Contains(ns[d])) throw new InvalidOperationException("Frozen support has a crossing face.");
                    if (reached.Add(ns[d])) queue.Enqueue(ns[d]);
                }
            }
            if (reached.Count != cells.Length) throw new InvalidOperationException("Frozen support is disconnected.");
            return support;
        }

        internal static double[][] Capture(int width, int height, int[] cells,
            float[] mask, float[] roof, float[] fx, float[] fz, int[] ports,
            float[] alpha, float[] beta, float[] pn, float[] rhs, float[] p, float[] stored,
            int[] enclosure, int[] aggregate, IList<int> enclosureCount, IList<int> aggregateCount,
            float[] divergence, float[] temperature)
        {
            CheckSupport(width, height, cells, mask, roof, fx, fz, ports);
            int size = checked(width * height);
            CheckLengths(size, alpha, beta, pn, rhs, p, stored, divergence, temperature);
            if (enclosure == null || aggregate == null || enclosure.Length != size || aggregate.Length != size
                || enclosureCount == null || aggregateCount == null)
                throw new InvalidOperationException("Native partition unavailable.");
            int e = enclosure[cells[0]];
            if (e <= 0 || e >= enclosureCount.Count || enclosureCount[e] != cells.Length)
                throw new InvalidOperationException("Not a complete native enclosure.");
            var counts = new Dictionary<int, int>();
            var rows = new double[cells.Length][];
            for (int k = 0; k < cells.Length; k++)
            {
                int i = cells[k], g = aggregate[i];
                if (enclosure[i] != e || g <= 0 || g >= aggregateCount.Count || alpha[i] <= 0f
                    || alpha[i] != alpha[cells[0]] || beta[i] != 0f)
                    throw new InvalidOperationException("Unsupported native partition or storage/sky coefficient.");
                int count; counts.TryGetValue(g, out count); counts[g] = count + 1;
                float fl = fx[i - 1], fr = fx[i], fd = fz[i - width], fu = fz[i];
                // Mirror the managed sweep's float addition order. The independent
                // reference also reconstructs the mathematical diagonal in double.
                float diag = fl + fr + fd + fu + alpha[i] + beta[i];
                double[] row = { i, mask[i], roof[i], alpha[i], beta[i], pn[i], rhs[i], p[i], stored[i],
                    fl, fr, fd, fu, diag, e, g, enclosureCount[e], aggregateCount[g], divergence[i], temperature[i] };
                foreach (double value in row) if (!Finite(value)) throw new InvalidOperationException("Nonfinite native row.");
                rows[k] = row;
            }
            foreach (var pair in counts) if (pair.Value != aggregateCount[pair.Key])
                throw new InvalidOperationException("Partial native aggregate.");
            return rows;
        }
        private static void CheckLengths(int size, params float[][] arrays)
        {
            foreach (var a in arrays) if (a == null || a.Length != size)
                throw new InvalidOperationException("Invalid native array dimensions.");
        }
        private static bool Finite(double x) { return !double.IsNaN(x) && !double.IsInfinity(x); }
    }
}
