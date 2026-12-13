#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Xml;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;
using HarmonyLib;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // One disposable, already drained R07 replay. No ordinary save format change.
        // Once the ledger owns a live obligation there is no supported step or
        // user save in this client. Only the one synchronous writer may enter.
        private static AtmosphereMapComponent terminalCheckpoint;
        private const string CheckpointName = "ao-b10-checkpoint";

        [HarmonyPatch(typeof(GameDataSaveLoader), "SaveGame", new Type[] { typeof(string) })]
        private static class CheckpointSaveGuard
        {
            private static bool Prepare() => B07bRequest("SAVE_BASE") == "0" && B07bRequest("ROOT") != ""
                && (B07bRequest("B10_SAVE") == "Capture" || B07bRequest("B10_SAVE") == "Restore");

            [HarmonyPriority(Priority.First)]
            private static bool Prefix(string __0) => terminalCheckpoint?.checkpointWriting == true
                && terminalCheckpoint.checkpointWrote == 0 && __0 == CheckpointName;
        }

        private void EnterTerminalCheckpoint()
        {
            terminalCheckpoint = this;
            var hooks = Harmony.GetPatchInfo(AccessTools.Method(typeof(GameDataSaveLoader), "SaveGame", new[] { typeof(string) }));
            B07bNeed(hooks != null && hooks.Prefixes.Any(p => p.PatchMethod.DeclaringType == typeof(CheckpointSaveGuard)),
                "checkpoint save guard missing");
        }

        private const int CheckpointCell = 2355;
        private const string CheckpointTag = "aoDuctDelivery";
        private string checkpointLoaded, checkpointPayload;
        private bool checkpointPending, checkpointWriting;
        private int checkpointTick, checkpointRead, checkpointWrote;
        private uint checkpointPacked;

        private void ExposeDeliveryCheckpoint()
        {
            if (Scribe.mode == LoadSaveMode.LoadingVars && RegressionAutoload.LoadingVerifiedReplay
                && (B07bRequest("B10_SAVE") == "Restore" || B07bRequest("B10_SAVE") == "Capture"))
            {
                Scribe_Values.Look(ref checkpointLoaded, CheckpointTag);
                checkpointRead++;
            }
            if (Scribe.mode == LoadSaveMode.Saving && checkpointWriting)
            {
                CheckDeliverySnapshot();
                string data = checkpointPayload;
                Scribe_Values.Look(ref data, CheckpointTag);
                checkpointWrote++;
            }
        }

        private void CheckDeliveryOwner()
        {
            RequireOrdinarySaveBoundary();
            B07bNeed(RegressionAutoload.ReplayLoadReturned && Find.Maps.Count == 1 && Find.CurrentMap == map
                && map.uniqueID == 0 && map.Size.x == 250 && map.Size.z == 250 && checkpointRead == 1
                && simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null
                && !gasManager.HasPendingDuctGas && engine.ObstacleMask[CheckpointCell] > 0
                && (map.gasGrid.GetDirect(CheckpointCell) & 255u) == 255u, "checkpoint owner or receiver");
        }

        private void CollectCheckpointDebt()
        {
            lock (engineLock)
            {
                EnterTerminalCheckpoint();
                CheckDeliveryOwner();
                B07bNeed(checkpointLoaded == null && boundedDeliveryLedger == null && regressionOwner == this
                    && b10Delivery != null && b10DeliveryMode == "R07Bridge" && b07bSynced == 40
                    && ductNetwork == fixtureFanNetwork && gasManager.Ducts == ductNetwork && !ductTopologyDirty
                    && !ductNetwork.Prepared && ductNetwork.Grilles[1].Port == CheckpointCell, "checkpoint collection");
                double due = ductNetwork.GasGiveCarry[BoundedDelivery.Species][1];
                B07bNeed(double.IsFinite(due) && due >= 1, "missing integer debt");
                boundedDeliveryLedger = new DuctDeliveries(map.uniqueID, map.Size.x, map.Size.z);
                B07bNeed(boundedDeliveryLedger.Collect(map.uniqueID, ductNetwork, true)
                    && boundedDeliveryLedger.Due(CheckpointCell, BoundedDelivery.Species) == due
                    && ductNetwork.GasGiveCarry.Count == 0, "conflicting checkpoint debt");
                checkpointPayload = boundedDeliveryLedger.Capture();
                B07bNeed(DuctDeliveries.Restore(map.uniqueID, map.Size.x, map.Size.z, checkpointPayload).Capture()
                    == checkpointPayload, "checkpoint encoding");
                checkpointTick = Find.TickManager.TicksGame;
                checkpointPacked = map.gasGrid.GetDirect(CheckpointCell);
                checkpointPending = true;
            }
        }

        private void CheckDeliverySnapshot()
        {
            CheckDeliveryOwner();
            B07bNeed(Find.TickManager.Paused && Find.TickManager.TicksGame == checkpointTick && regressionRun == null
                && map.gasGrid.GetDirect(CheckpointCell) == checkpointPacked && !ductNetwork.Prepared
                && ductNetwork.GasGiveCarry.Count == 0 && boundedDeliveryLedger.Capture() == checkpointPayload,
                "checkpoint moved");
        }

        private string[] DeliveryIdentity(string hash) => new[] {
            "sha256=" + hash, "tick=" + checkpointTick.ToString(Inv),
            "mvid=" + typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D"),
            "mapId=" + map.uniqueID.ToString(Inv), "packed=" + checkpointPacked.ToString(Inv),
            "payload=" + checkpointPayload };

        private static void PublishDeliveryReceipt(string path, string[] rows)
        {
            string temp = path + "." + Guid.NewGuid().ToString("N");
            File.WriteAllLines(temp, rows);
            File.Move(temp, path);
        }

        private void SaveDeliveryCheckpoint()
        {
            checkpointPending = false;
            string root = autoRegressionRoot;
            try
            {
                const string name = CheckpointName;
                string path = Path.GetFullPath(GenFilePaths.FilePathForSavedGame(name));
                string parent = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "AO-DuctDiagnostics", "isolated-regression");
                B07bNeed(B07bRequest("B10_SAVE") == "Capture" && !Find.GameInfo.permadeathMode
                    && string.Equals(Path.GetDirectoryName(Path.GetFullPath(root)), parent, StringComparison.OrdinalIgnoreCase)
                    && string.Equals(path, Path.Combine(root, "Saves", name + ".rws"), StringComparison.OrdinalIgnoreCase)
                    && File.ReadAllText(Path.Combine(root, "ao-regression.marker")).Trim() == "ao-regression-v1"
                    && File.Exists(Path.Combine(root, "result", "run.json")) && !File.Exists(path), "checkpoint path");
                CheckDeliverySnapshot();
                checkpointWriting = true;
                try { GameDataSaveLoader.SaveGame(name); }
                finally { checkpointWriting = false; }
                CheckDeliverySnapshot();
                B07bNeed(checkpointWrote == 1, "checkpoint write count");
                // SaveGame can log a failure without throwing. Verify the committed bytes.
                using (var stream = File.OpenRead(path))
                using (var sha = SHA256.Create())
                {
                    using (var xml = XmlReader.Create(stream, new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit }))
                    {
                        B07bNeed(xml.ReadToFollowing(CheckpointTag) && xml.ReadElementContentAsString() == checkpointPayload
                            && !xml.IsStartElement(CheckpointTag) && !xml.ReadToFollowing(CheckpointTag), "saved ledger mismatch");
                    }
                    stream.Position = 0;
                    string hash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
                    PublishDeliveryReceipt(Path.Combine(root, "b10-checkpoint.txt"), DeliveryIdentity(hash));
                }
            }
            catch (Exception failure)
            {
                LatchOrdinaryCycleFailure(failure);
                File.WriteAllText(Path.Combine(root, "bootstrap-error.txt"), failure.ToString(), Encoding.UTF8);
            }
        }

        private void RestoreDeliveryCheckpoint(string root)
        {
            EnterTerminalCheckpoint();
            CheckDeliveryOwner();
            B07bNeed(B07bRequest("OPERATION") == "reload" && B07bRequest("FIXTURE") == "B"
                && B07bRequest("MEASURE") == "0" && B07bRequest("SAVE_BASE") == "0" && Find.TickManager.Paused
                && regressionRun == null && boundedDeliveryLedger == null && !string.IsNullOrEmpty(checkpointLoaded),
                "unexpected checkpoint replay");
            checkpointTick = Find.TickManager.TicksGame;
            checkpointPacked = map.gasGrid.GetDirect(CheckpointCell);
            string actual = checkpointTick.ToString(Inv) + ",0,250,250";
            string expected = File.ReadAllText(Path.Combine(root, "baseline.txt")).Trim();
            File.WriteAllText(Path.Combine(root, "autoload-identity-observed.txt"),
                "expected=" + expected + "\nactual=" + actual, Encoding.UTF8);
            B07bNeed(expected == actual, "checkpoint map or tick");
            File.WriteAllText(Path.Combine(root, "autoload-identity-confirmed.txt"), actual, Encoding.UTF8);
            var restored = DuctDeliveries.Restore(map.uniqueID, map.Size.x, map.Size.z, checkpointLoaded);
            checkpointPayload = restored.Capture();
            string[] identity = DeliveryIdentity(B07bRequest("BASE_SHA256"));
            B07bNeed(checkpointPayload == checkpointLoaded &&
                File.ReadAllLines(Path.Combine(root, "b10-checkpoint.txt")).SequenceEqual(identity), "checkpoint identity");
            lock (engineLock)
            {
                boundedDeliveryLedger = restored;
                string result = gasManager.ReleaseBoundedBridge(restored, CheckpointCell, BoundedDelivery.Species, true);
                File.WriteAllText(Path.Combine(root, "result", "b10-delivery-release.csv"),
                    "cycle,syncTick,mapId,cell,species,before,freed,after,repeated,debt,paid,remaining,second,graphGives,pending\n"
                    + string.Format(Inv, "40,{0},{1},{2},{3},{4}\n", checkpointTick, map.uniqueID,
                        CheckpointCell, BoundedDelivery.Species, result));
            }
            PublishDeliveryReceipt(Path.Combine(root, "b10-reloaded.txt"), identity);
        }
    }
}
#endif
