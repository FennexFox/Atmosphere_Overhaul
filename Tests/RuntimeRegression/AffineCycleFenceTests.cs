using System;
using System.Threading;
using System.Threading.Tasks;
using AtmosphereOverhaul.Simulation;
using A = AtmosphereOverhaul.Simulation.AffineCycleAdmission;

internal static class AffineCycleFenceTests
{
    private static void Check(bool condition, string context)
    {
        if (!condition) throw new Exception("Cycle fence test: " + context);
    }
    private static void Reject(Action action, Exception expected = null)
    {
        Exception error = null;
        try { action(); } catch (Exception ex) { error = ex; }
        Check(error != null && (expected == null || ReferenceEquals(expected, error)), "expected original rejection");
    }
    private static bool Collect(AffineCycleFence f, Task local, Task gas, Action action,
        int before = 3, int after = 4, bool consumed = true, bool success = true, Exception error = null)
        => f.Collect(local, null, gas, error, before, action, () => consumed, () => after, () => success);

    internal static void CycleFenceNominal()
    {
        var f = new AffineCycleFence(); int calls = 0;
        Check(Collect(f, null, Task.CompletedTask, () => calls++, after: 3) && f.Idle, "independent gas tick");
        for (int i = 0; i < 4; i++)
        {
            int step = 3 + i;
            var worker = new TaskCompletionSource<bool>();
            f.BeginLaunch(step); f.Launched(worker.Task);
            Check(!Collect(f, worker.Task, null, () => calls++, before: step, after: step+1), "live local defers");
            worker.SetResult(true);
            Check(Collect(f, worker.Task, Task.CompletedTask, () => calls++, before: step, after: step+1), "settled collection");
            Check(!f.Idle, "observation still outstanding");
            f.Observed(); Check(f.Idle && f.Failure == null, "completed owner reusable");
        }
        Check(calls == 5, "exact callback count");
    }

    internal static void CycleFencePreflight()
    {
        int calls = 0;
        var original = new InvalidOperationException("worker original");
        var failed = Task.FromException(original);
        var f = new AffineCycleFence(); f.BeginLaunch(3); f.Launched(failed);
        Reject(() => Collect(f, failed, Task.CompletedTask, () => calls++, error: original), original);
        Check(ReferenceEquals(f.Failure, original) && calls == 0, "worker fault before any collection");
        Reject(() => f.BeginLaunch(3)); Check(ReferenceEquals(f.Failure, original), "first failure wins");
        f = new AffineCycleFence(); f.BeginLaunch(3); var local = Task.FromResult(123); f.Launched(local);
        var gas = new TaskCompletionSource<bool>();
        Check(!Collect(f, local, gas.Task, () => calls++), "live gas defers");
        gas.SetException(original);
        Reject(() => Collect(f, local, gas.Task, () => calls++), original);
        Check(calls == 0 && f.Failure == original, "gas fault before local collection");
        f = new AffineCycleFence(); f.BeginLaunch(3); var canceled = Task.FromCanceled(new CancellationToken(true)); f.Launched(canceled);
        Reject(() => Collect(f, canceled, null, () => calls++));
        f = new AffineCycleFence(); f.BeginLaunch(3); f.Launched(Task.FromResult(123));
        Reject(() => Collect(f, Task.FromResult(987), null, () => calls++));
        Check(calls == 0, "canceled or replaced handle cannot collect");
    }

    internal static void SchedulerHandleAndFailureBoundary()
    {
        Check(AffineCycleFence.LocalHandlesConsumed(null, null), "empty scheduler launch");
        var pending = new TaskCompletionSource<bool>();
        Check(!AffineCycleFence.LocalHandlesConsumed(pending.Task, null), "live local owns handle");
        pending.SetResult(true);
        Check(!AffineCycleFence.LocalHandlesConsumed(pending.Task, null), "completed local still owns handle");
        Check(!AffineCycleFence.LocalHandlesConsumed(null, pending.Task), "completed patch still owns handle");
        AffineCycleFence.RequireSettledSuccess(pending.Task, null);
        var original = new InvalidOperationException("ordinary worker fault");
        var failed = Task.FromException(original);
        Reject(() => AffineCycleFence.RequireSettledSuccess(failed, original), original);
        Reject(() => AffineCycleFence.RequireSettledSuccess(failed, null), original);
        Reject(() => AffineCycleFence.RequireSettledSuccess(pending.Task, original), original);
        Reject(() => AffineCycleFence.RequireSettledSuccess(Task.FromCanceled(new CancellationToken(true)), null));
        Check(!AffineCycleFence.LocalHandlesConsumed(failed, null), "failed handle not implicitly consumed");
    }

    internal static void CycleFenceFailures()
    {
        var original = new InvalidOperationException("partial collection");
        var f = new AffineCycleFence(); f.BeginLaunch(3); f.Fail(original);
        Check(f.Disposition(false) == A.Failure.DeferWhileUnsettled && f.Disposition(true) == A.Failure.ContainPartialCycle, "launch failure not rollback");
        Reject(() => f.Launched(Task.CompletedTask)); Check(f.Failure == original, "launch latch");
        int writes = 0;
        f = new AffineCycleFence(); f.BeginLaunch(3); var local = Task.FromResult(123); f.Launched(local);
        Reject(() => Collect(f, local, null, () => { writes++; throw original; }), original);
        Reject(() => Collect(f, local, null, () => writes++));
        Reject(() => f.Observed());
        Check(writes == 1 && f.Failure == original && f.Disposition(true) == A.Failure.ContainPartialCycle, "partial collection not replayed");
        foreach (int mode in new[] { 0, 1, 2, 3 })
        {
            f = new AffineCycleFence(); f.BeginLaunch(3); local = Task.FromResult(123); f.Launched(local);
            if (mode == 3)
            {
                Collect(f, local, null, () => { });
                Reject(() => f.BeginLaunch(4));
            }
            else Reject(() => Collect(f, local, null, () => { }, after: mode == 0 ? 3 : 4,
                consumed: mode != 1, success: mode != 2));
            Check(f.Failure != null && !f.Idle, "invalid completion or observation");
        }
    }
}
