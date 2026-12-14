using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Linq;
using System.Security.Cryptography;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Buildings;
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
        // Instance-local, assigned only after isolated replay startup checks.
        private int regressionJacobiSweeps;
        private string fixtureScenario = "Default";
        private bool FixtureInactive { get { return fixtureScenario == "R09"; } }
        private bool FixtureSky { get { return fixtureScenario == "R11Sky" || fixtureScenario == "R11Open"; } }
        private bool FixtureOpen { get { return fixtureScenario == "R11Open"; } }
        private bool ExtendedStoppedReplay => autoFixture?.Name=="B" && autoFixture.GeometryVersion==4 &&
            !autoFixture.IndependentLayout && B07bRequest("MEASURE")=="150" &&
            B07bRequest("B10_POWERED_SERVICE")=="StoppedFan" && B07bRequest("B10_MAP_OWNER")=="StoppedFan" &&
            B07bRequest("B10_FRAME_CLOCK")=="ElapsedVent" && B07bRequest("B10_SPEED")=="" &&
            B07bRequest("B10_MIC_TIMING")=="" && B07bRequest("B10_MIC_INTERVAL")=="";
        private bool StagedFanReplay => autoFixture?.Name=="B" && !autoFixture.IndependentLayout &&
            B07bRequest("B10_MAP_OWNER")=="StagedFan" && B07bRequest("FAN_SCHEDULE")=="0:0,50:10,100:50,150:100,250:0" &&
            (B07bRequest("B10_MIC_INTERVAL")=="" || B07bRequest("B10_MIC_INTERVAL")=="1") &&
            B07bRequest("B10_MIC_TIMING")=="" && B07bRequest("B10_FRAME_CLOCK")=="" && B07bRequest("B10_DELIVERY")=="" &&
            B07bRequest("VENT_SCHEDULE")=="0:0" && B07bRequest("DOOR_SCHEDULE")=="0:0" &&
            B07bRequest("GRILLE_PORT")=="insideA" && B07bRequest("GRILLE_SCHEDULE")=="0:1" &&
            B07bRequest("DUCT_SCHEDULE")=="0:1";
        private bool CoastDeliveryCapture => B07bRequest("B10_DELIVERY") == "CoastCheckpoint" &&
            B07bRequest("B10_SAVE") == "Capture" && B07bRequest("B10_RESUME") == "";
        private bool CoastReplay
        {
            get
            {
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                return B07bRequest("B10_FRAME_CLOCK") == "Coast" && autoFixture?.IndependentLayout == true &&
                    B07bRequest("B10_SCHEDULE") == InteriorReplaySchedule &&
                    (B07bRequest("B10_DELIVERY") == "" || B07bRequest("B10_DELIVERY") == "CoastBridge" || CoastDeliveryCapture) &&
                    B07bRequest("FAN_SCHEDULE") == "0:0,8:100,40:0" && B07bRequest("VENT_SCHEDULE") == "0:0" &&
                    B07bRequest("DOOR_SCHEDULE") == "0:0" && B07bRequest("GRILLE_PORT") == "insideA" &&
                    B07bRequest("GRILLE_SCHEDULE") == "0:1,16:0,32:1" && B07bRequest("DUCT_SCHEDULE") == "0:1" &&
                    string.Equals(B07bRequest("BASE_SHA256"),
                        "40DD11459A9A81966D7E90536EFF1A004F70EA6559FC825F82BF5FEBF92A8FA9", StringComparison.OrdinalIgnoreCase);
#else
                return false;
#endif
            }
        }

        private bool HeldCoastReplay => CoastReplay && B07bRequest("B10_MIC_INTERVAL") == "1" &&
            B07bRequest("B10_MAP_OWNER") == "EndpointFan" && (B07bRequest("B10_SAVE") == "" || CoastDeliveryCapture) &&
            B07bRequest("B10_SPEED") == "" && B07bRequest("B10_PAUSE") == "" &&
            B07bRequest("B10_MIC_TIMING") == "" && B07bRequest("B10_CYCLE_FAULT") == "OrdinaryDirectFan";

        private bool BoundedR01Replay => fixtureScenario == "R10" && autoFixture?.Name == "C"
            && (autoFixture.DuctPressurePa == 600 || autoFixture.DuctPressurePa == 1600 || autoFixture.DuctPressurePa == 4000)
            && autoFixture.LobePressureDifferencePa == 200 && B07bRequest("B10_MAP_OWNER") == ""
            && B07bRequest("B10_MATCHED_R10") == "" && B07bRequest("B10_FRAME_CLOCK") == ""
            && B07bRequest("B10_PAUSE") == "" && B07bRequest("B10_SAVE") == ""
            && B07bRequest("BASE_SHA256").Equals(
                "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D", StringComparison.OrdinalIgnoreCase)
            && BoundedAccountingRequest;

        private bool BoundedMatchedReplay => fixtureScenario == "R10" && autoFixture?.Name == "C"
            && autoFixture.DuctPressurePa == 200 && autoFixture.LobePressureDifferencePa == 200
            && B07bRequest("B10_MATCHED_R10") == "1" && B07bRequest("B10_FRAME_CLOCK") == ""
            && B07bRequest("B10_PAUSE") == "" && B07bRequest("B10_SAVE") == ""
            && B07bRequest("BASE_SHA256").Equals(
                "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D", StringComparison.OrdinalIgnoreCase)
            && BoundedAccountingRequest;

        private bool BoundedOpenReplay => FixtureNoCoarse && B07bRequest("B10_MATCHED_R10") == "" && BoundedAccountingRequest;

        private bool BoundedR02Replay => autoFixture?.PassiveV1 == true && (autoFixture.Name == "B2" || autoFixture.Name == "B")
            && fixtureScenario == "Default" && autoFixture.DuctPressurePa == 200 && autoFixture.LobePressureDifferencePa == 200
            && B07bRequest("B10_MATCHED_R10") == "" && B07bRequest("B10_FRAME_CLOCK") == ""
            && B07bRequest("B10_PAUSE") == "" && B07bRequest("B10_SAVE") == ""
            && B07bRequest("B07B_ACCOUNTING") == "Off" && BoundedPassiveRequest;

        private bool BoundedAccountingRequest => B07bRequest("B07B_ACCOUNTING") == "SelectedOrdinaryV1" && BoundedPassiveRequest;

        private bool BoundedPassiveRequest
        {
            get
            {
#if AO_B10_BOUNDED
                return B07bRequest("B10_SCHEDULE") == InteriorReplaySchedule
                    && B07bRequest("B06_PROJECTION") == "" && B07bRequest("B10_CYCLE_FAULT") == "OrdinaryDirect"
                    && B07bRequest("B10_IMMEDIATE_FAULT") == ""
                    && B07bRequest("B10_SPEED") == "" && B07bRequest("B10_PORT_FLOOR") == ""
                    && B07bRequest("B10_COMPLETED_MIST") == ""
                    && B07bRequest("B10_MIC_INTERVAL") == "" && B07bRequest("B10_MIC_TIMING") == ""
                    && B07bRequest("B10_DELIVERY") == "";
#else
                return false;
#endif
            }
        }
        private bool FixtureNoCoarse { get { return fixtureScenario == "R10OpenPassive"; } }
        private bool FixtureRealJet { get { return fixtureScenario == "R12Jet"; } }
        private bool FixtureNozzle { get { return !FixtureRealJet && fixtureScenario.StartsWith("R12", StringComparison.Ordinal); } }
        private Thing fixtureRealJet;
        private readonly List<string> fixtureJetWindowRows = new List<string>(), fixtureJetSourceRows = new List<string>();
        private readonly List<string> fixtureJetSyncThermalRows = new List<string>();
        private readonly List<string> fixtureScenarioRows = new List<string>(), fixtureThermoRows = new List<string>();
        private IntVec3 fixtureOrigin;
        private readonly List<string> fixtureRows = new List<string>();
        private readonly List<string> fixtureFlowRows = new List<string>();
        private readonly List<string> fixtureFanRows = new List<string>();
        private RegressionFanSchedule fixtureFanSchedule;
        private DuctNetwork fixtureFanNetwork;
        private int fixtureFanCommand;
        private RegressionVentSchedule fixtureVentSchedule;
        private bool fixtureVentOpen;
        private RegressionVentSchedule fixtureDoorSchedule, fixtureGrilleSchedule, fixtureDuctSchedule;
        private bool fixtureDoorOpen, fixtureGrilleOpen = true, fixtureDuctConnected = true;
        private string fixtureGrillePort;
        private readonly List<string> fixtureTopologyRows = new List<string>();
        private readonly List<string> fixtureVentRows = new List<string>();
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
                UnityEngine.Application.runInBackground = true;
                File.WriteAllText(Path.Combine(root, "background-confirmed.txt"),
                    UnityEngine.Application.runInBackground ? "true" : "false", Encoding.UTF8);
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                if (B07bRequest("B10_SAVE") == "Restore")
                {
                    RestoreDeliveryCheckpoint(root);
                    return; // No fixture initialization or seeding. Only explicit Resume may advance.
                }
