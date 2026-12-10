namespace AtmosphereOverhaul.Simulation
{
    // Detached decision contract for the future opt-in adapter. It does not
    // select a live solver, authenticate a regression, or issue a duct lease.
    internal static class AffineCycleAdmission
    {
        internal enum Eligibility { Unknown, Supported, UnsupportedTopology, ResourceLimit, InvalidOperator }
        internal enum Route { Reject, ExistingSelection, AffineCandidate }
        // Mark a mutation stage BEFORE its first write. Setup may already
        // have consumed sources, and even a successful local restore is partial.
        internal enum Stage { Unknown, BeforeMutation, CycleMutation, Solve, Record, Finish, Queue, GasDrain, Synchronization }
        internal enum Failure { ContainUnknown, DeferWhileUnsettled, RejectBeforeMutation, ContainSolveLocalRestore, ContainPartialCycle }

        internal static Route Select(bool optedIn, bool activeDuct, Eligibility eligibility)
        {
            // ExistingSelection preserves the pre-existing selector, not a
            // recommendation to fall back to Legacy after a failed affine solve.
            if (!optedIn || !activeDuct) return Route.ExistingSelection;
            return eligibility == Eligibility.Supported ? Route.AffineCandidate : Route.Reject;
        }

        internal static Failure OnFailure(Stage stage, bool workersSettled, bool solveLocalRestored)
        {
            if (!workersSettled) return Failure.DeferWhileUnsettled;
            switch (stage)
            {
                case Stage.BeforeMutation: return Failure.RejectBeforeMutation;
                case Stage.Solve: return solveLocalRestored ? Failure.ContainSolveLocalRestore : Failure.ContainPartialCycle;
                case Stage.CycleMutation:
                case Stage.Record:
                case Stage.Finish:
                case Stage.Queue:
                case Stage.GasDrain:
                case Stage.Synchronization: return Failure.ContainPartialCycle;
                default: return Failure.ContainUnknown;
            }
        }

        // The caller must obtain these facts from the existing numerical
        // certification and preparation identity owner, not from flags or
        // evidence files. No permission to replay or complete a failed cycle.
        internal static bool CanRecord(Route route, Stage stage, bool currentSolveLease,
            bool acceptedOperatorAndResidual, bool exactTerminalLaw)
            => route == Route.AffineCandidate && stage == Stage.Solve && currentSolveLease
                && acceptedOperatorAndResidual && exactTerminalLaw;

        internal static bool CanFinish(Route route, Stage stage, bool matchingUnconsumedRecord)
            => route == Route.AffineCandidate && stage == Stage.Record && matchingUnconsumedRecord;
    }
}
