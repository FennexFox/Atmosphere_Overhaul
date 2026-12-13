#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;

namespace AtmosphereOverhaul.Simulation
{
    // One synchronous SafeSaver call. A component exception can be swallowed
    // inside deep serialization, so require every receipt before finalization.
    internal sealed class BoundedSaveAttempt
    {
        private enum Stage
        {
            Ready, Scheduling, Queued, Dispatching, Authorized,
            Wrapped, Checking, Writing, Complete, Published, Returned, Consumed,
            Publishing, Finished, Failed
        }
        private readonly Dictionary<int, object> pending = new Dictionary<int, object>();
        private readonly string path;
        private readonly int thread = Environment.CurrentManagedThreadId;
        private Stage stage;

        internal BoundedSaveAttempt(string path, params (int Id, object Owner)[] maps)
        {
            Require(!string.IsNullOrEmpty(path) && maps != null && maps.Length > 0);
            this.path = path;
            foreach (var map in maps)
            {
                Require(map.Id >= 0 && map.Owner != null && !pending.ContainsKey(map.Id));
                foreach (var other in pending.Values) Require(!ReferenceEquals(map.Owner, other));
                pending.Add(map.Id, map.Owner);
            }
        }

        private void Require(bool valid)
        {
            if (valid && Environment.CurrentManagedThreadId == thread) return;
            stage = Stage.Failed;
            throw new InvalidOperationException("Invalid or incomplete bounded save attempt.");
        }

        // Only enqueue the guarded action. A caller effect (including a
        // synthetic exit) cannot be a second event or a scheduled scene.
        internal void Queue(Action<Action> enqueue, Action validate, Action write,
            Action publish, Action continuation)
        {
            Require(stage == Stage.Ready && enqueue != null && validate != null && write != null
                && publish != null && continuation != null);
            try
            {
                stage = Stage.Scheduling;
                validate();
                Require(stage == Stage.Scheduling);
                enqueue(() =>
                {
                    Require(stage == Stage.Queued);
                    try
                    {
                        stage = Stage.Dispatching;
                        validate();
                        Require(stage == Stage.Dispatching);
                        stage = Stage.Authorized;
                        write();
                        Require(stage == Stage.Consumed);
                        stage = Stage.Publishing;
                        publish();
                        Require(stage == Stage.Publishing);
                        validate();
                        Require(stage == Stage.Publishing);
                        stage = Stage.Finished;
                        continuation();
                    }
                    catch
                    {
                        stage = Stage.Failed;
                        throw;
                    }
                });
                Require(stage == Stage.Scheduling);
                stage = Stage.Queued;
            }
            catch
            {
                stage = Stage.Failed;
                throw;
            }
        }

        internal Action Wrap(string target, Action save, Action check)
        {
            Require((stage == Stage.Ready || stage == Stage.Authorized) && target == path && save != null && check != null);
            stage = Stage.Wrapped;
            return () =>
            {
                Require(stage == Stage.Wrapped);
                try
                {
                    stage = Stage.Checking;
                    check();
                    Require(stage == Stage.Checking);
                    stage = Stage.Writing;
                    save();
                    Require(stage == Stage.Writing && pending.Count == 0);
                    stage = Stage.Checking;
                    check();
                    Require(stage == Stage.Checking);
                    stage = Stage.Complete;
                }
                catch
                {
                    stage = Stage.Failed;
                    throw;
                }
            };
        }

        internal void Complete(int id, object owner)
        {
            Require(stage == Stage.Writing && pending.TryGetValue(id, out var expected)
                && ReferenceEquals(owner, expected));
            pending.Remove(id);
        }

        internal void Published(string target)
        {
            Require(stage == Stage.Complete && target == path);
            stage = Stage.Published;
        }

        // SafeSaver can fail before entering its delegate. A retained
        // callback must be inert as soon as the outer save call returns.
        internal void EndCall()
        {
            stage = stage == Stage.Published && Environment.CurrentManagedThreadId == thread
                ? Stage.Returned : Stage.Failed;
        }

        // Only after the caller also verifies the staged bytes.
        internal void Consume(string target)
        {
            Require(stage == Stage.Returned && target == path);
            stage = Stage.Consumed;
        }
    }
}
#endif