#endif
                CompleteFinishedPatchSimulation(); CompleteFinishedSimulation();
                gasManager.CompleteScheduledBatchIfReady();
                gasManager.ApplyPendingDuctGasIfIdle();
                if (gasManager.HasPendingDuctGas) throw new InvalidOperationException("Duct gas batch is still pending.");
                if (simulationTask != null || patchSimulationTask != null) throw new InvalidOperationException("Simulation task remains pending.");
                string jacobiRequest = Environment.GetEnvironmentVariable("AO_REGRESSION_JACOBI_SWEEPS");
                if (!string.IsNullOrEmpty(jacobiRequest) && jacobiRequest != "0")
                {
                    int sweeps = ReadRegressionInt("AO_REGRESSION_JACOBI_SWEEPS", 1, 64);
                    int cycles = ReadRegressionInt("AO_REGRESSION_MEASURE", 1, 40);
                    bool guardedPort = Environment.GetEnvironmentVariable("AO_REGRESSION_GUARDED_PORT") == "1";
                    bool dynamicPort = Environment.GetEnvironmentVariable("AO_REGRESSION_DYNAMIC_PORT") == "1";
                    if (dynamicPort && (guardedPort || Environment.GetEnvironmentVariable("AO_REGRESSION_B03B_LIVE") != "1"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_FIXTURE") != "C"))
                        throw new InvalidOperationException("Unsupported dynamic Jacobi request.");
                    if (!replay || Environment.GetEnvironmentVariable("AO_REGRESSION_OPERATION") != "run"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_SCENARIO") != "Default"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_PROFILE") != "Off"
                        || ((guardedPort || dynamicPort) ? Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") != "0"
                            || Environment.GetEnvironmentVariable("AO_REGRESSION_SOLVER") != "RhsOnly"
                            || (Environment.GetEnvironmentVariable("AO_REGRESSION_FIXTURE") != "C"
                                && (Environment.GetEnvironmentVariable("AO_REGRESSION_FIXTURE") != "B"
                                    || (Environment.GetEnvironmentVariable("AO_REGRESSION_STIFFNESS_DIVISOR") != "1"
                                        && Environment.GetEnvironmentVariable("AO_REGRESSION_STIFFNESS_DIVISOR") != "128")))
                            || cycles != 1 || sweeps != 23
                            : Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") != "1"
                            || Environment.GetEnvironmentVariable("AO_REGRESSION_SOLVER") == "RhsOnly")
                        || sweeps % 8 == 0 || cycles * ((sweeps + 7) / 8) > 120)
                        throw new InvalidOperationException("Unsupported Jacobi regression request.");
                    regressionJacobiSweeps = sweeps;
                }
                EnsureEngine(); RefreshRuntimeSettings();
                if (settings.CompressiblePressure <= 0f || temporalPatchManager.Active || temporalPatchManager.UseGlobalSubcycling
                    || LocalAtmosphereEngine.DiagnoseCompressibleSolve)
                    throw new InvalidOperationException("Unsupported tuning: requires compressible pressure, no temporal patches, no legacy residual diagnostic.");
                ExperimentalDuctSolverMode solver;
                LocalAtmosphereProfileMode profile;
                if (!Enum.TryParse(Environment.GetEnvironmentVariable("AO_REGRESSION_SOLVER"), out solver) || !Enum.IsDefined(typeof(ExperimentalDuctSolverMode), solver)
                    || !Enum.TryParse(Environment.GetEnvironmentVariable("AO_REGRESSION_PROFILE"), out profile) || !Enum.IsDefined(typeof(LocalAtmosphereProfileMode), profile))
                    throw new InvalidOperationException("Invalid regression solver/profile.");
                int warmup = ReadRegressionInt("AO_REGRESSION_WARMUP", 0, 5000);
                int measure = ReadRegressionInt("AO_REGRESSION_MEASURE", 1, profile == LocalAtmosphereProfileMode.Off ? 600 : 5000);
                if (profile == LocalAtmosphereProfileMode.Off && warmup != 0) throw new InvalidOperationException("Numerical fixture requires zero warm-up after seeding.");
                string passiveV1Request = Environment.GetEnvironmentVariable("AO_R02_V1");
                bool passiveV1 = passiveV1Request == "1";
                if (!string.IsNullOrEmpty(passiveV1Request) && !passiveV1)
                    throw new InvalidOperationException("AO_R02_V1 accepts only the explicit value 1.");
                autoFixture = new RegressionFixture(Environment.GetEnvironmentVariable("AO_REGRESSION_FIXTURE"),
                    ReadRegressionInt("AO_REGRESSION_ROOM_WIDTH", 3, 30), ReadRegressionInt("AO_REGRESSION_ROOM_HEIGHT", 3, 30),
                    ReadRegressionInt("AO_REGRESSION_CORRIDOR_LENGTH", 1, 30), ReadRegressionInt("AO_REGRESSION_CORRIDOR_WIDTH", 1, 28),
                    ReadRegressionInt("AO_REGRESSION_DUCT_PRESSURE_PA", 1, 4000), ReadRegressionInt("AO_REGRESSION_LOBE_PRESSURE_DIFFERENCE_PA", 1, 4000), passiveV1);
                string operation = Environment.GetEnvironmentVariable("AO_REGRESSION_OPERATION");
                bool preparing = operation == "prepare";
                bool preparedReplay = operation == "run";
                if (passiveV1 && (!preparedReplay || !replay || (autoFixture.Name != "B2" && autoFixture.Name != "B")))
                    throw new InvalidOperationException("Historical passive-v1 geometry requires an isolated prepared B2/B replay.");
                int stiffnessDivisor = 1;
                string stiffnessRequest = Environment.GetEnvironmentVariable("AO_REGRESSION_STIFFNESS_DIVISOR");
                if (!string.IsNullOrEmpty(stiffnessRequest) && stiffnessRequest != "0")
                {
                    stiffnessDivisor = ReadRegressionInt("AO_REGRESSION_STIFFNESS_DIVISOR", 1, 1024);
                    if (!preparedReplay || !replay || !autoFixture.MultiDuctRoom || regressionJacobiSweeps != 23
                        || measure != 1 || warmup != 0
                        || ReadRegressionInt("AO_REGRESSION_DUCT_PRESSURE_PA", 1, 4000) != 1
                        || ReadRegressionInt("AO_REGRESSION_LOBE_PRESSURE_DIFFERENCE_PA", 1, 4000) != 1
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_FAN_SCHEDULE") != "0:0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_VENT_SCHEDULE") != "0:0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_DOOR_SCHEDULE") != "0:0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_GRILLE_SCHEDULE") != "0:1"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_DUCT_SCHEDULE") != "0:1")
                        throw new InvalidOperationException("Unsupported isolated stiffness experiment.");
                }
                fixtureScenario = Environment.GetEnvironmentVariable("AO_REGRESSION_SCENARIO") ?? "Default";
                if (autoFixture.IndependentLayout)
                {
#if AO_B10_BOUNDED
                    ValidateIndependentFixtureRequest(operation, replay, profile, warmup, stiffnessDivisor);
#else
                    throw new InvalidOperationException("BIndependent requires the BoundedInterior build.");
#endif
                }
                var b05 = B05RegressionRequest;
                bool b05Zero = b05.IsZero;
                bool b05Positive = b05.IsSource;
                bool b05Jet = b05.IsJet;
                bool b09HighSeed = b05.IsHighSeedDetached;
                bool b08Admission = b05.IsAdmission;
                bool b09HighSeedTracer = b05.IsHighSeedTracer;
                bool b09Record = b05.IsRecordEnvelope;
                bool b09Tracer = b05.Tracer;
                bool b09Repeat = b05.Repeat;
                if (b09Repeat && (!b09HighSeedTracer || !b09Tracer)) throw new InvalidOperationException("Repeat tracer scope.");
                if ((b09Tracer && !b09Record) || (b09HighSeedTracer && !b09Tracer)) throw new InvalidOperationException("Tracer requires record-envelope protocol.");
                bool b08Transport = b05.IsTransport;
                bool b06R10 = b05.IsR10;
                bool b05Affine = b05.IsAffine;
                string b05JetFault = Environment.GetEnvironmentVariable("AO_REGRESSION_B05_JET_FAULT");
                if (!string.IsNullOrEmpty(b05JetFault) && (!b05Jet || !FixtureRealJet
                    || (b05JetFault!="AfterUpdate" && b05JetFault!="AfterRecord")))
                    throw new InvalidOperationException("Unsupported isolated B05 jet fault.");
                if (b05.Kind == AffineRegressionProtocol.Unknown)
                    throw new InvalidOperationException("Unknown B05 affine protocol.");
                if (b05Affine && (!preparedReplay || autoFixture.Name != "C" || !(b06R10 ? fixtureScenario=="R10" : b05Jet ? FixtureRealJet : b05Zero ? fixtureScenario=="R12Zero" : b05Positive ? fixtureScenario=="R12Inlet" || fixtureScenario=="R12Outlet" : FixtureSky)
                    || solver != ExperimentalDuctSolverMode.RhsOnly || profile != LocalAtmosphereProfileMode.Off
                    || warmup != 0 || measure != (b09Tracer && !b09Repeat ? 1 : 40) || Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") != "0"))
                    throw new InvalidOperationException("Unsupported isolated B05 affine boundary trial.");
                if ((b08Admission || b08Transport) && (!replay || autoFixture.DuctPressurePa != ((b09HighSeed || b09HighSeedTracer) ? 4000 : b09Record ? 1600 : 600) || autoFixture.LobePressureDifferencePa != 200
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_B07B_PACING") != (b08Transport ? "PreTickV1" : "Off")
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_B07B_ACCOUNTING") != (b09Record ? "SelectedV1" : "Off")
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_B07_TIMING") != "Off"
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_B06_AGGREGATE_OVERFLOW") != "0"
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_TEMPORAL_PROBE") != "0"))
                    throw new InvalidOperationException("Unsupported isolated R01 admission witness.");
                bool directJet = B07bRequest("B10_CYCLE_FAULT") == "OrdinaryDirectJet" && FixtureRealJet
                    && b05.Kind == AffineRegressionProtocol.None && !b05.Tracer && !b05.Repeat;
                if (FixtureRealJet)
                {
                    if (!preparedReplay || !replay || autoFixture.Name != "C" || (b05Affine && !b05Jet)
                        || solver != (b05Jet || directJet ? ExperimentalDuctSolverMode.RhsOnly : ExperimentalDuctSolverMode.Legacy) || profile != LocalAtmosphereProfileMode.Off
                        || warmup != 0 || measure != 40 || autoFixture.RoomWidth != 12 || autoFixture.RoomHeight != 12
                        || autoFixture.CorridorLength != 9 || autoFixture.CorridorWidth != 1
                        || autoFixture.DuctPressurePa != 200 || autoFixture.LobePressureDifferencePa != 200
                        || regressionJacobiSweeps != 0 || stiffnessDivisor != 1
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_NATIVE_PROBE") != "None"
                        || !string.Equals(Environment.GetEnvironmentVariable("AO_REGRESSION_BASE_SHA256"),
                            "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D", StringComparison.OrdinalIgnoreCase))
                        throw new InvalidOperationException("Real jet requires exact C v1 Legacy or v4-jet SOR24 window.");
                    foreach (string flag in new[] { "MATRIX_TRACE", "FROZEN_PRESSURE", "FROZEN_COUPLED", "FROZEN_POST_SMOOTH", "FROZEN_TERMINAL_PROJECTION", "ATMOSPHERIC_CORRECTION", "VENT_TRANSITION", "MULTI_AGGREGATE", "TEMPORAL_PROBE", "E4_TIMING", "C_BASE_SWEEP", "GUARDED_PORT", "B03B_OBSERVE", "B03B_MANUFACTURED", "B03B_LIVE", "B03B_TRANSPORT", "B03B_WEIGHTED_JACOBI", "DYNAMIC_PORT" })
                        if (Environment.GetEnvironmentVariable("AO_REGRESSION_"+flag) != "0")
                            throw new InvalidOperationException("Conflicting real jet control flag: "+flag);
                    foreach (string flag in new[] { "B04_AFFINE", "B04_ARM", "B04_FAULT", "B04_CONTROL_ROWS", "B05_CONTROL_ROWS" })
                        if (!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_REGRESSION_"+flag)))
                            throw new InvalidOperationException("Conflicting real jet control protocol: "+flag);
                }
                // Only a provisional bootstrap classification. The full replay,
                // conflict and idle-owner authorization runs in B07bPreparePacing.
                bool b10Direct = ((B07bRequest("B10_CYCLE_FAULT") == "OrdinaryDirect" && (fixtureScenario == "R10" || FixtureInactive || FixtureNoCoarse || BoundedR02Replay))
                    || (B07bRequest("B10_CYCLE_FAULT") == "OrdinaryDirectSky" && FixtureSky) || directJet) && solver == ExperimentalDuctSolverMode.RhsOnly
                    && b05.Kind == AffineRegressionProtocol.None && !b05.Tracer && !b05.Repeat;
                string b10Schedule = B07bRequest("B10_SCHEDULE");
#if !AO_B10_GMRES
                if (b10Schedule == "ImmediateGmres")
                    throw new InvalidOperationException("ImmediateGmres is unavailable in this build.");
#endif
#if AO_B10_BOUNDED
                if (b10Schedule == "BoundedInterior" && B07bRequest("B06_PROJECTION") != "" && (!replay || !preparedReplay || autoFixture.Name != "C"
                    || B07bRequest("B06_PROJECTION") != "v1" || B07bRequest("MATRIX_TRACE") != "0"
                    || !string.Equals(B07bRequest("BASE_SHA256"), "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D", StringComparison.OrdinalIgnoreCase)))
                    throw new InvalidOperationException("BoundedInterior requires the pinned isolated C projection.");
#else
                if (b10Schedule == "BoundedInterior")
                    throw new InvalidOperationException("BoundedInterior is unavailable in this build.");
#endif
#if !AO_B10_INTERIOR || AO_B10_BOUNDED
                if (b10Schedule == "InteriorMic")
                    throw new InvalidOperationException("InteriorMic is unavailable in this build.");
#endif
#if AO_B10_INTERIOR
                bool boundedPowerRequest=false, boundedSplitRequest=false;
#if AO_B10_BOUNDED
                boundedSplitRequest=IsBoundedSplitReplay();
                boundedPowerRequest=B07bRequest("FAN_SCHEDULE")=="0:100" && B07bRequest("VENT_SCHEDULE")=="0:0"
                    && B07bRequest("B10_MIC_INTERVAL")=="" && B07bRequest("B10_MIC_TIMING")==""
                    && ((B07bRequest("DOOR_SCHEDULE")=="0:0,10:1,30:0" && B07bRequest("GRILLE_PORT")=="insideA"
                        && B07bRequest("GRILLE_SCHEDULE")=="0:1")
                        || (B07bRequest("DOOR_SCHEDULE")=="0:0" && B07bRequest("GRILLE_SCHEDULE")=="0:1,10:0,30:1"
                            && (B07bRequest("GRILLE_PORT")=="insideA" || B07bRequest("GRILLE_PORT")=="outside")));
#endif
                if ((BoundedMatchedReplay || BoundedR01Replay) && (!preparedReplay || !replay || !b10Direct ||
                    solver != ExperimentalDuctSolverMode.RhsOnly || profile != LocalAtmosphereProfileMode.Off ||
                    warmup != 0 || measure != 40 || regressionJacobiSweeps != 0 || stiffnessDivisor != 1 ||
                    B07bRequest("MATRIX_TRACE") != "0" || B07bRequest("B07B_PACING") != "Off"))
                    throw new InvalidOperationException("Invalid bounded R10 or R01 replay.");
                if (BoundedR02Replay && (!preparedReplay || !replay || !b10Direct ||
                    solver != ExperimentalDuctSolverMode.RhsOnly || profile != LocalAtmosphereProfileMode.Off ||
                    warmup != 0 || measure != 100 || regressionJacobiSweeps != 0 || stiffnessDivisor != 1 ||
                    B07bRequest("MATRIX_TRACE") != "0" || B07bRequest("B07B_PACING") != "Off"))
                    throw new InvalidOperationException("Invalid bounded R02 replay.");
                if (!BoundedR01Replay && !BoundedR02Replay && !BoundedMatchedReplay && !BoundedOpenReplay && b10Schedule == InteriorReplaySchedule && B07bRequest("B06_PROJECTION") == "" && (!preparedReplay || !replay
                    || (autoFixture.Name != "B" && !autoFixture.IndependentLayout) || !autoFixture.Partitioned
                    || fixtureScenario != "Default" || solver != ExperimentalDuctSolverMode.RhsOnly || profile != LocalAtmosphereProfileMode.Off
                    || warmup != 0 || measure != (StagedFanReplay ? 350 : CoastReplay || ExtendedStoppedReplay ? 150 : 40) || autoFixture.DuctPressurePa != 200 || autoFixture.LobePressureDifferencePa != 200
                    || B07bRequest("B10_CYCLE_FAULT") != "OrdinaryDirectFan" || B07bRequest("B10_IMMEDIATE_FAULT") != ""
                    || (B07bRequest("B10_SPEED") != "" && !FasterVentClock) || B07bRequest("B10_PORT_FLOOR") != "" || B07bRequest("B10_COMPLETED_MIST") != ""
                    || B07bRequest("B10_MATCHED_R10") != "" || B07bRequest("B07B_PACING") != "Off"
                    || B07bRequest("B07B_ACCOUNTING") != "Off" || B07bRequest("MATRIX_TRACE") != "0"
                    || (!CoastReplay && !StagedFanReplay && !boundedSplitRequest && ((!boundedPowerRequest && (B07bRequest("FAN_SCHEDULE") != "0:0" || B07bRequest("VENT_SCHEDULE") != "0:0,10:1,30:0"
                        || B07bRequest("DOOR_SCHEDULE") != "0:0" || B07bRequest("GRILLE_PORT") != "insideA"
                        || B07bRequest("GRILLE_SCHEDULE") != "0:1")) || B07bRequest("DUCT_SCHEDULE") != "0:1"))
                    || (!autoFixture.IndependentLayout && !string.Equals(B07bRequest("BASE_SHA256"),
                        "989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD", StringComparison.OrdinalIgnoreCase))))
                    throw new InvalidOperationException("Interior replay requires an authenticated partitioned fixture and schedule.");
#endif
                if (!new[] { "Default", "R09", "R10", "R10OpenPassive", "R11Sky", "R11Open", "R12Inlet", "R12Outlet", "R12Zero", "R12Jet" }.Contains(fixtureScenario)
                    || (fixtureScenario != "Default" && (!preparedReplay || autoFixture.Name != "C" || (solver == ExperimentalDuctSolverMode.RhsOnly && !b05Affine && !b10Direct))))
                    throw new InvalidOperationException("Advanced scenarios require a prepared C replay and Legacy or CoupledCoarse.");
                if (FixtureNoCoarse && (!b10Direct || !preparedReplay || !replay || autoFixture.Name != "C"
                    || !((autoFixture.DuctPressurePa == 200 && autoFixture.LobePressureDifferencePa == 200)
                        || (autoFixture.DuctPressurePa == 20 && autoFixture.LobePressureDifferencePa == 20))
                    || profile != LocalAtmosphereProfileMode.Off || warmup != 0 || measure != 40
                    || regressionJacobiSweeps != 0 || B07bRequest("MATRIX_TRACE") != "0"
                    || B07bRequest("B07B_PACING") != "Off"
                    || (B07bRequest("B07B_ACCOUNTING") != "Off" && !BoundedOpenReplay && !(B07bRequest("B07B_ACCOUNTING") == "SelectedOrdinaryV1"
                        && B07bRequest("B10_SCHEDULE") == "ImmediateGmres" && B07bRequest("B10_IMMEDIATE_FAULT") == ""))
                    || !string.Equals(B07bRequest("BASE_SHA256"), "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D", StringComparison.OrdinalIgnoreCase)))
                    throw new InvalidOperationException("Open passive fixture requires exact isolated ordinary C v1 replay.");
                if (fixtureScenario != "Default" && !FixtureInactive && !b05Affine && !b10Direct && !FixtureRealJet && (profile != LocalAtmosphereProfileMode.Off || Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") != "1" || measure > 40))
                    throw new InvalidOperationException("R10–R12 require Profile Off, MatrixTrace and at most 40 cycles.");
                if (FixtureInactive && Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") == "1")
                    throw new InvalidOperationException("R09 uses dispatch evidence, not matrix trace.");
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_PRESSURE") == "1"
                    && (!preparedReplay || !replay || autoFixture.Name != "C" || fixtureScenario != "Default"
                        || profile != LocalAtmosphereProfileMode.Off || warmup != 0 || measure != 1
                        || regressionJacobiSweeps != 0 || stiffnessDivisor != 1
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") != "0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_TEMPORAL_PROBE") != "0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_NATIVE_PROBE") != "None"))
                    throw new InvalidOperationException("Unsupported isolated frozen pressure request.");
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_COUPLED") == "1"
                    && (Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_PRESSURE") != "1"
                        || solver != ExperimentalDuctSolverMode.CoupledCoarse
                        || autoFixture.RoomWidth != 12 || autoFixture.RoomHeight != 12
                        || autoFixture.CorridorLength != 9 || autoFixture.CorridorWidth != 1))
                    throw new InvalidOperationException("FrozenCoupled requires the default C geometry and CoupledCoarse.");
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_ATMOSPHERIC_CORRECTION") == "1"
                    && Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_COUPLED") != "1"
                    && (!preparedReplay || !replay || solver != ExperimentalDuctSolverMode.CoupledCoarse
                        || profile != LocalAtmosphereProfileMode.Off || warmup != 0 || measure < 1 || measure > 500
                        || stiffnessDivisor != 1
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_PRESSURE") == "1"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_TEMPORAL_PROBE") != "0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_NATIVE_PROBE") != "None"))
                    throw new InvalidOperationException("Unsupported runtime atmospheric correction request.");
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_VENT_TRANSITION") == "1"
                    && (!preparedReplay || !replay || autoFixture.Name != "B" || fixtureScenario != "Default"
                        || profile != LocalAtmosphereProfileMode.Off || warmup != 0 || measure != 40
                        || solver == ExperimentalDuctSolverMode.RhsOnly || regressionJacobiSweeps != 0 || stiffnessDivisor != 1
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_VENT_SCHEDULE") != "0:0,10:1,30:0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_FAN_SCHEDULE") != "0:100"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_DOOR_SCHEDULE") != "0:0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_GRILLE_SCHEDULE") != "0:1"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_DUCT_SCHEDULE") != "0:1"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_TEMPORAL_PROBE") != "0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_NATIVE_PROBE") != "None"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_PRESSURE") == "1"))
                    throw new InvalidOperationException("Unsupported vent transition capture request.");
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_MULTI_AGGREGATE") == "1")
                {
                    bool trace = Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") == "1";
                    if (!preparedReplay || !replay || solver != ExperimentalDuctSolverMode.CoupledCoarse
                        || (autoFixture.Name != "A" && autoFixture.Name != "B" && autoFixture.Name != "C")
                        || profile != LocalAtmosphereProfileMode.Off || warmup != 0 || measure > 500
                        || stiffnessDivisor != 1 || (regressionJacobiSweeps != 0 && regressionJacobiSweeps != 23)
                        || (regressionJacobiSweeps == 23 && (fixtureScenario != "Default" || !trace))
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_ATMOSPHERIC_CORRECTION") != "1"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_PRESSURE") == "1"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_COUPLED") == "1"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_TEMPORAL_PROBE") != "0"
                        || Environment.GetEnvironmentVariable("AO_REGRESSION_NATIVE_PROBE") != "None"
                        || (Environment.GetEnvironmentVariable("AO_REGRESSION_VENT_TRANSITION") == "1"
                            && Environment.GetEnvironmentVariable("AO_REGRESSION_GRILLE_PORT") != "insideA")
                        || (FixtureInactive ? trace || measure > 40 : trace ? measure > 40
                            : autoFixture.Name != "C" || fixtureScenario != "Default" || measure <= 40))
                        throw new InvalidOperationException("Unsupported multi-aggregate basis request.");
                }
                if (autoFixture.MultiDuctRoom && preparedReplay && !autoFixture.PassiveV1)
                {
                    if (profile != LocalAtmosphereProfileMode.Off) throw new InvalidOperationException("Fan schedules currently require numerical windows.");
                    fixtureFanSchedule = RegressionFanSchedule.Parse(Environment.GetEnvironmentVariable("AO_REGRESSION_FAN_SCHEDULE"), measure);
                    if (autoFixture.Partitioned)
                    {
                        fixtureVentSchedule = RegressionVentSchedule.Parse(Environment.GetEnvironmentVariable("AO_REGRESSION_VENT_SCHEDULE"), measure);
                        fixtureDoorSchedule = RegressionVentSchedule.Parse(Environment.GetEnvironmentVariable("AO_REGRESSION_DOOR_SCHEDULE"), measure);
                        fixtureGrilleSchedule = RegressionVentSchedule.Parse(Environment.GetEnvironmentVariable("AO_REGRESSION_GRILLE_SCHEDULE"), measure);
                        fixtureDuctSchedule = RegressionVentSchedule.Parse(Environment.GetEnvironmentVariable("AO_REGRESSION_DUCT_SCHEDULE"), measure);
                        fixtureGrillePort = Environment.GetEnvironmentVariable("AO_REGRESSION_GRILLE_PORT");
                        if (fixtureGrillePort != "insideA" && fixtureGrillePort != "outside") throw new InvalidOperationException("Invalid grille target.");
                        if (fixtureDoorSchedule.OpenAt(0) || !fixtureGrilleSchedule.OpenAt(0) || !fixtureDuctSchedule.OpenAt(0))
                            throw new InvalidOperationException("Start with door closed, grilles open, duct connected.");
                        if (Enumerable.Range(0, measure).Any(i => !fixtureDuctSchedule.OpenAt(i)) &&
                            Enumerable.Range(0, measure).Any(i => fixtureFanSchedule.PercentAt(i) != 0))
                            throw new InvalidOperationException("Duct rebuild control requires fan stopped throughout.");
                    }
                }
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
                // No site search on replay. Advanced scenarios apply declared isolated edits after validating the saved geometry.
                // Verify the saved geometry, identity and byte hash, then apply
                // the requested perturbation only after loading.
                var saved = RegressionFixtureBase.Parse(File.ReadAllText(Path.Combine(root, "fixture-base.txt")), autoFixture);
                if (saved.MapIdentity != baseline || !string.Equals(saved.SaveHash,
                    Environment.GetEnvironmentVariable("AO_REGRESSION_BASE_SHA256"), StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("Prepared fixture identity/hash mismatch.");
                fixtureOrigin = new IntVec3(saved.OriginX, 0, saved.OriginZ);
                B07bNeed(B07bRequest("TEMPORAL_PROBE") != "1"
                    || B07bRequest("B07B_PACING") == "" || B07bRequest("B07B_PACING") == "Off",
                    "temporal probe conflicts with pacing");
                ConfigureNativeProbe(result, solver, profile, warmup, measure);
                EnableRegressionTemporalProbe();
                string b06Protocol = Environment.GetEnvironmentVariable("AO_REGRESSION_B06_PROJECTION");
                if (!string.IsNullOrEmpty(b06Protocol) && (b06Protocol != "v1" || !preparedReplay || !replay))
                    throw new InvalidOperationException("Unsupported isolated B06 projection request.");
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_B03B_LIVE") == "1" || b06Protocol == "v1") B03bLiveArm(autoFixture, result);
                InitializeFixtureAir(autoFixture, false);
                if (b03bLiveOwned) B03bLiveSeedReady();
                WriteFixtureDescription(autoFixture);
                File.WriteAllText(Path.Combine(root, "fixture-replay-confirmed.txt"), saved.ToString(), Encoding.UTF8);
                LocalAtmosphereEngine.ExperimentalDuctMode = solver;
                fixtureRows.Clear(); fixtureFlowRows.Clear(); fixtureFanRows.Clear(); fixtureVentRows.Clear(); fixtureTopologyRows.Clear();
                if (autoFixture.Partitioned) fixtureTopologyRows.Add("cycle,gameTick,doorOpen,roomSealed,roomCells,grillePort,grilleOpen,ductConnected,ductNodes,ductComponents,insideComponent,outsideComponent,insideAComponent,insideBComponent");
                if (autoFixture.Partitioned)
                    fixtureVentRows.Add("cycle,gameTick,commandOpen,actualOpen,portCells,bathroomCells,aggregateCount,speedLimitMps,ventGaugePa,ventWindMps");
                if (autoFixture.MultiDuctRoom)
                {
                    fixtureFanNetwork = ductNetwork;
                    if (fixtureFanNetwork == null) throw new InvalidOperationException("Missing fixture duct network.");
                    fixtureFanNetwork.RegressionImpedanceDivisor = stiffnessDivisor;
                    fixtureFanCommand = 0;
                    fixtureFanRows.Add("cycle,gameTick,commandPercent,sampledSpeed,spinFraction,fanHeadPa,fanFlowM3s,chainStandardFlow,fanWatts");
                }
                fixtureFlowRows.Add("cycle,gameTick,port,x,z,standardVolumeFlow");
                fixtureScenarioRows.Clear(); fixtureThermoRows.Clear();
                if (fixtureScenario != "Default")
                {
                    fixtureScenarioRows.Add("cycle,gameTick,scenario,roomSealed,roomCells,openGrilles,skyPorts,activeSkyPorts,skyStandardFlow,ductNodes,ductComponents"
                        + (FixtureNoCoarse ? ",ductGroups,jointGroups,corrections,initialCoarse" : ""));
                    fixtureThermoRows.Add("cycle,gameTick,region,cells,ambientPa,meanTempC,idealDryMassProxyKg");
                }
                fixtureRows.Add("cycle,gameTick,region,cells,meanGaugePa,minGaugePa,maxGaugePa,minTempC,maxTempC,maxWindMps");
                if (profile == LocalAtmosphereProfileMode.Off) CaptureFixtureRows(0);
                else if (FixtureInactive) CaptureAdvancedScenario(0);
                PrepareNativeArmProbe(result);
                B07bPreparePacing(result, replay, solver, profile, warmup, measure, saved.SaveHash);
                if (!ArmRegressionWindow(profile, warmup, measure, result))
                {
                    if (nativeProbe == "Arm") nativeProbeArmRejected = true;
                    throw new InvalidOperationException("Regression window refused to arm.");
                }
                if (nativeProbe == "Arm") throw new InvalidOperationException("Arm probe unexpectedly armed.");
                if (replay) RegressionAutoload.ReleaseReplayTickHold();
                TimeSpeed speed = TimeSpeed.Normal;
#if AO_B10_GMRES
                string requested = B07bRequest("B10_SPEED");
                if (requested == "Fast") speed = TimeSpeed.Fast;
                else if (requested == "Superfast") speed = TimeSpeed.Superfast;
                else if (!string.IsNullOrEmpty(requested) && requested != "Normal")
                    throw new InvalidOperationException("Unknown speed probe.");
#endif
                Find.TickManager.CurTimeSpeed = speed;
            }
            catch (Exception ex)
            {
                if (Find.TickManager != null) Find.TickManager.Pause();
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                if (B07bRequest("B10_SAVE") == "Restore") LatchOrdinaryCycleFailure(ex);
                else
#endif
                if (replay) RegressionAutoload.ReleaseReplayTickHold();
                if (b03bLiveOwned) b03bLiveQuarantined = true;
                Log.Error("[AtmosphereOverhaul] Regression bootstrap failed: " + ex);
                if (regressionOwner == this) FinishRegression(false, "bootstrap_failed", true);
                else B07bClearPreparedPacing(); // No worker launched: undo partial arm.
                autoFixture = null; fixtureRows.Clear(); fixtureFlowRows.Clear(); ClearFixtureFan();
                regressionJacobiSweeps = 0;
                regressionTemporalProbe = false;
                try { File.WriteAllText(Path.Combine(root, "bootstrap-error.txt"), ex.ToString(), Encoding.UTF8); }
                catch (Exception io) { Log.Error("[AtmosphereOverhaul] Regression bootstrap error export failed: " + io); }
                if (nativeProbe == "Arm") WriteNativeProbeResult("bootstrap_failed", false, 0);
                else nativeProbe = null;
            }
        }

