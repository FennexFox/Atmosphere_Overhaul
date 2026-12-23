using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using AtmosphereOverhaul.Simulation;

// Runs the real Legacy engine on rooms joined by ducts. A duct room that an open
// vent joins to another room used to reverse its flow for ever, because the last
// room correction left the duct response out. Recovery is the reference.
static class LegacyDuctRooms
{
    const int W = 250, H = 250, Trunk = 96;

    sealed class Outcome { internal readonly List<double[]> Flow = new List<double[]>(); internal double Sealed; internal int Reversals; internal double Peak; }

    sealed class Layout
    {
        internal bool VentOpen = true, OutdoorGrille = true, OtherRooms = true, BothSides, Fan;
        internal float SeedPa = 200f;
    }

    static string Root([CallerFilePath] string file = "") => Path.GetFullPath(Path.Combine(Path.GetDirectoryName(file), "../.."));

    static Outcome Run(Layout layout, int steps, bool recovery)
    {
        var settings = AtmosphereTuningManager.GetSettingsForInterval(6, 0);
        var engine = new LocalAtmosphereEngine(W, H);
        // Two duct rooms, then a duct room and its neighbour with a vent between them, then a sealed room without a duct.
        var rooms = new[] { (x: 100, w: 5, h: 7), (x: 108, w: 5, h: 7), (x: 116, w: 5, h: 3), (x: 122, w: 5, h: 3), (x: 140, w: 5, h: 5) };
        foreach (var r in rooms)
            for (int z = 99; z <= 100 + r.h; z++)
                for (int x = r.x - 1; x <= r.x + r.w; x++)
                {
                    engine.RoofMask[z * W + x] = 1f;
                    if (x < r.x || z < 100 || x == r.x + r.w || z == 100 + r.h) engine.ObstacleMask[z * W + x] = 0f;
                }
        if (layout.VentOpen) engine.ObstacleMask[101 * W + 121] = 1f;
        for (int i = 0; i < W * H; i++)
        {
            bool open = engine.ObstacleMask[i] > 0f;
            engine.FaceOpenX[i] = open && i % W + 1 < W && engine.ObstacleMask[i + 1] > 0f ? 1f : 0f;
            engine.FaceOpenZ[i] = open && i / W + 1 < H && engine.ObstacleMask[i + W] > 0f ? 1f : 0f;
        }
        engine.InvalidateAirMoverConnectivity();
        engine.SetUniformAmbient(20f, .4f, 21);
        engine.EnsureStoredPressure();
        engine.UpdatePressureMode(settings);

        var ducts = new HashSet<int>();
        var grilles = new List<DuctNetwork.GrilleSpec>();
        void Grille(int x, int z)
        {
            for (int k = Trunk; k <= z; k++) ducts.Add(k * W + x);
            grilles.Add(new DuctNetwork.GrilleSpec { Port = z * W + x, Duct = z * W + x, Floor = true, Id = grilles.Count + 1 });
        }
        if (layout.OtherRooms) { Grille(102, 103); Grille(110, 103); }
        Grille(118, 101);
        if (layout.BothSides) Grille(124, 101);
        if (layout.OutdoorGrille) Grille(134, 98);
        for (int x = grilles.Min(g => g.Port % W); x <= grilles.Max(g => g.Port % W); x++) ducts.Add(Trunk * W + x);
        var fans = new List<DuctNetwork.FanSpec>();
        if (layout.Fan) fans.Add(new DuctNetwork.FanSpec { Cell = Trunk * W + 114, DirX = 1, Id = 99 });
        var net = new DuctNetwork(W, H, ducts.ToList(), grilles, fans);
        for (int g = 0; g < grilles.Count; g++) net.GrilleOpening[g] = 1f;
        for (int f = 0; f < fans.Count; f++) net.FanSpeed[f] = 1f;

        void Seed((int x, int w, int h) r, float pa)
        { for (int z = 100; z < 100 + r.h; z++) for (int x = r.x; x < r.x + r.w; x++) engine.AddStoredPressurePa(z * W + x, pa); }
        Seed(rooms[layout.OtherRooms ? 1 : 2], layout.SeedPa);
        Seed(rooms[4], 60f);

        var heat = new float[W * H];
        var result = new Outcome();
        var touched = new List<int>();
        for (int step = 0; step < steps; step++)
        {
            // Hold the rooms a little apart in temperature, so the ducts keep working.
            for (int n = 0; n < 4; n++)
                for (int z = 100; z < 100 + rooms[n].h; z++)
                    for (int x = rooms[n].x; x < rooms[n].x + rooms[n].w; x++)
                        heat[z * W + x] = ((n & 1) == 0 ? 20.1f : 19.9f) * .02f - engine.Temperature.Read[z * W + x] * .02f;
            LocalAtmosphereEngine.AffineDispatch dispatch = null;
            if (recovery)
                dispatch = engine.CaptureGeneralDuctDispatch(net, new AffineCycleAdmission.DeviceCommands(
                    fans.Select(f => f.Id).ToArray(), fans.Select(f => 1f).ToArray(),
                    grilles.Select(g => g.Id).ToArray(), grilles.Select(g => 1f).ToArray()));
            using (engine.EnterAffineDispatch(dispatch))
            {
                engine.ApplyTemperatureDeltas(heat);
                engine.AdvanceProvisional(settings);
                engine.PrepareDucts(net, settings);
                engine.ProjectAndFinalize(settings);
                // The flow handed to transport must follow from the pressure recorded with it.
                var expected = new double[grilles.Count];
                net.EvaluateFlowsAtPortUnits(net.PortEvalUnits.Select(v => (float)v).ToArray(), expected);
                for (int g = 0; g < grilles.Count; g++)
                    Check(Math.Abs(expected[g] - net.FRecorded[g]) <= 1e-9 * (1d + Math.Abs(expected[g])), "recorded flow does not match the recorded pressure");
                engine.DetachDuctsForFinish();
                touched.Clear();
                engine.FinishDucts(net, settings, touched);
            }
            var flow = (double[])net.GrilleQ.Clone();
            for (int g = 0; g < flow.Length && step > 5; g++)
            {
                double before = result.Flow[step - 1][g];
                if (before * flow[g] < 0d && Math.Min(Math.Abs(before), Math.Abs(flow[g])) > .1) result.Reversals++;
                result.Peak = Math.Max(result.Peak, Math.Abs(flow[g]));
            }
            result.Flow.Add(flow);
        }
        for (int z = 100; z < 105; z++) for (int x = 140; x < 145; x++) result.Sealed += engine.StoredPressurePa[z * W + x] / 25d;
        return result;
    }

