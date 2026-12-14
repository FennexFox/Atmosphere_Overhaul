#if AO_B10_INTERVAL
using System;
using System.Threading.Tasks;

namespace AtmosphereOverhaul.Simulation
{
    // Main-thread bookkeeping for the isolated six-tick replay. The ordinary
    // collector owns the handles, gas drain, and any reaction to a failure.
    internal sealed class IsolatedIntervalGate
    {
        private enum Phase { New, Launching, InFlight, CollectingPaused, Collected, Terminal }
        private const int Interval = 6;
        private readonly long timeoutTicks;
        private Phase phase;
        private Task ownedLocal, deadlineGas;
        private int collectionTick;
        private bool deadlineSettled;
        private long firstVeto, lastPoll;

        internal Exception Failure { get; private set; }
        internal int LaunchTick { get; private set; } = -1;
        internal int Polls { get; private set; }
        internal int Held { get; private set; }
        internal int Rechecks { get; private set; }
        internal long HoldTicks { get; private set; }

        internal IsolatedIntervalGate(long timeoutTicks)
        {
            if (timeoutTicks <= 0) throw new ArgumentOutOfRangeException(nameof(timeoutTicks));
            this.timeoutTicks = timeoutTicks;
        }

        private void CheckFailure()
        {
            if (Failure != null) throw Failure;
        }

        private void Need(bool condition, string reason)
        {
            if (condition) return;
            Failure = new InvalidOperationException("Interval gate: " + reason);
            throw Failure;
        }

        // Call at the real launch boundary before the isolated fixture or
        // producer state can change. A completed task is still a live handle.
        internal void BeforeLaunch(int tick, Task local, Task gas)
        {
            CheckFailure();
            Need(phase == Phase.New || (phase == Phase.Collected && tick == LaunchTick + Interval),
                "unexpected launch or interval gap");
            Need(local == null && gas == null, "launch with unconsumed worker handle");
            Need(tick >= 0 && tick <= int.MaxValue - Interval, "invalid launch tick");
            LaunchTick = tick;
            Polls = Held = Rechecks = 0;
            HoldTicks = firstVeto = lastPoll = 0;
            deadlineSettled = false;
            phase = Phase.Launching;
        }

        internal void Launched(Task local)
        {
            CheckFailure();
            Need(phase == Phase.Launching && local != null, "missing or unexpected local launch handle");
            ownedLocal = local;
            phase = Phase.InFlight;
        }

        // Called before advancing the clock. A false result lets the next
        // component decide whether to tick. It does not consume permission:
        // downstream vetoes may cause another call at this same game tick.
        internal bool ShouldVeto(int tick, Task local, Task gas, long timestamp, Exception localError = null)
        {
            CheckFailure();
            if (phase == Phase.New || phase == Phase.Terminal) return false;
            int deadline = LaunchTick + Interval - 1;
            if (phase == Phase.Collected)
            {
                Need(tick >= collectionTick && tick <= deadline, "missed next launch after collection");
                // With local collection complete, independent gas work retains
                // its ordinary scheduler and must be consumed before launch.
                return false;
            }

            Need(phase == Phase.InFlight && tick >= LaunchTick && tick <= deadline && (Polls == 0 || tick == deadline),
                "unexpected pre-tick boundary before collection");
            Need(ReferenceEquals(local, ownedLocal), "missing or replaced local worker handle");
            if (localError != null)
            {
                Failure = localError;
                throw Failure;
            }
            if (tick < deadline) return false;

            Need(timestamp >= 0 && (Polls == 0 || timestamp >= lastPoll), "nonmonotonic deadline time");
            // No tick or gas dispatch runs between attempts at this deadline.
            // An absent handle is part of the first attempt's identity.
            Need(Polls == 0 || ReferenceEquals(gas, deadlineGas), "changed deadline gas handle");
            deadlineGas = gas;
            lastPoll = timestamp;
            Polls++;
            if (deadlineSettled)
            {
                Rechecks++;
                return false;
            }

            bool localSettled = SettledSuccessfully(local, "local");
            bool gasSettled = SettledSuccessfully(gas, "gas");
            if (Held > 0 && timestamp - firstVeto >= timeoutTicks)
            {
                Failure = new TimeoutException("Interval gate: workers exceeded the deadline hold.");
                throw Failure;
            }
            if (!localSettled || !gasSettled)
            {
                if (Held == 0) firstVeto = timestamp;
                Held++;
                return true;
            }

            deadlineSettled = true;
            if (Held > 0) HoldTicks = timestamp - firstVeto;
            return false;
        }

        // A paused launch owns exactly one handle. Collection still belongs to
        // the map. Never pump gas producers or re-enter while publishing.
        internal bool TryBeginPausedCollection(int tick, Task local, Task gas, long elapsed)
        {
            CheckFailure();
            Need(phase == Phase.InFlight && Polls == 0 && tick == LaunchTick && gas == null
                && ReferenceEquals(ownedLocal, local), "changed paused owner");
            Need(elapsed >= 0 && elapsed < timeoutTicks, "paused collection timeout");
            if (!SettledSuccessfully(local, "paused local")) return false;
            phase = Phase.CollectingPaused;
            return true;
        }

        private bool SettledSuccessfully(Task task, string worker)
        {
            if (task == null) return true;
            var status = task.Status;
            if (status == TaskStatus.Faulted) Need(false, worker + " worker faulted");
            if (status == TaskStatus.Canceled) Need(false, worker + " worker canceled");
            return status == TaskStatus.RanToCompletion;
        }

        internal void AfterCollection(int tick, Task local, Task gas, bool terminal = false)
        {
            CheckFailure();
            Need((phase == Phase.InFlight || (phase == Phase.CollectingPaused && tick == LaunchTick))
                && local == null && gas == null, "collection did not consume the active cycle");
            Need(Polls == 0 ? tick >= LaunchTick && tick < LaunchTick + Interval
                : deadlineSettled && tick == LaunchTick + Interval, "collection outside the admitted interval");
            Need(SettledSuccessfully(ownedLocal, "local") && SettledSuccessfully(deadlineGas, "gas"),
                "collection without settled workers");
            collectionTick = tick;
            ownedLocal = deadlineGas = null;
            phase = terminal ? Phase.Terminal : Phase.Collected;
        }
    }
}
#endif
