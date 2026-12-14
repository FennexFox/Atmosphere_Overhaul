#if AO_B10_BOUNDED && AO_B10_INTERVAL
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Xml;

namespace AtmosphereOverhaul.Simulation
{
    // One synchronous SafeSaver call. A component exception can be swallowed
    // inside deep serialization, so require every receipt before finalization.
    internal sealed class BoundedSaveAttempt
    {
        private enum Stage
        {
            Ready, Scheduling, Queued, Dispatching, Authorized,
            Wrapped, Checking, Writing, Complete, Published, Returned, Consumed,
            Publishing, Finished, Failed
        }
        private readonly Dictionary<int, object> pending = new Dictionary<int, object>();
        private readonly (int Id, string Delivery, string History, string Interval)[] snapshots;
        private readonly Dictionary<string, uint[]> grids = new Dictionary<string, uint[]>();
        private readonly string path;
        private readonly int thread = Environment.CurrentManagedThreadId;
        private Stage stage;

        internal BoundedSaveAttempt(string path, params (int Id, object Owner)[] maps)
        {
            Require(!string.IsNullOrEmpty(path) && maps != null && maps.Length > 0);
            this.path = path;
            foreach (var map in maps)
            {
                Require(map.Id >= 0 && map.Owner != null && !pending.ContainsKey(map.Id));
                foreach (var other in pending.Values) Require(!ReferenceEquals(map.Owner, other));
                pending.Add(map.Id, map.Owner);
            }
        }

        // Freeze owner and payload expectations together before enqueue.
        internal BoundedSaveAttempt(string path,
            params (int Id, object Owner, string Delivery, string History, string Interval)[] maps)
            : this(path, Array.ConvertAll(maps, map => (map.Id, map.Owner)))
        {
            snapshots = Array.ConvertAll(maps, map => (map.Id, map.Delivery, map.History, map.Interval));
        }

        // Freeze vanilla's receiver bytes with the AO payload, before queueing.
        // These are verification data only. The save already has a gas grid.
        internal void BindGrid(int id, object owner, uint[] words)
        {
            string key = id.ToString(System.Globalization.CultureInfo.InvariantCulture);
            Require(stage == Stage.Ready && snapshots != null && pending.TryGetValue(id, out var expected)
                && ReferenceEquals(owner, expected) && words != null && words.Length > 0 && !grids.ContainsKey(key));
            grids.Add(key, (uint[])words.Clone());
        }

        private void Require(bool valid)
        {
            if (valid && Environment.CurrentManagedThreadId == thread) return;
            stage = Stage.Failed;
            throw new InvalidOperationException("Invalid or incomplete bounded save attempt.");
        }

        // Only enqueue the guarded action. A caller effect (including a
        // synthetic exit) cannot be a second event or a scheduled scene.
        internal void Queue(Action<Action> enqueue, Action validate, Action write,
            Action publish, Action continuation)
        {
            Require(stage == Stage.Ready && enqueue != null && validate != null && write != null
                && publish != null && continuation != null);
            try
            {
                stage = Stage.Scheduling;
                validate();
                Require(stage == Stage.Scheduling);
                enqueue(() =>
                {
                    Require(stage == Stage.Queued);
                    try
                    {
                        stage = Stage.Dispatching;
                        validate();
                        Require(stage == Stage.Dispatching);
                        stage = Stage.Authorized;
                        write();
                        Require(stage == Stage.Consumed);
                        validate();
                        Require(stage == Stage.Consumed);
                        stage = Stage.Publishing;
                        publish();
                        Require(stage == Stage.Publishing);
                        validate();
                        Require(stage == Stage.Publishing);
                        stage = Stage.Finished;
                        continuation();
                    }
                    catch
                    {
                        stage = Stage.Failed;
                        throw;
                    }
                });
                Require(stage == Stage.Scheduling);
                stage = Stage.Queued;
            }
            catch
            {
                stage = Stage.Failed;
                throw;
            }
        }

        internal Action Wrap(string target, Action save, Action check)
        {
            Require((stage == Stage.Ready || stage == Stage.Authorized) && target == path && save != null && check != null);
            stage = Stage.Wrapped;
            return () =>
            {
                Require(stage == Stage.Wrapped);
                try
                {
                    stage = Stage.Checking;
                    check();
                    Require(stage == Stage.Checking);
                    stage = Stage.Writing;
                    save();
                    Require(stage == Stage.Writing && pending.Count == 0);
                    stage = Stage.Checking;
                    check();
                    Require(stage == Stage.Checking);
                    stage = Stage.Complete;
                }
                catch
                {
                    stage = Stage.Failed;
                    throw;
                }
            };
        }

