using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using System.Threading.Tasks;
using AtmosphereOverhaul.Debugging;
using Transition = AtmosphereOverhaul.Debugging.RegressionWindow.Transition;

internal static class WindowTests
{
    private static void Check(bool condition)
    {
        if (!condition) throw new Exception("Regression window assertion failed.");
    }

    private static void WarmupAndExactWindow()
    {
        var w = new RegressionWindow(100, 400);
        Check(w.AfterCompletion(true) == Transition.None); // pre-arm work
        Check(!w.Started && w.WarmupCompleted == 0);
        for (int i = 0; i < 100; i++)
        {
            Check(w.BeforeLaunch() == Transition.None);
            Check(w.AfterCompletion(true) == (i == 99 ? Transition.StartMeasurement : Transition.None));
        }
        Check(w.Measuring && w.WarmupCompleted == 100 && w.MeasuredCompleted == 0);
        for (int i = 0; i < 400; i++)
        {
            Check(w.BeforeLaunch() == Transition.None);
            Check(w.AfterCompletion(true) == (i == 399 ? Transition.Complete : Transition.None));
        }
        Check(w.Finished && w.MeasuredCompleted == 400);
        try { w.BeforeLaunch(); throw new Exception("Launch after completion accepted."); }
        catch (InvalidOperationException) { }
    }

    private static void ImmediateWindow()
    {
        var w = new RegressionWindow(0, 2);
        Check(w.BeforeLaunch() == Transition.StartMeasurement);
        Check(w.AfterCompletion(true) == Transition.None && w.MeasuredCompleted == 1);
        Check(w.BeforeLaunch() == Transition.None);
        Check(w.AfterCompletion(true) == Transition.Complete && w.MeasuredCompleted == 2);
    }

    private static void FailuresDoNotCount()
    {
        var w = new RegressionWindow(1, 1);
        w.BeforeLaunch();
        Check(w.AfterCompletion(false) == Transition.Failed && w.WarmupCompleted == 0 && w.Finished);
        w = new RegressionWindow(0, 2);
        w.BeforeLaunch(); w.AfterCompletion(true); w.BeforeLaunch();
        Check(w.AfterCompletion(false) == Transition.Failed && w.MeasuredCompleted == 1 && w.Finished);
        w = new RegressionWindow(0, 1);
        Check(w.AfterCompletion(false) == Transition.Failed && !w.Started);
    }

    private static void InvalidSequence()
    {
        var w = new RegressionWindow(1, 1);
        w.BeforeLaunch();
        try { w.BeforeLaunch(); throw new Exception("Double launch accepted."); }
        catch (InvalidOperationException) { }
        w.AfterCompletion(true);
        try { w.AfterCompletion(true); throw new Exception("Untracked completion accepted."); }
        catch (InvalidOperationException) { }
        try { new RegressionWindow(-1, 1); throw new Exception("Negative warmup accepted."); }
        catch (ArgumentOutOfRangeException) { }
        try { new RegressionWindow(0, 0); throw new Exception("Empty measurement accepted."); }
        catch (ArgumentOutOfRangeException) { }
    }

