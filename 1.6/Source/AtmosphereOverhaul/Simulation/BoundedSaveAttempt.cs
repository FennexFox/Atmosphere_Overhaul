#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;

namespace AtmosphereOverhaul.Simulation
{
    // One synchronous SafeSaver call. A component exception can be swallowed
    // inside deep serialization, so require every receipt before finalization.
    internal sealed class BoundedSaveAttempt
    {
        private enum Stage { Ready, Wrapped, Checking, Writing, Complete, Published, Returned, Consumed, Failed }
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

        internal Action Wrap(string target, Action save, Action check)
        {
            Require(stage == Stage.Ready && target == path && save != null && check != null);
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
