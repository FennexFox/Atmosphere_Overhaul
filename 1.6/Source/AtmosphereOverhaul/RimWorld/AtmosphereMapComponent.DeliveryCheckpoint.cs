#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;
using HarmonyLib;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private DuctDeliveries boundedDeliveryLedger;

        // Disposable settled R07 or independent coast replay only.
        // Keep live ownership on the graph. There is no supported step or
        // user save in this client. Only the one synchronous writer may enter.
        private static AtmosphereMapComponent terminalCheckpoint;
        private const string CheckpointName = "ao-b10-checkpoint";

        [HarmonyPatch(typeof(GameDataSaveLoader), "SaveGame", new Type[] { typeof(string) })]
        private static class CheckpointSaveGuard
        {
            private static bool Prepare() => B07bRequest("SAVE_BASE") == "0" && B07bRequest("ROOT") != ""
                && (B07bRequest("B10_SAVE") == "Capture" || B07bRequest("B10_SAVE") == "Restore");

            [HarmonyPriority(Priority.First)]
            private static bool Prefix(string __0)
            {
                var owner = terminalCheckpoint;
#if AO_B10_RECOVERY
                if (owner?.pendingStockWrite == true)
                    return __0 == CheckpointName && stockSave != null && owner.pendingCapture && !owner.checkpointWriting;
#endif
                if (owner?.checkpointAttempt == null || owner.checkpointWriting || __0 != CheckpointName) return false;
                owner.checkpointWriting = true;
                return true;
            }
        }

        // SaveGame catches exceptions and returns void. Bind its actual save
        // delegate and successful SafeSaver return to the same pending attempt.
        [HarmonyPatch(typeof(SafeSaver), "Save", new[] { typeof(string), typeof(string), typeof(Action), typeof(bool) })]
        private static class CheckpointPublication
        {
            private static bool Prepare() => B07bRequest("SAVE_BASE") == "0" && B07bRequest("ROOT") != ""
                && B07bRequest("B10_SAVE") == "Capture";

            [HarmonyPriority(Priority.First)]
            private static void Prefix(ref string __0, string __1, ref Action __2, bool __3, out BoundedSaveAttempt __state)
            {
                var owner = terminalCheckpoint;
                __state = owner?.checkpointAttempt;
                if (__state == null) return;
                B07bNeed(owner.checkpointWriting && __1 == "savegame" && !__3, "unexpected checkpoint writer");
                B07bNeed(Path.GetFullPath(__0) == Path.GetFullPath(GenFilePaths.FilePathForSavedGame(CheckpointName)),
                    "unexpected checkpoint path");
                // SafeSaver opens the real destination on first write. Keep
                // unverified XML outside the game's Saves directory instead.
                __0 = owner.checkpointStage;
                var attempt = __state;
                __2 = attempt.Wrap(__0, __2, () =>
                {
                    B07bNeed(Scribe.mode == LoadSaveMode.Saving && terminalCheckpoint == owner
                        && owner.checkpointAttempt == attempt && owner.checkpointWriting,
                        "checkpoint writer changed");
                    owner.CheckDeliverySnapshot();
                });
            }

            private static void Postfix(string __0, BoundedSaveAttempt __state, bool __runOriginal)
            {
                if (__state != null && __runOriginal) __state.Published(Path.GetFullPath(__0));
            }
        }

        private void EnterTerminalCheckpoint()
        {
            terminalCheckpoint = this;
            var ticks = Harmony.GetPatchInfo(AccessTools.Method(typeof(TickManager), "DoSingleTick"));
            B07bNeed(ticks != null && ticks.Prefixes.Any(p => p.PatchMethod.DeclaringType == typeof(RegressionReplayTickPatch)),
                "checkpoint tick guard missing");
            var hooks = Harmony.GetPatchInfo(AccessTools.Method(typeof(GameDataSaveLoader), "SaveGame", new[] { typeof(string) }));
            B07bNeed(hooks != null && hooks.Prefixes.Any(p => p.PatchMethod.DeclaringType == typeof(CheckpointSaveGuard)),
                "checkpoint save guard missing");
        }

        private static bool IndependentCheckpoint => B07bRequest("FIXTURE") == "BIndependent";
        private static int CheckpointCell => IndependentCheckpoint ? 2341 : 2355;
        private const string EmptyIndependentLedger = "1:0:250:250:0";

        private static bool PendingTrial
        {
            get
            {
#if AO_B10_RECOVERY
                return IndependentCheckpoint && B07bRequest("B10_PENDING") == "1" &&
                    B07bRequest("B10_DELIVERY") == "" && B07bRequest("B10_PARTIAL") == "" &&
                    B07bRequest("B10_MIC_INTERVAL") == "" && B07bRequest("B10_RESUME_SERIES") == "";
#else
                return false;
#endif
            }
        }

        private bool CaptureInterval => partialCapture || pendingCapture;
        private bool pendingCapture;

        private static bool BranchGasCheckpoint => IndependentCheckpoint &&
            B07bRequest("B10_DELIVERY") == "CoastCheckpoint";

        private static void CheckStoppedBranch(DuctNetwork net)
        {
            B07bNeed(net.Grilles.Select(g => g.Port).SequenceEqual(new[] {2323,2341,4829,7323}) &&
                net.Fans.Length == 1 && net.Fans[0].Cell == 2340 && !net.HasFanMomentum &&
                net.RegressionFanSpin(0) == 0, "unexpected stopped branch history");
            bool smoke = BranchGasCheckpoint;
            foreach (var store in new[] { net.GasTakeCarry, net.GasConc, net.GasGiveCarry })
                foreach (var pair in store)
                    B07bNeed(pair.Value.All(v => double.IsFinite(v) && v >= 0 &&
                        (v == 0 || smoke && pair.Key == BoundedDelivery.Species)), "unexpected coast gas");
            if (smoke)
                B07bNeed((!net.GasTakeCarry.TryGetValue(BoundedDelivery.Species, out var take) || take.All(v => v <= 1)) &&
                    net.GasConc[BoundedDelivery.Species].Length == 65, "missing branch gas history");
        }
        private const string CheckpointTag = "aoDuctDelivery";
        private const string HistoryTag = "aoDuctHistory";
        private string checkpointLoaded, checkpointPayload, checkpointHistory;
        private bool checkpointPending, checkpointWriting;
        private int checkpointTick, checkpointRead;
        private BoundedSaveAttempt checkpointAttempt;
        private string checkpointStage;
        private uint checkpointPacked;
        private DuctNetwork checkpointGraph;
        private object checkpointGrid;
        private uint[] checkpointWords;

        // Fixture and dispatch ownership are cleared before the queued
        // writer runs. Preserve only the exact terminal capture identity.
        private bool CaptureIntact()
        {
            if (checkpointGraph == null || ductNetwork != checkpointGraph || gasManager.Ducts != checkpointGraph ||
                !ReferenceEquals(map.gasGrid, checkpointGrid) || checkpointWords.Length != map.cellIndices.NumGridCells ||
                (BranchGasCheckpoint && (!CoastDeliveryCapture || !BoundedHardwareMatches(checkpointGraph) ||
                    map.uniqueID != boundedMapId || !ReferenceEquals(map.gasGrid, boundedGasGrid)))) return false;
            for (int i = 0; i < checkpointWords.Length; i++)
                if (checkpointWords[i] != map.gasGrid.GetDirect(i)) return false;
            return true;
        }

        private void ExposeDeliveryCheckpoint()
        {
            if (Scribe.mode == LoadSaveMode.LoadingVars && RegressionAutoload.LoadingVerifiedReplay
                && (B07bRequest("B10_SAVE") == "Restore" || B07bRequest("B10_SAVE") == "Capture"))
            {
#if AO_B10_RECOVERY
                if (PendingTrial && B07bRequest("B10_SAVE") == "Restore")
                {
                    ReadRecoverySave();
                    pendingRead = (checkpointLoaded, checkpointHistory);
                    return;
                }
#endif
                Scribe_Values.Look(ref checkpointLoaded, CheckpointTag);
                Scribe_Values.Look(ref checkpointHistory, HistoryTag);
                Scribe_Values.Look(ref intervalSaved, IntervalTag);
                checkpointRead++;
            }
#if AO_B10_RECOVERY
            else if (Scribe.mode == LoadSaveMode.LoadingVars) ReadRecoverySave();
#endif
            if (Scribe.mode == LoadSaveMode.Saving && checkpointWriting)
            {
                var attempt = checkpointAttempt;
                CheckDeliverySnapshot();
                string data = checkpointPayload;
                Scribe_Values.Look(ref data, CheckpointTag);
                string history = checkpointHistory;
                Scribe_Values.Look(ref history, HistoryTag);
                if (CaptureInterval) Scribe_Values.Look(ref intervalSaved, IntervalTag);
                B07bNeed(terminalCheckpoint == this && checkpointAttempt == attempt && checkpointWriting,
                    "checkpoint map writer changed");
                attempt.Complete(map.uniqueID, this);
            }
        }

        private void CheckDeliveryOwner()
        {
            RequireOrdinarySaveBoundary();
            B07bNeed(RegressionAutoload.ReplayLoadReturned && Find.Maps.Count == 1 && Find.CurrentMap == map
                && map.uniqueID == 0 && map.Size.x == 250 && map.Size.z == 250 && checkpointRead == 1
                && simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null
                && !gasManager.HasPendingDuctGas && engine.ObstacleMask[CheckpointCell] > 0
                && (IndependentCheckpoint ? (PendingTrial || (BranchGasCheckpoint ? map.gasGrid.GetDirect(CheckpointCell) <= 255u : map.gasGrid.GetDirect(CheckpointCell) == 0))
                    : (map.gasGrid.GetDirect(CheckpointCell) & 255u) == 255u), "checkpoint owner or receiver");
        }

        // Called on the paused map before binding a writer. No task waits
        // or additional tick. Never let Scribe perform a receiver payment
        // after vanilla has already written the packed gas grid.
        private void SettleBoundedSaveWorkers(bool refreshAtCollection = false)
        {
            RequireOrdinarySaveEntry();
            var local = simulationTask;
            var gas = gasManager.B07bPendingTask;
            var graph = ductNetwork;
            var cycle = boundedDuctCycle;
            if (!OrdinaryScheduler || !Find.TickManager.Paused || patchSimulationTask != null ||
                local == null || !local.IsCompleted || (gas != null && !gas.IsCompleted) ||
                graph == null || cycle == null || graph != gasManager.Ducts || ductTopologyDirty ||
                masksDirty && !refreshAtCollection || !PartialPauseMoversAbsent() || (boundedMapGraph != null && !BoundedReceiversIntact()))
                throw new InvalidOperationException("Unready bounded save owner.");

            try
            {
                RequireOrdinaryWorkersHealthy();
                var batch = cycle.InspectQueued(graph, gasManager.Ducts);
                if (gas != null) gasManager.CompleteScheduledBatchIfReady(true, allowDuctDrain: false);
                RequireOrdinaryWorkersHealthy();
                if (gasManager.B07bPendingTask != null || simulationTask != local || boundedDuctCycle != cycle ||
                    ductNetwork != graph || gasManager.Ducts != graph || graph.PendingGas.Count != 1 ||
                    graph.PendingGas[0] != batch || !PartialPauseMoversAbsent() || masksDirty && !refreshAtCollection || ductTopologyDirty ||
                    !OrdinaryScheduler || !Find.TickManager.Paused || patchSimulationTask != null ||
                    (boundedMapGraph != null && !BoundedReceiversIntact()))
                    throw new InvalidOperationException("Bounded save batch changed.");
                CompleteFinishedSimulation();
                RequireBoundedSaveSettled();
                if (ductNetwork != graph || graph.GasAmountRef != batch.Amount)
                    throw new InvalidOperationException("Bounded save lost its drain receipt.");
            }
            catch (Exception failure) { LatchOrdinaryCycleFailure(failure); throw; }
        }

        private void RequireBoundedSaveSettled()
        {
            RequireOrdinarySaveEntry();
            RequireOrdinaryWorkersHealthy();
            if (!OrdinaryScheduler || !Find.TickManager.Paused || simulationTask != null ||
                patchSimulationTask != null || gasManager.B07bPendingTask != null || boundedDuctCycle != null ||
                ductNetwork == null || ductNetwork != gasManager.Ducts || ductTopologyDirty ||
                ductNetwork.Prepared || ductNetwork.PendingGas.Count != 0 || gasManager.HasPendingDuctGas ||
                !PartialPauseMoversAbsent())
                throw new InvalidOperationException("Unsettled bounded save.");
        }

        private void CaptureCheckpointDebt()
        {
            lock (engineLock)
            {
                B07bNeed(!partialCapture || (servicingPartialPause && partialPauseOwner == this &&
                    partialCollected && partialPauseTick == CurrentGameTick), "missed partial pause boundary");
                EnterTerminalCheckpoint();
                CheckDeliveryOwner();
                B07bNeed(checkpointLoaded == null && checkpointHistory == null && boundedDeliveryLedger == null && regressionOwner == this
                    && (IndependentCheckpoint
                        ? CoastReplay && regressionRun.Coast && b07bSynced == 150 &&
                            (BranchGasCheckpoint ? b10Delivery != null && HeldCoastReplay && BoundedReceiversIntact()
                                : b10Delivery == null)
                        : b10Delivery != null && b10DeliveryMode == "R07Bridge" && b07bSynced == 40)
                    && ductNetwork == fixtureFanNetwork && gasManager.Ducts == ductNetwork && !ductTopologyDirty
                    && !ductNetwork.Prepared && ductNetwork.Grilles[1].Port == CheckpointCell, "checkpoint collection");
                double due = 0;
                if (IndependentCheckpoint)
                {
                    CheckStoppedBranch(ductNetwork);
                    if (BranchGasCheckpoint)
                    {
                        var gives = ductNetwork.GasGiveCarry[BoundedDelivery.Species];
                        B07bNeed(gives.Any(v => v > 0), "missing coast debt");
                        due = gives[1];
                    }
                }
                else
                {
                    due = ductNetwork.GasGiveCarry[BoundedDelivery.Species][1];
                    B07bNeed(double.IsFinite(due) && due >= 1, "missing integer debt");
                }
                checkpointTick = Find.TickManager.TicksGame;
                B07bNeed(intervalSaved==null, "unexpected saved partial state");
                if (partialCapture) PrepareIntervalTrial(false);
                boundedDeliveryLedger = new DuctDeliveries(map.uniqueID, map.Size.x, map.Size.z);
                var snapshot = ductNetwork.PreviewBoundedCheckpoint(map.uniqueID, checkpointTick, true, boundedDeliveryLedger);
                var decoded = DuctDeliveries.Restore(map.uniqueID, map.Size.x, map.Size.z, snapshot.Delivery);
                B07bNeed(decoded.Due(CheckpointCell, BoundedDelivery.Species) == due &&
                    decoded.Capture() == snapshot.Delivery, "checkpoint encoding or conflicting debt");
                checkpointPayload = snapshot.Delivery;
                checkpointHistory = snapshot.History;
                checkpointGraph = ductNetwork;
                checkpointGrid = map.gasGrid;
                checkpointWords = new uint[map.cellIndices.NumGridCells];
                for (int i = 0; i < checkpointWords.Length; i++) checkpointWords[i] = map.gasGrid.GetDirect(i);
                checkpointPacked = checkpointWords[CheckpointCell];
                checkpointPending = true;
            }
        }

        private void CheckDeliverySnapshot()
        {
            RequireBoundedSaveSettled();
            CheckDeliveryOwner();
            B07bNeed(Find.TickManager.Paused && Find.TickManager.TicksGame == checkpointTick && (pendingCapture ? regressionRun?.Service != null : regressionRun == null)
                && map.gasGrid.GetDirect(CheckpointCell) == checkpointPacked && !ductNetwork.Prepared
                && !ductTopologyDirty && ductNetwork == gasManager.Ducts
                && CaptureIntact()
                && (pendingCapture || ductNetwork.PreviewBoundedCheckpoint(map.uniqueID, checkpointTick, true, boundedDeliveryLedger)
                    == (checkpointPayload, checkpointHistory)),
                "checkpoint moved");
            if (partialCapture) CheckIntervalSnapshot();
#if AO_B10_RECOVERY
            if (pendingCapture) B07bNeed(CapturePendingWindow() == (checkpointPayload, checkpointHistory, intervalSaved), "pending ownership moved");
#endif
        }

        private string[] DeliveryIdentity(string hash) => new[] {
            "sha256=" + hash, "tick=" + checkpointTick.ToString(Inv),
            "mvid=" + typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D"),
            "mapId=" + map.uniqueID.ToString(Inv), "packed=" + checkpointPacked.ToString(Inv),
            "payload=" + checkpointPayload };

        private static void PublishDeliveryReceipt(string path, string[] rows, List<string> published = null)
        {
            string temp = path + "." + Guid.NewGuid().ToString("N");
            try
            {
                File.WriteAllLines(temp, rows);
                File.Move(temp, path);
                published?.Add(path);
            }
            catch
            {
                try { if (File.Exists(temp)) File.Delete(temp); }
                catch { }
                throw;
            }
        }

        private void SaveDeliveryCheckpoint()
        {
            checkpointPending = false;
            string root = autoRegressionRoot;
            void Fail(Exception failure)
            {
                LatchOrdinaryCycleFailure(failure);
                File.WriteAllText(Path.Combine(root, "bootstrap-error.txt"), failure.ToString(), Encoding.UTF8);
            }
            try
            {
                string path = Path.GetFullPath(GenFilePaths.FilePathForSavedGame(CheckpointName));
                string stage = Path.GetFullPath(Path.Combine(root, "checkpoint-" + Guid.NewGuid().ToString("N") + ".tmp"));
                string hash = null;
                bool moved = false;
                bool stageOwned = false;
                var publishedReceipts = new List<string>();
                string historyPath = Path.Combine(root, "b10-history.txt");
                string identityPath = Path.Combine(root, "b10-checkpoint.txt");
                void Validate()
                {
                    string parent = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                        "AO-DuctDiagnostics", "isolated-regression");
                    B07bNeed(terminalCheckpoint == this && autoRegressionRoot == root && checkpointAttempt == null
                        && !checkpointWriting && Scribe.mode == LoadSaveMode.Inactive
                        && B07bRequest("B10_SAVE") == "Capture" && !Find.GameInfo.permadeathMode
                        && string.Equals(Path.GetDirectoryName(Path.GetFullPath(root)), parent, StringComparison.OrdinalIgnoreCase)
                        && string.Equals(path, Path.Combine(root, "Saves", CheckpointName + ".rws"), StringComparison.OrdinalIgnoreCase)
                        && path == Path.GetFullPath(GenFilePaths.FilePathForSavedGame(CheckpointName))
                        && File.ReadAllText(Path.Combine(root, "ao-regression.marker")).Trim() == "ao-regression-v1"
                        && (pendingCapture || File.Exists(Path.Combine(root, "result", "run.json")))
                        && File.Exists(path) == moved && File.Exists(stage) == (hash != null && !moved),
                        "checkpoint path or owner");
#if AO_B10_RECOVERY
                    if (pendingCapture && !moved)
                    {
                        B07bNeed(CurrentGameTick == checkpointTick && Find.TickManager.Paused &&
                            recovery.Active && simulationTask != null && boundedDuctCycle != null &&
                            recovery.Inputs.Peek().Claimed && pendingCapture && regressionOwner == this &&
                            regressionRun?.Service?.Count == completedSteps, "missing active save worker");
                        return;
                    }
#endif
                    CheckDeliverySnapshot();
                }
                void Enqueue(Action guarded)
                {
                    LongEventHandler.QueueLongEvent(() =>
                    {
                        try { guarded(); }
                        catch (Exception failure) { Fail(failure); }
                    }, "SavingLongEvent", false, null);
                }
                void Publish()
                {
                    PublishDeliveryReceipt(historyPath, new[] { checkpointHistory }, publishedReceipts);
                    if (partialCapture)
                        PublishIntervalReceipt(root, publishedReceipts);
                    File.Move(stage, path);
                    moved = true;
                    using (var stream = File.OpenRead(path))
                    using (var sha = SHA256.Create())
                        B07bNeed(hash == BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", ""),
                            "published checkpoint changed");
                }
                void Rollback()
                {
                    void DeleteOwned(string target)
                    {
                        try { if (File.Exists(target)) File.Delete(target); }
                        catch { }
                    }
                    foreach (string receipt in publishedReceipts) DeleteOwned(receipt);
                    if (moved) DeleteOwned(path);
                    if (stageOwned) DeleteOwned(stage);
                }
#if AO_B10_RECOVERY
                if (pendingCapture)
                {
                    // Exercise the actual synchronous game writer. Only the
                    // fixture's scheduling and success receipt remain here.
                    Validate();
                    bool attempted = false;
                    Enqueue(() =>
                    {
                        B07bNeed(!attempted, "repeated stock capture");
                        attempted = true;
                        Validate();
                        pendingStockWrite = true;
                        try { GameDataSaveLoader.SaveGame(CheckpointName); }
                        finally { pendingStockWrite = false; }
                        moved = File.Exists(path);
                        B07bNeed(moved && stockSave == null, "missing stock publication");
                        VerifyPendingSettlement();
                        Validate();
                        using (var input = File.OpenRead(path))
                        {
                            BoundedSaveAttempt.VerifyStaged(input,
                                new System.Collections.Generic.Dictionary<string, uint[]> { [map.uniqueID.ToString(Inv)] = checkpointWords },
                                (map.uniqueID, checkpointPayload, checkpointHistory, intervalSaved));
                            input.Position = 0;
                            hash = Convert.ToHexString(SHA256.HashData(input));
                        }
                        PublishDeliveryReceipt(Path.Combine(root, "b10-history.txt"), new[] { checkpointHistory });
                        PublishPendingCapture(root);
                        PublishDeliveryReceipt(Path.Combine(root, "b10-checkpoint.txt"), DeliveryIdentity(hash));
                    });
                    return;
                }
#endif
                // The only caller effect in this disposable client is the
                // success receipt. Never schedule a level change or shutdown.
                var attempt = new BoundedSaveAttempt(stage, (map.uniqueID, this, checkpointPayload,
                    checkpointHistory, CaptureInterval ? intervalSaved : null));
                attempt.BindGrid(map.uniqueID, this, checkpointWords);
                attempt.Queue(Enqueue, Validate, () =>
                    {
                        stageOwned = true;
                        hash = WriteDeliveryStage(stage, attempt);
                    }, Publish,
                    () =>
                    {
                        PublishDeliveryReceipt(identityPath, DeliveryIdentity(hash), publishedReceipts);
                    }, Rollback);
            }
            catch (Exception failure) { Fail(failure); }
        }

        private string WriteDeliveryStage(string stage, BoundedSaveAttempt attempt)
        {
            var hooks = Harmony.GetPatchInfo(AccessTools.Method(typeof(SafeSaver), "Save",
                new[] { typeof(string), typeof(string), typeof(Action), typeof(bool) }));
            B07bNeed(hooks != null && hooks.Prefixes.Any(p => p.PatchMethod.DeclaringType == typeof(CheckpointPublication))
                && hooks.Postfixes.Any(p => p.PatchMethod.DeclaringType == typeof(CheckpointPublication)),
                "checkpoint publication guard missing");
            checkpointStage = stage;
            checkpointAttempt = attempt;
            try { GameDataSaveLoader.SaveGame(CheckpointName); }
            finally
            {
                attempt.EndCall();
                checkpointWriting = false;
                checkpointAttempt = null;
                checkpointStage = null;
            }
            B07bNeed(Scribe.mode == LoadSaveMode.Inactive, "checkpoint serializer still active");
            CheckDeliverySnapshot();
            // SaveGame can log a failure without throwing. Verify the staged bytes.
            return attempt.ConsumeStaged(stage);
        }

        private void RestoreDeliveryCheckpoint(string root)
        {
            EnterTerminalCheckpoint();
            CheckDeliveryOwner();
            B07bNeed(B07bRequest("OPERATION") == "reload" &&
                (IndependentCheckpoint ? B07bRequest("B10_RESUME") == "1" &&
                    (PendingTrial || (BranchGasCheckpoint ? checkpointLoaded != EmptyIndependentLedger :
                        B07bRequest("B10_DELIVERY") == "" && checkpointLoaded == EmptyIndependentLedger))
                    : B07bRequest("FIXTURE") == "B")
                && B07bRequest("MEASURE") == "0" && B07bRequest("SAVE_BASE") == "0" && Find.TickManager.Paused
                && regressionRun == null && (PendingTrial || (boundedDeliveryLedger == null &&
                    !string.IsNullOrEmpty(checkpointLoaded) && !string.IsNullOrEmpty(checkpointHistory))),
                "unexpected checkpoint replay");
            checkpointTick = Find.TickManager.TicksGame;
            checkpointPacked = map.gasGrid.GetDirect(CheckpointCell);
            string actual = checkpointTick.ToString(Inv) + ",0,250,250";
            string expected = File.ReadAllText(Path.Combine(root, "baseline.txt")).Trim();
            File.WriteAllText(Path.Combine(root, "autoload-identity-observed.txt"),
                "expected=" + expected + "\nactual=" + actual, Encoding.UTF8);
            B07bNeed(expected == actual, "checkpoint map or tick");
            File.WriteAllText(Path.Combine(root, "autoload-identity-confirmed.txt"), actual, Encoding.UTF8);
#if AO_B10_RECOVERY
            if (PendingTrial)
            {
                checkpointPayload = pendingRead.Delivery;
                var expectedIdentity = DeliveryIdentity(B07bRequest("BASE_SHA256"));
                B07bNeed(!string.IsNullOrEmpty(checkpointPayload) &&
                    File.ReadAllLines(Path.Combine(root, "b10-checkpoint.txt")).SequenceEqual(expectedIdentity),
                    "pending checkpoint identity");
                lock (engineLock) ResumePendingCheckpoint(expectedIdentity);
                return;
            }
#endif
            B07bNeed(B07bRequest("B10_PARTIAL") == (intervalSaved==null ? "" : "1") &&
                (intervalSaved==null || ((!IndependentCheckpoint || BranchGasCheckpoint) && B07bRequest("B10_RESUME")=="1")),
                "partial selection mismatch");
            var restored = DuctDeliveries.Restore(map.uniqueID, map.Size.x, map.Size.z, checkpointLoaded);
            checkpointPayload = restored.Capture();
            string[] identity = DeliveryIdentity(B07bRequest("BASE_SHA256"));
            B07bNeed(checkpointPayload == checkpointLoaded &&
                File.ReadAllLines(Path.Combine(root, "b10-checkpoint.txt")).SequenceEqual(identity), "checkpoint identity");
            lock (engineLock)
            {
                CheckDeliveryOwner();
                if (ductTopologyDirty && ductNetwork == null) RebuildDuctNetwork();
                B07bNeed(!ductTopologyDirty && ductNetwork != null && gasManager.Ducts == ductNetwork
                    && preparedDucts == null && ductGrilleComps.Length == 4 && ductFanComps.Length == 1
                    && ductCowlComps.Length == 0, "checkpoint live topology");
                var next = ductNetwork.RestoreBoundedHistory(map.uniqueID, checkpointTick, true, checkpointHistory);
                if (IndependentCheckpoint && !PendingTrial) CheckStoppedBranch(next);
                var grilles = next.Grilles.Select(g => ductGrilleComps.Single(c => c.parent.Spawned
                    && c.parent.Map == map && c.parent.thingIDNumber == g.Id)).ToArray();
                var fan = ductFanComps[0].parent;
                B07bNeed(fan.Spawned && fan.Map == map && fan.thingIDNumber == next.Fans[0].Id
                    && next.Grilles[1].Port == CheckpointCell, "checkpoint receiver join");

                ductGrilleComps = grilles;
                gasManager.Ducts = ductNetwork = next;
                boundedDeliveryLedger = restored;
                if (BranchGasCheckpoint)
                {
                    var ports = new StringBuilder("port,id,cell,packed\n");
                    for (int i = 0; i < next.Grilles.Length; i++)
                    {
                        var g = next.Grilles[i];
                        ports.AppendFormat(Inv, "{0},{1},{2},{3}\n", i, g.Id, g.Port, map.gasGrid.GetDirect(g.Port));
                    }
                    File.WriteAllText(Path.Combine(root, "result", "b10-restored-grid.csv"), ports.ToString());
                }
                if (intervalSaved!=null) PrepareIntervalTrial(true);
                if (!IndependentCheckpoint)
                {
                    string result = gasManager.ReleaseBoundedBridge(restored, CheckpointCell, BoundedDelivery.Species,
                        partialRestored ? engine.ObstacleMask : null, checkpointHistory, checkpointTick);
                    if (partialRestored)
                    {
                        B07bNeed(completedSteps==0 && engine.ActiveRegressionSolveTrace==null &&
                            !gasManager.HasPendingDuctGas && simulationTask==null && Find.TickManager.Paused,
                            "idle payment crossed a step");
                        PublishDeliveryReceipt(Path.Combine(root,"b10-idle-payment.txt"),new[] {
                            "schema=ao.b10.idle.v1", "tick="+checkpointTick.ToString(Inv), "steps=0",
                            "cell="+CheckpointCell.ToString(Inv), "species="+BoundedDelivery.Species,
                            "receiver=settled_graph", "pending=0", "release="+result });
                    }
                    File.WriteAllText(Path.Combine(root, "result", "b10-delivery-release.csv"),
                        "cycle,syncTick,mapId,cell,species,before,freed,after,repeated,debt,paid,remaining,second,graphGives,pending\n"
                        + string.Format(Inv, "40,{0},{1},{2},{3},{4}\n", checkpointTick, map.uniqueID,
                            CheckpointCell, BoundedDelivery.Species, result));
                }
            }
            string history = ductNetwork.CaptureBoundedHistory(map.uniqueID, checkpointTick, true);
            B07bNeed(history == checkpointHistory && checkpointTick == Find.TickManager.TicksGame
                && Find.TickManager.Paused, "checkpoint history changed during release");
            PublishDeliveryReceipt(Path.Combine(root, "b10-history.txt"), new[] { history });
            if (B07bRequest("B10_RESUME") == "1") BeginCheckpointResume(identity);
            else PublishDeliveryReceipt(Path.Combine(root, "b10-reloaded.txt"), identity);
        }
    }
}
#endif
