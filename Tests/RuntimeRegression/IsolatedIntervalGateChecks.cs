using System;
using System.Threading;
using System.Threading.Tasks;
using AtmosphereOverhaul.Simulation;

internal static class IsolatedIntervalGateChecks
{
    private static void Check(bool condition, string context)
    {
        if (!condition) throw new Exception("Isolated interval gate test: " + context);
    }

    private static Exception Reject(Action call)
    {
        try { call(); }
        catch (InvalidOperationException error) { return error; }
        catch (TimeoutException error) { return error; }
        throw new Exception("Isolated interval gate accepted an invalid boundary.");
    }

    private static IsolatedIntervalGate Launch(Task task, int tick = 10)
    {
        var gate = new IsolatedIntervalGate(10);
        gate.BeforeLaunch(tick, null, null);
        gate.Launched(task);
        return gate;
    }

    internal static void DeadlineAndDownstreamRechecks()
    {
        var local = new TaskCompletionSource<bool>();
        var gas = new TaskCompletionSource<bool>();
        var gate = Launch(local.Task);
        Check(!gate.ShouldVeto(14, local.Task, null, 100) && gate.Polls == 0, "no wait before deadline");
        Check(gate.ShouldVeto(15, local.Task, gas.Task, 101), "local and gas workers hold deadline");
        Check(gate.ShouldVeto(15, local.Task, gas.Task, 102), "same handles remain busy");
        local.SetResult(true);
        Check(gate.ShouldVeto(15, local.Task, gas.Task, 103), "gas still busy after local settles");
        gas.SetResult(true);
        Check(!gate.ShouldVeto(15, local.Task, gas.Task, 105), "both workers settled");
        Check(!gate.ShouldVeto(15, local.Task, gas.Task, 1000), "a downstream veto left the tick unchanged");
        Check(!gate.ShouldVeto(15, local.Task, gas.Task, 1001), "paused at the released deadline");
        Check(gate.Polls == 6 && gate.Held == 3 && gate.Rechecks == 2 && gate.HoldTicks == 4,
            "veto duration freezes at first settlement");
        gate.AfterCollection(16, null, null);
        Check(gate.LaunchTick == 10 && gate.HoldTicks == 4, "completed receipt remains readable");
        gate.BeforeLaunch(16, null, null);
        Check(gate.Polls == 0 && gate.Held == 0 && gate.Rechecks == 0 && gate.HoldTicks == 0, "new receipt resets");
        var ready = Task.CompletedTask;
        gate.Launched(ready);
        Check(!gate.ShouldVeto(21, ready, null, 2000), "no wait for a settled deadline");
        gate.AfterCollection(22, null, null, terminal: true);
        Check(gate.Polls == 1 && gate.Held == 0 && gate.HoldTicks == 0, "terminal receipt without hold");
        Check(!gate.ShouldVeto(22, null, null, 2001), "terminal gate stops holding");
        Reject(() => gate.BeforeLaunch(22, null, null));
    }

    internal static void PausedCollection()
    {
        var source = new TaskCompletionSource<bool>();
        var gate = Launch(source.Task);
        Check(!gate.TryBeginPausedCollection(10, source.Task, null, 0), "in-flight paused worker");
        source.SetResult(true);
        Check(gate.TryBeginPausedCollection(10, source.Task, null, 1), "first paused collection");
        gate.AfterCollection(10, null, null);
        Check(!gate.ShouldVeto(10, null, null, 50), "resume after paused collection");
        gate.BeforeLaunch(16, null, null);
        Task done = Task.CompletedTask;
        Reject(() => Launch(done).TryBeginPausedCollection(11, done, null, 0));
        Reject(() => Launch(done).TryBeginPausedCollection(10, source.Task, null, 0));
        Reject(() => Launch(done).TryBeginPausedCollection(10, done, done, 0));
        Reject(() => Launch(done).TryBeginPausedCollection(10, done, null, 10));
        Task canceled = Task.FromCanceled(new CancellationToken(true));
        Reject(() => Launch(canceled).TryBeginPausedCollection(10, canceled, null, 0));
        Task fault = Task.FromException(new Exception("worker fault"));
        Reject(() => Launch(fault).TryBeginPausedCollection(10, fault, null, 0));
        gate = Launch(done);
        gate.TryBeginPausedCollection(10, done, null, 1);
        Reject(() => gate.TryBeginPausedCollection(10, done, null, 2));
        Reject(() => gate.AfterCollection(10, null, null));
        gate = Launch(done);
        gate.TryBeginPausedCollection(10, done, null, 1);
        Reject(() => gate.AfterCollection(11, null, null));
    }