#if AO_B10_BOUNDED
        private void ValidateIndependentFixtureRequest(string operation, bool replay, LocalAtmosphereProfileMode profile,
            int warmup, int stiffnessDivisor)
        {
            if (!replay || map.Size.x != 250 || map.Size.z != 250 || Find.TickManager.TicksGame != 1
                || map.uniqueID != 0 || fixtureScenario != "Default"
                || profile != LocalAtmosphereProfileMode.Off || warmup != 0 || stiffnessDivisor != 1
                || regressionJacobiSweeps != 0 || autoFixture.DuctPressurePa != 200 || autoFixture.LobePressureDifferencePa != 200
                || B07bRequest("NATIVE_PROBE") != "None" || B07bRequest("B07_TIMING") != "Off"
                || B07bRequest("B07B_PACING") != "Off" || B07bRequest("B07B_ACCOUNTING") != "Off")
                throw new InvalidOperationException("BIndependent requires its exact isolated fixture settings.");
            foreach (string flag in new[] { "MATRIX_TRACE", "TEMPORAL_PROBE", "FROZEN_PRESSURE", "FROZEN_COUPLED",
                "FROZEN_POST_SMOOTH", "FROZEN_TERMINAL_PROJECTION", "ATMOSPHERIC_CORRECTION", "VENT_TRANSITION",
                "MULTI_AGGREGATE", "E4_TIMING", "C_BASE_SWEEP", "GUARDED_PORT", "B03B_OBSERVE", "B03B_MANUFACTURED",
                "B03B_LIVE", "B03B_TRANSPORT", "B03B_WEIGHTED_JACOBI", "DYNAMIC_PORT", "B06_AGGREGATE_OVERFLOW",
                "B09_TRACER", "B09_TRACER_REPEAT" })
                if (B07bRequest(flag) != "0") throw new InvalidOperationException("Conflicting BIndependent flag: " + flag);
            foreach (string flag in new[] { "B04_AFFINE", "B04_ARM", "B04_FAULT", "B04_CONTROL_ROWS", "B05_AFFINE",
                "B05_CONTROL_ROWS", "B05_JET_FAULT", "B06_PROJECTION", "B10_IMMEDIATE_FAULT", "B10_MIC_TIMING",
                "B10_MATCHED_R10", "B10_SPEED", "B10_PORT_FLOOR", "B10_COMPLETED_MIST" })
                if (B07bRequest(flag) != "") throw new InvalidOperationException("Conflicting BIndependent protocol: " + flag);
            if (B07bRequest("B10_MIC_INTERVAL") != "" && !(operation == "run" && HeldCoastReplay))
                throw new InvalidOperationException("BIndependent interval requires the pinned map-owned coast replay.");
            if (operation == "prepare")
            {
                const string rawHash = "64593F67E697313CA1C281925166FC300AF80C8E573441A536AE61647F4B2A18";
                if (B07bRequest("B10_SCHEDULE") != "Off" || B07bRequest("B10_CYCLE_FAULT") != "None"
                    || !string.Equals(B07bRequest("BASE_SHA256"), rawHash, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("BIndependent preparation requires the pinned raw B v4 Quicktest base.");
            }
            else if (operation != "run" || B07bRequest("B10_SCHEDULE") != InteriorReplaySchedule
                || B07bRequest("B10_CYCLE_FAULT") != "OrdinaryDirectFan")
                throw new InvalidOperationException("BIndependent measurements require the bounded ordinary vent or powered replay.");
        }
#endif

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
            var fanDef = f.MultiDuctRoom && !f.PassiveV1 ? DefDatabase<ThingDef>.GetNamed("AO_DuctFan") : null;
            var ventDef = f.Partitioned ? DefDatabase<ThingDef>.GetNamed("Vent") : null;
            if (ventDef != null && !ventDef.HasComp(typeof(CompAirVent))) throw new InvalidOperationException("Vanilla Vent lacks AO airflow comp.");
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
            foreach (var c in f.Walls.OrderBy(c => c.Z).ThenBy(c => c.X))
            {
                if (f.Partitioned && c.Equals(f.ExteriorDoor))
                {
                    var doorDef = DefDatabase<ThingDef>.GetNamed("Door");
                    var door = ThingMaker.MakeThing(doorDef, doorDef.MadeFromStuff ? steel : null);
                    GenSpawn.Spawn(door, FixturePosition(c), map, Rot4.East, WipeMode.Vanish);
                    if (door is Building building && building.Faction != Faction.OfPlayer) building.SetFaction(Faction.OfPlayer);
                }
                else SpawnFixtureThing(wall, FixturePosition(c), steel);
            }
            if (ventDef != null)
            {
                var vent = ThingMaker.MakeThing(ventDef, ventDef.MadeFromStuff ? steel : null);
                GenSpawn.Spawn(vent, FixturePosition(f.InteriorVent), map, Rot4.East, WipeMode.Vanish);
                if (vent is Building building && building.Faction != Faction.OfPlayer) building.SetFaction(Faction.OfPlayer);
            }
            foreach (var c in f.Ducts) SpawnFixtureThing(duct, FixturePosition(c));
            foreach (var port in f.Ports()) SpawnFixtureThing(grille, FixturePosition(port.Value));
            if (fanDef != null)
            {
                var fan = ThingMaker.MakeThing(fanDef);
                GenSpawn.Spawn(fan, FixturePosition(f.Fan), map, Rot4.East, WipeMode.Vanish);
                fan.TryGetComp<CompDuctFan>().SetRegressionSpeed(0f);
            }
            foreach (var c in f.Air.OrderBy(c => c.Z).ThenBy(c => c.X)) map.roofGrid.SetRoof(FixturePosition(c), roof);
            foreach (var c in f.Walls.OrderBy(c => c.Z).ThenBy(c => c.X)) map.roofGrid.SetRoof(FixturePosition(c), roof);
        }
        private void InitializeFixtureAir(RegressionFixture f, bool neutral)
        {
            ValidateFixtureBuildings(f);
            lock (engineLock)
            {
                if (f.Partitioned)
                {
                    if (f.IndependentLayout && !neutral && GetFixtureVent(f).SpeedLimit != 0f)
                        throw new InvalidOperationException("Prepared BIndependent vent must be sealed.");
                    SetFixtureVent(neutral ? false : fixtureVentSchedule.OpenAt(0));
                }
                if (!neutral && FixtureSky)
                {
                    // A real cowl replaces the exterior floor grille at the same
                    // coordinate. Its grille is shut; the roof terminal remains open.
                    var pos = FixturePosition(f.Outside);
                    pos.GetThingList(map).Single(t => t.Spawned && t.def.defName == "AO_FloorVentGrille").Destroy(DestroyMode.Vanish);
                    map.roofGrid.SetRoof(pos, DefDatabase<RoofDef>.GetNamed("RoofConstructed"));
                    // Resolve the actual installed floor-cowl definition, and fail
                    // closed on an ambiguous variant rather than guessing a defName.
                    var cowl = DefDatabase<ThingDef>.GetNamedSilentFail("AO_RoofVentCowl");
                    if (cowl == null || cowl.GetCompProperties<CompProperties_RoofCowl>() == null ||
                        cowl.GetCompProperties<CompProperties_VentGrille>()?.floor != true)
                        cowl = DefDatabase<ThingDef>.AllDefsListForReading.Single(d =>
                            d.GetCompProperties<CompProperties_RoofCowl>() != null &&
                            d.GetCompProperties<CompProperties_VentGrille>()?.floor == true);
                    SpawnFixtureThing(cowl, pos);
                    if (FixtureOpen)
                    {
                        var wallPos = FixturePosition(f.ExteriorDoor);
                        wallPos.GetThingList(map).Single(t => t.Spawned && t.def.defName == "Wall").Destroy(DestroyMode.Vanish);
                    }
                }
                if (!neutral && FixtureRealJet) SpawnFixtureRealJet(f);
                if (!neutral && FixtureNoCoarse) OpenPassiveFixtureEnclosures();
                RefreshCachedMapDataUnsafe(); RebuildDuctNetwork();
                RefreshWallLeak();
                ObserveNativeWallLeak("initial", 0);
                if (!neutral && (FixtureInactive || FixtureSky))
                    foreach (var grille in ductGrilleComps)
                        grille.SetRegressionOpening(!FixtureInactive && grille.parent.Position != FixturePosition(f.Outside));
                engine.InvalidateAirMoverConnectivity(); engine.EnsureAirMoverConnectivity();
                ValidateFixtureTopology();
                if (f.MultiDuctRoom && !f.PassiveV1) ductFanComps[0].SetRegressionSpeed(0f);
                // A fresh/early raw save may not have executed AdvanceProvisional
                // yet. Activate the configured pressure mode before writing the
                // initial field, including an all-zero neutral fixture. The
                // restore notification alone only activates a nonzero field.
                engine.UpdatePressureMode(settings);
                if (!engine.CompressibleActive)
                    throw new InvalidOperationException("Fixture requires active compressible pressure before seeding.");
                // Restore a known gauge-pressure perturbation only for the fixture.
                float ambient = engine.AmbientSurfacePressurePa;
                if (float.IsNaN(ambient) || float.IsInfinity(ambient) || ambient <= 0f || (!neutral && f.B.Count != 0 && ambient + f.BGaugePa <= 0f))
                    throw new InvalidOperationException("Fixture requires positive absolute initial pressures.");
                // Exterior grille is explicitly seeded at ambient; no claim that
                // the whole exterior field is uniform or held fixed during a run.
                foreach (var c in f.Air.Concat(new[] { f.Outside }).Where(c => !f.Partitioned || fixtureVentOpen || !c.Equals(f.InteriorVent)))
                {
                    int i = FixtureIndex(c);
                    engine.SeedCellAir(i, ambient + (neutral ? 0f : f.InitialGaugePa(c)), 21f, engine.Moisture.Read[i], 21);
                }
                engine.InvalidateAirMoverConnectivity(); engine.EnsureAirMoverConnectivity();
                // Check actual stored initial pressure even in timing-only mode.
                foreach (var c in f.Air.Concat(new[] { f.Outside }).Where(c => !f.Partitioned || fixtureVentOpen || !c.Equals(f.InteriorVent)))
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
        // Exact C v1 replay only: physically open the observed enclosed supports.
        // All targets checked before any mutation; no arbitrary search, no coarse
        // suppression, no changes to the existing topology classifiers.
        private void OpenPassiveFixtureEnclosures()
        {
            if (map.Size.x != 250 || map.Size.z != 250 || fixtureOrigin.x != 71 || fixtureOrigin.z != 5)
                throw new InvalidOperationException("Open passive fixture map/origin mismatch.");
            var positions = new[] { new IntVec3(73,0,10), new IntVec3(73,0,23),
                new IntVec3(107,0,23), new IntVec3(90,0,22), new IntVec3(13,0,10) };
            var walls = new List<Thing>();
            for (int i = 0; i < positions.Length; i++)
            {
                var candidates = positions[i].GetThingList(map).Where(t => t.Spawned && t is Building
                    && t.def.passability == Traversability.Impassable).ToArray();
                if (candidates.Length != 1 || (i < 4 && candidates[0].def.defName != "Wall"))
                    throw new InvalidOperationException("Open passive fixture target mismatch: " + positions[i]);
                walls.Add(candidates[0]);
            }
            foreach (var wall in walls) wall.Destroy(DestroyMode.Vanish);
        }
        private void ValidateFixtureBuildings(RegressionFixture f)
        {
            foreach (var c in f.Walls) RequireFixtureThing(c, f.Partitioned && c.Equals(f.ExteriorDoor) ? "Door" : "Wall");
            foreach (var c in f.Ducts) RequireFixtureThing(c, "AO_VentDuct");
            foreach (var port in f.Ports()) RequireFixtureThing(port.Value, "AO_FloorVentGrille");
            if (f.MultiDuctRoom && !f.PassiveV1) RequireFixtureThing(f.Fan, "AO_DuctFan");
            if (f.Partitioned) { GetFixtureVent(f); if (GetFixtureDoor().Open) throw new InvalidOperationException("Prepared door must be closed."); }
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
            string powerPolicy = "ideal_at_launch";
#if AO_B10_RECOVERY
            if (B07bRequest("B10_POWERED_SERVICE") != "") powerPolicy = "ideal_at_cut";
#endif
            File.WriteAllText(Path.Combine(root, "result", "fixture.json"), "{\"schema\":\"ao.regression-fixture.v1\",\"fixture\":\"" + f.Name
                + "\",\"originX\":" + fixtureOrigin.x + ",\"originZ\":" + fixtureOrigin.z + ",\"ductRoomCells\":" + f.DuctRoom.Count
                + ",\"aCells\":" + f.A.Count + ",\"bCells\":" + f.B.Count + ",\"corridorCells\":" + f.Corridor.Count
                + ",\"roomGaugePa\":" + f.DuctPressurePa.ToString(Inv) + ",\"lobePressureDifferencePa\":" + f.LobePressureDifferencePa.ToString(Inv)
                + ",\"aGaugePa\":" + f.AGaugePa.ToString(Inv) + ",\"bGaugePa\":" + f.BGaugePa.ToString(Inv)
                + ",\"corridorGaugePa\":0,\"outsideGaugePa\":0,\"seedTempC\":21,\"scenario\":\"" + fixtureScenario + "\""
                + (f.MultiDuctRoom ? ",\"geometryVersion\":" + f.GeometryVersion
                    + (f.PassiveV1 ? "" : ",\"fanX\":" + FixturePosition(f.Fan).x + ",\"fanZ\":" + FixturePosition(f.Fan).z
                        + ",\"fanDirX\":1,\"fanDirZ\":0,\"powerPolicy\":\"" + powerPolicy + "\"") : "")
                + (f.Partitioned ? ",\"bathroomCells\":" + f.Bathroom.Count + ",\"ventX\":" + FixturePosition(f.InteriorVent).x + ",\"ventZ\":" + FixturePosition(f.InteriorVent).z
                    + ",\"ventDirX\":1,\"ventDirZ\":0,\"ventOpenSpeedMps\":10,\"doorX\":" + FixturePosition(f.ExteriorDoor).x + ",\"doorZ\":" + FixturePosition(f.ExteriorDoor).z + ",\"splitX\":" + FixturePosition(f.SplitDuct).x + ",\"splitZ\":" + FixturePosition(f.SplitDuct).z : "")
                + (f.IndependentLayout ? ",\"disjointRoomCells\":" + f.DisjointRoom.Count
                    + ",\"disjointRoomProbeX\":" + FixturePosition(f.DisjointRoomProbe).x
                    + ",\"disjointRoomProbeZ\":" + FixturePosition(f.DisjointRoomProbe).z : "") + "}", Encoding.UTF8);
        }
        private void ValidateFixtureTopology()
        {
            var f = autoFixture;
            int inside = FixtureIndex(f.Inside), outside = FixtureIndex(f.Outside);
            int room = engine.AirMoverComponentOf(inside);
            int exterior = engine.AirMoverComponentOf(outside);
            if (engine.IsSealedComponent(exterior) || exterior <= 0 ||
                ((f.Partitioned && fixtureDoorOpen) || FixtureOpen || FixtureNoCoarse ? (room != exterior || engine.IsSealedComponent(room)) :
                    (!engine.IsSealedComponent(room) || engine.ComponentCellCount(room) != f.DuctRoom.Count)))
                throw new InvalidOperationException("Fixture duct room/exterior topology invalid.");
            if (f.Partitioned && (GetFixtureDoor().Open != fixtureDoorOpen ||
                engine.AirMoverComponentOf(FixtureIndex(f.DoorOutside)) != exterior ||
                (fixtureDoorOpen && engine.AirMoverComponentOf(FixtureIndex(f.ExteriorDoor)) != exterior)))
                throw new InvalidOperationException("Door state/connectivity differs.");
            foreach (var c in f.DuctRoom) if (engine.AirMoverComponentOf(FixtureIndex(c)) != room) throw new InvalidOperationException("Duct room is split.");
            var net = ductNetwork;
            var expectedPorts = new HashSet<int>(f.Ports().Select(p => FixtureIndex(p.Value)));
            if (net == null || net.Grilles.Length != expectedPorts.Count)
                throw new InvalidOperationException("Fixture grille count invalid.");
            int ductComponent = PortComponent(f.Inside, net);
            int lowerComponent = f.MultiDuctRoom ? PortComponent(f.InsideA, net) : ductComponent;
            for (int g = 0; g < net.Grilles.Length; g++)
                if (!expectedPorts.Remove(net.Grilles[g].Port) || net.GrilleKey[g] < 0 || ductComponent < 0
                    || net.GrilleComponent[g] != (f.Partitioned && !fixtureDuctConnected &&
                        (net.Grilles[g].Port == FixtureIndex(f.InsideA) || net.Grilles[g].Port == FixtureIndex(f.InsideB)) ? lowerComponent : ductComponent))
                    throw new InvalidOperationException("Fixture grille registration or duct connectivity invalid.");
            if (fixtureScenario != "Default")
            {
                if (net.ComponentCount != 1 || net.NodeCount != f.Ducts.Count + net.Grilles.Length || net.Fans.Length != 0
                    || net.Skies.Length != (FixtureSky ? 1 : 0) || ductGrilleComps.Length != net.Grilles.Length
                    || ductGrilleComps.Any(g => g.EffectiveOpening != (FixtureInactive || (FixtureSky && g.parent.Position == FixturePosition(f.Outside)) ? 0f : 1f)))
                    throw new InvalidOperationException("Advanced fixture topology/openings differ.");
                if (FixtureSky && (net.Skies[0].Duct != outside || net.SkyKey[0] < 0 || net.KeyComponent[net.SkyKey[0]] != ductComponent
                    || ductCowlComps.Length != 1 || !ductCowlComps[0].UnderConstructedRoof))
                    throw new InvalidOperationException("Fixture sky terminal missing or disconnected.");
            }
            if (f.MultiDuctRoom)
            {
                if (f.PassiveV1)
                {
                    if (net.Fans.Length != 0 || net.Skies.Length != 0 || net.ComponentCount != 1
                        || net.NodeCount != f.Ducts.Count + net.Grilles.Length || ductFanComps.Length != 0
                        || ductGrilleComps.Length != net.Grilles.Length
                        || ductGrilleComps.Any(g => g.EffectiveOpening != 1f))
                        throw new InvalidOperationException("Historical passive-v1 duct topology/openings invalid.");
                }
                else if (net.Fans.Length != 1 || net.Skies.Length != 0 || net.ComponentCount != (fixtureDuctConnected ? 1 : 2)
                    || (fixtureDuctConnected ? lowerComponent != ductComponent : lowerComponent == ductComponent)
                    || net.NodeCount != f.Ducts.Count + net.Grilles.Length + 1 - (fixtureDuctConnected ? 0 : 1)
                    || ductFanComps.Length != 1 || net.FanChain[0] < 0
                    || net.Fans[0].Cell != FixtureIndex(f.Fan) || net.Fans[0].DirX != 1 || net.Fans[0].DirZ != 0
                    || ductFanComps[0].parent.Rotation != Rot4.East
                    || ductGrilleComps.Length != net.Grilles.Length
                    || ductGrilleComps.Any(g => g.EffectiveOpening != ExpectedGrilleOpening(g)))
                    throw new InvalidOperationException("Static multi-room duct topology/openings invalid.");
                var expectedNodes = new HashSet<int>(f.Ducts.Select(FixtureIndex));
                expectedNodes.UnionWith(f.Ports().Select(p => FixtureIndex(p.Value)));
                if (!f.PassiveV1) expectedNodes.Add(FixtureIndex(f.Fan));
                if (!fixtureDuctConnected) expectedNodes.Remove(FixtureIndex(f.SplitDuct));
                if (!expectedNodes.SetEquals(net.NodeCell) || net.NodeLayer.Any(DuctNetwork.IsHiddenLayer))
                    throw new InvalidOperationException("Static fixture duct node positions/layers invalid.");
                var components = new HashSet<int> { room };
                ValidateSeparateFixtureRoom(f.A, f.InsideA, components);
                if (!f.Partitioned && f.B.Count != 0) ValidateSeparateFixtureRoom(f.B, f.InsideB, components);
                if (f.Partitioned) ValidatePartition(f, components);
                if (f.IndependentLayout) ValidateSeparateFixtureRoom(f.DisjointRoom, f.DisjointRoomProbe, components);
            }
            if (f.Name == "C")
            {
                int comp = -1;
                foreach (var c in f.Air)
                {
                    if (f.DuctRoom.Contains(c)) continue;
                    int k = engine.AirMoverComponentOf(FixtureIndex(c));
                    if (comp < 0) comp = k;
                    if (FixtureNoCoarse ? k != exterior : k != comp || k == room || !engine.IsSealedComponent(k))
                        throw new InvalidOperationException("A/B/corridor connectivity differs from the fixture contract.");
                }
                if (!FixtureNoCoarse && engine.ComponentCellCount(comp) != f.A.Count + f.B.Count + f.Corridor.Count)
                    throw new InvalidOperationException("Unexpected non-duct region extent.");
                if (FixtureNoCoarse && engine.AirMoverComponentOf(10 * map.Size.x + 14) != exterior)
                    throw new InvalidOperationException("Open passive incidental enclosure remains disconnected.");
            }
        }
        private void ValidateSeparateFixtureRoom(HashSet<RegressionFixture.Cell> cells, RegressionFixture.Cell port, HashSet<int> components)
        {
            int component = engine.AirMoverComponentOf(FixtureIndex(port));
            if (!components.Add(component) || !engine.IsSealedComponent(component)
                || engine.ComponentCellCount(component) != cells.Count
                || cells.Any(c => engine.AirMoverComponentOf(FixtureIndex(c)) != component))
                throw new InvalidOperationException("Fixture rooms must be distinct sealed atmospheric components.");
        }
        private Building_Door GetFixtureDoor()
        {
            var p = FixturePosition(autoFixture.ExteriorDoor);
            return p.GetThingList(map).OfType<Building_Door>().Single(t => t.Spawned && t.def.defName == "Door");
        }
        private int PortComponent(RegressionFixture.Cell cell, DuctNetwork net)
        {
            int index = Array.FindIndex(net.Grilles, g => g.Port == FixtureIndex(cell));
            if (index < 0) throw new InvalidOperationException("Missing fixture port.");
            return net.GrilleComponent[index];
        }
#if AO_B10_RECOVERY
        // The script changes live controls at the input boundary. It never
        // writes the network or rewinds controls to issue queued solves.
        private bool recoveryLiveGrilleOpen = true;
        private bool fixtureRequestedOpen;
        private List<string> servedVentRows;
        private void IssueRecoveryFixtureDevices(int tick)
        {
            int slot = tick / PartialInterval - 1;
            if (regressionRun.ElapsedVent)
            {
                bool desired = fixtureVentSchedule.OpenAt(slot);
                if (desired != fixtureRequestedOpen)
                {
                    var vent = GetFixtureVent(autoFixture);
                    vent.ApplySpeedLimit(desired ? 10f : 0f);
                    B07bNeed(vent.IsOpen == desired && PendingVents &&
                        ventHistory.Changes.Last().After == tick - PartialInterval, "vent request not captured");
                    fixtureRequestedOpen = desired;
                }
                return;
            }
            int percent = fixtureFanSchedule.PercentAt(slot);
            if (ductFanComps[0].EffectiveSpeed != percent / 100f)
                ductFanComps[0].SetRegressionSpeed(percent / 100f);
            if (!regressionRun.Coast) return;
            bool opening = fixtureGrilleSchedule.OpenAt(slot);
            if (opening == recoveryLiveGrilleOpen) return;
            recoveryLiveGrilleOpen = opening;
            foreach (var grille in ductGrilleComps)
                grille.SetRegressionOpening(ExpectedGrilleOpening(grille) == 1f);
        }
#endif
        private float ExpectedGrilleOpening(CompVentGrille comp)
        {
            bool open=fixtureGrilleOpen;
#if AO_B10_RECOVERY
            if (recovery != null && regressionRun?.Coast == true) open = recoveryLiveGrilleOpen;
#endif
#if AO_B10_BOUNDED
            // Registry checks see the new command. CaptureFixtureTopology
            // independently checks this launch's sampled opening and flow.
            open=regressionRun?.NextGrilleOpen ?? open;
#endif
            if (autoFixture.Partitioned && !open && comp.parent.Position == FixturePosition(
                fixtureGrillePort == "insideA" ? autoFixture.InsideA : autoFixture.Outside)) return 0f;
            return 1f;
        }
        private bool FixtureTopologyReady(int completed)
        {
            if (autoFixture == null || !autoFixture.Partitioned || fixtureDuctSchedule.OpenAt(completed) == fixtureDuctConnected) return true;
            // Do not replace a network while the previous gas task owns it.
            // Defer the launch without advancing the measurement window.
            if (gasManager.HasRunningTask) return false;
            gasManager.ApplyPendingDuctGasIfIdle();
            return !gasManager.HasPendingDuctGas;
        }
        private void SetFixtureDoor(bool door)
        {
            // Use the actual vanilla door transitions, not a fabricated air mask.
            // Resolve the exact API at runtime; fail closed if this game changes it.
            var b = GetFixtureDoor();
            var flags = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
            var method = typeof(Building_Door).GetMethod(door ? "DoorOpen" : "DoorTryClose", flags, null, door ? new[] { typeof(int) } : Type.EmptyTypes, null);
            if (method == null) throw new InvalidOperationException("Vanilla door transition API unavailable.");
            method.Invoke(b, door ? new object[] { 100000 } : null);
            if (b.Open != door) throw new InvalidOperationException("Vanilla door transition did not apply.");
            fixtureDoorOpen = door;
        }
#if AO_B10_BOUNDED
        // Change only the live component after the worker has received its
        // sampled opening. The worker holds the graph at pre-projection.
        private void ApplyInflightGrille(RegressionRun run,int tick)
        {
            int cycle=run.Window.MeasuredCompleted+1;
            if (cycle!=10 && cycle!=30) return;
            bool open=fixtureGrilleSchedule.OpenAt(cycle);
            int port=FixtureIndex(run.InsideGrille ? autoFixture.InsideA : autoFixture.Outside);
            int index=Array.FindIndex(ductNetwork.Grilles,g=>g.Port==port);
            B07bNeed(index>=0 && fixtureGrillePort==(run.InsideGrille ? "insideA" : "outside") && fixtureGrilleOpen!=open &&
                !run.NextGrilleOpen.HasValue && run.IssuedMapOwner=="FullFan" &&
                boundedMapGraph==fixtureFanNetwork && boundedDuctCycle!=null && ductNetwork==boundedMapGraph &&
                simulationTask!=null && !simulationTask.IsCompleted, "in-flight grille ownership");
            var comp=ductGrilleComps[index];
            int id=comp.parent.thingIDNumber;
            float sampled=fixtureGrilleOpen ? 1f : 0f;
            B07bNeed(ductNetwork.Grilles[index].Id==id && comp.EffectiveOpening==sampled &&
                ductNetwork.GrilleOpening[index]==sampled, "in-flight sampled opening");
            comp.SetRegressionOpening(open);
            B07bNeed(!simulationTask.IsCompleted && comp.EffectiveOpening==(open ? 1f : 0f) &&
                ductNetwork.GrilleOpening[index]==sampled, "in-flight live opening");
            run.NextGrilleOpen=open;
            var file=Path.Combine(run.Directory,"b10-inflight-grille.csv");
            if(cycle==10) File.WriteAllText(file,"cycle,launchTick,grilleId,port,sampledOpen,liveOpen,incomplete\n",Encoding.UTF8);
            File.AppendAllText(file,string.Format(Inv,"{0},{1},{2},{3},{4},{5},1\n",
                cycle,tick,id,port,fixtureGrilleOpen?1:0,open?1:0),Encoding.UTF8);
        }

        // Only the isolated R05 issuer moves a vanilla door here. Leave
        // invalidation to its Harmony patch and refresh to the normal tick.
        private void ApplyMapDoorCommand(RegressionRun run, int tick)
        {
            int completed=run.Window.MeasuredCompleted;
            bool open=fixtureDoorSchedule.OpenAt(completed);
            if (open==fixtureDoorOpen) return;
            B07bNeed(RegressionConditions(run) && OrdinaryScheduler && !masksDirty && !ductTopologyDirty
                && boundedMapGraph==fixtureFanNetwork && BoundedMapReady() &&
                (completed==10 && open || completed==30 && !open), "map door owner");
            SetFixtureDoor(open);
            B07bNeed(masksDirty, "vanilla door did not invalidate the map");
            var file=Path.Combine(run.Directory,"b10-map-door.csv");
            if(open) File.WriteAllText(file,"completed,tick,open,dirty\n",Encoding.UTF8);
            File.AppendAllText(file,string.Format(Inv,"{0},{1},{2},1\n",completed,tick,open?1:0),Encoding.UTF8);
        }
#endif
        private void ApplyFixtureTopologyCommands(int completed, ref bool splitCommandIssued)
        {
            if (autoFixture == null || !autoFixture.Partitioned) return;
            bool door = fixtureDoorSchedule.OpenAt(completed), grille = fixtureGrilleSchedule.OpenAt(completed), connected = fixtureDuctSchedule.OpenAt(completed);
            lock (engineLock)
            {
                if (door != fixtureDoorOpen)
                {
                    SetFixtureDoor(door);
                    RefreshCachedMapDataUnsafe(); RefreshWallLeak(); engine.EnsureAirMoverConnectivity();
                    ObserveNativeWallLeak("door", completed);
                }
                if (connected != fixtureDuctConnected)
                {
                    if (gasManager.HasRunningTask || gasManager.HasPendingDuctGas) throw new InvalidOperationException("Cannot change duct with pending gas batch.");
                    var pos = FixturePosition(autoFixture.SplitDuct);
#if AO_B10_BOUNDED
                    var staged = b10InteriorMic ? StageFixtureSplit(completed, connected) : null;
                    splitCommandIssued = staged != null;
#endif
                    if (connected) SpawnFixtureThing(DefDatabase<ThingDef>.GetNamed("AO_VentDuct"), pos);
                    else pos.GetThingList(map).Single(t => t.Spawned && t.def.defName == "AO_VentDuct").Destroy(DestroyMode.Vanish);
                    if (!ductTopologyDirty) throw new InvalidOperationException("Duct edit did not invalidate topology.");
                    fixtureDuctConnected = connected;
                    RefreshCachedMapDataUnsafe();
#if AO_B10_BOUNDED
                    if (staged != null) PublishFixtureSplit(staged);
                    else
#endif
                        RebuildDuctNetwork();
                    engine.EnsureAirMoverConnectivity();
                    if ((b10Immediate || b10InteriorMic) && (ReferenceEquals(fixtureFanNetwork, ductNetwork) || ductTopologyDirty))
                        throw new InvalidOperationException("Immediate duct transition retained a stale network.");
                    fixtureFanNetwork = ductNetwork;
                }
                fixtureGrilleOpen = grille;
#if AO_B10_RECOVERY
                if (recovery == null)
#endif
                    foreach (var comp in ductGrilleComps) comp.SetRegressionOpening(ExpectedGrilleOpening(comp) != 0);
#if AO_B10_RECOVERY
                // The served vent has advanced. ApplyFixtureVentCommand checks
                // this entire partition after advancing the expected state.
                if (recovery != null && regressionRun?.ElapsedVent == true) return;
#endif
                ValidateFixtureTopology();
            }
        }
        private void CaptureFixtureTopology(int cycle)
        {
            var f = autoFixture; var net = ductNetwork;
            int room = engine.AirMoverComponentOf(FixtureIndex(f.Inside));
            int target = FixtureIndex(fixtureGrillePort == "insideA" ? f.InsideA : f.Outside);
            for (int g = 0; g < net.Grilles.Length; g++)
            {
                bool expected = net.Grilles[g].Port != target || fixtureGrilleOpen;
                if (cycle > 0 && (net.GrilleIsOpen(g) != expected || net.GrilleOpening[g] != (expected ? 1f : 0f)
                    || (!expected && Math.Abs(net.GrilleQ[g]) > 1e-9)))
                    throw new InvalidOperationException("Grille sampled opening/closed flow differs.");
            }
            fixtureTopologyRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12},{13}",
                cycle, Find.TickManager.TicksGame, GetFixtureDoor().Open ? 1 : 0, engine.IsSealedComponent(room) ? 1 : 0,
                engine.ComponentCellCount(room), fixtureGrillePort, fixtureGrilleOpen ? 1 : 0, fixtureDuctConnected ? 1 : 0,
                net.NodeCount, net.ComponentCount, PortComponent(f.Inside, net), PortComponent(f.Outside, net), PortComponent(f.InsideA, net), PortComponent(f.InsideB, net)));
        }
        private CompAirVent GetFixtureVent(RegressionFixture f)
        {
            RequireFixtureThing(f.InteriorVent, "Vent");
            var vent = FixturePosition(f.InteriorVent).GetThingList(map).Single(t => t.Spawned && t.def.defName == "Vent");
            var comp = vent.TryGetComp<CompAirVent>();
            if (comp == null || vent.Rotation != Rot4.East || comp.MaxSpeedLimit < 10f)
                throw new InvalidOperationException("Fixture interior vent comp/orientation invalid.");
            return comp;
        }
        private void SetFixtureVent(bool open)
        {
            var comp = GetFixtureVent(autoFixture);
            // Use the AO speed-limit control (0 closes the cell), not a queued
            // vanilla flick job. No special solver or connectivity override.
            comp.ApplySpeedLimit(open ? 10f : 0f);
            if (comp.IsOpen != open) throw new InvalidOperationException("Fixture interior vent command not applied.");
            fixtureVentOpen = open;
        }
        private void SetAndRefreshVent(bool open)
        {
            SetFixtureVent(open);
            RefreshCachedMapDataUnsafe();
            RefreshWallLeak();
            engine.EnsureAirMoverConnectivity();
        }
        private void ApplyFixtureVentCommand(int completed, ref bool editIssued)
        {
            if (autoFixture == null || !autoFixture.Partitioned) return;
            if (fixtureVentSchedule == null) throw new InvalidOperationException("Missing vent schedule.");
            bool open = fixtureVentSchedule.OpenAt(completed);
            lock (engineLock)
            {
                if (open != fixtureVentOpen)
                {
#if AO_B10_RECOVERY
                    // Live commands were issued at input time. The map must
                    // already have served the right topology before admission.
                    if (recovery != null)
                    {
                        B07bNeed(regressionRun.ElapsedVent &&
                            ServedLimit(FixtureIndex(autoFixture.InteriorVent), true) == (open ? 10f : 0f),
                            "vent not served at the input boundary");
                        fixtureVentOpen = open;
                    }
                    else
#endif
                    {
                        editIssued = true;
                        SetAndRefreshVent(open);
                    }
                    ObserveNativeWallLeak("vent", completed);
                }
                ValidateFixtureTopology();
            }
        }
        private void ValidatePartition(RegressionFixture f, HashSet<int> components)
        {
            int vent = FixtureIndex(f.InteriorVent), port = FixtureIndex(f.InsideB);
            int bath = FixtureIndex(new RegressionFixture.Cell(5, 25));
            var comp = GetFixtureVent(f);
            bool requested = fixtureVentOpen;
#if AO_B10_RECOVERY
            if (recovery != null && (regressionRun?.ElapsedVent == true || pendingCapture))
            {
                requested = fixtureRequestedOpen;
                B07bNeed(ServedLimit(vent, true) == (fixtureVentOpen ? 10f : 0f), "vent operator differs");
            }
#endif
            if (comp.IsOpen != requested || comp.SpeedLimit != (requested ? 10f : 0f))
                throw new InvalidOperationException("Interior vent state differs.");
            if (fixtureVentOpen)
            {
                var joined = new HashSet<RegressionFixture.Cell>(f.B);
                joined.UnionWith(f.Bathroom); joined.Add(f.InteriorVent);
                ValidateSeparateFixtureRoom(joined, f.InsideB, components);
            }
            else
            {
                ValidateSeparateFixtureRoom(f.B, f.InsideB, components);
                ValidateSeparateFixtureRoom(f.Bathroom, new RegressionFixture.Cell(5, 25), components);
            }
            if (!engine.RegressionPartitionMatches(port, bath, vent, fixtureVentOpen,
                f.B.Select(FixtureIndex), f.Bathroom.Select(FixtureIndex), f.B.Count, f.Bathroom.Count))
                throw new InvalidOperationException("Interior vent enclosure/aggregate partition differs.");
        }
        private void CaptureFixtureRows(int cycle)
        {
            if (autoFixture == null) return;
            engine.EnsureAirMoverConnectivity();
            ValidateFixtureTopology();
            var f = autoFixture;
            // Exact membership used by the regional precommit envelope, not
            // the entire map or only the eligible coupled coarse groups.
            if (cycle == 0)
                engine.RegressionGuardedRegionCells = f.Partitioned
                    && Environment.GetEnvironmentVariable("AO_REGRESSION_GUARDED_PORT") == "1"
                    ? f.DuctRoom.Concat(f.A).Concat(f.B).Concat(f.Bathroom).Concat(f.Corridor).Concat(f.DisjointRoom)
                        .Select(FixtureIndex).Distinct().OrderBy(i => i).ToArray() : null;
            CaptureFixtureRegion(cycle, "ductRoom", f.DuctRoom);
            if (f.A.Count != 0) CaptureFixtureRegion(cycle, "A", f.A);
            if (f.B.Count != 0) CaptureFixtureRegion(cycle, "B", f.B);
            if (f.Partitioned)
            {
                CaptureFixtureRegion(cycle, "bathroom", f.Bathroom);
                CaptureFixtureTopology(cycle);
                var vent = GetFixtureVent(f);
                int port = FixtureIndex(f.InsideB), bath = FixtureIndex(new RegressionFixture.Cell(5, 25));
                int vi = FixtureIndex(f.InteriorVent);
#if AO_B10_RECOVERY
                if (recovery != null && regressionRun?.ElapsedVent == true)
                {
                    if (cycle == 1) servedVentRows = new List<string>();
                    servedVentRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4:R}", cycle,
                        CurrentGameTick, recovery.Observed, recovery.Committed, ServedLimit(vi, true)));
                }