    private static void FixtureGeometry()
    {
        var a = new RegressionFixture("A");
        Check(a.DuctRoom.Count == 35 && a.Air.Count == 35);
        Check(a.DuctRoom.Contains(a.Inside) && !a.Air.Contains(a.Outside) && !a.Walls.Contains(a.Outside));
        Check(a.Ducts.Contains(new RegressionFixture.Cell(10,5)) && a.Walls.Contains(new RegressionFixture.Cell(10,5)));
        foreach (var f in new[] { new RegressionFixture("C"), new RegressionFixture("C", 9, 7, 4, 2) })
        {
            var seen = new HashSet<RegressionFixture.Cell>();
            var queue = new Queue<RegressionFixture.Cell>();
            var start = new RegressionFixture.Cell(3,13); seen.Add(start); queue.Enqueue(start);
            while (queue.Count != 0)
            {
                var c = queue.Dequeue();
                foreach (var n in new[] { new RegressionFixture.Cell(c.X+1,c.Z), new RegressionFixture.Cell(c.X-1,c.Z),
                    new RegressionFixture.Cell(c.X,c.Z+1), new RegressionFixture.Cell(c.X,c.Z-1) })
                    if (f.Air.Contains(n) && seen.Add(n)) queue.Enqueue(n);
            }
            Check(seen.Count == f.A.Count + f.B.Count + f.Corridor.Count);
            Check(!seen.Overlaps(f.DuctRoom));
            Check(!f.Air.Overlaps(f.Walls));
            foreach (var c in f.Air) Check(c.X > 0 && c.X < f.Width-1 && c.Z > 0 && c.Z < f.Height-1);
        }
        var cDefault = new RegressionFixture("C");
        Check(cDefault.A.Count == 144 && cDefault.B.Count == 144 && cDefault.Corridor.Count == 9);
        try { new RegressionFixture("C",12,4,9,3); throw new Exception("Invalid corridor accepted."); }
        catch (ArgumentOutOfRangeException) { }
    }

    private static void FixturePressure()
    {
        var f = new RegressionFixture("C");
        Check(f.InitialGaugePa(f.Inside) == 200f && f.InitialGaugePa(f.Outside) == 0f);
        Check(f.InitialGaugePa(new RegressionFixture.Cell(3,13)) == 100f);
        foreach (var c in f.B) Check(f.InitialGaugePa(c) == -100f);
        foreach (var c in f.Corridor) Check(f.InitialGaugePa(c) == 0f);
        f = new RegressionFixture("C", ductPressurePa:4000, lobePressureDifferencePa:201);
        Check(f.InitialGaugePa(f.Inside) == 4000f && f.AGaugePa == 100.5f && f.BGaugePa == -100.5f);
        try { new RegressionFixture("A", ductPressurePa:4001); throw new Exception("Out-of-range pressure accepted."); }
        catch (ArgumentOutOfRangeException) { }
        try { new RegressionFixture("C", lobePressureDifferencePa:0); throw new Exception("Zero difference accepted."); }
        catch (ArgumentOutOfRangeException) { }
    }

    private static void FixtureBaseIdentity()
    {
        var f = new RegressionFixture("C", 12, 12, 9, 1);
        string hash = new string('A', 64);
        var identity = new RegressionFixtureBase(f, 10, 20, 1, 0, 250, 250, hash);
        Check(identity.MapIdentity == "1,0,250,250");
        string serialized = identity.ToString();
        var replay = RegressionFixtureBase.Parse(serialized,
            new RegressionFixture("C", 12, 12, 9, 1, 4000, 1000));
        Check(replay.ToString() == serialized && replay.OriginX == 10 && replay.OriginZ == 20 && replay.SaveHash == hash);
        RejectBase(serialized, new RegressionFixture("A"));
        RejectBase(serialized, new RegressionFixture("C", 12, 12, 9, 2));
        RejectBase(serialized.Replace(",10,20,", ",249,20,"), f);
        RejectBase(serialized.Replace(hash, "bad-hash"), f);
        RejectBase(serialized + ",extra", f);
        RejectBase(serialized.Replace("ao.fixture-base.v1", "ao.fixture-base.v2"), f);
    }

    private static void RejectBase(string data, RegressionFixture f)
    {
        try { RegressionFixtureBase.Parse(data, f); throw new Exception("Invalid fixture base accepted."); }
        catch (ArgumentException) { }
    }

    private static void FixtureFootprint()
    {
        var f = new RegressionFixture("C");
        var cells = new HashSet<RegressionFixture.Cell>(f.Footprint());
        Check(cells.Count < f.Width * f.Height && cells.IsSupersetOf(f.Air) && cells.IsSupersetOf(f.Walls));
        Check(cells.IsSupersetOf(f.Ducts) && cells.Contains(f.Inside) && cells.Contains(f.Outside));
        Check(!cells.Contains(new RegressionFixture.Cell(0, 0)));
        foreach (var c in cells) Check(c.X >= 0 && c.Z >= 0 && c.X < f.Width && c.Z < f.Height);
    }