    static void Check(bool ok, string message) { if (!ok) throw new Exception(message); }

    static void Compare(string name, Layout layout)
    {
        const int steps = 60;
        Outcome legacy = Run(layout, steps, false), reference = Run(layout, steps, true);
        double gap = 0d;
        for (int step = 6; step < steps; step++)
            for (int g = 0; g < legacy.Flow[step].Length; g++) gap = Math.Max(gap, Math.Abs(legacy.Flow[step][g] - reference.Flow[step][g]));
        Console.WriteLine($"{name}: strong reversals {legacy.Reversals}, peak {legacy.Peak:0.000} Q, largest gap to Recovery {gap:0.0000} Q");
        Check(legacy.Reversals <= reference.Reversals, name + ": the duct flow keeps reversing");
        Check(gap < .1, name + ": the duct flow leaves the Recovery reference");
        Check(Math.Abs(legacy.Sealed - 60d) < .01, name + ": a sealed room without a duct changed");
    }

    static void Main()
    {
        AtmosphereTuningManager.Initialize(new Verse.ModContentPack { RootDir = Root() });
        Compare("vent closed", new Layout { VentOpen = false });
        Compare("vent open", new Layout());
        Compare("vent open, grille on both sides", new Layout { BothSides = true });
        Compare("vent open, only this room and outdoors", new Layout { OtherRooms = false });
        Compare("vent open, no outdoor grille", new Layout { OutdoorGrille = false, BothSides = true });
        Compare("vent open, fan running", new Layout { Fan = true });
        Compare("vent open, 2,000 Pa start", new Layout { SeedPa = 2000f });
        Console.WriteLine("Legacy duct rooms: PASS");
    }
}
