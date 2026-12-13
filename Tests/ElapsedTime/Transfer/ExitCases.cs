using System;
using System.Collections.Generic;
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
        internal enum Fault { None, Missing, Duplicate, ComponentThrow, BeforeCommit }
        readonly HashSet<int> outstanding = new HashSet<int> { 13, 27 };
        bool invalid, published;
        internal bool ReturnedFromDeep, Refused, Swallowed;
        internal int Continuations;

        sealed class MapReceipt : IExposable
        {
            internal ExitProbe Owner;
            internal int Id;
            internal bool Fail;

            public void ExposeData()
            {
                if (Fail) throw new InvalidOperationException("injected map failure");
                Scribe.saver.WriteElement("owner", Id.ToString());
                var graph=Line();
                graph.GasGiveCarry["probe"]=new[]{0d,Id/32d,0,0};
                var deliveries=new DuctDeliveries(Id,11,5);
                Need(deliveries.Collect(Id,graph,true),"settled map");
                string payload=deliveries.Capture();
                Scribe_Values.Look(ref payload,"aoDuctDelivery");
                if (!Owner.outstanding.Remove(Id)) Owner.invalid = true;
            }
        }

        void Write(int id, string label, bool fail = false)
        {
            var receipt = new MapReceipt { Owner = this, Id = id, Fail = fail };
            Scribe_Deep.Look(ref receipt, label);
        }

        void Serialize(string generation, Fault fault)
        {
            Scribe.saver.WriteElement("generation", generation);
            Write(13, "first");
            if (fault != Fault.Missing) Write(27, "second", fault == Fault.ComponentThrow);
            if (fault == Fault.Duplicate) Write(13, "extra");
            ReturnedFromDeep = true;
            // Outside Look, inside Save's callback, before FinalizeSaving or file rotation.
            if (invalid || outstanding.Count != 0 || fault == Fault.BeforeCommit)
            {
                Refused = true;
                throw new InvalidOperationException("refused before publication");
            }
        }

        internal void Attempt(string path, string generation, Fault fault)
        {
            try
            {
                SafeSaver.Save(path, "savegame", () => Serialize(generation, fault), leaveOldFile: true);
                published = true;
            }
            catch (Exception)
            {
                // Model SaveGame's void return. Headless SafeSaver error reporting
                // may itself throw because there is no active language worker.
                Swallowed = true;
            }
            if (published && !invalid && outstanding.Count == 0) Continuations++;
        }
    }

    static void ExitCases()
    {
        string dir = Directory.CreateTempSubdirectory("ao-exit-").FullName;
        try
        {
            string path = Path.Combine(dir, "probe.xml");
            var firstFailure = new ExitProbe();
            firstFailure.Attempt(path,"invalid",ExitProbe.Fault.ComponentThrow);
            Need(firstFailure.Refused && firstFailure.Swallowed && firstFailure.Continuations==0 &&
                !File.Exists(path) && Scribe.mode==LoadSaveMode.Inactive,"partial first save");
            byte[] previous = null;
            foreach (string generation in new[] { "first", "overwrite" })
            {
                var pass = new ExitProbe();
                pass.Attempt(path, generation, ExitProbe.Fault.None);
                Need(!pass.Swallowed && pass.Continuations == 1, "save continuation");
                var root = XDocument.Load(path).Root;
                Need(root.Name == "savegame" && root.Element("generation").Value == generation &&
                    root.Element("first").Element("owner").Value == "13" &&
                    root.Element("second").Element("owner").Value == "27", "two published receipts");
                foreach (var name in new[]{"first","second"})
                {
                    int id=name=="first" ? 13 : 27;
                    string payload=root.Element(name).Element("aoDuctDelivery").Value;
                    Need(DuctDeliveries.Restore(id,11,5,payload).Due(26,"probe")==id/32d,
                        "cross-map credit");
                }
                if (previous != null)
                    Need(File.ReadAllBytes(path + ".old").SequenceEqual(previous), "overwrite backup");
                previous = File.ReadAllBytes(path);
            }

            foreach (var fault in new[] { ExitProbe.Fault.Missing, ExitProbe.Fault.Duplicate,
                ExitProbe.Fault.ComponentThrow, ExitProbe.Fault.BeforeCommit })
            {
                var failed = new ExitProbe();
                failed.Attempt(path, "invalid", fault);
                Need(failed.ReturnedFromDeep && failed.Refused && failed.Swallowed &&
                    failed.Continuations == 0, "abort outside deep look: " + fault);
                Need(Scribe.mode == LoadSaveMode.Inactive && !File.Exists(path + ".new") &&
                    File.ReadAllBytes(path).SequenceEqual(previous), "active save changed: " + fault);
            }
            // SafeSaver cleans the previous .old before attempting a new save.
            Need(!File.Exists(path + ".old"), "prior backup cleanup witness");
            Console.WriteLine("PASS SafeSaver first/overwrite with two receipts, missing/duplicate/deep throw/" +
                "precommit withheld exit and preserved active bytes; prior backup removed");
        }
        finally { Directory.Delete(dir, true); }
    }
}