    private static HashSet<RegressionFixture.Cell> Reachable(HashSet<RegressionFixture.Cell> cells, RegressionFixture.Cell start)
    {
        var seen = new HashSet<RegressionFixture.Cell> { start };
        var queue = new Queue<RegressionFixture.Cell>(); queue.Enqueue(start);
        while (queue.Count != 0)
        {
            var c = queue.Dequeue();
            foreach (var n in new[] { new RegressionFixture.Cell(c.X+1,c.Z), new RegressionFixture.Cell(c.X-1,c.Z),
                new RegressionFixture.Cell(c.X,c.Z+1), new RegressionFixture.Cell(c.X,c.Z-1) })
                if (cells.Contains(n) && seen.Add(n)) queue.Enqueue(n);
        }
        return seen;
    }

    private static void MultiRoomGeometry()
    {
        foreach (string name in new[] { "B2", "B" })
        {
            var f = new RegressionFixture(name);
            int rooms = name == "B" ? 3 : 2;
            var passive = new RegressionFixture(name, passiveV1:true);
            var v1 = new RegressionFixtureBase(passive, 89, 4, 1, 0, 250, 250, new string('A',64));
            Check(v1.Version=="ao.fixture-base.v1" && !passive.Partitioned && passive.Outside.X==14);
            Check(RegressionFixtureBase.Parse(v1.ToString(),passive).ToString()==v1.ToString());
            RejectBase(v1.ToString(),f);
            Check(passive.Air.Count==rooms*35 && passive.Bathroom.Count==0);
            Check(Reachable(passive.Air,passive.Inside).SetEquals(passive.DuctRoom));
            Check(Reachable(passive.Air,passive.InsideA).SetEquals(passive.A));
            if(rooms==3) Check(Reachable(passive.Air,passive.InsideB).SetEquals(passive.B) &&
                passive.B.Count==35 && passive.InitialGaugePa(passive.InsideB)==-100);
            var nodes=new HashSet<RegressionFixture.Cell>(passive.Ducts);
            nodes.UnionWith(passive.Ports().Select(p=>p.Value));
            Check(nodes.Count==(rooms==2 ? 24 : 40) && !nodes.Contains(passive.Fan));
            Check(Reachable(nodes,passive.Outside).SetEquals(nodes));
            Check(f.MultiDuctRoom && f.Air.Count == 35 * rooms - (rooms == 3 ? 4 : 0) && f.Corridor.Count == 0);
            Check(f.DuctRoom.Count == 35 && f.A.Count == 35 && f.B.Count == (rooms == 3 ? 15 : 0));
            Check(Reachable(f.Air, f.Inside).SetEquals(f.DuctRoom));
            Check(Reachable(f.Air, f.InsideA).SetEquals(f.A));
            if (rooms == 3)
            {
                Check(f.Partitioned && f.Bathroom.Count == 15 && f.Air.Contains(f.InteriorVent));
                var joined = new HashSet<RegressionFixture.Cell>(f.B);
                joined.UnionWith(f.Bathroom); joined.Add(f.InteriorVent);
                Check(Reachable(f.Air, f.InsideB).SetEquals(joined));
                var closed = new HashSet<RegressionFixture.Cell>(f.Air); closed.Remove(f.InteriorVent);
                Check(Reachable(closed, f.InsideB).SetEquals(f.B));
                Check(Reachable(closed, new RegressionFixture.Cell(5,25)).SetEquals(f.Bathroom));
                for (int z = 23; z <= 27; z++) if (z != 25) Check(f.Walls.Contains(new RegressionFixture.Cell(6,z)));
                Check(f.InitialGaugePa(f.InteriorVent) == -100 && f.InitialGaugePa(new RegressionFixture.Cell(5,25)) == -100);
            }
            Check(!f.Air.Overlaps(f.Walls) && !f.Air.Contains(f.Outside) && !f.Walls.Contains(f.Outside));
            var ports = f.Ports().Select(p => p.Value).ToArray();
            var network = new HashSet<RegressionFixture.Cell>(f.Ducts);
            Check(network.Count == f.Ducts.Count && ports.Length == rooms + 1 && !network.Overlaps(ports));
            network.UnionWith(ports);
            Check(!network.Contains(f.Fan) && f.Outside.X == 16 && f.Fan.X == 15);
            Check(network.Add(f.Fan));
            Check(Reachable(network, f.Outside).SetEquals(network));
            network.Remove(f.Fan);
            Check(Reachable(network, f.Outside).Count == 1);
            Check(f.Ducts.Contains(new RegressionFixture.Cell(10,15)) && f.Walls.Contains(new RegressionFixture.Cell(10,15)));
            foreach (var c in f.Footprint()) Check(c.X >= 0 && c.Z >= 0 && c.X < f.Width && c.Z < f.Height);
            Check(f.InitialGaugePa(f.Inside) == 200 && f.InitialGaugePa(f.InsideA) == 100 && f.InitialGaugePa(f.Outside) == 0);
            if (rooms == 3) Check(f.InitialGaugePa(f.InsideB) == -100);
            var identity = new RegressionFixtureBase(f, 10, 20, 1, 0, 250, 250, new string('A', 64));
            Check(RegressionFixtureBase.Parse(identity.ToString(), f).ToString() == identity.ToString());
            RejectBase(identity.ToString(), new RegressionFixture(name == "B" ? "B2" : "B"));
            Check(identity.Version == (rooms == 3 ? "ao.fixture-base.v4" : "ao.fixture-base.v2"));
            RejectBase(identity.ToString().Replace(identity.Version, "ao.fixture-base.v1"), f);
            if (rooms == 3)
            {
                RejectBase(identity.ToString().Replace(identity.Version, "ao.fixture-base.v2"), f);
                RejectBase(identity.ToString().Replace(identity.Version, "ao.fixture-base.v3"), f);
                Check(f.Walls.Contains(f.ExteriorDoor));
                var split = new HashSet<RegressionFixture.Cell>(network); split.Add(f.Fan); Check(split.Remove(f.SplitDuct));
                Check(Reachable(split, f.Inside).Contains(f.Outside));
                Check(!Reachable(split, f.Inside).Contains(f.InsideA));
                Check(Reachable(split, f.InsideA).Contains(f.InsideB));
            }
        }
    }

