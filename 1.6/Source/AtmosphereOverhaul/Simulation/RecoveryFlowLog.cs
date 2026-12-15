using System;
using System.Globalization;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    // TR-0005 diagnostics only. Reads committed grille flow, port cells and
    // fan commands after a GeneralDuct cut settles. Never writes state.
    // The worker may already be recording the next cut, so a line can mix
    // the settled cut with the next record; summaries are unaffected.
    public sealed class RecoveryFlowLog
    {
        internal const int SampleCuts = 10, SummaryCuts = 600;
        internal const double Deadband = 1e-6, Strong = 1.0;
        private int[] ids = Array.Empty<int>();
        private double[] min, max, last, lastStrong;
        private int[] reversals, strongReversals;
        private int cuts, windowStart = -1;

        private void Reset(int[] grilleIds, int tick)
        {
            ids = grilleIds;
            int n = ids.Length;
            min = new double[n]; max = new double[n]; last = new double[n]; lastStrong = new double[n];
            reversals = new int[n]; strongReversals = new int[n];
            for (int g = 0; g < n; g++) { min[g] = double.PositiveInfinity; max[g] = double.NegativeInfinity; }
            cuts = 0; windowStart = tick;
        }

        // Returns the lines to log for this cut, or null.
        public string Note(int tick, int[] grilleIds, double[] q, Func<int, string> port, Func<string> extra)
        {
            if (grilleIds.Length != ids.Length || !grilleIds.AsSpan().SequenceEqual(ids)) Reset(grilleIds, tick);
            cuts++;
            for (int g = 0; g < ids.Length; g++)
            {
                double v = q[g];
                if (!double.IsFinite(v)) continue;
                if (v < min[g]) min[g] = v;
                if (v > max[g]) max[g] = v;
                if (Math.Abs(v) > Deadband)
                {
                    if (last[g] != 0 && Math.Sign(v) != Math.Sign(last[g])) reversals[g]++;
                    last[g] = v;
                }
                if (Math.Abs(v) > Strong)
                {
                    if (lastStrong[g] != 0 && Math.Sign(v) != Math.Sign(lastStrong[g])) strongReversals[g]++;
                    lastStrong[g] = v;
                }
            }
            var c = CultureInfo.InvariantCulture;
            StringBuilder text = null;
            if (cuts % SampleCuts == 0)
            {
                text = new StringBuilder();
                text.AppendFormat(c, "flow sample at {0}:", tick);
                for (int g = 0; g < ids.Length; g++)
                    text.AppendFormat(c, " g{0} Q={1:+0.00;-0.00;0.00} {2};", ids[g], q[g], port(g));
                text.Append(" ").Append(extra());
            }
            if (cuts >= SummaryCuts)
            {
                text = text == null ? new StringBuilder() : text.Append('\n');
                text.AppendFormat(c, "flow summary ticks {0}-{1} ({2} cuts, reversal deadband {3:g} Q, strong |Q|>{4:0.#}):",
                    windowStart, tick, cuts, Deadband, Strong);
                for (int g = 0; g < ids.Length; g++)
                    text.AppendFormat(c, " g{0} min/max {1:0.00}/{2:0.00} max|Q| {3:0.00} reversals {4} strong {5};",
                        ids[g], min[g], max[g], Math.Max(Math.Abs(min[g]), Math.Abs(max[g])), reversals[g], strongReversals[g]);
                var keep = ids;
                Reset(keep, tick);
            }
            return text?.ToString();
        }
    }
}
