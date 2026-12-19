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

        // The coolers' share of the live input, as positive amounts. The water is
        // already in a pipe or a device pool, so this debt must survive a save.
        // Other Legacy one-shots are not saved.
        private readonly Dictionary<int, (float vapor, float mist)> queuedCondensate =
            new Dictionary<int, (float, float)>();
        private List<int> savedCondensateCells;
        private List<float> savedCondensateVapor, savedCondensateMist;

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
                queuedCondensate.TryGetValue(index, out var queued);
                queuedCondensate[index] = (queued.vapor + vapor, queued.mist + mist);
                return true;
            }
        }

        // Additions stay out of the limit until the snapshot shows them. A
        // reload can drop them while the withdrawals they offset remain owed.
        private (float vapor, float mist) UnpublishedWithdrawals(int index)
        {
            queuedCondensate.TryGetValue(index, out var queued);
            float vapor = Mathf.Max(queued.vapor, -(incomingMoistureDeltas?[index] ?? 0f));
            float mist = Mathf.Max(queued.mist, -(incomingMistDeltas?[index] ?? 0f));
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
            queuedCondensate.Clear();
            for (int i = 0; i < engine.Size; i++)
            {
                float vapor = Mathf.Max(0f, -(incomingMoistureDeltas?[i] ?? 0f));
                float mist = Mathf.Max(0f, -(incomingMistDeltas?[i] ?? 0f));
                if (vapor > 0f || mist > 0f) drainedWithdrawals[i] = (vapor, mist);
            }
        }

        // Saving has already collected the running step, so only live input is owed.
        private void ExposeCondensation()
        {
            if (Scribe.mode == LoadSaveMode.Saving)
            {
                savedCondensateCells = null;
                savedCondensateVapor = savedCondensateMist = null;
                lock (incomingDeltasLock)
                {
                    if (queuedCondensate.Count == 0) return;
                    savedCondensateCells = new List<int>();
                    savedCondensateVapor = new List<float>();
                    savedCondensateMist = new List<float>();
                    foreach (var item in queuedCondensate)
                    {
                        savedCondensateCells.Add(item.Key);
                        savedCondensateVapor.Add(item.Value.vapor);
                        savedCondensateMist.Add(item.Value.mist);
                    }
                }
            }
            else if (Scribe.mode != LoadSaveMode.LoadingVars) return;
            Scribe_Collections.Look(ref savedCondensateCells, "aoCondensateCells", LookMode.Value);
            Scribe_Collections.Look(ref savedCondensateVapor, "aoCondensateVapor", LookMode.Value);
            Scribe_Collections.Look(ref savedCondensateMist, "aoCondensateMist", LookMode.Value);
            if (Scribe.mode == LoadSaveMode.Saving)
            {
                savedCondensateCells = null;
                savedCondensateVapor = savedCondensateMist = null;
            }
        }

        // A Recovery checkpoint restores its own live input, including this debt.
        // There only the coolers' share is restored, for a later Legacy save.
        private void RestoreCondensation(bool inputRestoredByRecovery)
        {
            var cells = savedCondensateCells;
            var vapors = savedCondensateVapor;
            var mists = savedCondensateMist;
            savedCondensateCells = null;
            savedCondensateVapor = savedCondensateMist = null;
            if (cells == null) return;
            if (vapors?.Count != cells.Count || mists?.Count != cells.Count)
            {
                Log.Warning("[AtmosphereOverhaul] Ignored a damaged condensate record.");
                return;
            }
            lock (incomingDeltasLock)
            {
                for (int i = 0; i < cells.Count; i++)
                {
                    int cell = cells[i];
                    float vapor = vapors[i], mist = mists[i];
                    if ((uint)cell >= (uint)engine.Size || queuedCondensate.ContainsKey(cell) ||
                        !IsFinite(vapor) || !IsFinite(mist) || vapor < 0f || mist < 0f)
                    {
                        Log.Warning("[AtmosphereOverhaul] Ignored a damaged condensate record at " + cell + ".");
                        continue;
                    }
                    queuedCondensate[cell] = (vapor, mist);
                    if (inputRestoredByRecovery) continue;
                    // The patch journal saves its own copy of the original offer.
                    EnsureBufferLocked(ref incomingMoistureDeltas, engine.Size);
                    EnsureBufferLocked(ref incomingMistDeltas, engine.Size);
                    incomingMoistureDeltas[cell] -= vapor;
                    incomingMistDeltas[cell] -= mist;
                }
            }
        }
    }
}
#endif