        internal void Complete(int id, object owner)
        {
            Require(stage == Stage.Writing && pending.TryGetValue(id, out var expected)
                && ReferenceEquals(owner, expected));
            pending.Remove(id);
        }

        internal void Published(string target)
        {
            Require(stage == Stage.Complete && target == path);
            stage = Stage.Published;
        }

        // SafeSaver can fail before entering its delegate. A retained
        // callback must be inert as soon as the outer save call returns.
        internal void EndCall()
        {
            stage = stage == Stage.Published && Environment.CurrentManagedThreadId == thread
                ? Stage.Returned : Stage.Failed;
        }

        internal string ConsumeStaged(string target)
        {
            Require(stage == Stage.Returned && target == path && snapshots != null);
            try
            {
                using (var stream = File.OpenRead(target))
                {
                    VerifyStaged(stream, grids, snapshots);
                    stream.Position = 0;
                    string digest = Convert.ToHexString(SHA256.HashData(stream));
                    stage = Stage.Consumed;
                    return digest;
                }
            }
            catch
            {
                stage = Stage.Failed;
                throw;
            }
        }

        // Stage files are unique and self-identify the destination they may
        // publish to. The caller must use this path as the SafeSaver target.
        internal static string CreateUniqueStagePath(string target)
        {
            if (string.IsNullOrEmpty(target)) throw new ArgumentException("A target path is required.", nameof(target));
            string fullTarget = Path.GetFullPath(target);
            for (int i = 0; i < 8; i++)
            {
                string stagePath = fullTarget + ".ao-stage-" + Guid.NewGuid().ToString("N") + ".tmp";
                if (!File.Exists(stagePath) && !File.Exists(stagePath + ".new")) return stagePath;
            }
            throw new IOException("Could not allocate a unique staged save path.");
        }

        // Both renames stay on the destination volume. Do not use
        // ReplaceFileW, which can detach the active file before failing.
        internal string PublishStaged(string target, bool leaveOldFile)
        {
            Require(!string.IsNullOrEmpty(target));
            string stagePath = Path.GetFullPath(path);
            string fullTarget = Path.GetFullPath(target);
            string stagePrefix = fullTarget + ".ao-stage-";
            Require(stagePath.Length == stagePrefix.Length + 32 + 4 &&
                stagePath.StartsWith(stagePrefix, StringComparison.Ordinal) &&
                stagePath.EndsWith(".tmp", StringComparison.Ordinal) &&
                Guid.TryParseExact(stagePath.Substring(stagePrefix.Length, 32), "N", out _) &&
                !PathExists(stagePath + ".new"));

            Require(IsRegularFile(stagePath));
            bool targetExists = PathExists(fullTarget);
            if (targetExists) Require(IsRegularFile(fullTarget));
            string oldPath = fullTarget + ".old";
            if (leaveOldFile && PathExists(oldPath)) Require(IsRegularFile(oldPath));

            // This consumes the single verified callback receipt. No target
            // or backup path has been opened or changed if verification fails.
            string digest = ConsumeStaged(stagePath);
            try
            {
                if (!targetExists)
                {
                    File.Move(stagePath, fullTarget);
                }
                else
                {
                    if (leaveOldFile)
                    {
                        // A failed final rename may leave .old refreshed with
                        // the still-active bytes, never a partial backup.
                        string copy = stagePath + ".backup";
                        bool created = false;
                        try
                        {
                            using (var source = File.OpenRead(fullTarget))
                            using (var destination = new FileStream(copy, FileMode.CreateNew, FileAccess.Write))
                            {
                                created = true;
                                source.CopyTo(destination);
                                destination.Flush(true);
                            }
                            File.Move(copy, oldPath, overwrite: true);
                        }
                        finally { if (created && File.Exists(copy)) File.Delete(copy); }
                    }
                    File.Move(stagePath, fullTarget, overwrite: true);
                }
                stage = Stage.Finished;
                return digest;
            }
            catch
            {
                stage = Stage.Failed;
                throw;
            }
        }

        private static bool IsRegularFile(string file)
        {
            if (!PathExists(file)) return false;
            var attributes = File.GetAttributes(file);
            return (attributes & FileAttributes.Directory) == 0 && (attributes & FileAttributes.ReparsePoint) == 0;
        }

        private static bool PathExists(string file) => File.Exists(file) || Directory.Exists(file);

        // Deep serialization can succeed yet put a value on the wrong map.
        // Check the actual RW1.7 envelope in one pass before publishing the stage.
        internal static void VerifyStaged(Stream input,
            params (int Id, string Delivery, string History, string Interval)[] maps) =>
            VerifyStaged(input, new Dictionary<string, uint[]>(), maps);