    private static void IndependentLayoutGeometry()
    {
        var f = new RegressionFixture(RegressionFixture.IndependentName);
        Check(f.IndependentLayout && f.Partitioned && f.MultiDuctRoom && !f.PassiveV1 && f.GeometryVersion == 5);
        Check(f.Width == 34 && f.Height == 31 && f.Air.Count == 149 && !f.Air.Overlaps(f.Walls));
        Check(f.DuctRoom.Count == 48 && f.A.Count == 36 && f.B.Count == 20 &&
            f.Bathroom.Count == 20 && f.DisjointRoom.Count == 24 && f.Corridor.Count == 0);
        var ports = f.Ports().ToArray();
        Check(ports.Select(p => p.Key).SequenceEqual(new[] { "inside", "outside", "insideA", "insideB" }));
        Check(ports.Select(p => p.Value).SequenceEqual(new[] { new RegressionFixture.Cell(7, 5),
            new RegressionFixture.Cell(25, 5), new RegressionFixture.Cell(13, 15), new RegressionFixture.Cell(7, 25) }));
        Check(f.InitialGaugePa(f.Inside) == 200 && f.InitialGaugePa(f.InsideA) == 100 && f.InitialGaugePa(f.Outside) == 0 &&
            f.InitialGaugePa(f.InsideB) == -100 && f.InitialGaugePa(f.InteriorVent) == -100 &&
            f.DisjointRoom.All(c => f.InitialGaugePa(c) == 0));
        Check(f.Walls.Contains(f.ExteriorDoor) && !f.Walls.Contains(f.DoorOutside) && !f.Air.Contains(f.DoorOutside));
        var openDoor = new HashSet<RegressionFixture.Cell>(f.Air) { f.ExteriorDoor, f.DoorOutside };
        Check(Reachable(openDoor, f.Inside).Count == f.DuctRoom.Count + 2);
        Check(Reachable(f.Air, f.Inside).SetEquals(f.DuctRoom) && Reachable(f.Air, f.InsideA).SetEquals(f.A));
        Check(Reachable(f.Air, f.DisjointRoomProbe).SetEquals(f.DisjointRoom));
        var joined = new HashSet<RegressionFixture.Cell>(f.B) { f.InteriorVent };
        joined.UnionWith(f.Bathroom);
        Check(Reachable(f.Air, f.InsideB).SetEquals(joined));
        var closed = new HashSet<RegressionFixture.Cell>(f.Air);
        Check(closed.Remove(f.InteriorVent));
        Check(Reachable(closed, f.InsideB).SetEquals(f.B)
            && Reachable(closed, new RegressionFixture.Cell(5, 25)).SetEquals(f.Bathroom));
        Check(f.Footprint().All(c => c.X >= 0 && c.X < f.Width && c.Z >= 0 && c.Z < f.Height));

        var network = new HashSet<RegressionFixture.Cell>(f.Ducts);
        Check(network.Count == f.Ducts.Count && !network.Overlaps(ports.Select(p => p.Value)));
        network.UnionWith(ports.Select(p => p.Value));
        Check(f.Fan.Equals(new RegressionFixture.Cell(24, 5)) && network.Add(f.Fan));
        Check(network.Count == 65 && !network.Overlaps(f.DisjointRoom) && Reachable(network, f.Inside).SetEquals(network));
        Check(network.Remove(f.Fan) && Reachable(network, f.Outside).Count == 1 && network.Add(f.Fan));
        Check(f.SplitDuct.Equals(new RegressionFixture.Cell(20, 10)) && network.Remove(f.SplitDuct));
        var exhaust = Reachable(network, f.Inside);
        var lower = Reachable(network, f.InsideA);
        Check(exhaust.Count == 23 && exhaust.Contains(f.Outside) && exhaust.Contains(f.Fan));
        Check(lower.Count == 41 && lower.Contains(f.InsideB) && !lower.Overlaps(exhaust));
        Check(network.Add(f.SplitDuct) && Reachable(network, f.Outside).SetEquals(network));
    }

