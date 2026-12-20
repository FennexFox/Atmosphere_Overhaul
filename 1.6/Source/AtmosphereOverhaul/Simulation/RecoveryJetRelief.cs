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
    // quarantine follows. Jet relief is never saved, a load arms it again.
    // A cut with an explosion gets the same relief with the higher BlastMaxQ,
    // until the flow is back under MaxQ. Its progress is saved. Air that a blast heated keeps moving
    // after it first looks calm, so this relief ends only after CalmCuts in a
    // row within both limits. After MaxCuts outside them the map is handed to
    // Legacy, and the queued cuts keep the relief for at most MaxCuts more. A
    // running jet keeps a map outside them by itself, so those cuts count only
    // while the flow still needs BlastMaxQ.
    internal sealed class RecoveryJetRelief
    {
        internal const int MaxCuts = 600, CalmCuts = 100;

        private readonly object gate = new object();
        private int used = -1; // -1 unarmed, otherwise cuts since a jet ran
        private bool ran;
        private bool explosion; // an explosion has not settled yet
        private int calm;       // cuts in a row within both limits since
        private bool blastCut;  // the next cut carries an explosion
        private int flowCuts = -1; // cuts above MaxQ since the explosion, -1 once back under it
        private readonly StringBuilder log = new StringBuilder();

        internal void Reset()
        {
            lock (gate) { blastCut = false; End(); }
        }

        private void End()
        {
            used = flowCuts = -1;
            ran = explosion = false;
            calm = 0;
        }

        private double LimitQ => flowCuts >= 0 ? GuardedPortBlock.BlastMaxQ : GuardedPortBlock.MaxQ;

        // The flow limit of the cut that Relax just relaxed.
        internal double FlowLimitQ { get { lock (gate) return LimitQ; } }

        internal void Arm()
        {
            lock (gate) used = 0;
        }

        internal void ArmExplosion()
        {
            lock (gate) { used = calm = flowCuts = 0; explosion = blastCut = true; }
        }

        // Progress of an unsettled explosion for a save. False when there is none.
        internal bool SaveExplosion(out int usedCuts, out int calmCuts, out int highFlowCuts)
        {
            lock (gate)
            {
                bool open = used >= 0 && explosion;
                usedCuts = open ? used : -1;
                calmCuts = open ? calm : 0;
                highFlowCuts = open ? flowCuts : -1;
                return open;
            }
        }

        internal void RestoreExplosion(int usedCuts, int calmCuts, int highFlowCuts)
        {
            lock (gate)
            {
                used = Math.Max(0, Math.Min(usedCuts, 2 * MaxCuts));
                calm = Math.Max(0, Math.Min(calmCuts, CalmCuts - 1));
                flowCuts = Math.Max(-1, Math.Min(highFlowCuts, 2 * MaxCuts));
                explosion = true;
                blastCut = false;
            }
        }

        internal bool Explosion { get { lock (gate) return used >= 0 && explosion; } }

        internal bool ExplosionOverdue { get { lock (gate) return explosion && (used > MaxCuts || flowCuts > MaxCuts); } }

        private string Source => explosion ? "explosion" : "jet";

        private int Bound => explosion ? 2 * MaxCuts : MaxCuts;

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
                if (used < 0) return;
                calm = 0; // not checked, so not calm
                if (running) return;
                if (blastCut) { blastCut = false; return; }
                if (++used <= MaxCuts) return;
                if (ran) log.Append(Source + " stopped: relief ended with every grille shut; ordinary limits from this cut.\n");
                End();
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
                if (!blastCut && flowCuts >= 0 && (seedQ <= GuardedPortBlock.MaxQ || ++flowCuts > 2 * MaxCuts)) flowCuts = -1;
                if (running)
                {
                    if (!ran)
                        log.AppendFormat(culture, "jet running: pressure envelope suspended and flow limits at {0:0} Q (finite checks stay) until it stops and the air settles.\n",
                            LimitQ);
                    ran = true;
                    used = 0;
                    calm = 0;
                    blastCut = false;
                    return true;
                }
                if (blastCut)
                {
                    blastCut = false;
                    return true;
                }
                if (peakPa < GuardedPortBlock.MaxPa && seedQ <= normalQ)
                {
                    if (explosion && ++calm < CalmCuts) return true;
                    if (ran)
                        log.AppendFormat(culture, Source + (explosion ? " settled" : " stopped") + ": duct-coupled max|p| {0:0} Pa, max|Q| {1:0.###} Q after {2} cuts; ordinary limits from this cut.\n",
                            peakPa, seedQ, used);
                    End();
                    settled = true;
                    return false;
                }
                calm = 0;
                if (explosion && !ran)
                {
                    log.AppendFormat(culture, "explosion: duct-coupled max|p| {0:0} Pa, max|Q| {1:0.###} Q; pressure envelope suspended and flow limits at {2:0} Q (finite checks stay) until the air settles.\n",
                        peakPa, seedQ, LimitQ);
                    ran = true;
                }
                if (++used <= Bound) return true;
                string failure = string.Format(culture,
                    "recovery " + Source + " relief did not settle within {0} cuts (max|p| {1:0} Pa, max|Q| {2:0.###} Q, screen {3:R} Q)",
                    Bound, peakPa, seedQ, normalQ);
                End();
                log.Append("FAILED: ").Append(failure).Append('\n');
                throw new InvalidOperationException("AffineDynamicSolve: " + failure);
            }
        }
    }
}
