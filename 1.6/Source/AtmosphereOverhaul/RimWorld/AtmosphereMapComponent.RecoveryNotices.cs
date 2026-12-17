#if RW17
using System;
using AtmosphereOverhaul.Simulation;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // Player notices for the experimental Duct Recovery solver. Main thread
    // and read-only: no worker join, retry, admission or ownership change.
    public sealed partial class AtmosphereMapComponent
    {
        // A declined GeneralDuct request leaves Legacy running; say why.
        partial void NoteRecoveryRequestRefused(AffineCycleAdmission.MapKind kind, string reason)
        {
            if (kind != AffineCycleAdmission.MapKind.GeneralDuct) return;
            try
            {
                Messages.Message("AO_RecoveryDeclined".Translate(map.uniqueID.Named("MAPID"), reason.Named("REASON")).Resolve(),
                    MessageTypeDefOf.RejectInput, historical: false);
            }
            catch (Exception noticeFailure)
            {
                Log.Warning("[AtmosphereOverhaul] Recovery refusal notice failed: " + noticeFailure.Message);
            }
        }

        // One line per activation or checkpoint restore.
        partial void NoteRecoveryOrigin(string origin)
        {
            Log.Message($"[AtmosphereOverhaul] Recovery map {map.uniqueID} at {CurrentGameTick}: {origin}.");
        }

        // Threshold crossings only (half and three quarters of the limit),
        // rearmed at a third of it or below. The cut has already been
        // captured; these notices never reserve, drop or consume inputs.
        private void ReportRecoveryQueue()
        {
            var r = recovery;
            if (r == null || boundedMapKind != AffineCycleAdmission.MapKind.GeneralDuct) return;
            int level = r.NoteQueueLevel(r.Inputs.Count);
            if (level == 0) return;
            try
            {
                string key = level == 2 ? "AO_RecoveryQueueNearCapacity" : "AO_RecoveryQueueElevated";
                string message = key.Translate(map.uniqueID.Named("MAPID"), r.Inputs.Count.Named("COUNT"),
                    NormalRecovery.Limit.Named("LIMIT")).Resolve();
                Log.Warning("[AtmosphereOverhaul] " + message);
                Messages.Message(message, MessageTypeDefOf.RejectInput, historical: false);
            }
            catch (Exception noticeFailure)
            {
                Log.Warning("[AtmosphereOverhaul] Recovery queue notice failed: " + noticeFailure.Message);
            }
        }

        // Called only for the first failure, after the existing safety pause.
        // Do not attempt to repair or serialize a partially mutated owner.
        private void ReportRecoveryFailure()
        {
            try
            {
                string guidance = "AO_RecoveryStoppedGuidance".Translate().Resolve();
                Messages.Message(guidance, MessageTypeDefOf.RejectInput, historical: false);
                // A transient message can be missed while a save is still
                // loading; a letter stays until it is read.
                Find.LetterStack?.ReceiveLetter("AO_RecoveryStopped".Translate().Resolve(),
                    guidance + "\n\n" + "AO_RecoveryReason".Translate(
                        (ordinaryCycleFailure?.Message ?? "AO_RecoveryUnknown".Translate().Resolve()).Named("REASON")).Resolve(), LetterDefOf.NegativeEvent);
                // Warm-up lines of the failing cut, which SettleRecovery never logged.
                string warmup = engine?.RecoveryWarmup.TakeLog();
                if (warmup != null) Log.Warning($"[AtmosphereOverhaul] Recovery map {map.uniqueID}: " + warmup.TrimEnd());
                string pressureWarmup = engine?.RecoveryPressureWarmup.TakeLog();
                if (pressureWarmup != null) Log.Warning($"[AtmosphereOverhaul] Recovery map {map.uniqueID}: " + pressureWarmup.TrimEnd());
                string flowWarmup = engine?.RecoveryFlowWarmup.TakeLog();
                if (flowWarmup != null) Log.Warning($"[AtmosphereOverhaul] Recovery map {map.uniqueID}: " + flowWarmup.TrimEnd());
                Log.Warning("[AtmosphereOverhaul] " + guidance);
            }
            catch (Exception noticeFailure)
            {
                Log.Warning("[AtmosphereOverhaul] Recovery failure notice failed: " + noticeFailure.Message);
            }
        }
    }
}
#endif
