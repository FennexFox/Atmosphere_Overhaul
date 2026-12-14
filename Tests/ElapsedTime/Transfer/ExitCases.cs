using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using System.Xml;
using Verse;
using AtmosphereOverhaul.Simulation;

partial class BoundaryTransfer
{
    // One detached attempt per save. No game, menus, scene changes or actual exit.
    sealed class ExitProbe
    {
        internal enum Fault { None, Missing, Duplicate, ComponentThrow, WrongOwner, Stale, BeforeCommit }
        readonly object firstOwner = new object(), secondOwner = new object();
        readonly BoundedSaveAttempt attempt;
        readonly string path;
        internal bool ReturnedFromDeep, StartedValidation, Refused;
        internal int DeepRejections, Checks, Continuations;

        internal ExitProbe(string path)
        {
            this.path = path;
            attempt = new BoundedSaveAttempt(path, (13, firstOwner), (27, secondOwner));
        }

        sealed class MapReceipt : IExposable
        {
            internal ExitProbe Probe;
            internal BoundedSaveAttempt Attempt;
            internal object Owner;
            internal int Id;
            internal bool Fail;

            public void ExposeData()
            {
                try
                {
                    if (Fail) throw new InvalidOperationException("injected map failure");
                    Scribe.saver.WriteElement("owner", Id.ToString());
                    var graph=Line();
                    graph.GasGiveCarry["probe"]=new[]{0d,Id/32d,0,0};
                    var deliveries=new DuctDeliveries(Id,11,5);
                    Need(deliveries.Collect(Id,graph,true),"settled map");
                    string payload=deliveries.Capture();
                    Scribe_Values.Look(ref payload,"aoDuctDelivery");
                    Attempt.Complete(Id, Owner);
                }
                catch (InvalidOperationException)
                {
                    Probe.DeepRejections++;
                    throw;
                }
            }
        }

        void Write(int id, string label, object owner, BoundedSaveAttempt receiptAttempt, bool fail = false)
        {
            var receipt = new MapReceipt { Probe = this, Attempt = receiptAttempt, Owner = owner, Id = id, Fail = fail };
            Scribe_Deep.Look(ref receipt, label);
        }

        void Serialize(string generation, Fault fault, ExitProbe stale)
        {
            Scribe.saver.WriteElement("generation", generation);
            Write(13, "first", firstOwner, attempt);
            if (fault == Fault.Stale) Write(27, "second", stale.secondOwner, stale.attempt);
            else if (fault != Fault.Missing)
                Write(27, "second", fault == Fault.WrongOwner ? firstOwner : secondOwner, attempt,
                    fault == Fault.ComponentThrow);
            if (fault == Fault.Duplicate) Write(13, "extra", firstOwner, attempt);
            if (fault == Fault.WrongOwner) Write(27, "retry", secondOwner, attempt);
            ReturnedFromDeep = true;
        }

        internal void Attempt(string generation, Fault fault, ExitProbe stale = null)
        {
            try
            {
                try
                {
                    Action save = attempt.Wrap(path, () => Serialize(generation, fault, stale), () =>
                    {
                        Checks++;
                        if (fault == Fault.BeforeCommit && ReturnedFromDeep)
                            throw new InvalidOperationException("injected precommit failure");
                    });
                    SafeSaver.Save(path, "savegame", save, leaveOldFile: true);
                    attempt.Published(path);
                }
                finally { attempt.EndCall(); }
                StartedValidation = true;
                Validate(path, generation);
                attempt.Consume(path);
                Continuations++;
            }
            catch (Exception)
            {
                // Model SaveGame's void return. Headless SafeSaver error reporting
                // may itself throw because there is no active language worker.
                Refused = true;
                if (fault == Fault.None) throw;
            }
        }