    internal static void TerminalPartialCollection()
    {
        // The map's partial collector runs after the first gameplay tick.
        // Only the launch-tick probe uses TryBeginPausedCollection.
        var gate = new IsolatedIntervalGate(10);
        for (int cycle = 1; cycle < 150; cycle++)
        {
            int start = 6 * cycle;
            gate.BeforeLaunch(start, null, null);
            gate.Launched(Task.CompletedTask);
            Check(!gate.ShouldVeto(start + 5, Task.CompletedTask, null, cycle), "prior deadline");
            gate.AfterCollection(start + 6, null, null);
        }
        var local = new TaskCompletionSource<bool>();
        gate.BeforeLaunch(900, null, null);
        gate.Launched(local.Task);
        Check(!gate.ShouldVeto(900, local.Task, null, 150), "first post-launch tick");
        local.SetResult(true);
        gate.AfterCollection(901, null, null, terminal:true);
        Check(gate.Polls == 0 && gate.Held == 0 && gate.Rechecks == 0 && gate.HoldTicks == 0,
            "no deadline attempt for a terminal partial collection");
        Reject(() => gate.BeforeLaunch(906, null, null));
        Reject(() => Launch(Task.CompletedTask,900).AfterCollection(901,null,Task.CompletedTask,true));
        Reject(() => Launch(new TaskCompletionSource<bool>().Task,900).AfterCollection(901,null,null,true));
        Reject(() => Launch(Task.CompletedTask,900).AfterCollection(906,null,null,true));
    }

    internal static void EarlyCollection()
    {
        var local = new TaskCompletionSource<bool>();
        var gate = Launch(local.Task);
        Check(!gate.ShouldVeto(11, local.Task, null, 0), "running worker before deadline");
        Check(!gate.ShouldVeto(11, local.Task, null, 1000), "repeated earlier tick while paused");
        local.SetResult(true);
        gate.AfterCollection(12, null, null);
        var independentGas = new TaskCompletionSource<bool>();
        Check(!gate.ShouldVeto(15, null, independentGas.Task, 1001), "independent gas scheduled after early collection");
        Check(!gate.ShouldVeto(15, null, independentGas.Task, 1002), "independent gas handled by ordinary collection");
        Check(gate.Polls == 0 && gate.Held == 0 && gate.Rechecks == 0 && gate.HoldTicks == 0, "early receipt has no deadline poll");
        independentGas.SetResult(true);
        gate.BeforeLaunch(16, null, null);
        gate.Launched(Task.CompletedTask);
        gate.AfterCollection(17, null, null, terminal: true);
        Check(!gate.ShouldVeto(18, null, null, 1003), "terminal may collect before deadline");
    }

    internal static void WorkerFailures()
    {
        var original = new InvalidOperationException("worker original");
        var running = new TaskCompletionSource<bool>();
        var faulted = Task.FromException(original);
        var canceled = Task.FromCanceled(new CancellationToken(true));
        foreach (Task worker in new[] { faulted, canceled })
        {
            var badLocal = Launch(worker);
            Check(ReferenceEquals(Reject(() => badLocal.ShouldVeto(15, worker, running.Task, 0)), badLocal.Failure),
                "local failure is terminal even with a busy gas worker");
            var badGas = Launch(running.Task);
            Check(ReferenceEquals(Reject(() => badGas.ShouldVeto(15, running.Task, worker, 0)), badGas.Failure),
                "gas failure is terminal even with a busy local worker");
        }
        var gate = Launch(faulted);
        Check(ReferenceEquals(Reject(() => gate.ShouldVeto(12, faulted, null, 0, original)), original),
            "preserve actual local failure before the deadline");
        Check(ReferenceEquals(Reject(() => gate.AfterCollection(13, null, null)), original),
            "failure cannot become a collected cycle");
        Check(!running.Task.IsCompleted, "gate did not mutate a live task");
    }