#endif
                // Closed is a blocked cell; zeroes are sentinels, not air samples.
                double p = fixtureVentOpen ? engine.StoredPressureAt(vi) : 0;
                double u = engine.VelocityX.Read[vi], v = engine.VelocityZ.Read[vi];
                double wind = fixtureVentOpen ? Math.Sqrt(u*u+v*v) : 0;
                if (double.IsNaN(p + wind) || double.IsInfinity(p + wind)) throw new InvalidOperationException("Nonfinite interior vent air state.");
                fixtureVentRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4},{5},{6},{7:R},{8:R},{9:R}", cycle, Find.TickManager.TicksGame,
                    fixtureVentOpen ? 1 : 0, vent.IsOpen ? 1 : 0,
                    engine.ComponentCellCount(engine.AirMoverComponentOf(port)), engine.ComponentCellCount(engine.AirMoverComponentOf(bath)),
                    fixtureVentOpen ? 3 : 2, vent.SpeedLimit, p, wind)); // aggregate count checked above by RegressionPartitionMatches
                engine.VentTransitionObserved(cycle, Find.TickManager.TicksGame, fixtureVentOpen);
                if (Math.Abs(p) > 20000 || wind > 50) throw new InvalidOperationException("Interior vent exceeded provisional pressure/wind abort guard.");
            }
            if (f.Corridor.Count != 0) CaptureFixtureRegion(cycle, "corridor", f.Corridor);
            if (f.IndependentLayout) CaptureFixtureRegion(cycle, "disjoint", f.DisjointRoom);
            if (f.MultiDuctRoom && !f.PassiveV1) CaptureFixtureFan(cycle);
            if (fixtureScenario != "Default") CaptureAdvancedScenario(cycle);
            if (FixtureRealJet) CaptureFixtureRealJet(cycle);
            var labels = f.Ports().ToDictionary(p => FixtureIndex(p.Value), p => p.Key);
            for (int g = 0; g < ductNetwork.Grilles.Length; g++)
            {
                int port = ductNetwork.Grilles[g].Port;
                double q = ductNetwork.GrilleQ[g];
                if (double.IsNaN(q) || double.IsInfinity(q)) throw new InvalidOperationException("Nonfinite grille flow.");
                if (f.Partitioned && Math.Abs(q) > 1000) throw new InvalidOperationException("Fixture exceeded provisional grille flow abort guard (1000 standard m3/s).");
                fixtureFlowRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4},{5:R}", cycle, Find.TickManager.TicksGame,
                    labels[port], port % engine.Width, port / engine.Width, q));
            }
        }
        private void ApplyFixtureFanCommand(int completed)
        {
            if (autoFixture == null || !autoFixture.MultiDuctRoom || autoFixture.PassiveV1) return;
            if (fixtureFanSchedule == null || ductNetwork != fixtureFanNetwork || ductTopologyDirty)
                throw new InvalidOperationException("Regression fan network changed before launch.");
            fixtureFanCommand = fixtureFanSchedule.PercentAt(completed);
#if AO_B10_RECOVERY
            if (recovery != null) return;
#endif
            ductFanComps[0].SetRegressionSpeed(fixtureFanCommand / 100f);
        }
        private void CaptureFixtureFan(int cycle)
        {
            var net = ductNetwork;
            if (net != fixtureFanNetwork || ductTopologyDirty)
                throw new InvalidOperationException("Regression fan network changed during cycle.");
            double speed = net.FanSpeed[0], spin = net.RegressionFanSpin(0);
            if (Math.Abs(speed - fixtureFanCommand / 100.0) > 1e-6 || spin < 0 || spin > 1)
                throw new InvalidOperationException("Regression fan command/spin mismatch.");
            var readout = net.Readout;
            if (cycle > 0 && (readout == null || !readout.FanConnected[0] || readout.FanId[0] != net.Fans[0].Id))
                throw new InvalidOperationException("Missing synchronized fan readout.");
            // Cycle zero is the unadvanced seed; readouts are not solve results.
            double head = cycle == 0 ? 0 : readout.FanPressure[0];
            double flow = cycle == 0 ? 0 : readout.FanFlow[0];
            double chain = cycle == 0 ? 0 : net.FanSign[0] * net.ChainQ[net.FanChain[0]];
            double watts = cycle == 0 ? 0 : readout.FanWatts[0];
            if (new[] { speed, spin, head, flow, chain, watts }.Any(v => double.IsNaN(v) || double.IsInfinity(v)))
                throw new InvalidOperationException("Nonfinite fixture fan state.");
            fixtureFanRows.Add(string.Format(Inv, "{0},{1},{2},{3:R},{4:R},{5:R},{6:R},{7:R},{8:R}", cycle,
                Find.TickManager.TicksGame, fixtureFanCommand, speed, spin, head, flow, chain, watts));
        }
        private void ClearFixtureFan()
        {
            if (fixtureFanNetwork != null) fixtureFanNetwork.RegressionImpedanceDivisor = 1;
            fixtureFanRows.Clear(); fixtureFanSchedule = null; fixtureFanNetwork = null; fixtureFanCommand = 0;
            fixtureVentRows.Clear(); fixtureVentSchedule = null; fixtureVentOpen = false;
            fixtureScenarioRows.Clear(); fixtureThermoRows.Clear(); fixtureScenario = "Default";
            fixtureTopologyRows.Clear(); fixtureDoorSchedule = fixtureGrilleSchedule = fixtureDuctSchedule = null;
            fixtureDoorOpen = false; fixtureGrilleOpen = fixtureDuctConnected = true; fixtureGrillePort = null;
        }
        private Dictionary<string, int[]> AdvancedTraceRegions()
        {
            if (autoFixture == null || fixtureScenario == "Default") return null;
            return new Dictionary<string, int[]> {
                { "ductRoom", autoFixture.DuctRoom.Select(FixtureIndex).OrderBy(i => i).ToArray() },
                { "A", autoFixture.A.Select(FixtureIndex).OrderBy(i => i).ToArray() },
                { "B", autoFixture.B.Select(FixtureIndex).OrderBy(i => i).ToArray() },
                { "corridor", autoFixture.Corridor.Select(FixtureIndex).OrderBy(i => i).ToArray() }
            };
        }
        private void CaptureAdvancedScenario(int cycle)
        {
            var net = ductNetwork;
            int room = engine.AirMoverComponentOf(FixtureIndex(autoFixture.Inside));
            int open = cycle == 0 ? ductGrilleComps.Count(g => g.EffectiveOpening > 0f) : Enumerable.Range(0, net.Grilles.Length).Count(net.GrilleIsOpen);
            int sky = cycle == 0 ? 0 : Enumerable.Range(0, net.Skies.Length).Count(net.SkyActive);
            double q = cycle == 0 ? 0d : net.SkyQ.Sum();
            if (open != (FixtureInactive ? 0 : FixtureSky ? 1 : 2) || (cycle > 0 && sky != (FixtureSky ? 1 : 0))
                || double.IsNaN(q) || double.IsInfinity(q) || Math.Abs(q) > 1000)
                throw new InvalidOperationException("Advanced fixture actual prepared opening/sky state differs.");
            if (FixtureInactive && cycle > 0 && net.GrilleQ.Any(v => Math.Abs(v) > 1e-9))
                throw new InvalidOperationException("Inactive duct has nonzero flow.");
            fixtureScenarioRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4},{5},{6},{7},{8:R},{9},{10}", cycle, Find.TickManager.TicksGame,
                fixtureScenario, engine.IsSealedComponent(room) ? 1 : 0, engine.ComponentCellCount(room), open, net.Skies.Length, sky, q, net.NodeCount, net.ComponentCount)
                + (FixtureNoCoarse ? (cycle == 0 ? ",-1,-1,-1,-1" : string.Format(Inv, ",{0},{1},{2},{3}",
                    engine.LastIndependentDuctGroups, engine.LastIndependentJointGroups,
                    engine.LastIndependentCoarseCorrections, engine.LastIndependentInitialCoarse ? 1 : 0)) : ""));
        }
        // 0009: one real shipped turbojet, without altering its Def, tick or rate law.
        // Only the isolated prepared C replay enters here. West wall replacement
        // preserves the 35-cell room and leaves the existing east duct untouched.
        private void SpawnFixtureRealJet(RegressionFixture f)
        {
            var def = DefDatabase<ThingDef>.GetNamed("AO_Turbojet");
            var props = def.GetCompProperties<CompProperties_PairedJet>();
            if (props == null || def.size.x != 3 || def.size.z != 3 || props.inletSize.x != 1 || props.inletSize.z != 1
                || props.inletOffset.x != 0 || props.inletOffset.z != -2 || props.outletSize.x != 3 || props.outletSize.z != 13
                || props.outletOffset.x != 0 || props.outletOffset.z != 7)
                throw new InvalidOperationException("Unexpected installed turbojet geometry.");
            var center = FixturePosition(new RegressionFixture.Cell(1, 5));
            var expectedWalls = new HashSet<IntVec3>(Enumerable.Range(4,3).Select(z => FixturePosition(new RegressionFixture.Cell(2,z))));
            var actualBody = new HashSet<IntVec3>(GenAdj.OccupiedRect(center, Rot4.West, def.size));
            var expectedBody = new HashSet<IntVec3>(Enumerable.Range(0,3).SelectMany(x => Enumerable.Range(4,3).Select(z => FixturePosition(new RegressionFixture.Cell(x,z)))));
            if (!actualBody.SetEquals(expectedBody) || actualBody.Any(c => !c.InBounds(map)))
                throw new InvalidOperationException("Real jet body outside expected footprint.");
            var replace = new List<Thing>();
            foreach (var c in actualBody)
            {
                if (expectedWalls.Contains(c))
                {
                    var old = c.GetThingList(map).Single(t => t.Spawned && t.def.defName == "Wall");
                    replace.Add(old);
                    if (c.GetThingList(map).Any(t => t != old && (t is Building || t is Pawn)))
                        throw new InvalidOperationException("Real jet wall replacement is obstructed.");
                }
                else if (c.Impassable(map) || c.GetThingList(map).Any(t => t is Building || t is Pawn))
                    throw new InvalidOperationException("Real jet exterior body is obstructed; no clearance edits allowed.");
            }
            foreach (var t in replace) t.Destroy(DestroyMode.Vanish);
            fixtureRealJet = ThingMaker.MakeThing(def, def.MadeFromStuff ? DefDatabase<ThingDef>.GetNamed("Steel") : null);
            GenSpawn.Spawn(fixtureRealJet, center, map, Rot4.West, WipeMode.Vanish);
            if (fixtureRealJet is Building building && building.Faction != Faction.OfPlayer) building.SetFaction(Faction.OfPlayer);
            var jet = fixtureRealJet.TryGetComp<CompPairedJet>();
            var fuel = fixtureRealJet.TryGetComp<CompRefuelable>();
            if (jet == null || fuel == null) throw new InvalidOperationException("Missing real jet components.");
            fuel.Refuel(500f);
            jet.SetPower(0.001f); // deliberately low-power transport compatibility control, not a full-power claim
            fixtureJetWindowRows.Clear(); fixtureJetSourceRows.Clear();
            fixtureJetSyncThermalRows.Clear();
            fixtureJetSyncThermalRows.Add("cycle,gameTick,cell,temperatureC,moisture,storedGaugePa");
            fixtureJetWindowRows.Add("cycle,gameTick,ownerId,centerX,centerZ,width,height,power,fuel,registered,prepared,sources,pumps,elapsedGameTicks,dt,acceleration,substeps,gasQueuePending,running,flamedOut");
            fixtureJetSourceRows.Add("cycle,gameTick,index,inlet,outlet,commandCount,commandTicks,nominalVolumes,requestedRate,rate,head,sweptPerPa,pinInlet,pinOutlet,pinInletPressure,pinOutletPressure,footprint,weights,scaledVolumes,acceptedVolumes,acceptedWater,speed,dirX,dirZ,path");
        }

        private void CaptureFixtureRealJet(int cycle)
        {
            // Capture read-only synchronized room state before checking command ownership.
            // Preserve the last completed solve even when its owner check fails.
            int syncTick=Find.TickManager.TicksGame;
            foreach(int c in autoFixture.DuctRoom.Select(FixtureIndex).OrderBy(i=>i))
                fixtureJetSyncThermalRows.Add(string.Format(Inv,"{0},{1},{2},{3:R},{4:R},{5:R}",cycle,syncTick,c,
                    engine.GetTemperature(c),engine.Moisture.Read[c],engine.StoredPressureAt(c)));
            RegressionEvidencePublication.ReplaceLines(Path.Combine(autoRegressionRoot,"result","jet-sync-thermal.csv"),fixtureJetSyncThermalRows);
            if (fixtureRealJet == null || !fixtureRealJet.Spawned || fixtureRealJet.Map != map
                || fixtureRealJet.Rotation != Rot4.West || !engine.CompressibleActive)
                throw new InvalidOperationException("Real jet owner/pressure mode changed.");
            var jet = fixtureRealJet.TryGetComp<CompPairedJet>();
            var fuel = fixtureRealJet.TryGetComp<CompRefuelable>();
            if (jet == null || fuel == null || jet.Power != 0.001f || airMovers.Any(m => m.Owner != fixtureRealJet))
            {
                var foreign=airMovers.Where(m=>m.Owner!=fixtureRealJet).Select(m=>
                    "id="+m.Id+",key="+m.Key+",owner="+(m.Owner==null?"null":m.Owner.def.defName+":"+m.Owner.thingIDNumber)
                    +",validUntil="+m.ValidUntilTick.ToString("R",Inv));
                throw new InvalidOperationException("Unexpected real jet command/owner: cycle="+cycle+", tick="+syncTick
                    +", jetMissing="+(jet==null)+", fuelMissing="+(fuel==null)+", expectedPower=0.001, actualPower="
                    +(jet==null?"null":jet.Power.ToString("R",Inv))+", registered="+airMovers.Count
                    +", foreign=["+string.Join(";",foreign)+"]");
            }
            int tick = Find.TickManager.TicksGame;
            // Capture only after the actual worker and ordinary main-thread handoff.
            // Pump state objects are retained in nozzlePumpStates after the engine clears its list.
            int n = cycle == 0 ? 0 : nozzleSources.Count;
            int pumps = cycle == 0 ? 0 : nozzlePumpStates.Count;
            if (n != pumps) throw new InvalidOperationException("Real jet source/pump membership differs.");
            fixtureJetWindowRows.Add(string.Format(Inv,"{0},{1},{2},{3},{4},{5},{6},{7:R},{8:R},{9},{10},{11},{12},{13},{14:R},{15:R},{16},{17},{18},{19}",
                cycle,tick,fixtureRealJet.thingIDNumber,fixtureRealJet.Position.x,fixtureRealJet.Position.z,engine.Width,engine.Height,
                jet.Power,fuel.Fuel,airMovers.Count,cycle==0?0:preparedAirMovers.Length,n,pumps,cycle==0?0:lastCompletedSimulationElapsedGameTicks,
                settings.TimeStep,settings.PressureAccelerationScale,cycle==0?0:jetTransport.LastSubsteps,cycle==0?0:completedAirMoverTransfers.Count,
                cycle>0&&jet.IsRunning?1:0,jet.FlamedOut?1:0));
            for (int i=0; i<n; i++)
            {
                var s=nozzleSources[i]; var p=nozzlePumpStates[i];
                if(s.Inlet!=p.Inlet || s.Outlet!=p.Outlet) throw new InvalidOperationException("Real jet source/pump endpoints differ.");
                var commands=preparedAirMovers.Where(c=>c.Inlet==s.Inlet&&c.Outlet==s.Outlet&&c.Settings.ConditionExhaust).ToArray();
                double ticks=0d,nominal=0d;
                foreach(var c in commands) { ticks+=c.ElapsedTicks; nominal+=(double)c.Settings.CubicMetresPerTick*c.ElapsedTicks/c.Settings.AirColumnHeightMetres; }
                string fp=p.InletCells==null?"":string.Join(";",p.InletCells);
                string weights=p.InletWeights==null?"":string.Join(";",p.InletWeights.Select(v=>v.ToString("R",Inv)));
                string path=s.Path==null?"":string.Join(";",s.Path);
                fixtureJetSourceRows.Add(string.Format(Inv,"{0},{1},{2},{3},{4},{5},{6:R},{7:R},{8:R},{9:R},{10:R},{11:R},{12},{13},{14:R},{15:R},{16},{17},{18:R},{19:R},{20:R},{21:R},{22:R},{23:R},{24}",
                    cycle,tick,i,p.Inlet,p.Outlet,commands.Length,ticks,nominal,p.Requested,p.Rate,p.Head,p.SweptPerPa,
                    p.PinInlet?1:0,p.PinOutlet?1:0,p.PinInletPressure,p.PinOutletPressure,fp,weights,s.Volumes,s.AcceptedVolumes,s.AcceptedWater,s.Speed,s.Direction.x,s.Direction.y,path));
            }
            // Write the completed prefix now, so a later abort retains actual data.
            RegressionEvidencePublication.ReplaceLines(Path.Combine(autoRegressionRoot,"result","jet-window.csv"),fixtureJetWindowRows);
            RegressionEvidencePublication.ReplaceLines(Path.Combine(autoRegressionRoot,"result","jet-control.csv"),fixtureJetSourceRows);
        }

        // Pressure-only manufactured nozzle. This exercises the actual native
        // edge/footprint solver and basis exclusion, NOT jet building power,
        // source transport, pinned-room mass transfer, or full thermodynamics.
        // Only called inside the isolated regression worker after normal jets.
        private void ApplyFixtureNozzleUnsafe()
        {
            if (autoFixture == null || regressionOwner != this || !FixtureNozzle) return;
            if (preparedAirMovers.Length != 0) throw new InvalidOperationException("Unexpected air movers in manufactured nozzle fixture.");
            int interior = FixtureIndex(new RegressionFixture.Cell(6, 5));
            int exterior = FixtureIndex(autoFixture.Outside);
            bool outlet = fixtureScenario == "R12Outlet";
            var pump = engine.AddNozzlePump(outlet ? exterior : interior, outlet ? FixtureIndex(autoFixture.Inside) : exterior,
                fixtureScenario == "R12Zero" ? 0f : 0.02f, 100f, false, 0f, false, 0f);
            if (!outlet) engine.SetNozzleInletSpread(pump, 2);
        }
        private void CaptureFixtureRegion(int cycle, string label, HashSet<RegressionFixture.Cell> cells)
        {
            double sum = 0, min = double.PositiveInfinity, max = double.NegativeInfinity, tmin = min, tmax = max, wind = 0, tsum = 0, massProxy = 0;
            foreach (var c in cells)
            {
                int i = FixtureIndex(c);
                double p = engine.StoredPressureAt(i), t = engine.GetTemperature(i), u = engine.VelocityX.Read[i], v = engine.VelocityZ.Read[i];
                if (double.IsNaN(p + t + u + v) || double.IsInfinity(p + t + u + v)) throw new InvalidOperationException("Nonfinite fixture air state.");
                if (fixtureScenario != "Default")
                {
                    double absolute = engine.AmbientSurfacePressurePa + p, kelvin = t + 273.15;
                    if (absolute <= 0 || kelvin <= 0) throw new InvalidOperationException("Invalid thermodynamic proxy input.");
                    tsum += t; massProxy += DuctNetwork.CellVolume * absolute / (287.05 * kelvin);
                }
                sum += p; min = Math.Min(min, p); max = Math.Max(max, p); tmin = Math.Min(tmin, t); tmax = Math.Max(tmax, t); wind = Math.Max(wind, Math.Sqrt(u * u + v * v));
            }
            fixtureRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4:R},{5:R},{6:R},{7:R},{8:R},{9:R}", cycle, Find.TickManager.TicksGame, label, cells.Count, sum / cells.Count, min, max, tmin, tmax, wind));
            if (fixtureScenario != "Default") fixtureThermoRows.Add(string.Format(Inv, "{0},{1},{2},{3},{4:R},{5:R},{6:R}", cycle,
                Find.TickManager.TicksGame, label, cells.Count, engine.AmbientSurfacePressurePa, tsum / cells.Count, massProxy));
            // Conservative experiment abort guard, not a physical correctness gate.
            // The authenticated B03b one-cycle transport trial has its own
            // predeclared envelope, already checked on the full final field.
            if (Math.Max(Math.Abs(min), Math.Abs(max)) > 20000 || wind > B03bTransportRegionWindLimit(cycle))
                throw new InvalidOperationException("Fixture exceeded provisional pressure/wind abort guard.");
        }
    }
}