        static void Validate(string path, string generation)
        {
            var root = XDocument.Load(path).Root;
            Need(root.Name == "savegame" && root.Element("generation").Value == generation &&
                root.Element("first").Element("owner").Value == "13" &&
                root.Element("second").Element("owner").Value == "27", "two published receipts");
            foreach (var name in new[]{"first","second"})
            {
                int id=name=="first" ? 13 : 27;
                string payload=root.Element(name).Element("aoDuctDelivery").Value;
                Need(DuctDeliveries.Restore(id,11,5,payload).Due(26,"probe")==id/32d, "cross-map credit");
            }
        }
    }

    static void RejectSaveTransition(Action action, string label)
    {
        try { action(); }
        catch (InvalidOperationException) { return; }
        throw new Exception("Expected save attempt rejection: " + label);
    }

    const string StagedComponent = "AtmosphereOverhaul.RimWorld.AtmosphereMapComponent";

    static XElement StagedMap(int id, string delivery, string history, string interval = null, string owner = StagedComponent)
    {
        var component = new XElement("li", new XAttribute("Class", owner),
            new XElement("aoDuctDelivery", delivery), new XElement("aoDuctHistory", history));
        if (interval != null) component.Add(new XElement("aoDuctInterval", interval));
        return new XElement("li", new XElement("uniqueID", id),
            new XElement("components", new XElement("li", new XAttribute("Class", "Unrelated.Component"),
                new XElement("other", "untouched")), component));
    }

    static XDocument StagedDocument()
    {
        return new XDocument(new XElement("savegame", new XElement("game", new XElement("maps",
            StagedMap(13, "shared-delivery", "shared-history", "interval-13"),
            StagedMap(27, "shared-delivery", "shared-history")))));
    }

    static void VerifyStaged(XDocument document,
        params (int Id, string Delivery, string History, string Interval)[] maps)
    {
        using (var stream = new MemoryStream())
        {
            document.Save(stream);
            stream.Position = 0;
            BoundedSaveAttempt.VerifyStaged(stream, maps);
        }
    }

    static void RejectStaged(XDocument document, string label)
    {
        try { VerifyStaged(document, (13, "shared-delivery", "shared-history", "interval-13"),
            (27, "shared-delivery", "shared-history", (string)null)); }
        catch (InvalidOperationException) { return; }
        throw new Exception("Expected staged save guard rejection: " + label);
    }

    static void StagedXmlGuards()
    {
        VerifyStaged(StagedDocument(), (13, "shared-delivery", "shared-history", "interval-13"),
            (27, "shared-delivery", "shared-history", (string)null));

        var absent = StagedDocument();
        var second = absent.Descendants().Last(e => (string)e.Attribute("Class") == StagedComponent);
        second.RemoveNodes();
        VerifyStaged(absent, (13, "shared-delivery", "shared-history", "interval-13"), (27, null, null, null));
        RejectStaged(absent, "missing required checkpoint");
        second.Add(new XElement("aoDuctHistory", "unexpected"));
        RejectSaveTransition(() => VerifyStaged(absent, (13, "shared-delivery", "shared-history", "interval-13"),
            (27, null, null, null)), "unexpected inactive checkpoint");

        var duplicateId = StagedDocument();
        duplicateId.Descendants("uniqueID").Last().Value = "13";
        RejectStaged(duplicateId, "duplicate map id");

        var wrongMap = StagedDocument();
        wrongMap.Descendants("uniqueID").First().Value = "14";
        RejectStaged(wrongMap, "wrong map id");

        var wrongOwner = StagedDocument();
        wrongOwner.Descendants().First(e => (string)e.Attribute("Class") == StagedComponent)
            .SetAttributeValue("Class", "Unrelated.Component");
        RejectStaged(wrongOwner, "wrong component owner");

        var nullOwner = StagedDocument();
        nullOwner.Descendants().First(e => (string)e.Attribute("Class") == StagedComponent)
            .SetAttributeValue("IsNull", "true");
        RejectStaged(nullOwner, "null component owner");

        var nested = StagedDocument();
        var history = nested.Descendants("aoDuctHistory").First();
        history.ReplaceWith(new XElement("nested", history));
        RejectStaged(nested, "nested history tag");

        var misplaced = StagedDocument();
        var delivery = misplaced.Descendants("aoDuctDelivery").First();
        delivery.Remove();
        misplaced.Root.Add(delivery);
        RejectStaged(misplaced, "misplaced delivery tag");

        var duplicate = StagedDocument();
        duplicate.Descendants("aoDuctHistory").First().AddAfterSelf(new XElement("aoDuctHistory", "shared-history"));
        RejectStaged(duplicate, "duplicate history tag");

        var unexpectedInterval = StagedDocument();
        unexpectedInterval.Descendants().First(e => (string)e.Attribute("Class") == StagedComponent &&
            e.Parent.Parent.Element("uniqueID").Value == "27").Add(new XElement("aoDuctInterval", "interval-27"));
        RejectStaged(unexpectedInterval, "unexpected interval");

        var missing = StagedDocument();
        missing.Descendants("li").Where(e => e.Element("uniqueID")?.Value == "27").Single().Remove();
        RejectStaged(missing, "missing map");

        var extra = StagedDocument();
        extra.Root.Element("game").Element("maps").Add(StagedMap(99, "extra", "extra"));
        RejectStaged(extra, "extra map");

        var badValue = StagedDocument();
        badValue.Descendants("aoDuctDelivery").First().Value = "different";
        RejectStaged(badValue, "snapshot value mismatch");

        RejectMalformedStagedXml();
        Console.WriteLine("PASS staged XML accepts exact per-map snapshots and rejects owner, path, cardinality, value and malformed XML faults");
    }

