#if RW17
using System;
using System.Collections.Generic;
using AtmosphereOverhaul.Simulation;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // Coolers credit water and heat when they offer a withdrawal, but read the
    // last published snapshot. A withdrawal the snapshot does not show yet must
    // keep limiting later offers, or the same vapor is credited twice.
    public sealed partial class AtmosphereMapComponent
    {
        // Vapor and mist taken by the running local step, as positive amounts.
        // Main thread only. Recovery keeps its own in the queued cuts.
        private readonly Dictionary<int, (float vapor, float mist)> drainedWithdrawals =
            new Dictionary<int, (float, float)>();

        internal bool QueueCondensation(IntVec3 cell, float available, float droplets, ref float vapor, ref float mist)
        {
            if (engine == null || !cell.InBounds(map)) return false;
            int index = cell.z * engine.Width + cell.x;
            if (!IntervalCellOpen(index) || !CanAcceptRecoveryOffer(index)) return false;
            lock (incomingDeltasLock)
            {
                var held = UnpublishedWithdrawals(index);
                vapor = Mathf.Min(vapor, Mathf.Max(0f, available - held.vapor));
                mist = Mathf.Min(mist, Mathf.Max(0f, droplets - held.mist));
                if (!IsFinite(vapor) || !IsFinite(mist) || (vapor <= 0f && mist <= 0f)) return false;
                EnqueueExternalDeltas(index, new AtmosphereDeltas { Moisture = -vapor, Mist = -mist }, 1f);
                return true;
            }
        }

        // Net additions stay out of the limit until the snapshot shows them.
        private (float vapor, float mist) UnpublishedWithdrawals(int index)
        {
            float vapor = Mathf.Max(0f, -(incomingMoistureDeltas?[index] ?? 0f));
            float mist = Mathf.Max(0f, -(incomingMistDeltas?[index] ?? 0f));
            if (drainedWithdrawals.TryGetValue(index, out var drained))
            {
                vapor += drained.vapor;
                mist += drained.mist;
            }
            // A cut leaves the queue only after its result is published.
            if (recovery != null)
                foreach (var cut in recovery.Inputs)
                    if (cut.TryGetWater(index, out float water, out float spray))
                    {
                        vapor += Mathf.Max(0f, -water);
                        mist += Mathf.Max(0f, -spray);
                    }
            return (vapor, mist);
        }

        // Caller holds the incoming lock and is about to empty these buffers.
        private void HoldDrainedWithdrawals()
        {
            drainedWithdrawals.Clear();
            for (int i = 0; i < engine.Size; i++)
            {
                float vapor = Mathf.Max(0f, -(incomingMoistureDeltas?[i] ?? 0f));
                float mist = Mathf.Max(0f, -(incomingMistDeltas?[i] ?? 0f));
                if (vapor > 0f || mist > 0f) drainedWithdrawals[i] = (vapor, mist);
            }
        }
    }
}
#endif
