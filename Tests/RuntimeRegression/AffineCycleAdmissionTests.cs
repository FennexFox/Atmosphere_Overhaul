using System;
using A = AtmosphereOverhaul.Simulation.AffineCycleAdmission;

internal static class AffineCycleAdmissionTests
{
    private static void Check(bool condition, string context)
    {
        if (!condition) throw new Exception("Affine cycle admission: " + context);
    }

    internal static void Selection()
    {
        foreach (A.Eligibility e in Enum.GetValues(typeof(A.Eligibility)))
        foreach (bool opt in new[] { false, true })
        foreach (bool active in new[] { false, true })
        {
            var expected = !opt || !active ? A.Route.ExistingSelection
                : e == A.Eligibility.Supported ? A.Route.AffineCandidate : A.Route.Reject;
            Check(A.Select(opt, active, e) == expected, $"selection {opt}/{active}/{e}");
        }
        Check(A.Select(true, true, (A.Eligibility)99) == A.Route.Reject, "invalid eligibility");
    }

    internal static void FailureBoundary()
    {
        foreach (A.Stage stage in Enum.GetValues(typeof(A.Stage)))
        foreach (bool restored in new[] { false, true })
        {
            Check(A.OnFailure(stage, false, restored) == A.Failure.DeferWhileUnsettled, "unsettled " + stage);
            var expected = stage == A.Stage.BeforeMutation ? A.Failure.RejectBeforeMutation
                : stage == A.Stage.Unknown ? A.Failure.ContainUnknown
                : stage == A.Stage.Solve && restored ? A.Failure.ContainSolveLocalRestore
                : A.Failure.ContainPartialCycle;
            Check(A.OnFailure(stage, true, restored) == expected, $"failure {stage}/{restored}");
        }
        Check(A.OnFailure((A.Stage)99, true, true) == A.Failure.ContainUnknown, "invalid stage");
    }

    internal static void PublicationBoundary()
    {
        foreach (A.Route route in Enum.GetValues(typeof(A.Route)))
        foreach (A.Stage stage in Enum.GetValues(typeof(A.Stage)))
        foreach (bool lease in new[] { false, true })
        foreach (bool accepted in new[] { false, true })
        foreach (bool terminal in new[] { false, true })
        {
            bool selected = route == A.Route.AffineCandidate;
            Check(A.CanRecord(route, stage, lease, accepted, terminal)
                == (selected && stage == A.Stage.Solve && lease && accepted && terminal),
                $"Record {route}/{stage}/{lease}/{accepted}/{terminal}");
            Check(A.CanFinish(route, stage, lease) == (selected && stage == A.Stage.Record && lease),
                $"Finish {route}/{stage}/{lease}");
        }
        Check(!A.CanRecord((A.Route)99, A.Stage.Solve, true, true, true), "invalid route Record");
        Check(!A.CanFinish(A.Route.AffineCandidate, (A.Stage)99, true), "invalid stage Finish");
    }
}