        internal static void VerifyStaged(Stream input, Dictionary<string, uint[]> grids,
            params (int Id, string Delivery, string History, string Interval)[] maps)
        {
            const string owner = "AtmosphereOverhaul.RimWorld.AtmosphereMapComponent";
            void Check(bool ok)
            {
                if (!ok) throw new InvalidOperationException("Invalid staged atmosphere map or payload.");
            }
            var remaining = new Dictionary<string, (string Delivery, string History, string Interval)>();
            Check(maps != null && maps.Length > 0);
            foreach (var map in maps)
            {
                string key = map.Id.ToString(System.Globalization.CultureInfo.InvariantCulture);
                // A participating map without a checkpoint still owes an owner receipt.
                bool absent = map.Delivery == null && map.History == null && map.Interval == null;
                Check(map.Id >= 0 && !remaining.ContainsKey(key) && (absent ||
                    !string.IsNullOrEmpty(map.Delivery) && !string.IsNullOrEmpty(map.History) && map.Interval != ""));
                remaining.Add(key, (map.Delivery, map.History, map.Interval));
            }

            bool game = false, list = false, components = false, component = false;
            bool grid = false, sawGrid = false, sawDensity = false;
            bool sawGame = false, sawList = false, sawComponents = false, sawOwner = false;
            string id = null, delivery = null, history = null, interval = null;
            using (var xml = XmlReader.Create(input, new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit }))
            {
                string Value()
                {
                    Check(!xml.HasAttributes && !xml.IsEmptyElement);
                    string text = xml.ReadString();
                    Check(xml.NodeType == XmlNodeType.EndElement && text.Length > 0);
                    return text;
                }
                while (xml.Read())
                {
                    int depth = xml.Depth;
                    if (xml.NodeType == XmlNodeType.EndElement && depth == 3 && list)
                    {
                        Check(id != null && sawOwner && remaining.TryGetValue(id, out var expected)
                            && delivery == expected.Delivery && history == expected.History && interval == expected.Interval);
                        Check(!grids.ContainsKey(id) || sawDensity);
                        remaining.Remove(id);
                    }
                    if (xml.NodeType != XmlNodeType.Element) continue;
                    string name = xml.Name;
                    if (depth == 0) Check(name == "savegame" && !xml.HasAttributes);
                    if (depth == 1)
                    {
                        game = name == "game";
                        if (game) { Check(!sawGame && !xml.HasAttributes); sawGame = true; }
                    }
                    if (depth == 2)
                    {
                        list = game && name == "maps";
                        if (list) { Check(!sawList && !xml.HasAttributes); sawList = true; }
                    }
                    if (depth == 3 && list)
                    {
                        Check(name == "li" && !xml.IsEmptyElement && !xml.HasAttributes);
                        id = delivery = history = interval = null;
                        sawComponents = sawOwner = sawGrid = sawDensity = grid = false;
                    }
                    if (depth == 4)
                    {
                        grid = list && name == "gasGrid" && grids.Count != 0;
                        if (grid)
                        {
                            Check(!sawGrid && !sawComponents && id != null && !xml.HasAttributes);
                            sawGrid = true;
                        }
                        components = list && name == "components";
                        if (components) { Check(!sawComponents && !xml.HasAttributes); sawComponents = true; }
                        if (list && name == "uniqueID") { Check(id == null); id = Value(); }
                    }
                    if (depth == 5)
                    {
                        if (grid && (name == "gasDensity" || name == "gasDensityDeflate") &&
                            grids.TryGetValue(id, out var words))
                        {
                            Check(!sawDensity);
                            sawDensity = true;
                            var data = Convert.FromBase64String(Value());
                            using (var bytes = new MemoryStream(data))
                            using (Stream source = name == "gasDensity" ? (Stream)bytes :
                                new DeflateStream(bytes, CompressionMode.Decompress))
                            using (var reader = new BinaryReader(source))
                            {
                                foreach (uint word in words) Check(reader.ReadUInt32() == word);
                                Check(source.ReadByte() == -1);
                            }
                        }
                        component = components && name == "li" && xml.GetAttribute("Class") == owner;
                        if (component) { Check(!sawOwner && xml.AttributeCount == 1); sawOwner = true; }
                    }
                    if (name == "aoDuctDelivery" || name == "aoDuctHistory" || name == "aoDuctInterval")
                    {
                        Check(depth == 6 && component);
                        if (name == "aoDuctDelivery") { Check(delivery == null); delivery = Value(); }
                        else if (name == "aoDuctHistory") { Check(history == null); history = Value(); }
                        else { Check(interval == null); interval = Value(); }
                    }
                }
            }
            Check(remaining.Count == 0);
        }

        // Only after the caller also verifies the staged bytes.
        internal void Consume(string target)
        {
            Require(stage == Stage.Returned && target == path && snapshots == null);
            stage = Stage.Consumed;
        }
    }
}
#endif
