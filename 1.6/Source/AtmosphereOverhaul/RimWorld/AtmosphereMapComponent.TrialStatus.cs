#if AO_B10_RECOVERY
using System;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Read-only, main-thread diagnostics. No worker join, checkpoint preview,
        // admission retry, trace buffer, persistent field or change to game speed.
        private LocalAtmosphereEngine.AffineBackend? trialSelectedBackend;
        private string trialCoarseSupport;

        // After a declined general request: report on screen, and for coarse
        // resource refusals record the full totals the cap check stopped short
        // of. Never retries, rebuilds caches or changes ownership.
        partial void NoteRecoveryRequestRefused(AffineCycleAdmission.MapKind kind, string reason)
        {
            if (kind != AffineCycleAdmission.MapKind.GeneralDuct) return;
            try
            {
                if (reason != null && reason.Contains("Affine resource cap: Coarse") && engine != null)
                {
                    lock (engineLock) trialCoarseSupport = engine.DescribeCoarseSupport(ductNetwork ?? boundedMapGraph, general: true);
                    Log.Warning($"[AtmosphereOverhaul] Recovery trial map={map.uniqueID} tick={CurrentGameTick} {trialCoarseSupport}");
                }
                Messages.Message($"AO trial map {map.uniqueID}: Recovery request declined. {reason}",
                    MessageTypeDefOf.RejectInput, historical: false);
            }
            catch (Exception diagnosticFailure)
            {
                Log.Warning("[AtmosphereOverhaul] Recovery trial refusal notification failed: " + diagnosticFailure.Message);
            }
        }

        internal string RecoveryTrialStatus()
        {
            var r = recovery;
            var net = ductNetwork;
            string owner = ordinaryCycleFailure != null ? "QUARANTINED" :
                recoveryLoadPending ? "restoring" : r != null ? boundedMapKind.ToString() :
                requestedRecovery.HasValue ? "requested (not active)" :
                boundedMapGraph != null ? "other bounded owner" : "no Recovery owner";
            string save = ordinaryCycleFailure != null ? "BLOCKED: quarantined" :
                recoveryLoadPending ? "BLOCKED: incomplete recovery load" :
                boundedLaunchActive ? "BLOCKED: source preparation" :
                r != null && (ductTopologyDirty || masksDirty || recoveryConnectionDirty || patchSimulationTask != null)
                    ? "unverified: unsettled map/edit" : "not checked; stock save preflight required";
            string queue = r == null ? "n/a" :
                $"{r.Inputs.Count}/{NormalRecovery.Limit}, sessionPeak={Math.Max(r.TrialPeak, r.Inputs.Count)}, " +
                $"observed={r.Observed}, committed={r.Committed}, lagTicks={r.Observed - r.Committed}, " +
                $"active={r.Active}, lastCompletion={r.CompletedAt}";
            return $"[AtmosphereOverhaul] Recovery trial map={map.uniqueID} tick={CurrentGameTick} " +
                $"size={map.Size.x}x{map.Size.z} speed={Find.TickManager?.CurTimeSpeed} " +
                $"mvid={typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId} " +
                $"owner={owner}; lastSelectedLaunchBackend={trialSelectedBackend?.ToString() ?? "none"}; queue={queue}; save={save}. " +
                $"Graph nodes={net?.NodeCount ?? 0}, grilles={net?.Grilles.Length ?? 0}/{GuardedPortBlock.MaxPorts}, " +
                $"fans={net?.Fans.Length ?? 0}, skies={net?.Skies.Length ?? 0}; " +
                $"registered nodes/grilles/fans/cowls={ductNodes.Count}/{ductGrilles.Count}/{ductFans.Count}/{ductCowls.Count}, " +
                $"hiddenNodes={ductNodes.Count(n => DuctNetwork.IsHiddenLayer(n.Layer))}, " +
                $"wallGrilles={ductGrilles.Count(g => !g.Props.floor)}, " +
                $"hiddenGrilles/fans={ductGrilles.Count(g => g.UsesHiddenGrid)}/{ductFans.Count(f => f.UsesHiddenGrid)}, " +
                $"graphDirty={ductTopologyDirty}, editPending={recoveryConnectionDirty}, masksDirty={masksDirty}, " +
                $"interval={AtmosphereOverhaulSettings.SimulationIntervalTicks}, timestep={settings?.TimeStep}, " +
                $"listeners={AtmosphereInterface.RecoveryListeners}, explosion={explosionSimulationRequested}, patch={patchSimulationTask != null}, " +
                $"beam/shaft/vortex={beamSources.Count}/{shaftSources.Count}/{vortexSources.Count}, " +
                $"jet/movers/pending/transfers={installedJets.Count}/{airMovers.Count}/{pendingAirMovers.Count}/{completedAirMoverTransfers.Count}; " +
                $"autoRequest={AutoRecoveryState()}; fallback={RecoveryFallbackState()}; lastRequestRefusal={trialRequestRefusal ?? "none"}; " +
                (requestedRecovery.HasValue ? $"requestWaitingSince={recoveryRequestTick} (limit {RecoveryRequestWaitTicks} ticks){(recoverySeedWait != null ? ", entry envelope: " + recoverySeedWait : "")}; " : "") +
                (trialCoarseSupport != null ? $"lastCoarse: {trialCoarseSupport}; " : "") +
                $"recordScreen={engine?.RecoveryWarmup.Basis() ?? "n/a"} (fan rating {DuctNetwork.FanMaxFlow} Q each x{RecoveryWarmup.FanRatedFactor}), warmup={engine?.RecoveryWarmup.State() ?? "n/a"}, pressureWarmup={engine?.RecoveryPressureWarmup.State() ?? "n/a"}, entryFlowWarmup={engine?.RecoveryFlowWarmup.State() ?? "n/a"}; {engine?.RecoveryTiming.Describe() ?? "cutTiming n/a"}; " +
                $"failure={ordinaryCycleFailure?.Message ?? "none"}.";
        }

        // Threshold crossings only (half and three quarters of the limit),
        // rearmed at a third of it or below. The cut has already been
        // captured; these notifications never reserve, drop or consume inputs.
        private void ReportRecoveryTrialQueue()
        {
            var r = recovery;
            if (r == null || boundedMapKind != AffineCycleAdmission.MapKind.GeneralDuct) return;
            int level = r.NoteTrialQueue(r.Inputs.Count);
            if (level == 0 ||
                regressionOwner != null || regressionRun != null) return;
            try
            {
                string message = $"AO trial map {map.uniqueID}: Recovery queue {r.Inputs.Count}/{NormalRecovery.Limit}. " +
                    (level == 2 ? "Near capacity: further delay can stop play and block saving. " : "Recovery backlog elevated. ") +
                    "Use Normal; observe whether the queue drains. Keep the last good save.";
                Log.Warning(message);
                Messages.Message(message, MessageTypeDefOf.RejectInput, historical: false);
            }
            catch (Exception diagnosticFailure)
            {
                Log.Warning("[AtmosphereOverhaul] Recovery trial notification failed: " + diagnosticFailure.Message);
            }
        }

        // Called only for the first failure, after the existing safety pause.
        // Do not attempt to repair or serialize a partially mutated owner.
        private void ReportRecoveryTrialFailure()
        {
            try
            {
                const string guidance = "AO trial stopped: saving is blocked. Reload the last known-good save with the matching AO build. " +
                    "Progress since that save may be lost. Do not resume, force-save or switch solvers.";
                Messages.Message(guidance, MessageTypeDefOf.RejectInput, historical: false);
                // A transient message can be missed while a save is still
                // loading; a letter stays until it is read (diagnostic only).
                Find.LetterStack?.ReceiveLetter("AO trial stopped",
                    guidance + "\n\nReason: " + (ordinaryCycleFailure?.Message ?? "unknown"), LetterDefOf.NegativeEvent);
                string warmup = engine?.RecoveryWarmup.TakeLog();
                if (warmup != null) Log.Warning($"[AtmosphereOverhaul] Recovery map {map.uniqueID}: " + warmup.TrimEnd());
                string pressureWarmup = engine?.RecoveryPressureWarmup.TakeLog();
                if (pressureWarmup != null) Log.Warning($"[AtmosphereOverhaul] Recovery map {map.uniqueID}: " + pressureWarmup.TrimEnd());
                string flowWarmup = engine?.RecoveryFlowWarmup.TakeLog();
                if (flowWarmup != null) Log.Warning($"[AtmosphereOverhaul] Recovery map {map.uniqueID}: " + flowWarmup.TrimEnd());
                Log.Warning(RecoveryTrialStatus() + " " + guidance);
            }
            catch (Exception diagnosticFailure)
            {
                Log.Warning("[AtmosphereOverhaul] Recovery trial failure notification failed: " + diagnosticFailure.Message);
            }
        }
    }
}
#endif