    private static void IndependentLayoutIdentity()
    {
        var f = new RegressionFixture(RegressionFixture.IndependentName);
        var b = new RegressionFixture("B");
        var id = new RegressionFixtureBase(f, 10, 20, 1, 0, 250, 250, new string('B', 64));
        var original = new RegressionFixtureBase(b, 10, 20, 1, 0, 250, 250, new string('A', 64));
        string descriptor = id.ToString();
        Check(descriptor == "ao.fixture-base.v5,BIndependent,12,12,9,1,10,20,1,0,250,250," + new string('B', 64));
        Check(RegressionFixtureBase.Parse(descriptor, f).ToString() == descriptor);
        RejectBase(descriptor, b);
        RejectBase(original.ToString(), f);
        RejectBase(descriptor.Replace("ao.fixture-base.v5", "ao.fixture-base.v4"), f);
        RejectBase(descriptor.Replace("12,12,9,1", "12,12,8,1"), f);
        RejectBase(descriptor.Replace("10,20,1,0", "217,20,1,0"), f);
    }

    private static void FanSchedule()
    {
        var schedule = RegressionFanSchedule.Parse("0:0,50:10,100:50,150:100,250:0", 350);
        Check(schedule.PercentAt(0) == 0 && schedule.PercentAt(49) == 0 && schedule.PercentAt(50) == 10);
        Check(schedule.PercentAt(100) == 50 && schedule.PercentAt(249) == 100 && schedule.PercentAt(250) == 0);
        foreach (string bad in new[] { "", "1:0", "0:101", "0:0,0:1", "0:0,350:0", "0:0,2:10,1:1", "0:-1" })
        {
            bool rejected = false;
            try { RegressionFanSchedule.Parse(bad, 350); } catch (ArgumentException) { rejected = true; }
            Check(rejected);
        }
    }

