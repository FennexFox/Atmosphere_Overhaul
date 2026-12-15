#if AO_B10_RECOVERY && RW17 && AO_GENERAL_NATIVE_SMOKE
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using AtmosphereOverhaul.Buildings;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using HarmonyLib;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // Only the separately built, explicitly isolated smoke client can drive the
    // stock lifecycle. No AO_REGRESSION_* protocol or solver override is used.
    [StaticConstructorOnStartup]
    internal static class GeneralSmokeBootstrap
    {
        internal static string Root;
        internal static int Leg;
        internal static bool Loaded;
        internal static bool Quality, VentQuality, Topology;
        static string Normalize(string path) => Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        static string Hash(string path)
        {
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(path))
                return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
        }
        static void Need(bool condition, string reason)
        {
            if (!condition) throw new InvalidOperationException(reason);
        }
        static GeneralSmokeBootstrap()
        {
            if (!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_ROOT")))
                LongEventHandler.ExecuteWhenFinished(Begin);
        }
        static void Begin()
        {
            try
            {
                string root = Normalize(Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_ROOT"));
                string parent = Normalize(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "AO-DuctDiagnostics", "isolated-regression"));
                Need(root.StartsWith(parent + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) &&
                    string.Equals(root, Normalize(GenFilePaths.SaveDataFolderPath), StringComparison.OrdinalIgnoreCase) &&
                    File.ReadAllText(Path.Combine(root,"ao-general-smoke.marker")).Trim() == "ao-general-smoke-v1",
                    "General smoke isolation not authenticated.");
                Root = root;
                Need(int.TryParse(Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_LEG"), out Leg) && (Leg == 1 || Leg == 2), "Invalid smoke leg.");
                var mods = LoadedModManager.RunningModsListForReading.Select(m => m.PackageIdPlayerFacing).OrderBy(x=>x,StringComparer.OrdinalIgnoreCase).ToArray();
                Need(mods.SequenceEqual(new[]{"acutus.atmosphereoverhaul.release","brrainz.harmony","ludeon.rimworld"},StringComparer.OrdinalIgnoreCase), "Unexpected smoke mods.");
                Need(Current.ProgramState == ProgramState.Entry, "Smoke requires entry state.");
                var assembly = typeof(AtmosphereMapComponent).Assembly;
                Need(string.Equals(assembly.ManifestModule.ModuleVersionId.ToString("D"), Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_MVID"), StringComparison.OrdinalIgnoreCase), "Loaded smoke assembly MVID differs.");
                string quality = Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_QUALITY");
                Need(string.IsNullOrEmpty(quality) || quality == "1" || quality == "2" || quality == "3", "Unknown quality mode.");
                Quality = quality == "1" || quality == "2";
                VentQuality = quality == "2";
                Topology = quality == "3";
                if (Topology && Leg == 1)
                    Need(string.Equals(Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_SEED_SHA256"),
                        "40dd11459a9a81966d7e90536eff1a004f70ea6559fc825f82bf5febf92a8fa9",
                        StringComparison.OrdinalIgnoreCase), "Topology smoke requires pinned BIndependent v5 seed.");
                if (VentQuality)
                    Need(string.Equals(Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_SEED_SHA256"),
                        "989309e065a88de36d89a9541a23462a1734e7a93ec55bccb15a4da510a037dd",
                        StringComparison.OrdinalIgnoreCase), "Vent quality requires pinned B v4 seed.");
                string name = Quality || Leg == 1 ? "G17-fixture" : Topology ? "G21-edited" : "G17-02-edited";
                string path = Normalize(GenFilePaths.FilePathForSavedGame(name));
                Need(string.Equals(path, Normalize(Path.Combine(root,"Saves",name+".rws")),StringComparison.OrdinalIgnoreCase) &&
                    string.Equals(Hash(path),Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_SEED_SHA256"),StringComparison.OrdinalIgnoreCase), "Smoke seed differs.");
                File.WriteAllText(Path.Combine(root,"smoke-load-"+Leg+".txt"), assembly.ManifestModule.ModuleVersionId.ToString("D")+"\n"+Hash(path));
                GameDataSaveLoader.LoadGame(name);
            }
            catch (Exception ex) { Fail(ex); }
        }
        internal static void Fail(Exception ex)
        {
            Log.Error("[AtmosphereOverhaul] General smoke failed: " + ex);
            if (Root != null) File.WriteAllText(Path.Combine(Root,"smoke-error-"+Leg+".txt"), ex.ToString());
            Find.TickManager?.Pause();
        }
        [HarmonyPatch(typeof(Game), nameof(Game.LoadGame))]
        private static class PauseLoadedGame
        {
            static bool Prepare() => !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_GENERAL_SMOKE_ROOT"));
            static void Postfix()
            {
                if (Root == null) return;
                Find.TickManager.Pause();
                Loaded = true;
            }
        }
    }

    public sealed partial class AtmosphereMapComponent
    {
        private int smokeStage, smokeStart, smokeBaseline, smokeFanId, smokeGrilleId, smokeDirX, smokeDirZ;
        private bool smokeFailed;
        private static void SmokeNeed(bool ok, string why)
        {
            if (!ok) throw new InvalidOperationException(why);
        }
        private void SmokeMark(string name)
        {
            File.AppendAllText(Path.Combine(GeneralSmokeBootstrap.Root,"smoke-progress-"+GeneralSmokeBootstrap.Leg+".tsv"),
                name+"\t"+CurrentGameTick+"\t"+(recovery?.Committed ?? -1)+"\t"+(recovery?.Inputs.Count ?? -1)+"\n");
        }
        // Called immediately before the existing request consumer, after ordinary
        // task collection, settings and mask refresh. Never request twice.
        private void GeneralSmokeRequestAtBoundary(bool due)
        {
            if (GeneralSmokeBootstrap.VentQuality) { VentQualityStart(due); return; }
            if (GeneralSmokeBootstrap.Quality) { GeneralQualityStart(due); return; }
            if (smokeStage != 1 || !due || smokeFailed || GeneralSmokeBootstrap.Leg != 1) return;
            if (completedSteps < 2 || lastSynchronizedSimulationTick != lastSimulationLaunchTick ||
                CurrentGameTick-lastSynchronizedSimulationTick != PartialInterval ||
                lastCompletedSimulationElapsedGameTicks != PartialInterval || !SettledPartialInputs(true)) return;
            smokeStart = CurrentGameTick;
            smokeStage = 2;
            RequestMapRecovery(AffineCycleAdmission.MapKind.GeneralDuct);
            SmokeMark("request");
        }
        private void SmokeSave(string name)
        {
            Find.TickManager.Pause();
            string path = GenFilePaths.FilePathForSavedGame(name);
            SmokeNeed(!File.Exists(path), "Smoke refuses to overwrite an existing save.");
            // The stock Recovery writer owns worker settlement and input capture.
            GameDataSaveLoader.SaveGame(name);
            SmokeNeed(File.Exists(path) && ordinaryCycleFailure == null && recovery != null,"Stock smoke save failed.");
            SmokeMark(name);
        }
        private void SmokeFinish()
        {
            Find.TickManager.Pause();
            SmokeMark("done");
            File.WriteAllText(Path.Combine(GeneralSmokeBootstrap.Root,"smoke-done-"+GeneralSmokeBootstrap.Leg+".txt"),"done\n");
            smokeStage=99;
        }
        // Matched powered control. Both clients load the same ordinary fixture;
        // only leg 2 requests GeneralDuct. Force the same ideal electrical
        // command, using the existing isolated fan helper, not a solver override.
        private int qualityCuts;
        private bool QualityActive => GeneralSmokeBootstrap.Quality && GeneralSmokeBootstrap.Loaded &&
            GeneralSmokeBootstrap.Root != null && Find.CurrentMap == map;
        private void GeneralQualityUpdate()
        {
            if (smokeStage != 0) return;
            if (GeneralSmokeBootstrap.VentQuality) { VentQualityInitialize(); return; }
            SmokeNeed(recovery == null && boundedMapGraph == null &&
                AtmosphereOverhaulSettings.SimulationIntervalTicks == PartialInterval &&
                !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling &&
                settings.TimeStep == .2f && settings.PressureIterations == 24 &&
                settings.CompressibleSolver >= .5f && settings.CompressibleAdaptive < .5f,
                "Unsupported powered quality fixture or settings.");
            LocalAtmosphereEngine.ExperimentalDuctMode = ExperimentalDuctSolverMode.Legacy;
            smokeStage=1;
            SmokeMark("loaded");
            Find.TickManager.CurTimeSpeed=TimeSpeed.Normal;
        }
        private bool GeneralQualityPower()
        {
            if (GeneralSmokeBootstrap.Topology) return TopologyPower();
            if (!QualityActive || smokeStage == 0) return false;
            if (smokeFailed || smokeStage == 99) return true;
            if (GeneralSmokeBootstrap.VentQuality) return VentQualityCommands();
            try
            {
                // Spawn registration precedes the first PrepareDuctLaunch;
                // ductFanComps is a graph-derived array, initially empty.
                // Set the command on the registered component before that
                // first launch, without building or publishing a graph here.
                SmokeNeed(ductFans.Count == 1 && ductFans[0] != null &&
                    ductFans[0].parent.Spawned && ductFans[0].parent.Map == map,
                    "Powered quality requires one spawned registry fan; count=" + ductFans.Count +
                    ", graph components=" + ductFanComps.Length);
                ductFans[0].SetRegressionSpeed(smokeStage == 1 ? 0f : 1f);
                return false;
            }
            catch (Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); return true; }
        }
        private void GeneralQualityStart(bool due)
        {
            if (!QualityActive || smokeStage != 1 || !due || smokeFailed || CurrentGameTick < 66) return;
            if (completedSteps < 2 || lastSynchronizedSimulationTick != lastSimulationLaunchTick ||
                CurrentGameTick-lastSynchronizedSimulationTick != PartialInterval ||
                lastCompletedSimulationElapsedGameTicks != PartialInterval || !SettledPartialInputs(true)) return;
            try
            {
                smokeStart=CurrentGameTick;
                SmokeNeed(ductNetwork != null && ductNetwork.Fans.Length == 1 &&
                    ductNetwork.FanChain[0] >= 0 && ductNetwork.Grilles.Length == 4 &&
                    ductNetwork.GrilleKey.All(k=>k>=0) && ductNetwork.GrilleOpening.All(o=>o==1f) &&
                    ductFans.Count == 1 && ductFanComps.Length == 1 &&
                    ReferenceEquals(ductFanComps[0], ductFans[0]) &&
                    ductNetwork.Fans[0].Id == ductFans[0].parent.thingIDNumber &&
                    ductNetwork.FanSpeed[0] == 0f && ductFans[0].EffectiveSpeed == 0f,
                    "Unsupported powered quality geometry or unsettled zero-command baseline.");
                string path=Path.Combine(GeneralSmokeBootstrap.Root,"quality-"+GeneralSmokeBootstrap.Leg+".tsv");
                SmokeNeed(!File.Exists(path),"Duplicate quality trace.");
                File.WriteAllText(path,"cut\tstart\tserved\tlaunch\tsync\telapsed\towner\tschedule\tqueue\tgrille\tport\tfan\tfanCell\tdirX\tdirZ\ttarget\tspin\tq\tflow\ttemp\twind\troofMinT\troofMaxWind\n");
                QualityRow(0);
                ductFanComps[0].SetRegressionSpeed(1f);
                smokeStage=2;
                if (GeneralSmokeBootstrap.Leg == 2) RequestMapRecovery(AffineCycleAdmission.MapKind.GeneralDuct);
                SmokeMark("quality-start");
            }
            catch (Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); }
        }
        private void QualityRow(int cut)
        {
            var net=ductNetwork;
            SmokeNeed(net != null && net.Fans.Length == 1 && net.FanChain[0] >= 0 &&
                net.Grilles.Length == 4 && net.Readout != null && net.GrilleKey.All(k=>k>=0) &&
                net.GrilleOpening.All(o=>o==1f), "Quality graph changed.");
            var t=engine.Temperature.Read; var x=engine.VelocityX.Read; var z=engine.VelocityZ.Read;
            var mask=engine.ObstacleMask; var roof=engine.RoofMask;
            double Wind(int i) => Math.Sqrt((double)x[i]*x[i]+(double)z[i]*z[i]);
            double minT=double.PositiveInfinity,maxWind=0;
            for(int i=0;i<t.Length;i++)
                if(mask[i]>0f && roof[i]>0f)
                {
                    double w=Wind(i);
                    SmokeNeed(float.IsFinite(t[i]) && double.IsFinite(w),"Nonfinite roofed atmosphere.");
                    minT=Math.Min(minT,t[i]);maxWind=Math.Max(maxWind,w);
                }
            SmokeNeed(double.IsFinite(minT),"No roofed open cells.");
            var fan=net.Fans[0];var rows=new System.Text.StringBuilder();
            for(int g=0;g<net.Grilles.Length;g++)
            {
                int port=net.Grilles[g].Port;
                double spin=net.RegressionFanSpin(0), q=net.GrilleQ[g], flow=net.Readout.GrilleFlow[g], wind=Wind(port);
                SmokeNeed(mask[port]>0f && new[]{spin,q,flow,wind,(double)t[port]}.All(double.IsFinite),"Nonfinite or blocked quality port.");
                rows.AppendLine(FormattableString.Invariant($"{cut}\t{smokeStart}\t{recovery?.Committed ?? lastSynchronizedSimulationTick}\t{lastSimulationLaunchTick}\t{CurrentGameTick}\t{lastCompletedSimulationElapsedGameTicks}\t{(recovery == null ? "Legacy" : boundedMapKind.ToString())}\t{engine.LastIndependentSchedule}\t{recovery?.Inputs.Count ?? 0}\t{net.Grilles[g].Id}\t{port}\t{fan.Id}\t{fan.Cell}\t{fan.DirX}\t{fan.DirZ}\t{net.FanSpeed[0]:R}\t{spin:R}\t{q:R}\t{flow:R}\t{t[port]:R}\t{wind:R}\t{minT:R}\t{maxWind:R}"));
            }
            File.AppendAllText(Path.Combine(GeneralSmokeBootstrap.Root,"quality-"+GeneralSmokeBootstrap.Leg+".tsv"),rows.ToString());
        }
        // Called exactly after ordinary synchronization and transport settlement,
        // before the next launch can overwrite the engine/graph arrays.
        private void GeneralQualityRecord()
        {
            if (GeneralSmokeBootstrap.Topology) { TopologyRecord(); return; }
            if (!QualityActive || smokeStage != 2 || smokeFailed) return;
            if (GeneralSmokeBootstrap.VentQuality) { VentQualityRecord(); return; }
            try
            {
                bool general=GeneralSmokeBootstrap.Leg == 2;
                SmokeNeed(regressionLastCycleSucceeded && !gasManager.HasPendingDuctGas &&
                    ductNetwork != null && ductNetwork.Fans.Length == 1 &&
                    ductFans.Count == 1 && ductFanComps.Length == 1 &&
                    ReferenceEquals(ductFanComps[0], ductFans[0]) &&
                    ductNetwork.Fans[0].Id == ductFans[0].parent.thingIDNumber &&
                    ductNetwork.FanSpeed[0] == 1f && (general ?
                    recovery != null && boundedMapKind == AffineCycleAdmission.MapKind.GeneralDuct &&
                    boundedMapGraph == ductNetwork && engine.LastIndependentSchedule == DynamicGuardedSolve.NumericalSchedule.BoundedInterior :
                    recovery == null && boundedMapGraph == null && LocalAtmosphereEngine.ExperimentalDuctMode == ExperimentalDuctSolverMode.Legacy),
                    "Wrong powered quality owner, fan command or solve receipt.");
                QualityRow(++qualityCuts);
                if (qualityCuts == 40) SmokeFinish();
            }
            catch (Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); }
        }
        // Historical 325/338/351 B-v4 stopped-fan vent workload. Reuse the
        // existing geometry and pressure initialization, not a neutral save's
        // unseeded fields. No ordinary regression owner, hold or selector.
        private RegressionFixture ventQualityFixture;
        private CompAirVent ventQualityComp;
        private int ventQualityPort, ventQualityCell;
        private int[] ventQualityRoom;
        private bool ventQualityOpened, ventQualityClosed;
        private string VentQualityPath => Path.Combine(GeneralSmokeBootstrap.Root,
            "vent-quality-" + GeneralSmokeBootstrap.Leg + ".tsv");
        private void VentQualityInitialize()
        {
            RefreshRuntimeSettings();
            SmokeNeed(CurrentGameTick == 1 && map.uniqueID == 0 && map.Size.x == 250 && map.Size.z == 250 &&
                Find.TickManager.CurTimeSpeed == TimeSpeed.Paused && completedSteps == 0 &&
                simulationTask == null && patchSimulationTask == null && !gasManager.HasPendingDuctGas &&
                recovery == null && boundedMapGraph == null && autoFixture == null &&
                AtmosphereOverhaulSettings.SimulationIntervalTicks == PartialInterval &&
                !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling &&
                settings.TimeStep == .2f && settings.PressureIterations == 24 && settings.CompressiblePressure > 0f &&
                settings.CompressibleSolver >= .5f && settings.CompressibleAdaptive < .5f,
                "Unsupported historical vent seed, clock or settings.");
            LocalAtmosphereEngine.ExperimentalDuctMode = ExperimentalDuctSolverMode.Legacy;
            ventQualityFixture = new RegressionFixture("B", 12, 12, 9, 1, 200, 200, false);
            fixtureOrigin = new IntVec3(89, 0, 4);
            fixtureVentSchedule = RegressionVentSchedule.Parse("0:0,10:1,30:0", 150);
            fixtureGrillePort = "insideA";
            autoFixture = ventQualityFixture;
            try
            {
                InitializeFixtureAir(ventQualityFixture, false);
                ventQualityComp = GetFixtureVent(ventQualityFixture);
                ventQualityPort = FixtureIndex(ventQualityFixture.InsideB);
                ventQualityCell = FixtureIndex(ventQualityFixture.InteriorVent);
                ventQualityRoom = ventQualityFixture.B.Select(FixtureIndex).OrderBy(i=>i).ToArray();
            }
            finally { autoFixture = null; }
            SmokeNeed(ventQualityFixture.GeometryVersion == 4 && ventQualityCell == 7345 &&
                ventQualityRoom.Length > 0 && ductNetwork != null && ductNetwork.Fans.Length == 1 &&
                ductNetwork.Grilles.Length == 4 && !ductNetwork.HasFanMomentum &&
                ductFanComps.Length == 1 && ductFanComps[0].EffectiveSpeed == 0f &&
                !ventQualityComp.IsOpen && engine.ObstacleMask[ventQualityCell] == 0f,
                "Historical B-v4 initialized graph differs.");
            SmokeNeed(!File.Exists(VentQualityPath), "Duplicate vent quality trace.");
            File.WriteAllText(VentQualityPath,"cut\tserved\tlaunch\tsync\telapsed\towner\tschedule\tqueue\trequested\topen\tport\tgrille\tfan\troomCells\tq\tminTemp\tmaxWind\tminPa\tmaxPa\n");
            VentQualityRow(0);
            smokeStage = 1;
            SmokeMark("loaded");
            Find.TickManager.CurTimeSpeed = TimeSpeed.Normal;
        }
        private bool VentQualityCommands()
        {
            try
            {
                SmokeNeed(ductFans.Count == 1 && ductFans[0].parent.Spawned && ductFans[0].parent.Map == map &&
                    ventQualityComp.parent.Spawned && ventQualityComp.parent.Map == map,
                    "Historical vent fixture device changed.");
                ductFans[0].SetRegressionSpeed(0f);
                // This hook runs before ObserveRecovery and the ordinary mask
                // rebuild. Use the same actual UI command path as the B trial.
                if (CurrentGameTick == 66 && !ventQualityOpened)
                {
                    ventQualityComp.ApplySpeedLimit(10f); ventQualityOpened = true;
                    SmokeNeed(ventQualityComp.IsOpen, "Vent did not accept open command.");
                    SmokeMark("vent-open");
                }
                if (CurrentGameTick == 186 && !ventQualityClosed)
                {
                    SmokeNeed(ventQualityOpened, "Missed opening command.");
                    ventQualityComp.ApplySpeedLimit(0f); ventQualityClosed = true;
                    SmokeNeed(!ventQualityComp.IsOpen, "Vent did not accept close command.");
                    SmokeMark("vent-close");
                }
                return false;
            }
            catch (Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); return true; }
        }
        private void VentQualityStart(bool due)
        {
            if (!QualityActive || smokeStage != 1 || !due || smokeFailed) return;
            try
            {
                // Both legs start at the original first full interval, not at
                // an opportunistic later boundary after a different warm-up.
                SmokeNeed(CurrentGameTick == 6 && completedSteps == 0 && lastSimulationLaunchTick == -1 &&
                    lastSynchronizedSimulationTick == -1 && SettledPartialInputs(true),
                    "Historical first six-tick boundary not eligible.");
                smokeStage = 2;
                if (GeneralSmokeBootstrap.Leg == 2) RequestMapRecovery(AffineCycleAdmission.MapKind.GeneralDuct);
                SmokeMark("quality-start");
            }
            catch (Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); }
        }
        private void VentQualityRow(int cut)
        {
            var net=ductNetwork;
            SmokeNeed(net != null && net.Fans.Length == 1 && net.Grilles.Length == 4 &&
                ductFanComps.Length == 1 && ductFanComps[0].EffectiveSpeed == 0f && !net.HasFanMomentum &&
                net.GrilleOpening.All(o=>o==1f), "Stopped fixture graph/command changed.");
            int g=Array.FindIndex(net.Grilles,x=>x.Port==ventQualityPort);
            SmokeNeed(g>=0 && net.GrilleKey[g]>=0, "Missing InsideB port.");
            double tmin=double.PositiveInfinity, pmin=tmin, pmax=double.NegativeInfinity, wind=0;
            foreach (int i in ventQualityRoom)
            {
                double p=engine.StoredPressureAt(i), t=engine.GetTemperature(i), u=engine.VelocityX.Read[i], v=engine.VelocityZ.Read[i];
                SmokeNeed(engine.ObstacleMask[i]>0f && new[]{p,t,u,v}.All(double.IsFinite),"Invalid Room B field.");
                tmin=Math.Min(tmin,t); pmin=Math.Min(pmin,p); pmax=Math.Max(pmax,p); wind=Math.Max(wind,Math.Sqrt(u*u+v*v));
            }
            double q=net.GrilleQ[g];
            SmokeNeed(double.IsFinite(q) && Math.Abs(q)<=1000 && Math.Max(Math.Abs(pmin),Math.Abs(pmax))<=20000 && wind<=50,
                "Historical vent provisional flow/pressure/wind abort guard.");
            bool open=engine.ObstacleMask[ventQualityCell]>0f;
            if (recovery != null) SmokeNeed(open == (ServedLimit(ventQualityCell,true)>0f), "Published vent mask differs from served command.");
            File.AppendAllText(VentQualityPath,FormattableString.Invariant($"{cut}\t{(cut==0?0:recovery?.Committed ?? lastSynchronizedSimulationTick)}\t{lastSimulationLaunchTick}\t{CurrentGameTick}\t{(cut==0?0:lastCompletedSimulationElapsedGameTicks)}\t{(recovery==null?"Legacy":boundedMapKind.ToString())}\t{engine.LastIndependentSchedule}\t{recovery?.Inputs.Count ?? 0}\t{(ventQualityComp.IsOpen?1:0)}\t{(open?1:0)}\t{ventQualityPort}\t{net.Grilles[g].Id}\t{net.Fans[0].Id}\t{ventQualityRoom.Length}\t{q:R}\t{tmin:R}\t{wind:R}\t{pmin:R}\t{pmax:R}\n"));
        }
        private void VentQualityRecord()
        {
            try
            {
                bool general=GeneralSmokeBootstrap.Leg==2;
                SmokeNeed(regressionLastCycleSucceeded && !gasManager.HasPendingDuctGas &&
                    (general ? recovery!=null && boundedMapKind==AffineCycleAdmission.MapKind.GeneralDuct &&
                        boundedMapGraph==ductNetwork && engine.LastIndependentSchedule==DynamicGuardedSolve.NumericalSchedule.BoundedInterior :
                        recovery==null && boundedMapGraph==null && LocalAtmosphereEngine.ExperimentalDuctMode==ExperimentalDuctSolverMode.Legacy),
                    "Historical vent owner or completion receipt differs.");
                VentQualityRow(++qualityCuts);
                if (qualityCuts==(general?150:40))
                {
                    SmokeNeed(ventQualityOpened && ventQualityClosed, "Missing historical vent edits.");
                    SmokeFinish();
                }
            }
            catch (Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); }
        }
        // Quarantine returns before the normal smoke update and pauses game ticks.
        private void ReportGeneralSmokeFailure()
        {
            if (!GeneralSmokeBootstrap.Loaded || smokeFailed || smokeStage == 99 ||
                Current.ProgramState != ProgramState.Playing || Find.CurrentMap != map ||
                ordinaryCycleFailure == null) return;
            smokeFailed = true;
            GeneralSmokeBootstrap.Fail(ordinaryCycleFailure);
        }

        private void GeneralSmokeUpdate()
        {
            if (!GeneralSmokeBootstrap.Loaded || smokeFailed || smokeStage == 99 || Current.ProgramState != ProgramState.Playing || Find.CurrentMap != map) return;
            try
            {
                SmokeNeed(Find.Maps.Count == 1 && ordinaryCycleFailure == null && regressionOwner == null && regressionRun == null, "Invalid smoke map owner.");
                if (recoveryLoadPending || engine == null) return;
                if (GeneralSmokeBootstrap.Topology) { TopologyUpdate(); return; }
                if (GeneralSmokeBootstrap.Quality) { GeneralQualityUpdate(); return; }
                if (smokeStage == 0)
                {
                    SmokeNeed(AtmosphereOverhaulSettings.SimulationIntervalTicks == PartialInterval &&
                        !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling, "Unsupported smoke clock.");
                    SmokeNeed(GeneralSmokeBootstrap.Leg == 1 ? recovery == null : recovery != null && boundedMapKind == AffineCycleAdmission.MapKind.GeneralDuct,
                        "Wrong fresh/restored smoke owner.");
                    smokeBaseline = recovery?.Committed ?? -1;
                    smokeStage = GeneralSmokeBootstrap.Leg == 1 ? 1 : 6;
                    SmokeMark("loaded");
                    Find.TickManager.CurTimeSpeed = TimeSpeed.Normal;
                    return;
                }
                if (smokeStage == 1) return;
                SmokeNeed(recovery != null && boundedMapKind == AffineCycleAdmission.MapKind.GeneralDuct,"General activation/load not published.");
                if (smokeStage == 2)
                {
                    smokeStage=3; SmokeMark("activated");
                    SmokeNeed(recovery.Committed >= smokeStart-PartialInterval &&
                        (recovery.Committed-(smokeStart-PartialInterval))%PartialInterval==0 && boundedMapGraph==ductNetwork,
                        "Fresh smoke owner or origin changed.");
                    File.WriteAllText(Path.Combine(GeneralSmokeBootstrap.Root,"smoke-activated-1.txt"),
                        map.uniqueID+"\n"+smokeStart+"\n"+(smokeStart-PartialInterval)+"\n"+boundedMapKind+"\n");
                }
                if (smokeStage == 3 && recovery.Committed-smokeStart >= 40*PartialInterval)
                {
                    SmokeSave("G17-01-active");
                    smokeBaseline = recovery.Committed;
                    var fan = ductFanComps.First();
                    var grille = ductGrilleComps.First(g=>g.Props.floor && g.EffectiveOpening > 0f);
                    smokeFanId = fan.parent.thingIDNumber; smokeGrilleId = grille.parent.thingIDNumber;
                    var old = ductNetwork.Fans.Single(f=>f.Id==smokeFanId); smokeDirX=old.DirX; smokeDirZ=old.DirZ;
                    // Exercise the same method as the actual rotation Gizmo.
                    var rotate = AccessTools.Method(typeof(CompDuctFan),"Rotate",new[]{typeof(bool)});
                    SmokeNeed(rotate != null,"Fan rotation entry missing.");
                    rotate.Invoke(fan,new object[]{true});
                    grille.SetRegressionOpening(false);
                    SmokeMark("rotate-close"); smokeStage=4;
                    Find.TickManager.CurTimeSpeed=TimeSpeed.Normal;
                }
                else if (smokeStage == 4 && recovery.Committed-smokeBaseline >= 10*PartialInterval && !recoveryConnectionDirty)
                {
                    var f=ductNetwork.Fans.Single(x=>x.Id==smokeFanId);
                    int g=Array.FindIndex(ductNetwork.Grilles,x=>x.Id==smokeGrilleId);
                    SmokeNeed((f.DirX!=smokeDirX || f.DirZ!=smokeDirZ) && g>=0 && ductNetwork.GrilleOpening[g]==0f,"Rotation or closed command not applied.");
                    SmokeMark("closed-observed");
                    ductGrilleComps.Single(x=>x.parent.thingIDNumber==smokeGrilleId).SetRegressionOpening(true);
                    SmokeMark("reopen"); smokeStage=5;
                }
                else if (smokeStage == 5 && recovery.Committed-smokeBaseline >= 40*PartialInterval && !recoveryConnectionDirty)
                {
                    int g=Array.FindIndex(ductNetwork.Grilles,x=>x.Id==smokeGrilleId);
                    SmokeNeed(g>=0 && ductNetwork.GrilleOpening[g]==1f,"Reopened command not applied.");
                    SmokeMark("reopened-observed"); SmokeSave("G17-02-edited"); SmokeFinish();
                }
                else if (smokeStage == 6 && recovery.Committed-smokeBaseline >= 40*PartialInterval)
                {
                    SmokeSave("G17-03-reloaded"); SmokeFinish();
                }
            }
            catch (Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); }
        }
    }
}
#endif
