using System;
using System.Threading.Tasks;

namespace AtmosphereOverhaul.Debugging
{
    // Only the authenticated paced harness uses these main-thread boundaries.
    // A completed task need not have been consumed; do not wait or collect here.
    internal static class PacedRegressionBoundary
    {
        internal static bool WorkersSettled(Task local, Task patch, Task gas)
        {
            return (local == null || local.IsCompleted) && (patch == null || patch.IsCompleted)
                && (gas == null || gas.IsCompleted);
        }

        internal static bool TryCollect(Action collect, Action<Exception> failed)
        {
            try { collect(); return true; }
            catch (Exception ex)
            {
                // Collection may already have mutated gas storage. Never retry.
                failed(ex);
                return false;
            }
        }
    }
}