    private static void VentSchedule()
    {
        var schedule = RegressionVentSchedule.Parse("0:0,10:1,30:0", 40);
        Check(!schedule.OpenAt(0) && !schedule.OpenAt(9) && schedule.OpenAt(10) && schedule.OpenAt(29) && !schedule.OpenAt(30));
        Check(RegressionVentSchedule.Parse("0:1", 1).OpenAt(0));
        foreach (string bad in new[] { "", "1:0", "0:2", "0:01", "0:0,0:1", "0:0,40:1", "0:1,3:0,2:1" })
        {
            bool rejected = false;
            try { RegressionVentSchedule.Parse(bad, 40); } catch (ArgumentException) { rejected = true; }
            Check(rejected);
        }
    }

    private static void PacedCollectionFailure()
    {
        var original = new IOException("take receipt failed after debit");
        int debit = 0, later = 0, failed = 0;
        var window = new RegressionWindow(0, 1);
        window.BeforeLaunch();
        bool collected = PacedRegressionBoundary.TryCollect(() =>
        {
            debit++;
            throw original;
        }, ex =>
        {
            Check(ReferenceEquals(ex, original));
            failed++;
        });
        if (collected) { later++; window.AfterCompletion(true); }
        Check(!collected && debit == 1 && later == 0 && failed == 1 && window.MeasuredCompleted == 0);
        Check(PacedRegressionBoundary.TryCollect(() => later++, ex => { throw new Exception("Unexpected failure", ex); }));
        Check(later == 1 && failed == 1);
    }

    private static void PacedWorkersNeverWait()
    {
        // Uncompleted TCS tasks cannot finish until this same thread sets them.
        // A wait here would hang the suite; every live handle independently blocks export.
        var local = new TaskCompletionSource<bool>();
        var patch = new TaskCompletionSource<bool>();
        var gas = new TaskCompletionSource<bool>();
        Check(!PacedRegressionBoundary.WorkersSettled(local.Task, null, null));
        Check(!PacedRegressionBoundary.WorkersSettled(null, patch.Task, null));
        Check(!PacedRegressionBoundary.WorkersSettled(null, null, gas.Task));
        local.SetResult(true); patch.SetCanceled();
        Check(!PacedRegressionBoundary.WorkersSettled(local.Task, patch.Task, gas.Task));
        gas.SetException(new IOException("worker failed"));
        var observed = gas.Task.Exception;
        Check(observed != null && PacedRegressionBoundary.WorkersSettled(local.Task, patch.Task, gas.Task));
        Check(PacedRegressionBoundary.WorkersSettled(null, null, null));
    }

