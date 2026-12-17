using System.Globalization;

namespace AtmosphereOverhaul.Simulation
{
    internal sealed partial class RecoveryWarmup
    {
        private bool settled;
        partial void NoteSettled(bool value) => settled = value;

        internal string State()
        {
            lock (gate)
                return used < 0 ? (settled ? "settled" : "none") : "active " + used + "/" + Cuts;
        }
    }

    internal sealed partial class RecoveryFlowWarmup
    {
        private bool settled;
        partial void NoteSettled(bool value) => settled = value;

        internal string State()
        {
            lock (gate)
                return used < 0 ? (settled ? "settled" : "none")
                    : string.Format(CultureInfo.InvariantCulture, "active {0}/{1} best {2:0.###} Q", used, MaxCuts, best);
        }
    }

    internal sealed partial class RecoveryPressureWarmup
    {
        private bool settled;
        partial void NoteSettled(bool value) => settled = value;

        internal string State()
        {
            lock (gate)
                return used < 0 ? (settled ? "settled" : "none")
                    : string.Format(CultureInfo.InvariantCulture, "active {0}/{1} best {2:0} Pa", used, MaxCuts, best);
        }
    }
}