    static void RejectMalformedStagedXml()
    {
        try
        {
            using (var stream = new MemoryStream(System.Text.Encoding.UTF8.GetBytes("<savegame><game><maps>")))
                BoundedSaveAttempt.VerifyStaged(stream, (13, "shared-delivery", "shared-history", "interval-13"),
                    (27, "shared-delivery", "shared-history", (string)null));
        }
        catch (XmlException) { return; }
        throw new Exception("Expected malformed staged XML rejection");
    }

    enum QueuedSaveFault { None, Preflight, ChangedOwner, SkippedWrite, SkippedConsume, ChangedAfterWrite, PublishThrow, FinalCheck, Inline, EnqueueThrow }

    static void SaveAttemptTransitions(string path)
    {
        string wrongPath = path + ".other";
        var owner = new object();
        var wrongTarget = new BoundedSaveAttempt(path, (13, owner));
        RejectSaveTransition(() => wrongTarget.Wrap(wrongPath, () => { }, () => { }), "wrong SafeSaver path");
        RejectSaveTransition(() => wrongTarget.Wrap(path, () => { }, () => { }), "retry after wrong SafeSaver path");

        int writes = 0;
        BoundedSaveAttempt Written(out Action save)
        {
            var attempt = new BoundedSaveAttempt(path, (13, owner));
            save = attempt.Wrap(path, () => { writes++; attempt.Complete(13, owner); }, () => { });
            save();
            return attempt;
        }

        var absentPublication = Written(out _);
        absentPublication.EndCall();
        RejectSaveTransition(() => absentPublication.Consume(path), "missing publication");
        RejectSaveTransition(() => absentPublication.Published(path), "late publication after rejection");

        var wrongPublication = Written(out _);
        RejectSaveTransition(() => wrongPublication.Published(wrongPath), "wrong publication path");
        RejectSaveTransition(() => wrongPublication.Published(path), "retry after wrong publication path");

        var wrongConsumption = Written(out _);
        wrongConsumption.Published(path);
        wrongConsumption.EndCall();
        RejectSaveTransition(() => wrongConsumption.Consume(wrongPath), "wrong consumption path");
        RejectSaveTransition(() => wrongConsumption.Consume(path), "retry after wrong consumption path");

        var openCall = Written(out _);
        openCall.Published(path);
        RejectSaveTransition(() => openCall.Consume(path), "continuation before save call returned");
        openCall.EndCall();
        RejectSaveTransition(() => openCall.Consume(path), "retry after an early continuation");

        var consumed = Written(out _);
        consumed.Published(path);
        consumed.EndCall();
        consumed.Consume(path);
        RejectSaveTransition(() => consumed.Consume(path), "reused continuation");

        var stale = Written(out Action staleSave);
        stale.Published(path);
        stale.EndCall();
        stale.Consume(path);
        int beforeReplay = writes;
        RejectSaveTransition(staleSave, "replayed SafeSaver callback");
        Need(writes == beforeReplay, "stale action wrote again");

        var skipped = new BoundedSaveAttempt(path, (13, owner));
        Action skippedSave = skipped.Wrap(path, () => { writes++; skipped.Complete(13, owner); }, () => { });
        skipped.EndCall();
        RejectSaveTransition(skippedSave, "stale uninvoked callback after the save call returned");
        RejectSaveTransition(() => skipped.Published(path), "publication after the save call was skipped");
        Need(writes == beforeReplay, "stale skipped action wrote after the save call ended");

        int manualNotifications=0, autoTimerAdvances=0, menuDisposals=0, osShutdowns=0;
        int[] Effects() => new[]{manualNotifications,autoTimerAdvances,menuDisposals,osShutdowns};
        var effects=new Action[]{()=>manualNotifications++,()=>autoTimerAdvances++,()=>menuDisposals++,()=>osShutdowns++};

        void Queued(int route,QueuedSaveFault fault,string expected,int expectedWrites)
        {
            var attempt=new BoundedSaveAttempt(path,(13,owner));
            var events=new List<string>();
            var before=Effects();
            bool ownerMatches=fault!=QueuedSaveFault.Preflight;
            int written=0;
            Action scheduled=null;
            void Enqueue(Action action)
            {
                events.Add("enqueue");
                scheduled=action;
                if(fault==QueuedSaveFault.Inline) action();
                if(fault==QueuedSaveFault.EnqueueThrow) throw new InvalidOperationException("enqueue failed after retaining action");
            }
            void Validate()
            {
                events.Add("validate");
                if(!ownerMatches) throw new InvalidOperationException("save owner changed");
            }
            void Write()
            {
                events.Add("write");
                if(fault==QueuedSaveFault.SkippedWrite)return;
                try
                {
                    var save=attempt.Wrap(path,()=>{ written++;attempt.Complete(13,owner); },()=>{ });
                    save();
                    attempt.Published(path);
                }
                finally { attempt.EndCall(); }
                if(fault!=QueuedSaveFault.SkippedConsume)attempt.Consume(path);
                if(fault==QueuedSaveFault.ChangedAfterWrite)ownerMatches=false;
            }
            void Publish()
            {
                events.Add("publish");
                if(fault==QueuedSaveFault.PublishThrow)throw new InvalidOperationException("publication failed");
                if(fault==QueuedSaveFault.FinalCheck)ownerMatches=false;
            }
            void Continue()
            {
                events.Add("continue");
                effects[route]();
            }
            void Request() => attempt.Queue(Enqueue,Validate,Write,Publish,Continue);

            if(fault==QueuedSaveFault.Preflight || fault==QueuedSaveFault.Inline || fault==QueuedSaveFault.EnqueueThrow)
                RejectSaveTransition(Request,"queue entry "+fault);
            else
            {
                Request();
                Need(scheduled!=null && string.Join(",",events)=="validate,enqueue" && Effects().SequenceEqual(before),
                    "queue ran before dispatch: "+fault);
                if(fault==QueuedSaveFault.ChangedOwner)ownerMatches=false;
                if(fault==QueuedSaveFault.None)scheduled();
                else RejectSaveTransition(scheduled,"queued save "+fault);
            }

            if(fault==QueuedSaveFault.None)before[route]++;
            Need((scheduled==null)==(fault==QueuedSaveFault.Preflight),"unexpected retained callback: "+fault);
            if(scheduled!=null)RejectSaveTransition(scheduled,"replayed queued save "+fault);
            RejectSaveTransition(Request,"requeued save attempt "+fault);
            RejectSaveTransition(()=>attempt.Wrap(path,()=>{ },()=>{ }),"reused queued writer "+fault);
            Need(string.Join(",",events)==expected && written==expectedWrites && Effects().SequenceEqual(before),
                "queued save order, writer or continuation changed: "+fault);
        }

        for(int route=0;route<effects.Length;route++)
        {
            Queued(route,QueuedSaveFault.None,"validate,enqueue,validate,write,validate,publish,validate,continue",1);
            Queued(route,QueuedSaveFault.Preflight,"validate",0);
            Queued(route,QueuedSaveFault.ChangedOwner,"validate,enqueue,validate",0);
            Queued(route,QueuedSaveFault.SkippedWrite,"validate,enqueue,validate,write",0);
            Queued(route,QueuedSaveFault.SkippedConsume,"validate,enqueue,validate,write",1);
            Queued(route,QueuedSaveFault.ChangedAfterWrite,"validate,enqueue,validate,write,validate",1);
            Queued(route,QueuedSaveFault.PublishThrow,"validate,enqueue,validate,write,validate,publish",1);
            Queued(route,QueuedSaveFault.FinalCheck,"validate,enqueue,validate,write,validate,publish,validate",1);
            Queued(route,QueuedSaveFault.Inline,"validate,enqueue",0);
            Queued(route,QueuedSaveFault.EnqueueThrow,"validate,enqueue",0);
        }
        Need(Effects().SequenceEqual(new[]{1,1,1,1}),"each queued save continuation has exactly one effect");
    }

