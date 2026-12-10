using System;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Only set after launcher, prepared-save hash and identity checks.
        private bool regressionTemporalProbe;
        private bool regressionTemporalFault;
        private SimulationObservation regressionObservation;

        private void EnableRegressionTemporalProbe()
        {
            if (Environment.GetEnvironmentVariable("AO_REGRESSION_TEMPORAL_PROBE") != "1") return;
            string affineProtocol = Environment.GetEnvironmentVariable("AO_REGRESSION_B05_AFFINE");
            bool affineTemporal = affineProtocol == "v6-r10-aggregate"
                && fixtureScenario == "R10" && Environment.GetEnvironmentVariable("AO_REGRESSION_SOLVER") == "RhsOnly"
                && Environment.GetEnvironmentVariable("AO_REGRESSION_MEASURE") == "40"
                && Environment.GetEnvironmentVariable("AO_REGRESSION_NATIVE_PROBE") == "None"
                && Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") == "0"
                && string.IsNullOrEmpty(Environment.GetEnvironmentVariable("AO_REGRESSION_B05_JET_FAULT"))
                && string.Equals(Environment.GetEnvironmentVariable("AO_REGRESSION_BASE_SHA256"),
                    "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D", StringComparison.OrdinalIgnoreCase);
            if (autoFixture == null || autoFixture.Name != "C"
                || (fixtureScenario != "R09" && fixtureScenario != "R10")
                || Environment.GetEnvironmentVariable("AO_REGRESSION_OPERATION") != "run"
                || Environment.GetEnvironmentVariable("AO_REGRESSION_SAVE_BASE") != "0"
                || Environment.GetEnvironmentVariable("AO_REGRESSION_PROFILE") != "Off"
                || (Environment.GetEnvironmentVariable("AO_REGRESSION_SOLVER") == "RhsOnly" && !affineTemporal)
                || (!string.IsNullOrEmpty(affineProtocol) && !affineTemporal)
                || regressionJacobiSweeps != 0
                || ReadRegressionInt("AO_REGRESSION_MEASURE", 2, 40) < 2
                || ReadRegressionInt("AO_REGRESSION_WARMUP", 0, 0) != 0
                || AtmosphereOverhaulSettings.SimulationIntervalTicks != 6
                || temporalPatchManager.Active || temporalPatchManager.UseGlobalSubcycling)
                throw new InvalidOperationException("Temporal probe requires isolated C R09/R10, fixed six-tick interval, numerical zero-warmup replay.");
            regressionTemporalProbe = true;
            regressionTemporalFault = false;
            RefreshRuntimeSettings();
        }

        private void ApplyRegressionTemporalSettings()
        {
            if (!regressionTemporalProbe) return;
            // Native settings scaling for 3 and 6 ticks; do not set global tuning.
            settings.EnableTemporalPatches = 1f;
            settings.PatchActivationIntervalTicks = 6;
            settings.PatchSubstepTicks = 3;
        }

        private void StartRegressionTemporalObservation()
        {
            if (!regressionTemporalProbe) return;
            regressionObservation = new SimulationObservation(FixtureIndex(autoFixture.Inside));
            temporalPatchManager.RegressionObservation = regressionObservation;
        }

        private void SeedRegressionTemporalDetection(int coarseInterval)
        {
            if (!regressionTemporalProbe || regressionObservation == null) return;
            // Manufactured detection-only risk, not a source injected into the
            // thermodynamic fields or source journal. Refresh every coarse cycle.
            temporalPatchManager.ConsiderCell(regressionObservation.TargetCell,
                settings.PatchSafeDivergence, 0f, 0f, 0f, engine, settings, coarseInterval);
        }
    }
}
