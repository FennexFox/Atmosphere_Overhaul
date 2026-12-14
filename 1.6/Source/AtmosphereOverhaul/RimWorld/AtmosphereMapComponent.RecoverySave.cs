#if AO_B10_RECOVERY
using System;
using System.IO;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using HarmonyLib;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        [ThreadStatic] private static RecoverySave stockSave;

        // Reject a graph the writer could never preserve, including hidden
        // ports on a stopped fan. Preview keeps every carry with its owner.
        private void RequireFreshRecoverySave(int tick)
        {
            if (boundedDeliveryLedger != null || !engine.ProductionAffineScheduleEligible(settings))
                throw new InvalidOperationException("Unexpected recovery save domain.");
            ductNetwork.PreviewBoundedCheckpoint(map.uniqueID, tick, true,
                new DuctDeliveries(map.uniqueID, engine.Width, engine.Height));
        }

        // SaveGame catches failures from SafeSaver. Its caller must still see
        // the failure before any queued scene change or shutdown can run.
        [HarmonyPatch(typeof(GameDataSaveLoader), "SaveGame", new[] { typeof(string) })]
        private static class RecoveryGameSave
        {
            [HarmonyPriority(Priority.First + 1)]
            private static void Prefix(string __0, out RecoverySave __state)
            {
                __state = null;
                RecoveryRequest.Active?.Enter(__0);
                if (stockSave != null) throw new InvalidOperationException("Nested recovery save.");
                if (Current.Game == null || terminalCheckpoint != null && !terminalCheckpoint.pendingStockWrite) return;
                var owners = Find.Maps.Select(m => m.GetComponent<AtmosphereMapComponent>()).ToArray();
                if (owners.Any(c => c?.recoveryLoadPending == true))
                    throw new InvalidOperationException("Cannot save an incomplete recovery load.");
                if (!owners.Any(c => c?.recovery != null)) return;
                var hooks = Harmony.GetPatchInfo(AccessTools.Method(typeof(SafeSaver), "Save",
                    new[] { typeof(string), typeof(string), typeof(Action), typeof(bool) }));
                if (hooks == null || !hooks.Prefixes.Any(p => p.PatchMethod.DeclaringType == typeof(RecoveryWriter)) ||
                    !hooks.Postfixes.Any(p => p.PatchMethod.DeclaringType == typeof(RecoveryWriter)))
                    throw new InvalidOperationException("Missing recovery writer.");
                stockSave = __state = new RecoverySave(GenFilePaths.FilePathForSavedGame(__0),
                    Find.GameInfo.permadeathMode, owners);
            }

            private static Exception Finalizer(Exception __exception, RecoverySave __state)
            {
                if (__state == null)
                    return __exception ?? (RecoveryRequest.Active == null ? null :
                        new InvalidOperationException("Skipped recovery save."));
                stockSave = null;
                __state.End();
                if (__state.Published)
                {
                    RecoveryRequest.Active?.Confirm();
                    return __exception;
                }
                return __exception ?? new InvalidOperationException("Game save did not publish a verified recovery snapshot.");
            }
        }

        // Validate before SafeSaver returns, while lastSaveTick still points
        // at the previous successful save.
        [HarmonyPatch(typeof(SafeSaver), "Save", new[] { typeof(string), typeof(string), typeof(Action), typeof(bool) })]
        private static class RecoveryWriter
        {
            [HarmonyPriority(Priority.First)]
            private static void Prefix(ref string __0, string __1, ref Action __2, bool __3, out RecoverySave __state)
            {
                __state = stockSave;
                if (__state != null) __state.Bind(ref __0, __1, ref __2, __3);
            }

            private static void Postfix(string __0, RecoverySave __state, bool __runOriginal)
            {
                if (__state == null) return;
                if (!__runOriginal) throw new InvalidOperationException("Skipped recovery writer.");
                __state.Publish(__0);
            }
        }

        // The stock save action already owns a paused world. Collect only work
        // that was dispatched before that action. Never run extra intervals.
        private void SettleRecoveryForSave()
        {
            RequireOrdinarySaveEntry();
            if (recovery == null || recovery.MainThread != Environment.CurrentManagedThreadId ||
                !Find.TickManager.Paused || patchSimulationTask != null || masksDirty || ductTopologyDirty ||
                !BoundedReceiversIntact() || !PartialPauseMoversAbsent() ||
                recovery.Active != (simulationTask != null) || recovery.Active != (boundedDuctCycle != null))
                throw new InvalidOperationException("Invalid recovery save boundary.");

            // ExposeData already joins the current worker during a stock save.
            // Move that join ahead of vanilla's grid snapshot, with no tick veto.
            var local = simulationTask;
            var gas = gasManager.B07bPendingTask;
            try
            {
                local?.GetAwaiter().GetResult();
                gas?.GetAwaiter().GetResult();
                RequireOrdinaryWorkersHealthy();
            }
            catch (Exception failure) { LatchOrdinaryCycleFailure(failure); throw; }
            if (local != null) SettleBoundedSaveWorkers();
            else if (gas != null)
            {
                if (gasManager.HasPendingDuctGas)
                    throw new InvalidOperationException("Unowned duct batch before save.");
                try { gasManager.CompleteScheduledBatchIfReady(true, allowDuctDrain: false); }
                catch (Exception failure) { LatchOrdinaryCycleFailure(failure); throw; }
            }
            RequireBoundedSaveSettled();
        }

        // One synchronous GameDataSaveLoader invocation. All maps owe exactly
        // one component receipt, including maps without a recovery queue.
        private sealed class RecoverySave
        {
            private sealed class Snapshot
            {
                internal AtmosphereMapComponent Owner;
                internal int Id;
                internal object Grid;
                internal uint[] Words;
                internal (string Delivery, string History, string Interval) Data;
            }

            private readonly Snapshot[] maps;
            private readonly int tick;
            private readonly bool backup;
            private readonly string target, stage;
            private readonly BoundedSaveAttempt attempt;
            private bool writing, bound;
            internal bool Published { get; private set; }

            internal RecoverySave(string path, bool leaveOldFile, AtmosphereMapComponent[] owners)
            {
                tick = CurrentGameTick;
                target = Path.GetFullPath(path);
                stage = BoundedSaveAttempt.CreateUniqueStagePath(target);
                backup = leaveOldFile;
                if (!Find.TickManager.Paused || Scribe.mode != LoadSaveMode.Inactive ||
                    owners.Any(owner => owner == null) || owners.Distinct().Count() != owners.Length)
                    throw new InvalidOperationException("Missing recovery save owners.");
                foreach (var owner in owners)
                {
                    owner.RequireOrdinarySaveEntry();
                    if (owner.recovery != null) owner.SettleRecoveryForSave();
                }
                maps = owners.Select(Freeze).ToArray();
                attempt = new BoundedSaveAttempt(stage, maps.Select(s =>
                    (s.Id, (object)s.Owner, s.Data.Delivery, s.Data.History, s.Data.Interval)).ToArray());
                foreach (var s in maps)
                    if (s.Words != null) attempt.BindGrid(s.Id, s.Owner, s.Words);
            }

            private Snapshot Freeze(AtmosphereMapComponent owner)
            {
                var map = owner.map;
                var s = new Snapshot { Owner = owner, Id = map.uniqueID, Grid = map.gasGrid };
                if (owner.recovery == null) return s;
                s.Data = owner.CaptureRecoverySnapshot(tick);
                s.Words = new uint[map.cellIndices.NumGridCells];
                for (int i = 0; i < s.Words.Length; i++) s.Words[i] = map.gasGrid.GetDirect(i);
                return s;
            }

            private void Check()
            {
                if (CurrentGameTick != tick || !Find.TickManager.Paused || Find.Maps.Count != maps.Length)
                    throw new InvalidOperationException("Moved recovery save clock or map set.");
                foreach (var s in maps)
                {
                    var owner = s.Owner;
                    var map = owner.map;
                    if (map.uniqueID != s.Id || map.gasGrid != s.Grid || !Find.Maps.Contains(map) ||
                        map.GetComponent<AtmosphereMapComponent>() != owner ||
                        (owner.recovery != null) != (s.Words != null))
                        throw new InvalidOperationException("Replaced recovery save owner.");
                    if (s.Words == null) continue;
                    if (owner.CaptureRecoverySnapshot(tick) != s.Data || map.cellIndices.NumGridCells != s.Words.Length)
                        throw new InvalidOperationException("Recovery payload changed.");
                    for (int i = 0; i < s.Words.Length; i++)
                        if (map.gasGrid.GetDirect(i) != s.Words[i])
                            throw new InvalidOperationException("Recovery grid changed.");
                }
            }

            internal void Bind(ref string path, string document, ref Action save, bool leaveOldFile)
            {
                if (writing || Published || target != Path.GetFullPath(path) || document != "savegame" ||
                    backup != leaveOldFile || File.Exists(stage) || File.Exists(stage + ".new") || Scribe.mode != LoadSaveMode.Inactive)
                    throw new InvalidOperationException("Wrong recovery save call.");
                path = stage;
                save = attempt.Wrap(stage, save, Check);
                bound = writing = true;
            }

            internal void Write(AtmosphereMapComponent owner)
            {
                if (!writing || Scribe.mode != LoadSaveMode.Saving)
                    throw new InvalidOperationException("Unbound recovery writer.");
                var data = maps.Single(s => s.Owner == owner).Data;
                if (data.Interval != null)
                {
                    Scribe_Values.Look(ref data.Delivery, CheckpointTag);
                    Scribe_Values.Look(ref data.History, HistoryTag);
                    Scribe_Values.Look(ref data.Interval, IntervalTag);
                }
                attempt.Complete(owner.map.uniqueID, owner);
            }

            internal void Publish(string path)
            {
                if (!writing || Scribe.mode != LoadSaveMode.Inactive)
                    throw new InvalidOperationException("Unfinished recovery writer.");
                attempt.Published(Path.GetFullPath(path));
                attempt.EndCall();
                writing = false;
                Check();
                attempt.PublishStaged(target, backup);
                Published = true;
            }

            internal void End()
            {
                if (writing) attempt.EndCall();
                writing = false;
                if (bound && !Published && File.Exists(stage)) File.Delete(stage);
            }
        }
    }
}
#endif