    static void CheckStagedPublication(string path)
    {
        var first = new object();
        var second = new object();
        var inactive = new object();
        string Payload(int id)
        {
            var graph = Line();
            graph.GasGiveCarry["probe"] = new[] { 0d, id / 32d, 0, 0 };
            var ledger = new DuctDeliveries(id, 11, 5);
            Need(ledger.Collect(id, graph, true), "staged map");
            return ledger.Capture();
        }
        string a = Payload(13), b = Payload(27);
        foreach (bool queued in new[] { true, false })
        foreach (var fault in new[] { "none", "none", "none", "none-no-old", "subset", "substitution", "misplaced", "swapped", "unexpected",
            "stale-grid", "sibling", "missing-grid", "duplicate-grid", "long-grid", "swapped-grid" })
        {
            string stagePath = BoundedSaveAttempt.CreateUniqueStagePath(path);
            Need(stagePath != BoundedSaveAttempt.CreateUniqueStagePath(path), "unique stage paths");
            byte[] previousTarget = File.Exists(path) ? File.ReadAllBytes(path) : null;
            byte[] previousOld = File.Exists(path + ".old") ? File.ReadAllBytes(path + ".old") : null;
            bool success = fault == "none" || fault == "none-no-old";
            bool leaveOldFile = fault != "none-no-old";
            var attempt = new BoundedSaveAttempt(stagePath, (13, first, a, "history-a", "interval-13"),
                (27, second, b, "history-b", null), (42, inactive, null, null, null));
            var packed = new[] { 0xa0b0c0fbu, 0x01020304u };
            attempt.BindGrid(13, first, packed);
            attempt.BindGrid(27, second, new[] { 27u });
            packed[0] = 0; // The caller cannot replace the frozen expectation.
            int published = 0, effects = 0;
            void Map(int id, string payload, string history, string interval)
            {
                Scribe.EnterNode("li");
                Scribe.saver.WriteElement("uniqueID", id.ToString());
                if (id == 13 && fault != "missing-grid")
                {
                    uint word = fault == "stale-grid" ? 0xa0b0c0fau : fault == "sibling" ? 0xa0b0c1fbu : 0xa0b0c0fbu;
                    using (var bytes = new MemoryStream())
                    {
                        using (var zip = new System.IO.Compression.DeflateStream(bytes,
                            System.IO.Compression.CompressionMode.Compress, true))
                        using (var writer = new BinaryWriter(zip))
                        {
                            writer.Write(word);
                            writer.Write(0x01020304u);
                            if (fault == "long-grid") writer.Write((byte)0);
                        }
                        Scribe.EnterNode("gasGrid");
                        Scribe.saver.WriteElement("gasDensityDeflate", Convert.ToBase64String(bytes.ToArray()));
                        if (fault == "duplicate-grid") Scribe.saver.WriteElement("gasDensity", "AAAAAA==");
                        Scribe.ExitNode();
                    }
                }
                if (id == 27)
                {
                    Scribe.EnterNode("gasGrid");
                    Scribe.saver.WriteElement("gasDensity", Convert.ToBase64String(
                        BitConverter.GetBytes(fault == "swapped-grid" ? 13u : 27u)));
                    Scribe.ExitNode();
                }
                Scribe.EnterNode("components");
                Scribe.EnterNode("li");
                Scribe.saver.WriteAttribute("Class", StagedComponent);
                Scribe_Values.Look(ref payload, "aoDuctDelivery");
                Scribe_Values.Look(ref history, "aoDuctHistory");
                Scribe_Values.Look(ref interval, "aoDuctInterval");
                Scribe.ExitNode();
                Scribe.ExitNode();
                Scribe.ExitNode();
            }
            void Serialize()
            {
                Scribe.EnterNode("game");
                Scribe.EnterNode("maps");
                Map(13, fault == "swapped" ? b : a, "history-a", fault == "misplaced" ? null : "interval-13");
                if (fault != "subset")
                    Map(fault == "substitution" ? 28 : 27, fault == "swapped" ? a : b, "history-b",
                        fault == "misplaced" ? "interval-13" : null);
                Map(42, fault == "unexpected" ? a : null, null, null);
                Scribe.ExitNode();
                Scribe.ExitNode();
                // Even all three successful callbacks must not authorize corrupted bytes.
                attempt.Complete(13, first);
                attempt.Complete(27, second);
                attempt.Complete(42, inactive);
            }
            void WriteStage()
            {
                try
                {
                    SafeSaver.Save(stagePath, "savegame", attempt.Wrap(stagePath, Serialize, () => { }), leaveOldFile: true);
                    attempt.Published(stagePath);
                }
                finally { attempt.EndCall(); }
            }
            if (queued)
            {
                Action run = null;
                attempt.Queue(action => run = action, () => { }, () =>
                {
                    WriteStage();
                    string digest = attempt.ConsumeStaged(stagePath);
                    Need(digest == Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
                        File.ReadAllBytes(stagePath))), "queued verified bytes");
                }, () => published++, () => effects++);
                if (success) run();
                else RejectSaveTransition(run, fault);
                Need(published == (success ? 1 : 0) && effects == published, "queued publication " + fault);
                RejectSaveTransition(() => attempt.ConsumeStaged(stagePath), "reused queue " + fault);
                if (File.Exists(stagePath)) File.Delete(stagePath);
                continue;
            }
            WriteStage();
            if (success)
            {
                string digest = attempt.PublishStaged(path, leaveOldFile);
                Need(digest == Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(path))),
                    "verified staged bytes");
                published++;
                effects++;
            }
            else RejectSaveTransition(() => attempt.PublishStaged(path, leaveOldFile), fault);
            Need(published == (success ? 1 : 0) && effects == published, "staged publication " + fault);
            RejectSaveTransition(() => attempt.PublishStaged(path, leaveOldFile), "reused stage " + fault);
            if (success)
            {
                Need(File.Exists(path) && !File.Exists(stagePath), "published stage removed");
                if (leaveOldFile && previousTarget != null)
                    Need(File.ReadAllBytes(path + ".old").SequenceEqual(previousTarget), "atomic overwrite backup");
                else
                    Need((previousOld == null) == !File.Exists(path + ".old") &&
                        (previousOld == null || File.ReadAllBytes(path + ".old").SequenceEqual(previousOld)),
                        "unowned backup preserved");
            }
            else
            {
                Need((previousTarget == null) == !File.Exists(path) &&
                    (previousTarget == null || File.ReadAllBytes(path).SequenceEqual(previousTarget)),
                    "verification failure preserved target: " + fault);
                Need((previousOld == null) == !File.Exists(path + ".old") &&
                    (previousOld == null || File.ReadAllBytes(path + ".old").SequenceEqual(previousOld)),
                    "verification failure preserved backup: " + fault);
            }
            if (File.Exists(stagePath)) File.Delete(stagePath);
            if (File.Exists(stagePath + ".new")) File.Delete(stagePath + ".new");
        }
        string mismatchedStage = BoundedSaveAttempt.CreateUniqueStagePath(path + ".other");
        var mismatched = new BoundedSaveAttempt(mismatchedStage,
            (13, first, a, "history-a", "interval-13"));
        RejectSaveTransition(() => mismatched.PublishStaged(path, leaveOldFile: true), "stage bound to another target");
        Console.WriteLine("PASS same-directory unique staged publication: verified first write, overwrite backup, leaveOldFile=false, " +
            "map/grid validation failures preserving target and .old, and target binding.");
    }

    static void ExitCases()
    {
        string dir = Directory.CreateTempSubdirectory("ao-exit-").FullName;
        try
        {
            string path = Path.Combine(dir, "probe.xml");
            StagedXmlGuards();
            CheckStagedPublication(Path.Combine(dir, "stage.xml"));
            SaveAttemptTransitions(path);
            var firstFailure = new ExitProbe(path);
            firstFailure.Attempt("invalid",ExitProbe.Fault.ComponentThrow);
            Need(firstFailure.DeepRejections == 1 && firstFailure.ReturnedFromDeep && firstFailure.Refused &&
                !firstFailure.StartedValidation && firstFailure.Continuations==0 &&
                !File.Exists(path) && Scribe.mode==LoadSaveMode.Inactive,"partial first save");
            byte[] previous = null;
            ExitProbe published = null;
            foreach (string generation in new[] { "first", "overwrite" })
            {
                published = new ExitProbe(path);
                published.Attempt(generation, ExitProbe.Fault.None);
                Need(!published.Refused && published.DeepRejections == 0 && published.ReturnedFromDeep &&
                    published.Checks == 2 && published.StartedValidation && published.Continuations == 1, "save continuation");
                if (previous != null)
                    Need(File.ReadAllBytes(path + ".old").SequenceEqual(previous), "overwrite backup");
                previous = File.ReadAllBytes(path);
            }

            foreach (var fault in new[] { ExitProbe.Fault.Missing, ExitProbe.Fault.Duplicate, ExitProbe.Fault.ComponentThrow,
                ExitProbe.Fault.WrongOwner, ExitProbe.Fault.Stale, ExitProbe.Fault.BeforeCommit })
            {
                var failed = new ExitProbe(path);
                failed.Attempt("invalid", fault, published);
                int deepRejections = fault == ExitProbe.Fault.Missing || fault == ExitProbe.Fault.BeforeCommit ? 0
                    : fault == ExitProbe.Fault.WrongOwner ? 2 : 1;
                Need(failed.DeepRejections == deepRejections && failed.ReturnedFromDeep && failed.Refused &&
                    failed.Checks == (fault == ExitProbe.Fault.BeforeCommit ? 2 : 1) &&
                    !failed.StartedValidation && failed.Continuations == 0, "abort outside deep look: " + fault);
                Need(Scribe.mode == LoadSaveMode.Inactive && !File.Exists(path + ".new") &&
                    File.ReadAllBytes(path).SequenceEqual(previous), "active save changed: " + fault);
            }
            // SafeSaver cleans the previous .old before attempting a new save.
            Need(!File.Exists(path + ".old"), "prior backup cleanup witness");
            Console.WriteLine("PASS SafeSaver first/overwrite with two receipts. Missing, duplicate, wrong-owner, stale, " +
                "deep throw and precommit preserved active bytes and withheld continuation. Wrong path, absent publication " +
                "and repeated consumption rejected. Prior backup removed.");
        }
        finally { Directory.Delete(dir, true); }
    }
}
