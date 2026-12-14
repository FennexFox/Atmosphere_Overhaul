using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // The real RecoverySave nested class is linked by run.py. Only its RimWorld
    // owner, clock and map surroundings are represented here.
    public sealed partial class AtmosphereMapComponent
    {
        const string CheckpointTag = "aoDuctDelivery", HistoryTag = "aoDuctHistory", IntervalTag = "aoDuctInterval";
        internal static int CurrentGameTick;
        static int continuations, reports;
        static void ReportSaveFailure(string file, Exception failure) => reports++;

        internal sealed class RecoveryState { }
        internal sealed class Grid
        {
            internal uint[] Words;
            internal uint GetDirect(int index) => Words[index];
        }
        internal sealed class Cells { internal int NumGridCells; }
        internal sealed class TestMap
        {
            internal int uniqueID;
            internal Grid gasGrid;
            internal Cells cellIndices;
            internal AtmosphereMapComponent Component;
            internal T GetComponent<T>() where T : class => Component as T;
        }

        internal TestMap map;
        internal RecoveryState recovery;
        internal bool recoveryLoadPending;
        internal int entryChecks, settlements, captures;
        internal (string Delivery, string History, string Interval) Snapshot = ("delivery", "history", "interval");
        internal void RequireOrdinarySaveEntry() => entryChecks++;
        internal void SettleRecoveryForSave() => settlements++;
        internal (string Delivery, string History, string Interval) CaptureRecoverySnapshot(int tick)
        {
            captures++;
            return Snapshot;
        }

        static class RecoverySaveContext
        {
            internal static bool Paused, permadeathMode;
            internal static string permadeathModeUniqueName;
            internal static object Game = new object();
            internal static List<TestMap> Maps;
        }

        static void Need(bool ok, string label)
        {
            if (!ok) throw new InvalidOperationException("RecoverySave: " + label);
        }

        static AtmosphereMapComponent Owner(int id, bool active, uint seed)
        {
            var owner = new AtmosphereMapComponent { recovery = active ? new RecoveryState() : null };
            owner.map = new TestMap
            {
                uniqueID = id,
                gasGrid = new Grid { Words = new[] { seed, seed + 1 } },
                cellIndices = new Cells { NumGridCells = 2 },
                Component = owner
            };
            return owner;
        }

        static void Serialize(RecoverySave save, AtmosphereMapComponent first, AtmosphereMapComponent legacy,
            Action duringWrite = null, bool omitLegacy = false)
        {
            Scribe.EnterNode("game");
            Scribe.EnterNode("maps");
            foreach (var owner in new[] { first, legacy })
            {
                Scribe.EnterNode("li");
                uint[] bytes = owner.map.gasGrid.Words;
                Scribe.saver.WriteElement("uniqueID", owner.map.uniqueID.ToString());
                Scribe.EnterNode("gasGrid");
                byte[] raw = new byte[bytes.Length * sizeof(uint)];
                Buffer.BlockCopy(bytes, 0, raw, 0, raw.Length);
                Scribe.saver.WriteElement("gasDensity", Convert.ToBase64String(raw));
                Scribe.ExitNode();
                Scribe.EnterNode("components");
                Scribe.EnterNode("li");
                Scribe.saver.WriteAttribute("Class", "AtmosphereOverhaul.RimWorld.AtmosphereMapComponent");
                if (!(omitLegacy && ReferenceEquals(owner, legacy))) save.Write(owner);
                Scribe.ExitNode();
                Scribe.ExitNode();
                Scribe.ExitNode();
                if (ReferenceEquals(owner, first)) duringWrite?.Invoke();
            }
            Scribe.ExitNode();
            Scribe.ExitNode();
        }

        static bool Attempt(string path, AtmosphereMapComponent first, AtmosphereMapComponent legacy,
            Action beforeEnd = null, bool omitLegacy = false, bool publish = true)
        {
            RecoverySave save = null;
            bool continued = false;
            try
            {
                save = new RecoverySave(path, leaveOldFile: true, RecoverySaveContext.Maps.Select(m => m.Component).ToArray());
                Action writer = () => Serialize(save, first, legacy, beforeEnd, omitLegacy);
                string activePath = path;
                save.Bind(ref activePath, "savegame", ref writer, leaveOldFile: true);
                SafeSaver.Save(activePath, "savegame", writer, leaveOldFile: true);
                if (publish) save.Publish(activePath);
                continued = save.Published;
                if (continued) continuations++;
                return continued;
            }
            finally { save?.End(); }
        }

        static void Failure(string label, Action action, string path, byte[] prior)
        {
            int before = continuations;
            bool rejected = false;
            try { action(); }
            catch (Exception) { rejected = true; }
            Need(rejected && continuations == before && File.ReadAllBytes(path).SequenceEqual(prior),
                label + " rejected without continuation or replacing active save");
            Need(!Directory.GetFiles(Path.GetDirectoryName(path), Path.GetFileName(path) + ".ao-stage-*.tmp").Any(),
                label + " removed its stage");
        }

        static void CallerCases(string path, AtmosphereMapComponent first, AtmosphereMapComponent legacy)
        {
            int effects = 0;
            Action success = () => effects++;
            Action write = () =>
            {
                RecoveryRequest.Active.Enter(path);
                if (Attempt(path, first, legacy)) RecoveryRequest.Active.Confirm();
            };
            Action once = new RecoveryRequest().Guard(write, success);
            once();
            byte[] prior = File.ReadAllBytes(path);
            Failure("duplicate dispatch", once, path, prior);
            Failure("same-tick unpublished request", new RecoveryRequest().Guard(
                () => RecoveryRequest.Active.Enter(path), success), path, prior);
            Failure("redirected manual save", new RecoveryRequest(path + ".other").Guard(write, success), path, prior);
            Action stale = new RecoveryRequest().Guard(write, success);
            CurrentGameTick++;
            Failure("changed clock", stale, path, prior);
            var swap = new RecoveryRequest().Guard(write, success);
            RecoverySaveContext.Game = new object();
            Failure("changed game", swap, path, prior);
            var changed = new RecoveryRequest().Guard(write, success);
            RecoverySaveContext.Maps[1] = Owner(27, false, 7).map;
            Failure("replaced map", changed, path, prior);
            RecoverySaveContext.Maps[1] = legacy.map;
            int due = 60000;
            Failure("failed autosave", new RecoveryRequest().Guard(() =>
            {
                RecoveryRequest.Active.Enter(path);
                Attempt(path, first, legacy, omitLegacy: true);
            }, () => due = 0), path, prior);
            Need(due == 60000 && effects == 1, "failed caller effects");
            new RecoveryRequest().Guard(write, () => due = 0)();
            Need(due == 0, "verified timer reset");

            RecoverySaveContext.permadeathMode = true;
            RecoverySaveContext.permadeathModeUniqueName = "old";
            prior = File.ReadAllBytes(path);
            foreach (string name in new[] { "new", "OLD" })
            {
                Failure("permadeath rename", new RecoveryRequest().Guard(() =>
                {
                    RecoverySaveContext.permadeathModeUniqueName = name;
                    RecoveryRequest.Active.Enter(name);
                    if (name == "OLD") effects++;
                    throw new IOException("unpublished");
                }, success), path, prior);
                Need(RecoverySaveContext.permadeathModeUniqueName == "old", "restored name");
            }
            Need(effects == 1 && reports == 7 && RecoveryRequest.Active == null, "failure reporting without stale request");
            RecoverySaveContext.permadeathMode = false;
            RecoverySaveContext.permadeathModeUniqueName = null;
            Console.WriteLine("PASS one-shot caller identity, fresh receipt, deferred timer, failed rename and stale dispatch");
        }

        internal static void RunRecoverySaveCases()
        {
            string directory = Directory.CreateTempSubdirectory("ao-recovery-save-").FullName;
            string path = Path.Combine(directory, "active.xml");
            try
            {
                RecoverySaveContext.Paused = true;
                var first = Owner(13, active: true, seed: 0x10203040);
                var legacy = Owner(27, active: false, seed: 0xa0b0c0d0);
                RecoverySaveContext.Maps = new List<TestMap> { first.map, legacy.map };
                CurrentGameTick = 600;

                Need(Attempt(path, first, legacy), "first write published");
                byte[] firstBytes = File.ReadAllBytes(path);
                Need(!File.Exists(path + ".old") && first.captures >= 2 && legacy.captures == 0 &&
                    first.settlements == 1 && legacy.settlements == 0, "only recovery owner captured and settled");
                Need(Attempt(path, first, legacy), "overwrite published");
                byte[] overwriteBytes = File.ReadAllBytes(path);
                Need(overwriteBytes.Length > 0 && File.ReadAllBytes(path + ".old").SequenceEqual(firstBytes),
                    "SafeSaver active path and .old backup");

                byte[] prior = File.ReadAllBytes(path);
                if (OperatingSystem.IsWindows())
                {
                    using (File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                        Failure("blocked final rename", () => Attempt(path, first, legacy), path, prior);
                    using (File.Open(path + ".old", FileMode.Open, FileAccess.Read, FileShare.Read))
                        Failure("blocked backup rename", () => Attempt(path, first, legacy), path, prior);
                }
                Failure("missing receipt", () => Attempt(path, first, legacy, omitLegacy: true), path, prior);
                Failure("changed grid", () => Attempt(path, first, legacy, () => first.map.gasGrid.Words[0]++), path, prior);
                Failure("changed payload", () => Attempt(path, first, legacy, () => first.Snapshot = ("moved", "history", "interval")), path, prior);

                var replacement = Owner(13, true, 0x10203040);
                RecoverySaveContext.Maps = new List<TestMap> { replacement.map, legacy.map };
                Failure("replaced owner", () => Attempt(path, first, legacy), path, prior);
                RecoverySaveContext.Maps = new List<TestMap> { first.map, legacy.map };
                first.Snapshot = ("delivery", "history", "interval");

                var bindProbe = new RecoverySave(path, true, new[] { first, legacy });
                string wrong = path + ".wrong";
                Action noop = () => { };
                Failure("wrong path", () => bindProbe.Bind(ref wrong, "savegame", ref noop, true), path, prior);
                string bound = path;
                bindProbe.Bind(ref bound, "savegame", ref noop, true);
                Failure("repeated writer", () => bindProbe.Bind(ref bound, "savegame", ref noop, true), path, prior);
                bindProbe.End();
                int before = continuations;
                Need(!Attempt(path, first, legacy, publish: false) && continuations == before,
                    "no continuation without verified publication");
                Need(File.ReadAllBytes(path).SequenceEqual(prior), "missing publication preserved active save");
                CallerCases(path, first, legacy);
                Console.WriteLine("PASS linked RecoverySave uses RW1.7 Scribe/SafeSaver; verified first write and overwrite, owner/grid/payload checks, receipt and writer rejection, and no failed continuation");
            }
            finally
            {
                Scribe.ForceStop();
                RecoverySaveContext.Maps = null;
                Directory.Delete(directory, true);
            }
        }
    }

}
