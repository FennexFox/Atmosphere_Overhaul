using System;
using System.Globalization;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Opt-in only, after the prepared-save identity and isolated-path gates.
        // Never persisted. Each probe has its own disposable replay process.
        private string nativeProbe, nativeProbeDirectory, nativeProbeError = "none";
        private int nativeProbeInitialSteps, nativeProbeFaultTick = -1, nativeProbeFaultMeasured = -1;
        private bool nativeProbeInjected, nativeProbeArmRejected, nativeProbeFaultCollected;
        private bool nativeProbeExportAttempt, nativeProbeCapturesActive;

        private void ConfigureNativeProbe(string result, ExperimentalDuctSolverMode solver,
            LocalAtmosphereProfileMode profile, int warmup, int measure)
        {
            string mode = Environment.GetEnvironmentVariable("AO_REGRESSION_NATIVE_PROBE");
            if (string.IsNullOrEmpty(mode) || mode == "None") return;
            bool wall = mode == "WallLeak";
            bool fault = mode == "Arm" || mode == "FineFault" || mode == "Export";
            bool temporal = Environment.GetEnvironmentVariable("AO_REGRESSION_TEMPORAL_PROBE") == "1";
            if ((!wall && !fault) || !Prefs.DevMode || autoFixture == null
                || Environment.GetEnvironmentVariable("AO_REGRESSION_OPERATION") != "run"
                || Environment.GetEnvironmentVariable("AO_REGRESSION_SAVE_BASE") != "0"
                || solver != ExperimentalDuctSolverMode.CoupledCoarse || profile != LocalAtmosphereProfileMode.Off
                || warmup != 0 || regressionJacobiSweeps != 0
                || Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") != "1"
                || ReadRegressionInt("AO_REGRESSION_STIFFNESS_DIVISOR", 0, 1024) != 0
                || ReadRegressionInt("AO_REGRESSION_DUCT_PRESSURE_PA", 1, 4000) != 200
                || ReadRegressionInt("AO_REGRESSION_LOBE_PRESSURE_DIFFERENCE_PA", 1, 4000) != 200
                || (fault && (autoFixture.Name != "C" || fixtureScenario != "R10" || measure != 10
                    || temporal != (mode != "Arm")))
                || (wall && (!autoFixture.Partitioned || fixtureScenario != "Default" || temporal || measure != 5
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_FAN_SCHEDULE") != "0:0"
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_DOOR_SCHEDULE") != "0:0,1:1,2:0"
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_VENT_SCHEDULE") != "0:0,3:1,4:0"
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_GRILLE_SCHEDULE") != "0:1"
                    || Environment.GetEnvironmentVariable("AO_REGRESSION_DUCT_SCHEDULE") != "0:1")))
                throw new InvalidOperationException("Unsupported isolated native probe context.");
            nativeProbeDirectory = result;
            nativeProbeInitialSteps = completedSteps;
            nativeProbe = mode;
        }

        private void PrepareNativeArmProbe(string result)
        {
            if (nativeProbe != "Arm") return;
            // A directory at the file name fails the *real* AppendAllText call.
            string path = Path.Combine(result, "progress.tsv");
            if (File.Exists(path) || Directory.Exists(path)) throw new IOException("Arm probe path not fresh.");
            Directory.CreateDirectory(path);
            nativeProbeInjected = true;
        }

        private void RecordNativeArmWriteError(Exception ex)
        {
            if (nativeProbe == "Arm" && nativeProbeInjected)
                nativeProbeError = ex.GetType().Name;
        }

        private bool InjectNativeFineFault(int currentTick)
        {
            if (nativeProbe != "FineFault" || nativeProbeInjected || regressionOwner != this
                || !regressionTemporalProbe || regressionRun == null || !regressionRun.Window.Measuring
                || regressionRun.Window.MeasuredCompleted < 1 || simulationTask != null || patchSimulationTask != null)
                return false;
            // Deterministic stand-in for completion between scheduler checks.
            // Exercise the native completion/observation path, not a timing race.
            // Do not overwrite a real handle or execute any synthetic physics.
            var failure = new InvalidOperationException("AO native fine-task fault probe");
            var tcs = new TaskCompletionSource<bool>();
            tcs.SetException(failure);
            Task faulted = tcs.Task;
            var observed = faulted.Exception; // observe synthetic exception to avoid unobserved-task noise
            patchSimulationException = failure;
            patchSimulationTask = faulted;
            nativeProbeFaultTick = currentTick;
            nativeProbeFaultMeasured = regressionRun.Window.MeasuredCompleted;
            nativeProbeInjected = faulted.IsFaulted && observed != null;
            return true;
        }

        private void ObserveNativeFineFaultCollection()
        {
            nativeProbeFaultCollected = regressionTemporalFault && patchSimulationTask == null
                && patchSimulationException == null;
        }

        private void ObserveNativeFinishEntry(RegressionRun r)
        {
            if (nativeProbe != "FineFault" && nativeProbe != "Export") return;
            nativeProbeCapturesActive = r.DiagnosticIdentity != null
                && r.Engine.ActiveCoupledDiagnosticsIdentity == r.DiagnosticIdentity
                && r.MatrixTrace && r.Engine.RegressionMatrixTraceEnabled
                && regressionObservation != null && temporalPatchManager.RegressionObservation == regressionObservation;
        }

        private void PrepareNativeExportProbe(string directory)
        {
            if (nativeProbe != "Export") return;
            string path = Path.Combine(directory, "simulation-observation.json");
            if (File.Exists(path) || Directory.Exists(path)) throw new IOException("Export probe path not fresh.");
            Directory.CreateDirectory(path);
            nativeProbeInjected = true;
            nativeProbeExportAttempt = true;
        }

        private static string NativeBit(bool value) { return value ? "1" : "0"; }
        private static string NativeInt(int value) { return value.ToString(CultureInfo.InvariantCulture); }

        private void WriteNativeProbeResult(string reason, bool completed, int measured)
        {
            string mode = nativeProbe;
            nativeProbe = null; // one shot, even if publication fails
            try
            {
                // Publish after real cleanup, even when ordinary run.json cannot be written.
                string[] rows = {
                    "schema=ao.native-probe.v1", "mode=" + mode,
                    "assemblyMvid=" + typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D"),
                    "mapId=" + NativeInt(map.uniqueID), "reason=" + reason,
                    "finishCompleted=" + NativeBit(completed), "measured=" + NativeInt(measured),
                    "completedDelta=" + NativeInt(completedSteps - nativeProbeInitialSteps),
                    "injected=" + NativeBit(nativeProbeInjected), "error=" + nativeProbeError,
                    "armRejected=" + NativeBit(nativeProbeArmRejected),
                    "faultCollected=" + NativeBit(nativeProbeFaultCollected),
                    "faultTick=" + NativeInt(nativeProbeFaultTick), "faultMeasured=" + NativeInt(nativeProbeFaultMeasured),
                    "capturesActiveBeforeFinish=" + NativeBit(nativeProbeCapturesActive),
                    "exportWriteAttempt=" + NativeBit(nativeProbeExportAttempt),
                    "paused=" + NativeBit(Find.TickManager != null && Find.TickManager.CurTimeSpeed == TimeSpeed.Paused),
                    "ownerCleared=" + NativeBit(regressionOwner == null), "runCleared=" + NativeBit(regressionRun == null),
                    "fixtureCleared=" + NativeBit(autoFixture == null),
                    "tasksCleared=" + NativeBit(simulationTask == null && patchSimulationTask == null && patchSimulationException == null),
                    "diagnosticsOff=" + NativeBit(engine.ActiveCoupledDiagnosticsIdentity == null && engine.ActiveRegressionSolveTrace == null),
                    "matrixOff=" + NativeBit(!engine.RegressionMatrixTraceEnabled),
                    "observationOff=" + NativeBit(regressionObservation == null && temporalPatchManager.RegressionObservation == null),
                    "temporalProbeOff=" + NativeBit(!regressionTemporalProbe && !regressionTemporalFault),
                    "profilerOff=" + NativeBit(LocalAtmosphereProfiler.Mode == LocalAtmosphereProfileMode.Off)
                };
                string path = Path.Combine(nativeProbeDirectory, "native-probe.txt");
                File.WriteAllLines(path + ".tmp", rows, Encoding.UTF8);
                File.Move(path + ".tmp", path);
            }
            catch (Exception ex) { Log.Error("[AtmosphereOverhaul] Native probe result export failed: " + ex); }
            finally { nativeProbeExportAttempt = false; }
        }

        private string NativeWallPair(RegressionFixture.Cell center)
        {
            // Both fixture barriers are east/west aligned single-cell walls.
            // Read the existing table; do NOT rebuild it here (would mask the defect).
            int a = FixtureIndex(new RegressionFixture.Cell(center.X - 1, center.Z));
            int b = FixtureIndex(new RegressionFixture.Cell(center.X + 1, center.Z));
            int c = FixtureIndex(center);
            var table = engine.WallLeak;
            int count = 0;
            double air = 0, heat = 0;
            if (table != null)
                for (int i = 0; i < table.Count; i++)
                    if ((table.A[i] == a && table.B[i] == b) || (table.A[i] == b && table.B[i] == a))
                    { count++; air += table.AirConductance[i]; heat += table.HeatConductance[i]; }
            return string.Join(",", new[] { NativeInt(a), NativeInt(c), NativeInt(b),
                engine.ObstacleMask[a].ToString("R", Inv), engine.ObstacleMask[c].ToString("R", Inv),
                engine.ObstacleMask[b].ToString("R", Inv), NativeInt(count), air.ToString("R", Inv), heat.ToString("R", Inv) });
        }

        private void ObserveNativeWallLeak(string stage, int completed)
        {
            if (nativeProbe != "WallLeak") return;
            // Called under engineLock immediately after the real refresh, before
            // the next solve, including the initial prepared replay initialization.
            string path = Path.Combine(nativeProbeDirectory, "wall-leak-probe.csv");
            if (stage == "initial")
                File.WriteAllText(path, "stage,completed,gameTick,mapId,assemblyMvid,doorOpen,ventOpen,tableCount," +
                    "doorA,doorCenter,doorB,doorMaskA,doorMaskCenter,doorMaskB,doorPairs,doorAir,doorHeat," +
                    "ventA,ventCenter,ventB,ventMaskA,ventMaskCenter,ventMaskB,ventPairs,ventAir,ventHeat\n", Encoding.UTF8);
            File.AppendAllText(path, string.Join(",", new[] { stage, NativeInt(completed), NativeInt(Find.TickManager.TicksGame),
                NativeInt(map.uniqueID), typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D"),
                NativeBit(GetFixtureDoor().Open), NativeBit(GetFixtureVent(autoFixture).IsOpen),
                NativeInt(engine.WallLeak == null ? -1 : engine.WallLeak.Count),
                NativeWallPair(autoFixture.ExteriorDoor), NativeWallPair(autoFixture.InteriorVent) }) + "\n", Encoding.UTF8);
        }
    }
}
