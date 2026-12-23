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

        // A speed change hands over every time, so its notices appear once per
        // game; the log keeps every handoff. Other causes notify each time.
        // Weak, so the gate does not keep a finished game alive.
        private static System.WeakReference<Game> speedHandoffNoticeGame, speedReentryNoticeGame;

        private static bool FirstSpeedNotice(string cause, ref System.WeakReference<Game> shown)
        {
            if (cause != RecoverySpeedCause) return true;
            Game game = Current.Game;
            if (shown != null && shown.TryGetTarget(out Game noticed) && ReferenceEquals(noticed, game)) return false;
            shown = new System.WeakReference<Game>(game);
            return true;
        }

        partial void NoteRecoveryHandoff(string cause)
        {
            if (!FirstSpeedNotice(cause, ref speedHandoffNoticeGame)) return;
            // A saved handoff keeps its own cause, but Recovery cannot resume while it is off.
            string key = !AtmosphereOverhaulSettings.DuctRecovery ? "AO_RecoveryDisabledHandoff" :
                cause == RecoverySpeedCause ? "AO_RecoverySpeedHandoff" : "AO_RecoveryHandoff";
            Messages.Message(key.Translate(cause.Named("CAUSE")).Resolve(), MessageTypeDefOf.NeutralEvent, historical: false);
        }

        partial void NoteRecoveryReentry(string cause)
        {
            if (!FirstSpeedNotice(cause, ref speedReentryNoticeGame)) return;
            Messages.Message("AO_RecoveryReentry".Translate().Resolve(), MessageTypeDefOf.NeutralEvent, historical: false);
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
