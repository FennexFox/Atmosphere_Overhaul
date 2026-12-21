using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    // Diagnostics only. One summary window of a map: cut cost, queue depth,
    // solver ownership, handoffs and solve residuals. Nothing here is saved
    // or read by admission, refusal or handoff decisions.
    internal sealed class RecoverySummaryWindow
    {
        internal readonly int Start;
        private int lastTick;
        private readonly List<double> cutMs = new List<double>();
        private readonly List<double> residuals = new List<double>();
        private readonly SortedDictionary<string, int> handoffs = new SortedDictionary<string, int>(StringComparer.Ordinal);
        private double legacyMsTotal;
        private int legacyCycles, maxQueue, recoveryTicks, legacyTicks, waitingTicks;
        private double worstRatio = double.NaN;

        internal RecoverySummaryWindow(int start)
        {
            Start = lastTick = start;
        }

        internal int Cuts => cutMs.Count;
        internal int LegacyCycles => legacyCycles;
        internal int RecoveryTicks => recoveryTicks;
        internal int LegacyTicks => legacyTicks;
        internal int WaitingTicks => waitingTicks;

        // Elapsed game ticks since the last call go to the owner seen now.
        // waiting: Legacy runs while Recovery waits to re-enter.
        internal void Advance(int tick, bool recovery, bool waiting)
        {
            int span = tick - lastTick;
            if (span <= 0) return;
            lastTick = tick;
            if (recovery) recoveryTicks += span;
            else
            {
                legacyTicks += span;
                if (waiting) waitingTicks += span;
            }
        }

        internal void NoteCut(double workerMs, int queue, double initialResidual, double finalResidual)
        {
            if (IsFinite(workerMs) && workerMs >= 0d) cutMs.Add(workerMs);
            if (queue > maxQueue) maxQueue = queue;
            if (!IsFinite(finalResidual)) return;
            residuals.Add(finalResidual);
            if (IsFinite(initialResidual) && initialResidual > 0d)
            {
                double ratio = finalResidual / initialResidual;
                if (double.IsNaN(worstRatio) || ratio > worstRatio) worstRatio = ratio;
            }
        }

        internal void NoteLegacy(double workerMs)
        {
            if (!IsFinite(workerMs) || workerMs < 0d) return;
            legacyCycles++;
            legacyMsTotal += workerMs;
        }

        internal void NoteHandoff(string cause)
        {
            string key = string.IsNullOrEmpty(cause) ? "unknown" : cause;
            handoffs.TryGetValue(key, out int n);
            handoffs[key] = n + 1;
        }

        // Nearest rank on the sorted values; NaN when empty.
        internal static double Percentile(List<double> values, double p)
        {
            if (values == null || values.Count == 0) return double.NaN;
            var sorted = values.ToArray();
            Array.Sort(sorted);
            int rank = (int)Math.Ceiling(p * sorted.Length);
            return sorted[Math.Min(sorted.Length, Math.Max(1, rank)) - 1];
        }

        internal string Format(int end)
        {
            var c = CultureInfo.InvariantCulture;
            var b = new StringBuilder();
            int total = recoveryTicks + legacyTicks;
            b.AppendFormat(c, "ticks {0}-{1}: recovery {2} ({3:0}%), legacy {4}, waiting {5}", Start, end,
                recoveryTicks, total == 0 ? 0d : 100d * recoveryTicks / total, legacyTicks, waitingTicks);
            if (cutMs.Count == 0) b.Append("; cuts 0");
            else
                b.AppendFormat(c, "; cuts {0}, ms mean {1:0.0} p95 {2:0.0} max {3:0.0}", cutMs.Count,
                    cutMs.Average(), Percentile(cutMs, 0.95), cutMs.Max());
            b.AppendFormat(c, ", queue max {0}", maxQueue);
            if (legacyCycles != 0) b.AppendFormat(c, "; legacy cycles {0}, ms mean {1:0.0}", legacyCycles, legacyMsTotal / legacyCycles);
            if (residuals.Count == 0) b.Append("; residual none");
            else
            {
                b.AppendFormat(c, "; residual max {0:0.###E+0} p95 {1:0.###E+0}", residuals.Max(), Percentile(residuals, 0.95));
                if (!double.IsNaN(worstRatio)) b.AppendFormat(c, " ratio max {0:0.###E+0}", worstRatio);
            }
            b.Append("; handoffs ");
            b.Append(handoffs.Count == 0 ? "0" : string.Join(", ", handoffs.Select(kv => kv.Key + " x" + kv.Value.ToString(c))));
            return b.ToString();
        }

        private static bool IsFinite(double x) => !double.IsNaN(x) && !double.IsInfinity(x);
    }
}
