using System;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        // Only the explicitly requested dynamic guarded path owns these tokens.
        // Existing engineLock serializes callers; no transport ownership change.
        private DuctPreparationIdentity dynamicPreparation;
        private DuctPreparationIdentity.Lease dynamicPreparationLease;
        private DuctPreparationIdentity.Receipt dynamicPreparationReceipt;

        private static void PreparationNeed(bool condition, string reason)
        {
            if (!condition) throw new InvalidOperationException("NativeDuctPreparation: " + reason);
        }

        private DuctPreparationIdentity.Response CaptureDynamicResponse(DuctNetwork net)
        {
            PreparationNeed(net != null && net.Prepared && !airMoverConnectivityDirty
                && enclosureStamp >= 0 && enclosureStamp == airMoverConnectivityStamp,
                "missing prepared response or stale air topology");
            var ids = Array.ConvertAll(net.Grilles, g => g.Id);
            var cells = Array.ConvertAll(net.Grilles, g => g.Port);
            var open = new bool[cells.Length];
            for (int g = 0; g < open.Length; g++) open[g] = net.GrilleIsOpen(g);
            return new DuctPreparationIdentity.Response {
                AirStamp = airMoverConnectivityStamp, PortIds = ids, PortCells = cells,
                Components = net.GrilleComponent, Open = open, Order = net.ComponentGrilles,
                Counts = net.ComponentGrilleCount, Starts = net.ComponentGrilleStart,
                Offsets = net.ComponentYOffset, Y = net.Ys, F0 = net.F0s,
                PaPerUnit = net.PaPerUnit, FPerQ = net.FPerQ
            };
        }

        private bool PrepareDynamicDucts(DuctNetwork net, Func<bool> prepare)
        {
            if (dynamicPreparation == null) dynamicPreparation = new DuctPreparationIdentity();
            // If an active solve/receipt still exists, Begin rejects BEFORE Native writes.
            var attempt = dynamicPreparation.Begin(net);
            dynamicPreparationLease = null;
            dynamicPreparationReceipt = null;
            try
            {
                bool prepared = prepare();
                if (!prepared)
                {
                    if (attempt != null) dynamicPreparation.Cancel(attempt);
                    return false;
                }
                PreparationNeed(attempt != null && ReferenceEquals(net, Ducts)
                    && net.Prepared && !net.Recorded, "invalid Native preparation publication");
                dynamicPreparationLease = dynamicPreparation.Publish(attempt, net, CaptureDynamicResponse(net));
                return true;
            }
            catch
            {
                if (dynamicPreparation.CurrentStage == DuctPreparationIdentity.Stage.Preparing)
                    dynamicPreparation.Cancel(attempt);
                AbandonDynamicPreparation();
                Ducts = null;
                throw;
            }
        }

        private long AcquireDynamicPreparation(DuctNetwork net)
        {
            PreparationNeed(dynamicPreparationLease != null && ReferenceEquals(net, Ducts)
                && net != null && !net.Recorded, "missing current solve lease");
            dynamicPreparation.AcquireSolve(dynamicPreparationLease, net, CaptureDynamicResponse(net));
            return dynamicPreparationLease.Generation;
        }

        private void RequireDynamicPreparation(DuctNetwork net)
        {
            PreparationNeed(dynamicPreparationLease != null && ReferenceEquals(net, Ducts)
                && net != null && !net.Recorded, "invalid solve owner");
            dynamicPreparation.RequireSolve(dynamicPreparationLease, net, CaptureDynamicResponse(net));
        }

        private void MarkDynamicRecorded(DuctNetwork net)
        {
            PreparationNeed(dynamicPreparationLease != null && ReferenceEquals(net, Ducts)
                && net != null && net.Recorded, "missing Native Record");
            dynamicPreparationReceipt = dynamicPreparation.MarkRecorded(dynamicPreparationLease, net, CaptureDynamicResponse(net));
        }

        private void ConsumeDynamicFinish(DuctNetwork net)
        {
            PreparationNeed(!B06Requested, "B06 projection must not Finish");
            // No identity work on untouched Legacy / fixed-operator paths.
            if (dynamicPreparationLease == null)
            {
                PreparationNeed(!DynamicGuardedRequested && !B04ActiveRequested && !B05Requested && !B06Requested, "dynamic Finish without Record receipt");
                return;
            }
            try
            {
                PreparationNeed(net != null && net.Recorded && dynamicPreparationReceipt != null,
                    "missing Native Finish receipt");
                dynamicPreparation.ConsumeFinish(dynamicPreparationReceipt, net, CaptureDynamicResponse(net));
                dynamicPreparationLease = null;
                dynamicPreparationReceipt = null;
            }
            catch { AbandonDynamicPreparation(); throw; }
        }

        private void AbandonDynamicPreparation()
        {
            if (dynamicPreparationLease != null) dynamicPreparation.Reject(dynamicPreparationLease);
            dynamicPreparationLease = null;
            dynamicPreparationReceipt = null;
        }
    }
}
