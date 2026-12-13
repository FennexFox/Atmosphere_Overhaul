using System;
using System.IO;
using System.Globalization;
using System.Text;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Owned by one isolated replay, never scribed or a production setting.
        // A low-pressure pilot cannot be resumed on this map: exit the client.
        private bool b03bLiveOwned, b03bLiveQuarantined;
        private string b03bLiveDirectory;
        private DuctNetwork b03bLiveNetwork;
        private static void B03bLiveNeed(bool ok, string reason)
        { if (!ok) throw new InvalidOperationException("B03b live pilot: " + reason); }
        private static string LiveRequest(string key) => Environment.GetEnvironmentVariable("AO_REGRESSION_" + key);
        private string LiveIdentity(string schema)
        {
            return "{\"schema\":\"" + schema + "\",\"runId\":\"" + Directory.GetParent(b03bLiveDirectory).Name
                + "\",\"assemblyMvid\":\"" + typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D") + "\"";
        }
        private static string LiveBool(bool value) => value ? "true" : "false";
        private void LiveWrite(string file, string value)
        {
            string path = Path.Combine(b03bLiveDirectory, file);
            using (var f = new FileStream(path + ".tmp", FileMode.CreateNew, FileAccess.Write))
            using (var w = new StreamWriter(f, new UTF8Encoding(false))) w.Write(value);
            File.Move(path + ".tmp", path);
        }
        private void B03bLiveArm(RegressionFixture f, string directory)
        {
            // Called only after actual replay isolation/save/map/MVID verification.
            bool candidate = LiveRequest("DYNAMIC_PORT") == "1";
            bool affine = LiveRequest("B06_PROJECTION") == "v1";
            if (affine)
            {
                foreach (string flag in new[] { "B03B_LIVE", "B03B_OBSERVE", "B03B_TRANSPORT", "B03B_WEIGHTED_JACOBI", "DYNAMIC_PORT", "DYNAMIC_PORT_COARSE", "MATRIX_TRACE", "JACOBI_SWEEPS" })
                    B03bLiveNeed(LiveRequest(flag) == "0", "conflicting B06 flag " + flag);
                foreach (string flag in new[] { "DYNAMIC_PORT_PROTOCOL", "B04_AFFINE", "B04_ARM", "B04_FAULT", "B04_CONTROL_ROWS", "B04_FIXED_OMEGA", "B04_SOURCE_ENVELOPE", "B04_ENVELOPE_DIAG", "B05_AFFINE", "B05_CONTROL_ROWS", "B05_JET_FAULT" })
                    B03bLiveNeed(string.IsNullOrEmpty(LiveRequest(flag)), "conflicting B06 protocol " + flag);
                B03bLiveNeed(LiveRequest("DYNAMIC_PORT_FAULT") == "None" && LiveRequest("GUARDED_PORT_FAULT") == "None"
                    && LiveRequest("FAN_SCHEDULE") == "0:0" && LiveRequest("VENT_SCHEDULE") == "0:0"
                    && LiveRequest("DOOR_SCHEDULE") == "0:0" && LiveRequest("GRILLE_SCHEDULE") == "0:1"
                    && LiveRequest("DUCT_SCHEDULE") == "0:1" && LiveRequest("GRILLE_PORT") == "insideA", "B06 passive schedule");
            }
            B03bLiveNeed(!b03bLiveOwned && regressionOwner == null && Find.Maps.Count == 1 && Prefs.DevMode
                && f.Name == "C" && f.RoomWidth == 12 && f.RoomHeight == 12 && f.CorridorLength == 9 && f.CorridorWidth == 1
                && f.DuctPressurePa == 1 && f.LobePressureDifferencePa == (LocalAtmosphereEngine.B03bNominalRequested ? 200 : 1600)
                && LocalAtmosphereEngine.B03bNominalScopeAllowed
                && LiveRequest("OPERATION") == "run" && LiveRequest("SAVE_BASE") == "0"
                && LiveRequest("SCENARIO") == "Default" && LiveRequest("PROFILE") == "Off"
                && LiveRequest("WARMUP") == "0" && LiveRequest("MEASURE") == "1"
                && LiveRequest("B03B_MANUFACTURED") == "0" && LiveRequest("NATIVE_PROBE") == "None"
                && (affine ? LiveRequest("SOLVER") == "RhsOnly" : candidate ? LiveRequest("DYNAMIC_PORT_PROTOCOL") == "B03b-v1"
                    && LiveRequest("B03B_OBSERVE") == "0" && LiveRequest("MATRIX_TRACE") == "0"
                    && LiveRequest("SOLVER") == "RhsOnly"
                    && LocalAtmosphereEngine.B03bRollbackRequestAllowed(LiveRequest("DYNAMIC_PORT_FAULT"),
                        LiveRequest("DYNAMIC_PORT_COARSE"), LiveRequest("JACOBI_SWEEPS"))
                    : LiveRequest("B03B_OBSERVE") == "1" && LiveRequest("MATRIX_TRACE") == "1"
                    && (LiveRequest("SOLVER") == "Legacy" || LiveRequest("SOLVER") == "CoupledCoarse"))
                && (LiveRequest("JACOBI_SWEEPS") == "0" || LiveRequest("JACOBI_SWEEPS") == "23")
                && string.Equals(LiveRequest("BASE_SHA256"), "66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d", StringComparison.OrdinalIgnoreCase),
                "unsupported request");
            foreach (string flag in new[] { "GUARDED_PORT", "FROZEN_PRESSURE", "FROZEN_COUPLED", "FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION", "ATMOSPHERIC_CORRECTION", "VENT_TRANSITION", "MULTI_AGGREGATE", "TEMPORAL_PROBE", "E4_TIMING", "C_BASE_SWEEP", "STIFFNESS_DIVISOR" })
                B03bLiveNeed(LiveRequest(flag) == "0", "conflicting flag " + flag);
            B03bLiveNeed(!SimulationRunning && !gasManager.HasRunningTask && !gasManager.HasPendingDuctGas
                && !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling, "unsettled replay");
#if AO_B10_BOUNDED
            if (!string.IsNullOrEmpty(LiveRequest("B10_EPOCH_TRANSPORT")))
            {
                B03bLiveNeed(affine && !candidate && LiveRequest("B10_SCHEDULE") == "BoundedInterior" &&
                    LiveRequest("B10_EPOCH_TRANSPORT") == "1" && !B03bTransportRequested, "invalid epoch continuation");
                engine.ArmB06EpochTransport();
            }
#endif
            B03bTransportCheckRequest(candidate);
            b03bLiveDirectory = directory;
            b03bLiveOwned = true;
            engine.AmbientSurfacePressurePa = LocalAtmosphereEngine.B03bExpectedAmbientPa;
        }
        // The prepared save uses a lossy pressure codec. It can turn zero
        // gauge pressure into -4.625 Pa; do not inherit that background in a
        // 1 Pa pilot. Preserve every already seeded fixture cell, normalize
        // ONLY the stored gauge field outside it, never the production codec.
        private void B03bLiveNormalizePressureField()
        {
            var f = autoFixture;
            var stored = engine.StoredPressurePa;
            B03bLiveNeed(f != null && f.Name == "C" && engine.Width == 250 && engine.Height == 250
                && stored != null && stored.Length == engine.Size, "pressure initialization scope");
            var expected = new float[engine.Size];
            foreach (var cell in f.Air)
            {
                int i = FixtureIndex(cell);
                float gauge = f.InitialGaugePa(cell);
                B03bLiveNeed(engine.ObstacleMask[i] > 0f && stored[i] == gauge, "fixture seed differs at " + i);
                expected[i] = gauge;
            }
            int outside = FixtureIndex(f.Outside);
            B03bLiveNeed(engine.ObstacleMask[outside] > 0f && stored[outside] == 0f, "outside seed differs");
            int nonzero = 0, normalized = 0;
            float low = 0f, high = 0f;
            for (int i = 0; i < stored.Length; i++)
            {
                if (expected[i] != 0f) { nonzero++; continue; }
                if (stored[i] != 0f)
                {
                    normalized++;
                    low = Math.Min(low, stored[i]); high = Math.Max(high, stored[i]);
                }
            }
            B03bLiveNeed(nonzero == 323, "unexpected seeded pressure cell count");
            for (int i = 0; i < stored.Length; i++)
                if (expected[i] == 0f) stored[i] = 0f;
            engine.B03bLiveExpectedGauge = expected;
            engine.B03bLiveCheckExpectedStored();
            // InitializeFixtureAir published the original field. Publish the
            // normalized one before arming the isolated one-shot run.
            engine.PublishSnapshot();
            LiveWrite("b03b-live-pressure-init.json", LiveIdentity("ao.b03b-live-pressure-init.v1")
                + ",\"width\":250,\"height\":250,\"nonzeroSeedCells\":323,\"zeroGaugeCells\":62177"
                + ",\"normalizedCells\":" + normalized
                + ",\"priorBackgroundMinPa\":" + low.ToString("R", CultureInfo.InvariantCulture)
                + ",\"priorBackgroundMaxPa\":" + high.ToString("R", CultureInfo.InvariantCulture)
                + ",\"verifiedStoredField\":true}");
        }
        private void B03bLiveSeedReady()
        {
            B03bLiveNeed(engine.CompressibleActive && engine.AmbientSurfacePressurePa == LocalAtmosphereEngine.B03bExpectedAmbientPa
                && ductNetwork != null && !gasManager.HasPendingDuctGas, "seed state");
            engine.B03bLiveCheckStoredField();
            B03bLiveNormalizePressureField();
            b03bLiveNetwork = ductNetwork;
            b03bLiveNetwork.B03bLiveNeutralNodes(true, engine.AmbientSurfacePressurePa);
            engine.B03bLiveOwned = true;
            var b = new StringBuilder(LiveIdentity("ao.b03b-live-seed.v1"));
            b.Append(",\"ambientPa\":").Append(((double)engine.AmbientSurfacePressurePa).ToString("R", CultureInfo.InvariantCulture))
                .Append(",\"ductSeedPa\":1,\"lobeDifferencePa\":").Append(LocalAtmosphereEngine.B03bNominalRequested ? 200 : 1600)
                .Append(",\"nodeCount\":").Append(b03bLiveNetwork.NodeCount);
            b.Append(",\"nodePressureAbs\":[");
            for (int i=0;i<b03bLiveNetwork.NodeCount;i++) { if(i!=0)b.Append(','); b.Append(b03bLiveNetwork.NodePressureAbs[i].ToString("R",CultureInfo.InvariantCulture)); }
            b.Append("],\"nodeAmount\":[");
            for (int i=0;i<b03bLiveNetwork.NodeCount;i++) { if(i!=0)b.Append(','); b.Append(b03bLiveNetwork.NodeAmount[i].ToString("R",CultureInfo.InvariantCulture)); }
            b.Append("],\"zeroFlowHistory\":true,\"unitThrottle\":true}");
            LiveWrite("b03b-live-seed.json", b.ToString());
        }
        private void B03bLivePrepare()
        {
            B03bLiveNeed(b03bLiveOwned && engine.B03bLiveOwned && ReferenceEquals(regressionOwner,this)
                && engine.CompressibleActive && settings.CompressiblePressure > 0f
                && engine.AmbientSurfacePressurePa == LocalAtmosphereEngine.B03bExpectedAmbientPa
                && ReferenceEquals(preparedDucts,b03bLiveNetwork) && ReferenceEquals(ductNetwork,b03bLiveNetwork)
                && !gasManager.HasPendingDuctGas && (!B03bTransportRequested || !gasManager.HasRunningTask)
                && !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling,
                "pre-prepare ownership/state changed");
            engine.B03bLiveCheckStoredField();
            engine.B03bLiveCheckExpectedStored();
            b03bLiveNetwork.B03bLiveNeutralNodes(false, engine.AmbientSurfacePressurePa);
            LiveWrite("b03b-live-prepared.json", LiveIdentity("ao.b03b-live-prepared.v1")
                + ",\"ambientPa\":" + ((double)engine.AmbientSurfacePressurePa).ToString("R", CultureInfo.InvariantCulture)
                + ",\"sameNetwork\":true,\"zeroFlowHistory\":true,\"unitThrottle\":true}");
        }
        private void B03bLiveSynchronize()
        {
            // This is the failed-worker synchronization branch, intentionally
            // before any normal publish, gas transfer, or completion side effect.
            bool expected = simulationException is B03bLiveProjectionStop && simulationTask.IsFaulted;
            bool noPending = !gasManager.HasPendingDuctGas;
            bool recorded = false, prepared = false;
            lock (engineLock)
            {
                if (b03bLiveNetwork != null)
                {
                    prepared = b03bLiveNetwork.Prepared; recorded = b03bLiveNetwork.Recorded;
                    b03bLiveNetwork.Prepared = false; b03bLiveNetwork.Recorded = false;
                }
                engine.ClearDucts(); preparedDucts = null;
            }
            try
            {
                LiveWrite("b03b-live-quarantine.json", LiveIdentity("ao.b03b-live-quarantine.v1")
                    + ",\"expectedStop\":" + LiveBool(expected) + ",\"hadPrepared\":" + LiveBool(prepared)
                    + ",\"hadRecorded\":" + LiveBool(recorded) + ",\"noPendingDuctGas\":" + LiveBool(noPending && !gasManager.HasPendingDuctGas)
                    + ",\"clearedDucts\":true,\"normalSynchronizationSkipped\":true,\"completedCycle\":false}");
                if (!expected || !noPending)
                {
                    LiveWrite("b03b-live-rejection.txt", simulationException?.ToString() ?? "Unexpected normal worker return or pending duct gas");
                    Log.Error("[AtmosphereOverhaul] B03b live pilot rejected: " + simulationException);
                }
            }
            catch (Exception ex) { Log.Error("[AtmosphereOverhaul] B03b live pilot evidence failed: " + ex); }
            // RegressionWindow must observe a failed attempted cycle, not a
            // successful simulation. No completed interval/snapshot advances.
            completedSteps++;
            regressionLastCycleSucceeded = false;
            simulationTask = null; simulationException = null;
            Find.TickManager?.Pause();
            if (regressionOwner != this) b03bLiveQuarantined = true;
        }
    }
}
