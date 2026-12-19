using System;
using System.Globalization;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    // A fresh GeneralDuct activation inherits the
    // Legacy duct flow. For at most Cuts cuts the Record screen may use the
    // working-set limit while the largest terminal flow strictly falls; it
    // ends for the session once a cut is within the normal screen.
    // A cut that joins terminals arms it again (RecoveryJoinWatch). That cut
    // has no earlier flow through the joined path, so it only has to stay
    // within the working limit; every later cut must fall as usual.
    // Session-local: never saved. A load arms it only when the saved flow is
    // already above the normal screen, that is, when a warm-up was running.
    internal sealed partial class RecoveryWarmup
    {
        internal const int Cuts = 10;

        // Fan-rated Record screen for GeneralDuct. A duct fan's free
        // delivery is DuctNetwork.FanMaxFlow per fan at full speed; a grille
        // may carry at most what all fans drive plus pressure relaxation, so
        // allow FanRatedFactor x the summed rating. Never below the default
        // screen, never above the working-set limit or GuardedPortBlock.MaxQ.
        // Open roof cowls add the flow their outdoor head can drive.
        internal const double FanRatedFactor = 1.5;
        internal static double FanRatedLimit(double defaultQ, double workingQ, int fans, double skyQ = 0)
        {
            if (fans < 0 || !(skyQ >= 0) || fans == 0 && skyQ == 0 || !(defaultQ > 0) || !(workingQ >= defaultQ)) return defaultQ;
            double rated = FanRatedFactor * (DuctNetwork.FanMaxFlow * fans + skyQ);
            return Math.Max(defaultQ, Math.Min(Math.Min(workingQ, GuardedPortBlock.MaxQ), rated));
        }

        private readonly object gate = new object();
        private int used = -1; // -1 unarmed, otherwise completed warm-up cuts
        private bool joined;   // the next cut joins terminals
        partial void NoteSettled(bool value);
        private readonly StringBuilder log = new StringBuilder();

        internal void Arm()
        {
            lock (gate) { used = 0; joined = false; NoteSettled(false); log.Clear(); }
        }

        internal void ArmJoin()
        {
            lock (gate) { used = 0; joined = true; NoteSettled(false); }
        }

        internal bool Active { get { lock (gate) return used >= 0; } }

        // Main thread: the settle or failure line since the last call.
        internal string TakeLog()
        {
            lock (gate)
            {
                if (log.Length == 0) return null;
                string text = log.ToString();
                log.Clear();
                return text;
            }
        }

        // Worker, before Record. Returns the screen for this cut, or throws
        // (and so quarantines) when the rule fails. Nothing is written yet.
        internal double Limit(double[] exact, double[] prior, double fPerQ, double normalQ, double workingQ)
        {
            lock (gate)
            {
                if (used < 0) return normalQ;
                var culture = CultureInfo.InvariantCulture;
                double now = MaxAbs(exact, fPerQ), before = MaxAbs(prior, 1d);
                int cut = used + 1;
                bool first = joined;
                joined = false;
                if (now <= normalQ)
                {
                    // An ordinary opening never left the normal screen.
                    if (!first)
                        log.AppendFormat(culture, "warm-up cut {0}: max|Q| {1:0.###} <= {2:R} Q, settled; normal screen from now on.\n",
                            cut, now, normalQ);
                    used = -1;
                    NoteSettled(true);
                    return normalQ;
                }
                string failure = cut > Cuts ? "did not settle within " + Cuts + " cuts"
                    : !first && !(now < before) ? "max|Q| did not decrease"
                    : !(now <= workingQ) ? "max|Q| above the working limit " + workingQ.ToString("R", culture) + " Q" : null;
                if (failure != null)
                {
                    log.AppendFormat(culture, "warm-up cut {0}: max|Q| {1:0.###} (prior {2:0.###}), normal screen {3:R} Q; FAILED: {4}\n",
                        cut, now, before, normalQ, failure);
                    used = -1;
                    throw new InvalidOperationException(string.Format(culture,
                        "AffineDynamicSolve: recovery warm-up {0} (cut {1}, max|Q| {2:0.###}, prior {3:0.###}, screen {4:R} Q)",
                        failure, cut, now, before, normalQ));
                }
                if (first)
                    log.AppendFormat(culture, "joined terminals: max|Q| {0:0.###} (prior {1:0.###}) is above the normal screen {2:R} Q; working limit {3:R} Q for at most {4} cuts while it falls.\n",
                        now, before, normalQ, workingQ, Cuts);
                used = cut;
                return workingQ;
            }
        }

        private static double MaxAbs(double[] values, double scale)
        {
            double max = 0;
            if (values != null) foreach (double v in values) max = Math.Max(max, Math.Abs(v / scale));
            return max;
        }
    }

    // Worker only. Reports the cut on which two open terminals share a duct
    // component that they did not share on the previous cut: a new grille, an
    // opened grille or cowl, or a pipe that joins two networks. Closing,
    // removing or splitting reports nothing.
    internal sealed class RecoveryJoinWatch
    {
        private System.Collections.Generic.Dictionary<int, int> last;

        internal void Reset() { last = null; }

        // first is true on the first cut after a reset, which never reports.
        internal bool Update(int[] terminals, int[] components, out bool first)
        {
            first = last == null;
            bool join = false;
            for (int a = 0; a < terminals.Length && !first && !join; a++)
                for (int b = a + 1; b < terminals.Length && !join; b++)
                    join = components[a] == components[b] &&
                        !(last.TryGetValue(terminals[a], out int x) && last.TryGetValue(terminals[b], out int y) && x == y);
            var next = new System.Collections.Generic.Dictionary<int, int>();
            for (int i = 0; i < terminals.Length; i++) next[terminals[i]] = components[i];
            last = next;
            return join;
        }
    }
}
