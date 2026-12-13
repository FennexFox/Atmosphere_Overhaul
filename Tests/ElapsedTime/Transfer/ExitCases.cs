using System;
using System.IO;
using System.Linq;
using System.Xml.Linq;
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
    }

    static void ExitCases()
    {
        string dir = Directory.CreateTempSubdirectory("ao-exit-").FullName;
        try
        {
            string path = Path.Combine(dir, "probe.xml");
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
