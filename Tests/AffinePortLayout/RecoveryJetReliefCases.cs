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
        Check(log.Contains("jet or air mover running") && log.Contains("after 2 cuts") && log.Split('\n').Length == 3 && w.TakeLog() == null, "one start and one settle line");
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

        // An explosion in this cut relaxes it whatever it seeds. CalmCuts in a row end it.
        void Calm(double pa)
        {
            for (int i = 1; i < RecoveryJetRelief.CalmCuts; i++)
                Check(w.Relax(false, pa, 1, 4, out settled) && !settled && w.Settling, "calm cuts keep a blast relief");
        }
        w.ArmExplosion();
        Check(w.Settling && w.Relax(false, 10, 0, 4, out settled) && !settled, "a blast cut is relaxed");
        Calm(10);
        Check(!w.Relax(false, 10, 0, 4, out settled) && settled && !w.Settling && w.TakeLog() == null, "a quiet blast says nothing");
        w.ArmExplosion(); w.Relax(false, 90000, 1, 4, out _);
        Check(w.FlowLimitQ == GuardedPortBlock.BlastMaxQ, "blast cut flow limit");
        Check(w.Relax(false, 60000, 300, 4, out settled) && !settled && w.FlowLimitQ == GuardedPortBlock.BlastMaxQ, "a loud blast keeps it");
        Check(w.Relax(false, 60000, 100, 4, out _) && w.FlowLimitQ == GuardedPortBlock.MaxQ, "the higher flow limit ends first");
        // Hot air that moves again starts the calm count over.
        Calm(1999);
        Check(w.Relax(false, 357, 5.4, 4, out settled) && !settled, "the flow returned");
        Calm(1999);
        Check(!w.Relax(false, 1999, 1, 4, out settled) && settled && w.TakeLog().Contains("explosion settled"), "blast settles");
        // It asks for Legacy at MaxCuts and fails only after as many again.
        w.ArmExplosion(); w.Relax(false, 9000, 1, 4, out _);
        for (int i = 0; i < RecoveryJetRelief.MaxCuts; i++) w.Relax(false, 9000, 1, 4, out _);
        Check(!w.EventOverdue, "in time");
        w.Relax(false, 9000, 1, 4, out _);
        Check(w.EventOverdue, "overdue");
        for (int i = 1; i < RecoveryJetRelief.MaxCuts; i++) Check(w.Relax(false, 9000, 1, 4, out _), "handoff queue keeps it");
        Reject(() => w.Relax(false, 9000, 1, 4, out _), "explosion relief did not settle");
        // A closed blast cut counts from the next one. A blast during a jet still needs calm air after it.
        w.ArmExplosion(); w.CountClosed(false);
        Check(w.Active, "closed blast cut"); Calm(10);
        Check(!w.Relax(false, 10, 0, 4, out settled) && settled, "closed blast settles");
        w.Arm(); w.ArmExplosion();
        Check(w.Settling && w.Relax(true, 9000, 1, 4, out _) && w.Relax(false, 9000, 1, 4, out _) && w.TakeLog().Contains("air mover running"), "blast during a jet");
        w.ArmExplosion(); w.Arm();
        Check(w.Relax(true, 9000, 1, 4, out _) && w.FlowLimitQ == GuardedPortBlock.BlastMaxQ && w.Relax(true, 9000, 1, 4, out _) &&
            w.FlowLimitQ == GuardedPortBlock.MaxQ, "the blast cut of a running jet");

        // A jet does not hold the higher flow limit open past the same bound.
        w.Reset(); w.ArmExplosion(); w.Arm(); w.Relax(true, 9000, 1, 4, out _);
        Check(w.TakeLog().Contains("2000 Q"), "the log names the limit in force");
        for (int i = 0; i < RecoveryJetRelief.MaxCuts; i++) { w.Arm(); w.Relax(true, 9000, 300, 4, out _); }
        Check(!w.EventOverdue, "high flow beside a jet in time");
        w.Arm(); w.Relax(true, 9000, 300, 4, out _);
        Check(w.EventOverdue && w.FlowLimitQ == GuardedPortBlock.BlastMaxQ, "high flow beside a jet overdue");
        for (int i = 0; i < RecoveryJetRelief.MaxCuts; i++) w.Relax(true, 9000, 300, 4, out _);
        Check(w.FlowLimitQ == GuardedPortBlock.MaxQ, "then the ordinary working limit");
        w.Reset(); w.ArmExplosion(); w.Relax(false, 9000, 1, 4, out _); w.Relax(false, 9000, 1, 4, out _);
        for (int i = 0; i < 3 * RecoveryJetRelief.MaxCuts; i++) { w.Arm(); w.Relax(true, 9000, 1, 4, out _); }
        Check(!w.EventOverdue && w.Settling, "a jet's own pressure is not an overdue blast");

        // Closed cuts are not screened, so the calm count starts over, jet or not.
        foreach (bool jet in new[] { true, false })
        {
            w.Reset(); w.ArmExplosion(); w.Relax(false, 10, 1, 4, out _);
            Calm(10); w.CountClosed(jet); Calm(10);
            Check(!w.Relax(false, 10, 1, 4, out settled) && settled, "calm again after closed cuts");
        }
        // Closed cuts cannot settle an event, but they use up its higher flow limit.
        w.ArmExplosion(); w.Relax(false, 9000, 300, 4, out _);
        for (int i = 0; i <= RecoveryJetRelief.MaxCuts; i++) w.CountClosed(false);
        Check(w.Settling && !w.EventOverdue, "closed blast waits"); w.Arm();
        Check(w.Relax(true, 9000, 300, 4, out _) && w.FlowLimitQ == GuardedPortBlock.MaxQ, "no stale flow limit");

        foreach (string forcing in new[] { "none", "mover", "tornado", "orbital beam" })
        {
            w.Reset();
            w.ArmExplosion();
            for (int cut = 1; cut <= RecoveryJetRelief.MaxCuts + 1; cut++)
            {
                bool moving = forcing == "mover";
                if (moving) w.Arm();
                else if (forcing != "none") w.ArmStorm(forcing);
                w.CountClosed(moving);
                if (cut < RecoveryJetRelief.MaxCuts - 1) continue;
                Check(w.SaveEvent(out int closedUsed, out int closedCalm, out int closedFlow) &&
                    closedUsed == 0 && closedCalm == 0 && !w.EventOverdue, "closed event stays unsettled");
                var restored = new RecoveryJetRelief();
                restored.RestoreEvent(closedUsed, closedCalm, closedFlow, w.FirstCutPending);
                double expected = cut < RecoveryJetRelief.MaxCuts
                    ? GuardedPortBlock.BlastMaxQ : GuardedPortBlock.MaxQ;
                Check(restored.Relax(false, 2400, 201, 4, out _) && restored.FlowLimitQ == expected,
                    "closed blast limit after reload at cut " + cut + " with " + forcing);
            }
        }

        // A save keeps the progress: no second 2,000 Q phase and no new deadline.
        w.Reset();
        Check(!w.SaveEvent(out int used, out int calm, out int flow) && used == -1 && flow == -1, "nothing to save");
        w.ArmExplosion(); w.Relax(false, 9000, 300, 4, out _);
        for (int i = 0; i < RecoveryJetRelief.MaxCuts; i++) w.Relax(false, 9000, 100, 4, out _);
        Check(w.SaveEvent(out used, out calm, out flow) && used == RecoveryJetRelief.MaxCuts && calm == 0 && flow == -1, "saved progress");
        w = new RecoveryJetRelief(); w.RestoreEvent(used, calm, flow);
        Check(w.Relax(false, 9000, 300, 4, out _) && w.FlowLimitQ == GuardedPortBlock.MaxQ && w.EventOverdue, "restored deadline and limit");
        w.Reset(); w.ArmExplosion(); w.Relax(false, 10, 1, 4, out _); Calm(10);
        w.SaveEvent(out used, out calm, out flow);
        w = new RecoveryJetRelief(); w.RestoreEvent(used, calm, flow);
        Check(!w.Relax(false, 10, 1, 4, out settled) && settled, "restored calm count");
        // A save before the first blast cut keeps its exemption: the same limit as without the save.
        var plain = new RecoveryJetRelief(); plain.ArmExplosion();
        w = new RecoveryJetRelief(); w.ArmExplosion(); Check(w.FirstCutPending && w.SaveEvent(out used, out calm, out flow), "open first cut");
        w = new RecoveryJetRelief(); w.RestoreEvent(used, calm, flow, true);
        Check(plain.Relax(false, 9000, 1, 4, out _) == w.Relax(false, 9000, 1, 4, out _) && w.FlowLimitQ == plain.FlowLimitQ &&
            w.FlowLimitQ == GuardedPortBlock.BlastMaxQ && !w.FirstCutPending, "restored first cut");
        w.RestoreEvent(int.MaxValue, int.MaxValue, int.MinValue);
        Check(w.SaveEvent(out used, out calm, out flow) && used == 2 * RecoveryJetRelief.MaxCuts &&
            calm == RecoveryJetRelief.CalmCuts - 1 && flow == -1, "damaged progress is bounded");

        // A tornado holds the relief while it lasts, then needs calm air or a handoff.
        w.Reset();
        for (int i = 0; i < 3 * RecoveryJetRelief.MaxCuts; i++)
        {
            w.ArmStorm("tornado");
            Check(w.Relax(false, 14000, 60, 4, out settled) && !settled && !w.EventOverdue && w.FlowLimitQ == GuardedPortBlock.MaxQ, "tornado");
        }
        w.ArmStorm("tornado"); w.CountClosed(false);
        Check(w.SaveEvent(out used, out calm, out flow) && used == 0 && flow == -1, "a closed tornado cut uses up nothing");
        Calm(10);
        Check(!w.Relax(false, 10, 0, 4, out settled) && settled, "tornado settles");
        log = w.TakeLog();
        Check(log.Contains("tornado: ") && log.Contains("tornado settled") && log.Split('\n').Length == 3, "tornado log");
        w.ArmStorm("tornado"); w.Relax(false, 14000, 1, 4, out _);
        for (int i = 0; i <= RecoveryJetRelief.MaxCuts; i++) w.Relax(false, 9000, 1, 4, out _);
        Check(w.EventOverdue, "tornado wake overdue");
        // Every grille shut after a tornado: the wake still needs calm air or a handoff.
        foreach (bool calmAir in new[] { true, false })
        {
            w.Reset(); w.ArmStorm("tornado"); w.Relax(false, 14000, 1, 4, out _);
            for (int i = 0; i < 3 * RecoveryJetRelief.MaxCuts; i++) w.CountClosed(false);
            Check(w.SaveEvent(out used, out calm, out flow) && used == 0 && calm == 0 && !w.EventOverdue, "closed wake waits");
            if (calmAir) { Calm(10); Check(!w.Relax(false, 10, 1, 4, out settled) && settled, "reopened wake settles"); continue; }
            for (int i = 0; i <= RecoveryJetRelief.MaxCuts; i++) Check(w.Relax(false, 9000, 1, 4, out _), "reopened wake keeps the relief");
            Check(w.EventOverdue, "reopened wake overdue");
        }
        // A closed cut with a blast and a tornado or jet takes the blast.
        foreach (bool jet in new[] { true, false })
        {
            w.Reset(); w.ArmExplosion(); if (jet) w.Arm(); else w.ArmStorm("tornado");
            w.CountClosed(jet);
            Check(w.SaveEvent(out used, out calm, out flow) && used == 0 && flow == 1, "closed blast spends only the higher flow allowance");
            Check(w.Relax(false, 9000, 100, 4, out _) && w.FlowLimitQ == GuardedPortBlock.MaxQ, "blast taken by the closed cut");
        }
        w.Reset(); w.TakeLog(); w.ArmExplosion(); w.ArmStorm("orbital beam");
        Check(w.Relax(false, 9000, 300, 4, out _) && w.FlowLimitQ == GuardedPortBlock.BlastMaxQ && w.TakeLog().StartsWith("orbital beam: "), "a beam with its opening blast");
        w.Reset(); w.TakeLog(); w.ArmExplosion("gravship landing"); w.Relax(false, 9000, 1, 4, out _);
        Check(w.Relax(false, 9000, 300, 4, out _) && w.FlowLimitQ == GuardedPortBlock.BlastMaxQ && w.TakeLog().StartsWith("gravship landing: "), "a landing with its own pressure");
        w.Reset(); w.ArmStorm("tornado"); w.ArmExplosion(); w.Relax(false, 60000, 300, 4, out _);
        Check(w.FlowLimitQ == GuardedPortBlock.BlastMaxQ, "a blast during a tornado");

        w.Arm(); w.Reset();
        Check(!w.Active, "reset disarms");
    }
}
