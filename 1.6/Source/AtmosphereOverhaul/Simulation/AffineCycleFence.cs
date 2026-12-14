using System;
using System.Threading.Tasks;

namespace AtmosphereOverhaul.Simulation
{
    // Main-thread-owned execution fence. The worker never reads or writes it.
    // A fault is terminal for this owner; this is containment, not rollback.
    // The exact solver lease and Record/Finish receipt remain separate owners.
    internal sealed class AffineCycleFence
    {
        // The owner may carry raw offers across a refresh only after
        // checking their generation, order and each affected receiver.
        internal static bool CanRefreshInputs(int committed, int observed, int count,
            bool active, bool claimed, int headEnd, int notification, int now, int verifiedInterval = 0)
        {
            if (committed < 0 || observed < committed || observed > now || notification > now)
                return false;
            if (verifiedInterval > 0 && count > 0)
                return notification >= committed && claimed == active &&
                    headEnd - (long)committed == verifiedInterval &&
                    observed - (long)committed == (long)count * verifiedInterval;
            if (notification < observed) return false;
            return active
                ? claimed && count == 1 && headEnd == observed && observed > committed
                : !claimed && count == 0 && observed == committed;
        }

        private enum Phase { Idle, Launching, InFlight, Collecting, AwaitingObservation, Failed }
        private Phase phase;
        private Task ownedTask;
        private int launchSteps;
        private AffineCycleAdmission.Stage failedAt;
        internal Exception Failure { get; private set; }
        internal bool Idle => phase == Phase.Idle;

        private void Need(bool condition, string reason)
        {
            if (condition) return;
            var failure = new InvalidOperationException("Cycle fence: " + reason);
            Fail(failure);
            throw failure;
        }

        internal void Fail(Exception error)
        {
            if (Failure != null) return;
            if (error == null) throw new ArgumentNullException(nameof(error));
            // Launch happens after fixture commands: never claim pre-mutation.
            failedAt = phase == Phase.Launching || phase == Phase.InFlight
                ? AffineCycleAdmission.Stage.CycleMutation
                : phase == Phase.Collecting || phase == Phase.AwaitingObservation
                    ? AffineCycleAdmission.Stage.Synchronization : AffineCycleAdmission.Stage.Unknown;
            Failure = error;
            phase = Phase.Failed;
        }

        internal AffineCycleAdmission.Failure Disposition(bool settled)
            => AffineCycleAdmission.OnFailure(failedAt, settled, false);

        internal void BeginLaunch(int completedSteps)
        {
            Need(Idle, "launch without idle owner");
            launchSteps = completedSteps;
            phase = Phase.Launching;
        }

        internal void Launched(Task local)
        {
            Need(phase == Phase.Launching && local != null, "missing or duplicate launch handle");
            ownedTask = local;
            phase = Phase.InFlight;
        }

        // Call only on a settled handle. Shared with the ordinary scheduler;
        // this checks status, not whether any physical mutation was restored.
        internal static void RequireSettledSuccess(Task task, Exception error)
        {
            if (task == null) return;
            if (task.Status == TaskStatus.RanToCompletion && error == null) return;
            throw error ?? (task.IsFaulted ? task.Exception.GetBaseException()
                : (Exception)new InvalidOperationException("Cycle fence: worker canceled or incomplete"));
        }

        // Completion is not consumption. A completed handle still belongs to
        // its collector until the owner explicitly clears it.
        internal static bool LocalHandlesConsumed(Task local, Task patch)
            => local == null && patch == null;

        // No lock, wait, handle consumption or callback on a live worker.
        // Idle ticks still collect independent gas work; they cannot advance
        // the local cycle. An in-flight cycle must consume its exact handle.
        internal bool Collect(Task local, Task patch, Task gas, Exception localError, int before,
            Action collect, Func<bool> handlesConsumed, Func<int> steps, Func<bool> cycleSucceeded)
        {
            try
            {
                Need(Idle || phase == Phase.InFlight, "collection outside idle/in-flight state");
                bool active = phase == Phase.InFlight;
                Need(patch == null && (active ? ReferenceEquals(local, ownedTask) && local != null : local == null),
                    "unexpected or replaced worker handle");
                if ((local != null && !local.IsCompleted) || (gas != null && !gas.IsCompleted)) return false;
                RequireSettledSuccess(local, localError);
                RequireSettledSuccess(gas, null);
                Need(localError == null, "unowned local failure");
                Need(!active || before == launchSteps, "local completion changed before collection");
                phase = Phase.Collecting;
                collect();
                Need(handlesConsumed(), "collection left a worker handle");
                Need(steps() == (active ? checked(before + 1) : before), "unexpected local completion delta");
                Need(!active || cycleSucceeded(), "collected cycle failed");
                phase = active ? Phase.AwaitingObservation : Phase.Idle;
                return true;
            }
            catch (Exception error)
            {
                Fail(error);
                throw;
            }
        }

        internal void Observed()
        {
            Need(phase == Phase.AwaitingObservation, "observation without exactly one collected cycle");
            ownedTask = null;
            phase = Phase.Idle;
        }
    }
}
