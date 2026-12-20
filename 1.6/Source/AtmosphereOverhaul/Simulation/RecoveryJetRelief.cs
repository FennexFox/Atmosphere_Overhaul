using System;
using System.Globalization;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    // A running jet drives rooms and ports beyond the pressure envelope and
    // the transport screen on purpose. While one runs on a GeneralDuct map the
    // envelope is suspended and the flow limits are GuardedPortBlock.MaxQ; the
    // finite checks stay. After the last jet stops the ordinary limits return
    // on the first cut that enters within them, and at most MaxCuts cuts may
    // pass before that. A later cut fails before any write and the ordinary
    // quarantine follows. Session-local: never saved, a load arms it again.
    internal sealed class RecoveryJetRelief
    {
        internal const int MaxCuts = 600;

        private readonly object gate = new object();
        private int used = -1; // -1 unarmed, otherwise cuts since a jet ran
        private bool ran;
        private readonly StringBuilder log = new StringBuilder();

        internal void Reset()
        {
            lock (gate) { used = -1; ran = false; }
        }

        internal void Arm()
        {
            lock (gate) used = 0;
        }

        internal bool Active { get { lock (gate) return used >= 0; } }

        // Main thread: the start, settle or failure lines since the last call.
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

        // Worker, a cut with every port shut. Nothing is screened there, but the
        // cut counts, so a later opening cannot use a relief past its bound.
        internal void CountClosed(bool running)
        {
            lock (gate)
            {
                if (used < 0 || running || ++used <= MaxCuts) return;
                if (ran) log.Append("jet stopped: relief ended with every grille shut; ordinary limits from this cut.\n");
                used = -1;
                ran = false;
            }
        }

        // Worker, at cut entry, before anything is written. True relaxes the
        // limits of this cut. settled is true once, on the first ordinary cut.
        internal bool Relax(bool running, double peakPa, double seedQ, double normalQ, out bool settled)
        {
            settled = false;
            lock (gate)
            {
                if (used < 0) return false;
                var culture = CultureInfo.InvariantCulture;
                if (!(peakPa >= 0 && peakPa <= double.MaxValue) || !(seedQ >= 0 && seedQ <= double.MaxValue) || !(normalQ > 0))
                {
                    used = -1;
                    throw new InvalidOperationException("AffineDynamicSolve: recovery jet relief saw non-finite pressure or flow");
                }
                if (running)
                {
                    if (!ran)
                        log.AppendFormat(culture, "jet running: pressure envelope suspended and flow limits at {0:0} Q (finite checks stay) until it stops and the air settles.\n",
                            GuardedPortBlock.MaxQ);
                    ran = true;
                    used = 0;
                    return true;
                }
                if (peakPa < GuardedPortBlock.MaxPa && seedQ <= normalQ)
                {
                    if (ran)
                        log.AppendFormat(culture, "jet stopped: duct-coupled max|p| {0:0} Pa, max|Q| {1:0.###} Q after {2} cuts; ordinary limits from this cut.\n",
                            peakPa, seedQ, used);
                    used = -1;
                    ran = false;
                    settled = true;
                    return false;
                }
                if (++used <= MaxCuts) return true;
                string failure = string.Format(culture,
                    "recovery jet relief did not settle within {0} cuts (max|p| {1:0} Pa, max|Q| {2:0.###} Q, screen {3:R} Q)",
                    MaxCuts, peakPa, seedQ, normalQ);
                used = -1;
                log.Append("FAILED: ").Append(failure).Append('\n');
                throw new InvalidOperationException("AffineDynamicSolve: " + failure);
            }
        }
    }
}
