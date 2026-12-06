using System;
using System.Globalization;
using System.IO;
using System.Text;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Debug-only, main-thread, process-local. The native profiler is global,
        // so this first harness deliberately accepts only one active map and
        // excludes temporal/subcycled workloads. No state is scribed.
        private static AtmosphereMapComponent regressionOwner;
        private RegressionRun regressionRun;
        private bool regressionLastCycleSucceeded;

        private sealed class RegressionRun
        {
            internal RegressionWindow Window;
            internal LocalAtmosphereEngine Engine;
            internal ExperimentalDuctSolverMode Solver;
            internal LocalAtmosphereProfileMode Profile;
            internal int ObservedSteps, ArmTick, StartTick = -1;
            internal int ProfileGeneration = -1;
            internal object DiagnosticIdentity;
            internal LocalAtmosphereProfileContext StartContext;
            internal string Directory;
            internal bool ProgressWriteWarning;
        }

        internal void ArmRegressionWindow(LocalAtmosphereProfileMode profile, int warmup, int measure, string outputDirectory = null)
        {
            if (!Prefs.DevMode || Find.TickManager == null || Find.TickManager.CurTimeSpeed != TimeSpeed.Paused
                || Find.CurrentMap != map || Find.Maps == null || Find.Maps.Count != 1 || engine == null)
            {
                Log.Warning("[AtmosphereOverhaul] Regression requires developer mode, a paused disposable save, and exactly one loaded map.");
                return;
            }
            if (regressionOwner != null && regressionOwner != this && !Find.Maps.Contains(regressionOwner.map))
                regressionOwner.FinishRegression(false, "map_changed", false);
            if (regressionOwner != null)
            {
                Log.Warning("[AtmosphereOverhaul] A regression window is already armed; cancel it first.");
                return;
            }
            var ctx = CaptureProfileContext();
            if (!ctx.CompressibleActive || ctx.TemporalPatchesActive || ctx.GlobalSubcyclingActive
                || ctx.DiagnoseCompressibleSolve)
            {
                Log.Warning("[AtmosphereOverhaul] Regression window v1 requires compressible pressure, no temporal patches/subcycling, and legacy residual diagnostics off.");
                return;
            }
            var solver = LocalAtmosphereEngine.ExperimentalDuctMode;
            if (profile == LocalAtmosphereProfileMode.Off && solver == ExperimentalDuctSolverMode.Legacy)
            {
                Log.Warning("[AtmosphereOverhaul] Select an experimental duct solver for numerical windows. Legacy controls use Summary/Detailed.");
                return;
            }
            try
            {
                string dir = outputDirectory ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "AO-DuctDiagnostics", "regression", DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff", CultureInfo.InvariantCulture)
                    + "_" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(dir);
                engine.StopCoupledDiagnostics();
                LocalAtmosphereProfiler.SetMode(LocalAtmosphereProfileMode.Off, ctx);
                regressionRun = new RegressionRun { Window = new RegressionWindow(warmup, measure), Engine = engine,
                    Solver = solver, Profile = profile, ObservedSteps = completedSteps, ArmTick = Find.TickManager.TicksGame,
                    Directory = dir };
                regressionOwner = this;
                WriteRegressionProgress(regressionRun, "armed");
                Log.Message("[AtmosphereOverhaul] Regression armed: " + solver + ", " + profile + ", warmup " + warmup
                    + ", measurement " + measure + " completed cycles. "
                    + (autoFixture != null ? "Automatic run; supervise physical conditions. " : "Unpause manually; supervise physical conditions. ")
                    + "Output: " + dir);
            }
            catch (Exception ex) { Log.Warning("[AtmosphereOverhaul] Regression arm failed: " + ex); }
        }

        // Called only from the map tick after native task synchronization. A save
        // can synchronize a task too: the completedSteps delta is still observed
        // here, outside Scribe, before a new task is launched.
        private bool RegressionAfterSynchronization()
        {
            var owner = regressionOwner;
            if (owner == null) return false;
            if (owner != this)
            {
                owner.FinishRegression(false, "map_changed", false);
                return false;
            }
            var r = regressionRun;
            try
            {
                if (!RegressionConditions(r)) { FinishRegression(false, "conditions_changed", true); return true; }
                int delta = completedSteps - r.ObservedSteps;
                if (delta == 0) return false;
                r.ObservedSteps = completedSteps;
                if (delta != 1) { FinishRegression(false, "completion_count_changed", true); return true; }
                int previousMeasured = r.Window.MeasuredCompleted;
                var transition = r.Window.AfterCompletion(regressionLastCycleSucceeded);
                if (autoFixture != null && r.Profile == LocalAtmosphereProfileMode.Off && r.Window.MeasuredCompleted > previousMeasured)
                    CaptureFixtureRows(r.Window.MeasuredCompleted);
                if (transition == RegressionWindow.Transition.Failed)
                { FinishRegression(false, "simulation_failed", true); return true; }
                if (transition == RegressionWindow.Transition.Complete)
                {
                    if (autoFixture != null && r.Profile != LocalAtmosphereProfileMode.Off)
                    { engine.EnsureAirMoverConnectivity(); ValidateFixtureTopology(); }
                    FinishRegression(true, "target_reached", true); return true;
                }
                if (transition == RegressionWindow.Transition.StartMeasurement) BeginRegressionMeasurement(r);
                else if (r.Window.Started)
                {
                    int count = r.Window.Measuring ? r.Window.MeasuredCompleted : r.Window.WarmupCompleted;
                    if (count > 0 && count % 10 == 0)
                        WriteRegressionProgress(r, r.Window.Measuring ? "measurement" : "warmup");
                }
                return false;
            }
            catch (Exception ex)
            {
                Log.Warning("[AtmosphereOverhaul] Regression synchronization failed: " + ex);
                FinishRegression(false, "harness_exception", true, ex, "after_synchronization");
                return true;
            }
        }

        private bool RegressionBeforeLaunch()
        {
            if (regressionOwner != this) return true;
            try
            {
                var r = regressionRun;
                if (!RegressionConditions(r)) { FinishRegression(false, "conditions_changed", true); return false; }
                bool first = !r.Window.Started;
                if (r.Window.BeforeLaunch() == RegressionWindow.Transition.StartMeasurement) BeginRegressionMeasurement(r);
                else if (first) WriteRegressionProgress(r, "warmup");
                return true;
            }
            catch (Exception ex)
            {
                Log.Warning("[AtmosphereOverhaul] Regression launch failed: " + ex);
                FinishRegression(false, "harness_exception", true, ex, "before_launch");
                return false;
            }
        }

        private bool RegressionConditions(RegressionRun r)
        {
            return r != null && Prefs.DevMode && r.Engine == engine && Find.CurrentMap == map
                && Find.Maps != null && Find.Maps.Count == 1 && settings.CompressiblePressure > 0f
                && !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling
                && !LocalAtmosphereEngine.DiagnoseCompressibleSolve
                && r.Engine.ActiveCoupledDiagnosticsIdentity == r.DiagnosticIdentity
                && LocalAtmosphereEngine.ExperimentalDuctMode == r.Solver
                && (r.StartTick < 0 || (settings.PressureIterations == r.StartContext.PressureIterations
                    && settings.CompressibleSolver == r.StartContext.CompressibleSolver
                    && settings.CompressibleAdaptive == r.StartContext.CompressibleAdaptive
                    && settings.TimeStep == r.StartContext.TimeStep
                    && AtmosphereOverhaulSettings.SimulationIntervalTicks == r.StartContext.SimulationIntervalGameTicks))
                && LocalAtmosphereProfiler.Mode == (r.StartTick < 0 ? LocalAtmosphereProfileMode.Off : r.Profile)
                && (r.StartTick < 0 || r.Profile == LocalAtmosphereProfileMode.Off
                    || LocalAtmosphereProfiler.ActiveGeneration == r.ProfileGeneration);
        }

        private void BeginRegressionMeasurement(RegressionRun r)
        {
            // Progress I/O precedes activation of the measurement instruments.
            WriteRegressionProgress(r, "measurement");
            r.StartContext = CaptureProfileContext();
            r.StartTick = r.StartContext.GameTick;
            if (r.Profile == LocalAtmosphereProfileMode.Off)
            {
                r.Engine.StartCoupledDiagnostics(r.StartTick);
                r.DiagnosticIdentity = r.Engine.ActiveCoupledDiagnosticsIdentity;
            }
            else
            {
                r.Engine.StopCoupledDiagnostics();
                LocalAtmosphereProfiler.SetMode(r.Profile, r.StartContext);
                r.ProfileGeneration = LocalAtmosphereProfiler.ActiveGeneration;
            }
        }

        // Append-only milestone log, outside solver/profiler scopes. Retain the
        // last completed milestone even if the client is closed before export.
        // Observability is best effort and must not abort a numerical window.
        private void WriteRegressionProgress(RegressionRun r, string phase)
        {
            if (autoFixture == null) return;
            try
            {
                var tickManager = Find.TickManager;
                string line = string.Format(CultureInfo.InvariantCulture,
                    "{0}\t{1}/{2}\t{3}/{4}\t{5}\t{6}\t{7:O}\n", phase,
                    r.Window.WarmupCompleted, r.Window.WarmupTarget,
                    r.Window.MeasuredCompleted, r.Window.MeasureTarget,
                    tickManager == null ? -1 : tickManager.TicksGame,
                    tickManager == null ? "unknown" : tickManager.CurTimeSpeed.ToString(), DateTime.UtcNow);
                File.AppendAllText(Path.Combine(r.Directory, "progress.tsv"), line, Encoding.UTF8);
            }
            catch (Exception ex)
            {
                if (!r.ProgressWriteWarning)
                {
                    r.ProgressWriteWarning = true;
                    Log.Warning("[AtmosphereOverhaul] Regression progress write failed (continuing): " + ex);
                }
            }
        }

        internal static void CancelRegressionWindow()
        {
            var owner = regressionOwner;
            if (owner != null) owner.FinishRegression(false, "manual_cancel", true);
            else Log.Message("[AtmosphereOverhaul] No regression window armed.");
        }

        private void FinishRegression(bool completed, string reason, bool pause, Exception failure = null, string stage = null)
        {
            var r = regressionRun;
            if (r == null) return;
            // Clear ownership before logging/export, even if output fails.
            regressionRun = null;
            regressionOwner = null;
            try
            {
                if (pause && Find.TickManager != null) Find.TickManager.Pause();
                int tick = Find.TickManager != null ? Find.TickManager.TicksGame : -1;
                WriteRegressionProgress(r, completed ? "exporting" : "aborting");
                if (failure != null)
                {
                    // Preserve the cause even if a game log is outside the isolated
                    // save-data directory. Do not suppress it if export later fails.
                    try
                    {
                        File.WriteAllText(Path.Combine(r.Directory, "failure.txt"),
                            "stage=" + stage + "\nmapId=" + map.uniqueID + "\ngameTick=" + tick
                            + "\ncompletedSteps=" + completedSteps + "\nobservedSteps=" + r.ObservedSteps
                            + "\nmeasurementCompleted=" + r.Window.MeasuredCompleted
                            + "\nsimulationTask=" + (simulationTask == null ? "null" : simulationTask.Status.ToString())
                            + "\n" + failure, Encoding.UTF8);
                    }
                    catch (Exception ex) { Log.Warning("[AtmosphereOverhaul] Regression failure detail export failed: " + ex); }
                }
                r.Engine.StopCoupledDiagnostics();
                if (r.StartTick >= 0)
                {
                    string data = r.Profile == LocalAtmosphereProfileMode.Off
                        ? r.Engine.ExportCoupledDiagnostics(map.uniqueID, tick)
                        : LocalAtmosphereProfiler.ExportJson(tick);
                    if (data != null) File.WriteAllText(Path.Combine(r.Directory, "evidence.json"), data, Encoding.UTF8);
                }
                if (autoFixture != null && fixtureRows.Count > 1)
                {
                    File.WriteAllLines(Path.Combine(r.Directory, "trajectory.csv"), fixtureRows, Encoding.UTF8);
                    File.WriteAllLines(Path.Combine(r.Directory, "flows.csv"), fixtureFlowRows, Encoding.UTF8);
                }
                // Written last; absence means incomplete export, never a pass.
                var b = new StringBuilder();
                b.Append("{\"schema\":\"ao.regression-window.v1\",\"status\":\"").Append(completed ? "completed" : "aborted")
                    .Append("\",\"reason\":\"").Append(reason).Append("\",\"solver\":\"").Append(r.Solver)
                    .Append("\",\"profile\":\"").Append(r.Profile).Append("\",\"assemblyMvid\":\"")
                    .Append(typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D"))
                    .Append("\",\"mapId\":").Append(map.uniqueID).Append(",\"armTick\":").Append(r.ArmTick)
                    .Append(",\"startTick\":").Append(r.StartTick).Append(",\"endTick\":").Append(tick)
                    .Append(",\"warmupTarget\":").Append(r.Window.WarmupTarget).Append(",\"warmupCompleted\":").Append(r.Window.WarmupCompleted)
                    .Append(",\"measurementTarget\":").Append(r.Window.MeasureTarget).Append(",\"measurementCompleted\":").Append(r.Window.MeasuredCompleted)
                    .Append(",\"pressureIterations\":").Append(r.StartContext.PressureIterations)
                    .Append(",\"intervalTicks\":").Append(r.StartContext.SimulationIntervalGameTicks)
                    .Append(",\"lastCompletedIntervalAtStart\":").Append(r.StartContext.LastSimulationElapsedGameTicks).Append('}');
                string tmp = Path.Combine(r.Directory, "run.json.tmp");
                File.WriteAllText(tmp, b.ToString(), Encoding.UTF8);
                File.Move(tmp, Path.Combine(r.Directory, "run.json"));
                Log.Message("[AtmosphereOverhaul] Regression " + (completed ? "completed" : "aborted") + ": " + reason + "; " + r.Directory);
            }
            catch (Exception ex) { Log.Warning("[AtmosphereOverhaul] Regression export failed: " + ex); }
            finally
            {
                autoFixture = null; fixtureRows.Clear(); fixtureFlowRows.Clear();
                LocalAtmosphereProfiler.SetMode(LocalAtmosphereProfileMode.Off, default(LocalAtmosphereProfileContext));
            }
        }
    }
}
