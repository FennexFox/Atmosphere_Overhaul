using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Linq;
using System.Security.Cryptography;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using RimWorld;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Launcher opt-in only. Never mutate a normal game/save directory.
        private static readonly string autoRegressionRoot = Environment.GetEnvironmentVariable("AO_REGRESSION_ROOT");
        private static bool autoRegressionAttempted;
        private RegressionFixture autoFixture;
        private IntVec3 fixtureOrigin;
        private readonly List<string> fixtureRows = new List<string>();
        private readonly List<string> fixtureFlowRows = new List<string>();
        private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        private void TryAutoRegression()
        {
            if (string.IsNullOrEmpty(autoRegressionRoot) || autoRegressionAttempted || Current.ProgramState != ProgramState.Playing
                || Find.CurrentMap != map || Find.TickManager == null || Find.Maps == null || Find.Maps.Count != 1) return;
            // The launcher creates a new unique directory and sentinel. Check the
            // actual resolved game data path, not merely the command-line argument.
            string root = Path.GetFullPath(autoRegressionRoot).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
            string actual = Path.GetFullPath(GenFilePaths.SaveDataFolderPath).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
            if (!string.Equals(root, actual, StringComparison.OrdinalIgnoreCase) || !File.Exists(Path.Combine(root, "ao-regression.marker")))
            {
                autoRegressionAttempted = true;
                Log.Error("[AtmosphereOverhaul] Regression refused: isolated save-data path not confirmed.");
                return;
            }
            bool replay = Environment.GetEnvironmentVariable("AO_REGRESSION_SAVE_BASE") == "0";
            if (replay && !RegressionAutoload.ReplayLoadReturned) return;
            Find.TickManager.Pause();
            if (SimulationRunning || gasManager.HasRunningTask) return;
            autoRegressionAttempted = true;
            string result = Path.Combine(root, "result");
            try
            {
                Directory.CreateDirectory(result);
                string expected = Environment.GetEnvironmentVariable("AO_REGRESSION_MVID");
                string actualMvid = typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D");
                if (string.IsNullOrEmpty(expected) || !string.Equals(expected, actualMvid, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("Loaded AO assembly MVID does not match the build manifest.");
                File.WriteAllText(Path.Combine(root, "isolated-ready.txt"), actualMvid, Encoding.UTF8);
                if (Find.GameInfo.permadeathMode) throw new InvalidOperationException("Regression refuses permadeath even in the isolated directory.");
                var mods = LoadedModManager.RunningModsListForReading.Select(m => m.PackageIdPlayerFacing.ToLowerInvariant()).ToArray();
                var requiredMods = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "ludeon.rimworld", "brrainz.harmony", "acutus.atmosphereoverhaul.release" };
                if (mods.Length != requiredMods.Count || !requiredMods.SetEquals(mods))
                    throw new InvalidOperationException("Unexpected active mod list: " + string.Join(",", mods));
                File.WriteAllLines(Path.Combine(result, "mods.txt"), mods, Encoding.UTF8);
                Prefs.DevMode = true;
                CompleteFinishedPatchSimulation(); CompleteFinishedSimulation();
                gasManager.CompleteScheduledBatchIfReady();
                gasManager.ApplyPendingDuctGasIfIdle();
                if (gasManager.HasPendingDuctGas) throw new InvalidOperationException("Duct gas batch is still pending.");
                if (simulationTask != null || patchSimulationTask != null) throw new InvalidOperationException("Simulation task remains pending.");
                EnsureEngine(); RefreshRuntimeSettings();
                if (settings.CompressiblePressure <= 0f || temporalPatchManager.Active || temporalPatchManager.UseGlobalSubcycling
                    || LocalAtmosphereEngine.DiagnoseCompressibleSolve)
                    throw new InvalidOperationException("Unsupported tuning: requires compressible pressure, no temporal patches, no legacy residual diagnostic.");
                ExperimentalDuctSolverMode solver;
                LocalAtmosphereProfileMode profile;
                if (!Enum.TryParse(Environment.GetEnvironmentVariable("AO_REGRESSION_SOLVER"), out solver) || !Enum.IsDefined(typeof(ExperimentalDuctSolverMode), solver)
                    || !Enum.TryParse(Environment.GetEnvironmentVariable("AO_REGRESSION_PROFILE"), out profile) || !Enum.IsDefined(typeof(LocalAtmosphereProfileMode), profile)
                    || (solver == ExperimentalDuctSolverMode.Legacy && profile == LocalAtmosphereProfileMode.Off))
                    throw new InvalidOperationException("Invalid regression solver/profile.");
                int warmup = ReadRegressionInt("AO_REGRESSION_WARMUP", 0, 5000);
                int measure = ReadRegressionInt("AO_REGRESSION_MEASURE", 1, profile == LocalAtmosphereProfileMode.Off ? 600 : 5000);
                if (profile == LocalAtmosphereProfileMode.Off && warmup != 0) throw new InvalidOperationException("Numerical fixture requires zero warm-up after seeding.");
                autoFixture = new RegressionFixture(Environment.GetEnvironmentVariable("AO_REGRESSION_FIXTURE"),
                    ReadRegressionInt("AO_REGRESSION_ROOM_WIDTH", 3, 30), ReadRegressionInt("AO_REGRESSION_ROOM_HEIGHT", 3, 30),
                    ReadRegressionInt("AO_REGRESSION_CORRIDOR_LENGTH", 1, 30), ReadRegressionInt("AO_REGRESSION_CORRIDOR_WIDTH", 1, 28),
                    ReadRegressionInt("AO_REGRESSION_DUCT_PRESSURE_PA", 1, 4000), ReadRegressionInt("AO_REGRESSION_LOBE_PRESSURE_DIFFERENCE_PA", 1, 4000));
                string operation = Environment.GetEnvironmentVariable("AO_REGRESSION_OPERATION");
                bool preparing = operation == "prepare";
                bool preparedReplay = operation == "run";
                if (!preparing && !preparedReplay) throw new InvalidOperationException("Expected prepare or run operation.");
                if (preparedReplay && !replay) throw new InvalidOperationException("Run requires a prepared fixture replay.");
                string baseline = Find.TickManager.TicksGame.ToString(Inv) + "," + map.uniqueID.ToString(Inv) + "," + map.Size.x.ToString(Inv) + "," + map.Size.z.ToString(Inv);
                string baselineFile = Path.Combine(root, "baseline.txt");
                if (File.Exists(baselineFile))
                {
                    string savedIdentity = File.ReadAllText(baselineFile).Trim();
                    File.WriteAllText(Path.Combine(root, "autoload-identity-observed.txt"),
                        "expected=" + savedIdentity + "\nactual=" + baseline, Encoding.UTF8);
                    if (savedIdentity != baseline)
                        throw new InvalidOperationException("Loaded base tick/map identity differs; refuse unmatched replay. Expected "
                            + savedIdentity + "; actual " + baseline + " (tick,mapId,width,height).");
                }
                // The replay loader's request/dispatch markers are not proof of a
                // loaded map. Verify the saved identity before marking it loaded.
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_SAVE_BASE") == "0")
                {
                    if (!File.Exists(baselineFile)) throw new IOException("Replay baseline identity missing.");
                    File.WriteAllText(Path.Combine(root, "autoload-identity-confirmed.txt"), baseline, Encoding.UTF8);
                }
                if (preparing)
                {
                    // Keep the untouched Quicktest seed available for preparing a
                    // different fixture. It is not a measurement baseline.
                    if (!replay)
                    {
                        GameDataSaveLoader.SaveGame("ao-regression-base");
                        if (!File.Exists(GenFilePaths.FilePathForSavedGame("ao-regression-base"))) throw new IOException("Raw base save was not created.");
                        File.WriteAllText(baselineFile, baseline, Encoding.UTF8);
                    }
                    fixtureOrigin = FindFixtureSite(autoFixture);
                    BuildRegressionFixture(autoFixture);
                    InitializeFixtureAir(autoFixture, true);
                    SavePreparedFixture(root);
                    autoFixture = null;
                    if (replay) RegressionAutoload.ReleaseReplayTickHold();
                    Find.TickManager.Pause();
                    return;
                }
                // No spawning, terrain modification, or site search on replay.
                // Verify the saved geometry, identity and byte hash, then apply
                // the requested perturbation only after loading.
                var saved = RegressionFixtureBase.Parse(File.ReadAllText(Path.Combine(root, "fixture-base.txt")), autoFixture);
                if (saved.MapIdentity != baseline || !string.Equals(saved.SaveHash,
                    Environment.GetEnvironmentVariable("AO_REGRESSION_BASE_SHA256"), StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("Prepared fixture identity/hash mismatch.");
                fixtureOrigin = new IntVec3(saved.OriginX, 0, saved.OriginZ);
                InitializeFixtureAir(autoFixture, false);
                WriteFixtureDescription(autoFixture);
                File.WriteAllText(Path.Combine(root, "fixture-replay-confirmed.txt"), saved.ToString(), Encoding.UTF8);
                LocalAtmosphereEngine.ExperimentalDuctMode = solver;
                fixtureRows.Clear(); fixtureFlowRows.Clear();
                fixtureFlowRows.Add("cycle,gameTick,port,x,z,standardVolumeFlow");
                fixtureRows.Add("cycle,gameTick,region,cells,meanGaugePa,minGaugePa,maxGaugePa,minTempC,maxTempC,maxWindMps");
                if (profile == LocalAtmosphereProfileMode.Off) CaptureFixtureRows(0);
                ArmRegressionWindow(profile, warmup, measure, result);
                if (regressionOwner != this) throw new InvalidOperationException("Regression window refused to arm.");
                if (replay) RegressionAutoload.ReleaseReplayTickHold();
                Find.TickManager.CurTimeSpeed = TimeSpeed.Normal;
            }
            catch (Exception ex)
            {
                if (replay) RegressionAutoload.ReleaseReplayTickHold();
                Log.Error("[AtmosphereOverhaul] Regression bootstrap failed: " + ex);
                if (regressionOwner == this) FinishRegression(false, "bootstrap_failed", true);
                autoFixture = null; fixtureRows.Clear(); fixtureFlowRows.Clear();
                File.WriteAllText(Path.Combine(root, "bootstrap-error.txt"), ex.ToString(), Encoding.UTF8);
            }
        }

        private static int ReadRegressionInt(string key, int min, int max)
        {
            int n;
            if (!int.TryParse(Environment.GetEnvironmentVariable(key), NumberStyles.Integer, Inv, out n) || n < min || n > max)
                throw new ArgumentException("Invalid " + key);
            return n;
        }

        private IntVec3 FindFixtureSite(RegressionFixture f)
        {
            // Only actual fixture cells must be free; empty corners of the
            // bounding rectangle need not be cleared. Examine every origin.
            // Precompute occupancy once to avoid repeated ThingGrid iteration.
            int width = map.Size.x, height = map.Size.z;
            var clear = new bool[width * height];
            for (int z = 0; z < height; z++) for (int x = 0; x < width; x++)
            {
                var p = new IntVec3(x, 0, z);
                clear[z * width + x] = !p.Roofed(map) && p.GetThingList(map).All(t =>
                    t.def.category == ThingCategory.Plant || t.def.category == ThingCategory.Filth);
            }
            var cells = f.Footprint().ToArray();
            for (int z = 4; z + f.Height + 4 < height; z++)
                for (int x = 4; x + f.Width + 4 < width; x++)
                {
                    bool valid = true;
                    foreach (var c in cells)
                        if (!clear[(z + c.Z) * width + x + c.X]) { valid = false; break; }
                    if (valid) return new IntVec3(x, 0, z);
                }
            throw new InvalidOperationException("No clear unroofed fixture footprint. Prepare on a fresh isolated Quicktest map or use smaller fixture dimensions; no existing structures or natural rock will be removed.");
        }

        private IntVec3 FixturePosition(RegressionFixture.Cell c) { return new IntVec3(fixtureOrigin.x + c.X, 0, fixtureOrigin.z + c.Z); }
        private int FixtureIndex(RegressionFixture.Cell c) { return map.cellIndices.CellToIndex(FixturePosition(c)); }
        private void SpawnFixtureThing(ThingDef def, IntVec3 p, ThingDef stuff = null)
        {
            Thing t = ThingMaker.MakeThing(def, stuff);
            GenSpawn.Spawn(t, p, map, Rot4.North, WipeMode.Vanish);
        }
        private void BuildRegressionFixture(RegressionFixture f)
        {
            // Validate defs before modifying any tile. Terrain normalization is
            // deliberate and restricted to the launcher-created isolated map.
            var wall = DefDatabase<ThingDef>.GetNamed("Wall");
            var steel = DefDatabase<ThingDef>.GetNamed("Steel");
            var duct = DefDatabase<ThingDef>.GetNamed("AO_VentDuct");
            var grille = DefDatabase<ThingDef>.GetNamed("AO_FloorVentGrille");
            var terrain = DefDatabase<TerrainDef>.GetNamed("Concrete");
            var roof = DefDatabase<RoofDef>.GetNamed("RoofConstructed");
            foreach (var c in f.Footprint().OrderBy(c => c.Z).ThenBy(c => c.X))
            {
                var p = FixturePosition(c);
                var things = new List<Thing>(p.GetThingList(map));
                foreach (Thing t in things)
                {
                    if (t.def.category != ThingCategory.Plant && t.def.category != ThingCategory.Filth) throw new InvalidOperationException("Fixture site became occupied.");
                    t.Destroy(DestroyMode.Vanish);
                }
                map.terrainGrid.SetTerrain(p, terrain);
            }
            // Ducts can run under walls; place walls first, then non-edifice ducts.
            foreach (var c in f.Walls.OrderBy(c => c.Z).ThenBy(c => c.X)) SpawnFixtureThing(wall, FixturePosition(c), steel);
            foreach (var c in f.Ducts) SpawnFixtureThing(duct, FixturePosition(c));
            SpawnFixtureThing(grille, FixturePosition(f.Inside)); SpawnFixtureThing(grille, FixturePosition(f.Outside));
            foreach (var c in f.Air.OrderBy(c => c.Z).ThenBy(c => c.X)) map.roofGrid.SetRoof(FixturePosition(c), roof);
            foreach (var c in f.Walls.OrderBy(c => c.Z).ThenBy(c => c.X)) map.roofGrid.SetRoof(FixturePosition(c), roof);
        }
        private void InitializeFixtureAir(RegressionFixture f, bool neutral)
        {
            ValidateFixtureBuildings(f);
            lock (engineLock)
            {
                RefreshCachedMapDataUnsafe(); RebuildDuctNetwork();
                engine.InvalidateAirMoverConnectivity(); engine.EnsureAirMoverConnectivity();
                ValidateFixtureTopology();
                // A fresh/early raw save may not have executed AdvanceProvisional
                // yet. Activate the configured pressure mode before writing the
                // initial field, including an all-zero neutral fixture. The
                // restore notification alone only activates a nonzero field.
                engine.UpdatePressureMode(settings);
                if (!engine.CompressibleActive)
                    throw new InvalidOperationException("Fixture requires active compressible pressure before seeding.");
                // Restore a known gauge-pressure perturbation only for the fixture.
                float ambient = engine.AmbientSurfacePressurePa;
                if (float.IsNaN(ambient) || float.IsInfinity(ambient) || ambient <= 0f || (!neutral && f.Name == "C" && ambient + f.BGaugePa <= 0f))
                    throw new InvalidOperationException("Fixture requires positive absolute initial pressures.");
                // Exterior grille is explicitly seeded at ambient; no claim that
                // the whole exterior field is uniform or held fixed during a run.
                foreach (var c in f.Air.Concat(new[] { f.Outside }))
                {
                    int i = FixtureIndex(c);
                    engine.SeedCellAir(i, ambient + (neutral ? 0f : f.InitialGaugePa(c)), 21f, engine.Moisture.Read[i], 21);
                }
                engine.InvalidateAirMoverConnectivity(); engine.EnsureAirMoverConnectivity();
                // Check actual stored initial pressure even in timing-only mode.
                foreach (var c in f.Air.Concat(new[] { f.Outside }))
                {
                    int i = FixtureIndex(c);
                    float expected = neutral ? 0f : f.InitialGaugePa(c);
                    float actual = engine.StoredPressureAt(i);
                    if (float.IsNaN(actual) || float.IsInfinity(actual) || Math.Abs(actual - expected) > 0.1f)
                        throw new InvalidOperationException(string.Format(Inv,
                            "Fixture initial gauge pressure differs: cell={0}, neutral={1}, expectedPa={2:R}, actualPa={3:R}, ambientPa={4:R}, compressibleActive={5}, storedPa={6:R}, sealedPa={7:R}, oddityPa={8:R}, obstacle={9:R}",
                            FixturePosition(c), neutral, expected, actual, ambient, engine.CompressibleActive,
                            engine.StoredPressurePa[i], engine.SealedPressurePa[i], engine.PressureOddityPa[i], engine.ObstacleMask[i]));
                }
                ValidateFixtureTopology();
                engine.PublishSnapshot();
            }
            SetOverlayDrawersDirty();
        }
        private void ValidateFixtureBuildings(RegressionFixture f)
        {
            foreach (var c in f.Walls) RequireFixtureThing(c, "Wall");
            foreach (var c in f.Ducts) RequireFixtureThing(c, "AO_VentDuct");
            RequireFixtureThing(f.Inside, "AO_FloorVentGrille"); RequireFixtureThing(f.Outside, "AO_FloorVentGrille");
            var roof = DefDatabase<RoofDef>.GetNamed("RoofConstructed");
            foreach (var c in f.Air.Concat(f.Walls))
                if (map.roofGrid.RoofAt(FixtureIndex(c)) != roof) throw new InvalidOperationException("Prepared fixture roof differs.");
            if (FixturePosition(f.Outside).Roofed(map)) throw new InvalidOperationException("Prepared exterior grille is roofed.");
        }
        private void RequireFixtureThing(RegressionFixture.Cell c, string defName)
        {
            if (FixturePosition(c).GetThingList(map).Count(t => t.Spawned && t.def.defName == defName) != 1)
                throw new InvalidOperationException("Prepared fixture building missing or duplicated: " + defName + " at " + FixturePosition(c));
        }
        private void SavePreparedFixture(string root)
        {
            int tick = Find.TickManager.TicksGame;
            const string name = "ao-regression-fixture";
            string path = GenFilePaths.FilePathForSavedGame(name);
            if (File.Exists(path)) throw new IOException("Prepared fixture save already exists.");
            GameDataSaveLoader.SaveGame(name);
            if (!File.Exists(path) || Find.TickManager.TicksGame != tick) throw new IOException("Prepared fixture save/paused identity not confirmed.");
            string hash;
            using (var sha = SHA256.Create()) using (var stream = File.OpenRead(path))
                hash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
            var descriptor = new RegressionFixtureBase(autoFixture, fixtureOrigin.x, fixtureOrigin.z,
                tick, map.uniqueID, map.Size.x, map.Size.z, hash);
            string tmp = Path.Combine(root, "fixture-base.txt.tmp");
            File.WriteAllText(tmp, descriptor.ToString(), Encoding.UTF8);
            File.Move(tmp, Path.Combine(root, "fixture-base.txt")); // ready marker written last
            Log.Message("[AtmosphereOverhaul] Prepared neutral fixture saved: " + path);
        }
        private void WriteFixtureDescription(RegressionFixture f)
        {
            string root = autoRegressionRoot;
            File.WriteAllText(Path.Combine(root, "result", "fixture.json"), "{\"schema\":\"ao.regression-fixture.v1\",\"fixture\":\"" + f.Name
                + "\",\"originX\":" + fixtureOrigin.x + ",\"originZ\":" + fixtureOrigin.z + ",\"ductRoomCells\":" + f.DuctRoom.Count
                + ",\"aCells\":" + f.A.Count + ",\"bCells\":" + f.B.Count + ",\"corridorCells\":" + f.Corridor.Count
                + ",\"roomGaugePa\":" + f.DuctPressurePa.ToString(Inv) + ",\"lobePressureDifferencePa\":" + f.LobePressureDifferencePa.ToString(Inv)
                + ",\"aGaugePa\":" + f.AGaugePa.ToString(Inv) + ",\"bGaugePa\":" + f.BGaugePa.ToString(Inv)
                + ",\"corridorGaugePa\":0,\"outsideGaugePa\":0,\"seedTempC\":21}", Encoding.UTF8);
        }
        private void ValidateFixtureTopology()
        {
            var f = autoFixture;
            int inside = FixtureIndex(f.Inside), outside = FixtureIndex(f.Outside);
            int room = engine.AirMoverComponentOf(inside);
            if (!engine.IsSealedComponent(room) || engine.ComponentCellCount(room) != f.DuctRoom.Count
                || engine.IsSealedComponent(engine.AirMoverComponentOf(outside))) throw new InvalidOperationException("Fixture duct room/exterior topology invalid.");
            foreach (var c in f.DuctRoom) if (engine.AirMoverComponentOf(FixtureIndex(c)) != room) throw new InvalidOperationException("Duct room is split.");
            var net = ductNetwork;
            if (net == null || net.Grilles.Length != 2 || net.GrilleKey[0] < 0 || net.GrilleKey[1] < 0 || net.GrilleComponent[0] != net.GrilleComponent[1]
                || !((net.Grilles[0].Port == inside && net.Grilles[1].Port == outside) || (net.Grilles[1].Port == inside && net.Grilles[0].Port == outside)))
                throw new InvalidOperationException("Fixture grille registration or duct connectivity invalid.");
            if (f.Name == "C")
            {
                int comp = -1;
                foreach (var c in f.Air)
                {
                    if (f.DuctRoom.Contains(c)) continue;
                    int k = engine.AirMoverComponentOf(FixtureIndex(c));
                    if (comp < 0) comp = k;
                    if (k != comp || k == room || !engine.IsSealedComponent(k)) throw new InvalidOperationException("A/B/corridor must be one sealed, unducted region.");
                }
                if (engine.ComponentCellCount(comp) != f.A.Count + f.B.Count + f.Corridor.Count) throw new InvalidOperationException("Unexpected non-duct region extent.");
            }
        }
        private void CaptureFixtureRows(int cycle)
        {
            if (autoFixture == null) return;
            engine.EnsureAirMoverConnectivity();
            ValidateFixtureTopology();
            var f = autoFixture;
            CaptureFixtureRegion(cycle, "ductRoom", f.DuctRoom);
            if (f.Name == "C") { CaptureFixtureRegion(cycle, "A", f.A); CaptureFixtureRegion(cycle, "B", f.B); CaptureFixtureRegion(cycle, "corridor", f.Corridor); }
            for (int g = 0; g < ductNetwork.Grilles.Length; g++)
            {
                int port = ductNetwork.Grilles[g].Port;
                double q = ductNetwork.GrilleQ[g];
                if (double.IsNaN(q) || double.IsInfinity(q)) throw new InvalidOperationException("Nonfinite grille flow.");
                fixtureFlowRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4},{5:R}", cycle, Find.TickManager.TicksGame,
                    port == FixtureIndex(f.Inside) ? "inside" : "outside", port % engine.Width, port / engine.Width, q));
            }
        }
        private void CaptureFixtureRegion(int cycle, string label, HashSet<RegressionFixture.Cell> cells)
        {
            double sum = 0, min = double.PositiveInfinity, max = double.NegativeInfinity, tmin = min, tmax = max, wind = 0;
            foreach (var c in cells)
            {
                int i = FixtureIndex(c);
                double p = engine.StoredPressureAt(i), t = engine.GetTemperature(i), u = engine.VelocityX.Read[i], v = engine.VelocityZ.Read[i];
                if (double.IsNaN(p + t + u + v) || double.IsInfinity(p + t + u + v)) throw new InvalidOperationException("Nonfinite fixture air state.");
                sum += p; min = Math.Min(min, p); max = Math.Max(max, p); tmin = Math.Min(tmin, t); tmax = Math.Max(tmax, t); wind = Math.Max(wind, Math.Sqrt(u * u + v * v));
            }
            fixtureRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4:R},{5:R},{6:R},{7:R},{8:R},{9:R}", cycle, Find.TickManager.TicksGame, label, cells.Count, sum / cells.Count, min, max, tmin, tmax, wind));
            // Conservative experiment abort guard, not a physical correctness gate.
            if (Math.Max(Math.Abs(min), Math.Abs(max)) > 20000 || wind > 50) throw new InvalidOperationException("Fixture exceeded provisional pressure/wind abort guard.");
        }
    }
}