    private static void EvidencePublicationOwnership()
    {
        string root = Path.Combine(Path.GetTempPath(), "ao-evidence-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        try
        {
            string prior = Path.Combine(root, "prior.json");
            File.WriteAllText(prior, "original"); File.WriteAllText(prior + ".tmp", "unowned temp");
            var publication = new RegressionEvidencePublication();
            string fresh = Path.Combine(root, "new.bin");
            publication.WriteNew(fresh, stream => stream.WriteByte(42));
            bool rejected = false;
            try { publication.WriteNew(prior, stream => stream.WriteByte(99)); }
            catch (IOException) { rejected = true; }
            Check(rejected && File.ReadAllText(prior) == "original");
            var errors = new List<Exception>(); publication.Rollback(errors);
            Check(errors.Count == 0 && !File.Exists(fresh) && File.ReadAllText(prior) == "original"
                && File.ReadAllText(prior + ".tmp") == "unowned temp" && Directory.GetFiles(root).Length == 2);
            var failed = new RegressionEvidencePublication();
            var original = new IOException("partial binary write"); rejected = false;
            try { failed.WriteNew(fresh, stream => { stream.WriteByte(1); throw original; }); }
            catch (IOException ex) { rejected = ReferenceEquals(ex, original); }
            failed.Rollback(errors);
            Check(rejected && errors.Count == 0 && !File.Exists(fresh) && Directory.GetFiles(root).Length == 2);
        }
        finally { Directory.Delete(root, true); }
    }

    private static void EvidencePrefixReplacement()
    {
        string root = Path.Combine(Path.GetTempPath(), "ao-prefix-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        try
        {
            string path = Path.Combine(root, "jet.csv");
            RegressionEvidencePublication.ReplaceLines(path, new[] { "cycle,value", "0,1" });
            byte[] before = File.ReadAllBytes(path);
            var original = new IOException("partial replacement write"); bool rejected = false;
            try { RegressionEvidencePublication.ReplacePrefix(path, stream => { stream.WriteByte(1); throw original; }); }
            catch (IOException ex) { rejected = ReferenceEquals(ex, original); }
            Check(rejected && File.ReadAllBytes(path).SequenceEqual(before) && Directory.GetFiles(root).Length == 1);
            RegressionEvidencePublication.ReplaceLines(path, new[] { "cycle,value", "0,1", "1,2" });
            Check(File.ReadAllLines(path).SequenceEqual(new[] { "cycle,value", "0,1", "1,2" }) && Directory.GetFiles(root).Length == 1);
        }
        finally { Directory.Delete(root, true); }
    }

    private static void EvidenceQueuePublication()
    {
        var queue = new List<object>();
        var prior = new object(); var current = new object();
        queue.Add(prior);
        var error = new IOException("receipt failed after partial write");
        bool retired = false; bool caught = false;
        int receiptAttempts = 0; int publishes = 0;
        try
        {
            RegressionEvidencePublication.PublishQueuedStep(
                () => { receiptAttempts++; Check(queue.Count == 1); throw error; },
                () => { publishes++; queue.Add(current); },
                () => retired = true);
        }
        catch (IOException ex) { caught = ReferenceEquals(ex, error); }
        Check(caught && retired && receiptAttempts == 1 && publishes == 0);
        Check(queue.Count == 1 && ReferenceEquals(queue[0], prior));
        retired = false;
        RegressionEvidencePublication.PublishQueuedStep(
            () => { receiptAttempts++; Check(queue.Count == 1 && !retired); },
            () => { publishes++; queue.Add(current); },
            () => retired = true);
        Check(retired && receiptAttempts == 2 && publishes == 1);
        Check(queue.Count == 2 && ReferenceEquals(queue[1], current));
        retired = false; caught = false;
        try
        {
            RegressionEvidencePublication.PublishQueuedStep(
                () => { }, () => { throw error; }, () => retired = true);
        }
        catch (IOException ex) { caught = ReferenceEquals(ex, error); }
        Check(caught && retired && queue.Count == 2);
    }

    private static int Main()
    {
        Action[] cases = { WarmupAndExactWindow, ImmediateWindow, FailuresDoNotCount, InvalidSequence, FixtureGeometry, FixturePressure, FixtureBaseIdentity, FixtureFootprint, MultiRoomGeometry, IndependentLayoutGeometry, IndependentLayoutIdentity, FanSchedule, VentSchedule, PacedCollectionFailure, PacedWorkersNeverWait, EvidencePublicationOwnership, EvidencePrefixReplacement, EvidenceQueuePublication,
            AffineCycleAdmissionTests.Selection, AffineCycleAdmissionTests.TopologyPreflight, AffineCycleAdmissionTests.FailureBoundary,
            AffineCycleFenceTests.CycleFenceNominal, AffineCycleFenceTests.CycleFencePreflight, AffineCycleFenceTests.CycleFenceFailures, AffineCycleFenceTests.SchedulerHandleAndFailureBoundary,
            IsolatedIntervalGateChecks.DeadlineAndDownstreamRechecks, IsolatedIntervalGateChecks.EarlyCollection,
            IsolatedIntervalGateChecks.WorkerFailures, IsolatedIntervalGateChecks.OwnershipAndIntervals,
            IsolatedIntervalGateChecks.TimeoutAndClock, IsolatedIntervalGateChecks.PausedCollection,
            IsolatedIntervalGateChecks.TerminalPartialCollection };
        foreach (var test in cases) { test(); Console.WriteLine("PASS " + test.Method.Name); }
        Console.WriteLine(cases.Length + "/" + cases.Length + " regression window groups passed");
        return 0;
    }
}
