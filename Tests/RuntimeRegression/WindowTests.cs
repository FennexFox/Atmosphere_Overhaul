using System;
using System.Collections.Generic;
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

    private static int Main()
    {
        Action[] cases = { WarmupAndExactWindow, ImmediateWindow, FailuresDoNotCount, InvalidSequence, FixtureGeometry, FixturePressure, FixtureBaseIdentity, FixtureFootprint };
        foreach (var test in cases) { test(); Console.WriteLine("PASS " + test.Method.Name); }
        Console.WriteLine(cases.Length + "/" + cases.Length + " regression window groups passed");
        return 0;
    }
}