    internal static void OwnershipAndIntervals()
    {
        var local = new TaskCompletionSource<bool>();
        var gas = new TaskCompletionSource<bool>();
        var gate = new IsolatedIntervalGate(10);
        Check(!gate.ShouldVeto(9, null, null, 0), "no deadline before first launch");
        gate.BeforeLaunch(10, null, null);
        Reject(() => gate.ShouldVeto(10, null, null, 0));
        gate = new IsolatedIntervalGate(10);
        gate.BeforeLaunch(10, null, null);
        Reject(() => gate.Launched(null));
        Reject(() => Launch(local.Task).ShouldVeto(15, null, null, 0));
        Reject(() => Launch(local.Task).ShouldVeto(15, gas.Task, null, 0));
        Reject(() => Launch(local.Task).Launched(local.Task));
        Reject(() => Launch(local.Task).AfterCollection(11, null, null));
        Reject(() => Launch(Task.CompletedTask).AfterCollection(11, Task.CompletedTask, null));
        Reject(() => Launch(Task.CompletedTask).AfterCollection(16, null, null));
        var ready = Task.CompletedTask;
        Reject(() => Launch(ready).ShouldVeto(16, ready, null, 0));

        foreach (Task replacement in new[] { null, local.Task })
        {
            gate = Launch(local.Task);
            Check(gate.ShouldVeto(15, local.Task, gas.Task, 0), "initial gas handle pinned");
            Reject(() => gate.ShouldVeto(15, local.Task, replacement, 1));
        }
        gate = Launch(local.Task);
        Check(gate.ShouldVeto(15, local.Task, null, 0), "absence of a gas handle pinned while local worker runs");
        Reject(() => gate.ShouldVeto(15, local.Task, gas.Task, 1));
        gate = Launch(ready);
        Check(!gate.ShouldVeto(15, ready, null, 0), "ready without a gas handle");
        Reject(() => gate.ShouldVeto(15, ready, gas.Task, 1));

        foreach (int badTick in new[] { 15, 17 })
        {
            gate = Launch(Task.CompletedTask);
            gate.AfterCollection(12, null, null);
            Reject(() => gate.BeforeLaunch(badTick, null, null));
        }
        gate = Launch(Task.CompletedTask);
        gate.AfterCollection(12, null, null);
        Reject(() => gate.ShouldVeto(16, null, null, 1));
        gate = Launch(Task.CompletedTask);
        gate.AfterCollection(12, null, null);
        Reject(() => gate.BeforeLaunch(16, null, gas.Task));
        gate = Launch(ready);
        Check(!gate.ShouldVeto(15, ready, null, 0), "deadline reached before missing collection");
        Reject(() => gate.BeforeLaunch(16, null, null));
    }

    internal static void TimeoutAndClock()
    {
        foreach (bool settlesAtLimit in new[] { false, true })
        {
            var local = new TaskCompletionSource<bool>();
            var gate = Launch(local.Task);
            Check(gate.ShouldVeto(15, local.Task, null, 0), "first veto can start at timestamp zero");
            Check(gate.ShouldVeto(15, local.Task, null, 9), "inside the hold budget");
            if (settlesAtLimit) local.SetResult(true);
            Check(Reject(() => gate.ShouldVeto(15, local.Task, null, 10)) is TimeoutException,
                "hold deadline includes first settlement");
            Check(ReferenceEquals(Reject(() => gate.ShouldVeto(15, local.Task, null, 11)), gate.Failure),
                "timeout is terminal");
        }
        var pending = new TaskCompletionSource<bool>();
        var clock = Launch(pending.Task);
        Check(clock.ShouldVeto(15, pending.Task, null, 1), "first timed call");
        Reject(() => clock.ShouldVeto(15, pending.Task, null, 0));
        clock = Launch(pending.Task);
        Check(clock.ShouldVeto(15, pending.Task, null, 1), "first deadline call");
        Reject(() => clock.ShouldVeto(14, pending.Task, null, 2));
    }
}
