using System;
using AtmosphereOverhaul.Simulation;

internal static partial class Cases
{
    // A running jet relaxes the limits for as long as it runs. Afterwards they
    // return on the first cut within both, or the cut fails after MaxCuts.
    private static void RecoveryJetReliefBounds()
    {
        var w = new RecoveryJetRelief();
        bool settled;
        Check(!w.Active && !w.Relax(true, 9000, 100, 4, out settled) && !settled, "unarmed relief never relaxes");
        for (int i = 0; i < 3 * RecoveryJetRelief.MaxCuts; i++)
        {
            w.Arm();
            Check(w.Relax(true, 500, 1, 4, out settled) && !settled, "a running jet keeps the relief");
        }
        Check(w.Relax(false, 2500, 1, 4, out settled) && !settled && w.Relax(false, 100, 4.5, 4, out settled) && !settled, "either limit keeps it");
        Check(!w.Relax(false, 1999, 4, 4, out settled) && settled && !w.Active, "both limits end it");
        string log = w.TakeLog();
        Check(log.Contains("jet running") && log.Contains("after 2 cuts") && log.Split('\n').Length == 3 && w.TakeLog() == null, "one start and one settle line");
        Check(!w.Relax(false, 9000, 100, 4, out settled) && !settled, "ordinary limits afterwards");

        // A restore next to a quiet jet says nothing.
        w.Arm();
        Check(!w.Relax(false, 10, 0, 4, out settled) && settled && w.TakeLog() == null, "quiet restore");

        w.Arm();
        for (int i = 0; i < RecoveryJetRelief.MaxCuts; i++) Check(w.Relax(false, 2500, 1, 4, out settled), "within the cut bound");
        Reject(() => w.Relax(false, 2500, 1, 4, out _), "did not settle");
        Check(!w.Active && w.TakeLog().Contains("FAILED"), "bound failure disarms and logs");
        foreach (double bad in new[] { double.NaN, double.PositiveInfinity })
        {
            w.Arm(); Reject(() => w.Relax(true, bad, 1, 4, out _), "non-finite");
            w.Arm(); Reject(() => w.Relax(true, 1, bad, 4, out _), "non-finite");
        }
        // Cuts with every port shut use up the same bound, without a failure.
        w.Arm(); w.CountClosed(true);
        for (int i = 0; i < RecoveryJetRelief.MaxCuts; i++) w.CountClosed(false);
        Check(w.Active, "closed cuts within the bound");
        w.CountClosed(false);
        Check(!w.Active && !w.Relax(false, 2500, 1, 4, out _) && w.TakeLog() == null, "a relief cannot outlast closed cuts");
        w.Arm(); Check(w.Relax(true, 2500, 1, 4, out _), "jet ran");
        for (int i = 0; i <= RecoveryJetRelief.MaxCuts; i++) w.CountClosed(false);
        Check(!w.Active && w.TakeLog().Contains("every grille shut"), "closed end after a run is logged");

        w.Arm(); w.Reset();
        Check(!w.Active, "reset disarms");
    }
}
