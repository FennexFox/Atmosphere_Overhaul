using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using AtmosphereOverhaul.Debugging;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Debug-only, main-thread, process-local. The native profiler is global,
        // so this harness accepts only one active map. Temporal domains are
        // allowed only in the explicit isolated numerical probe; no subcycling.
        // No state is scribed.
        private static AtmosphereMapComponent regressionOwner;
        private RegressionRun regressionRun;
        private bool regressionLastCycleSucceeded;

        // Isolated bounded pacing trials only. DoSingleTick is withheld, not blocked on
        // a worker. No simulation handle is consumed or replaced here.
        private bool b07bPaced;
        private AffineCycleFence b07bCycleFence;
        private static bool b07bQuarantined;
        private int b07bLaunchTick = -1, b07bSynced;
        private long b07bHoldStarted;
        private string b07bPacingDirectory;
        private Exception b07bQuarantineFailure;
        private string b07bQuarantineStage;
        // Only the exact authenticated, isolated R10 failure probe may set this.
        private string b10CycleFault;
        // Nonpaced, exact isolated replay only. The regression owner retains
        // evidence ownership; the actual ordinary scheduler owns collection.
        private string b10OrdinaryFault; // "None" is the authenticated ordinary nominal control.
#if AO_B10_BOUNDED
        private const string InteriorReplaySchedule="BoundedInterior";
#else
        private const string InteriorReplaySchedule="InteriorMic";
#endif
        private bool b10BoundedSplit;
        private int? b10CoastOwner;
        private bool B10BathroomWitness =>
#if AO_B10_BOUNDED && AO_B10_INTERVAL
            regressionRun?.Service == null &&
#endif
            (b10PoweredFan || b10BoundedSplit);
        private bool b10PoweredFan, b10FanRamp, b10DirectAffine, b10SkyCandidate, b10FanCandidate, b10JetCandidate, b10StagedNoCoarse, b10Immediate, b10InteriorMic;
        private bool b10MicTimingOnly;
#if AO_B10_BOUNDED
        private string b10DeliveryMode, b10ExpectedMapOwner;
        private bool b10DeliveryRequested => !string.IsNullOrEmpty(b10DeliveryMode);
#endif
        private bool b10IndependentPassiveWitness; // Set only after the authenticated nominal affine arm.
        private int b10OrdinaryNominalCollections;
        private readonly List<string> b10JetBacktracks = new List<string>();
        private readonly List<string> b10SeedObservations = new List<string>();
        private int b10R01SeedPa;
        private bool B10OrdinaryFaultOwned => b10OrdinaryFault != null
            && regressionOwner == this && regressionRun != null;

        private static string B07bRequest(string key)
        { return Environment.GetEnvironmentVariable("AO_REGRESSION_" + key) ?? ""; }

        private static AffineRegressionRequest B05RegressionRequest => AffineRegressionRequest.Parse(
            B07bRequest("B05_AFFINE"), B07bRequest("B09_TRACER"), B07bRequest("B09_TRACER_REPEAT"));

        private static bool FasterVentClock
        {
            get
            {
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                string speed = B07bRequest("B10_SPEED");
                return (speed == "Fast" || speed == "Superfast") && B07bRequest("B10_FRAME_CLOCK") == "1"
                    && B07bRequest("B10_SAVE") == "" && B07bRequest("B10_PORT_FLOOR") == ""
                    && B07bRequest("B10_COMPLETED_MIST") == "" && B07bRequest("FAN_SCHEDULE") == "0:0"
                    && B07bRequest("VENT_SCHEDULE") == "0:0,10:1,30:0";
#else
                return false;
#endif
            }
        }

        private static void B07bNeed(bool ok, string reason)
        { if (!ok) throw new InvalidOperationException("B07b pacing: " + reason); }

        // Selected R10 accounting, only after the authenticated PreTickV1 arm.
        // Raw array digests use little-endian IEEE binary32 in map-index order.
        private int[][] b07bAuditRegions;
        private DuctGasStep b07bAuditQueued;
        private bool b07bAuditEnabled, b07bAuditDrained, b07bAuditCycle;
        private bool b10SelectedAccounting, b10MatchedR10;
        // The matched trial borrows only the pre-tick hold. Ordinary collection owns the drain.
        private bool RequireSixTickClock => b07bPaced || b10MatchedR10;
        private bool b10JetStageCycle;
        private bool b09TracerArmed, b09TracerSeeded;
        internal bool B09TracerArmed => b09TracerArmed;
        internal bool B09TracerRepeat => b09TracerArmed && (b10MatchedR10 || B05RegressionRequest.Repeat);
        internal bool B09TracerSeedPending => b09TracerArmed && !b09TracerSeeded;
        private static readonly string[] B07bAuditRegionNames = { "ductRoom", "A", "B", "corridor" };
        private int[] B07bAuditIndices(IEnumerable<RegressionFixture.Cell> cells)
        {
            var indices = new List<int>();
            foreach (var cell in cells) indices.Add(FixtureIndex(cell));
            indices.Sort();
            B07bNeed(indices.Count > 0, "empty accounting region");
            return indices.ToArray();
        }
        private void B07bInitAccounting()
        {
            B07bNeed(BitConverter.IsLittleEndian, "accounting requires little endian");
            b07bAuditRegions = new[] { B07bAuditIndices(autoFixture.DuctRoom), B07bAuditIndices(autoFixture.A),
                B07bAuditIndices(autoFixture.B), B07bAuditIndices(autoFixture.Corridor) };
            File.WriteAllText(Path.Combine(b07bPacingDirectory, "b07b-sources.csv"),
                "cycle,launchTick,stage,field,sha256,cells,total,ductRoom,A,B,corridor\n");
            File.WriteAllText(Path.Combine(b07bPacingDirectory, "b07b-state.csv"),
                "cycle,launchTick,stage,region,cells,gaugePaSum,tempCSum,moistureSum\n");
            File.WriteAllText(Path.Combine(b07bPacingDirectory, "b07b-use.csv"),
                "cycle,launchTick,stage,elapsedTicks,dt,ambientPa,ambientTempC,ambientHumidity,ambientWindX,ambientWindZ,pressureAcceleration,sunPower,beamCount,shaftCount,airMoverCount\n");
            File.WriteAllText(Path.Combine(b07bPacingDirectory, "b07b-queue.csv"),
                "cycle,launchTick,stage,port,dt,substeps,standardFlow,portAbsPa,nodeAmountSum,speciesCount\n");
            File.WriteAllText(Path.Combine(b07bPacingDirectory, "b07b-thermal.csv"),
                "cycle,launchTick,port,field,eligible,sourceValue,outContent,proposedContent,acceptedContent\n");
            File.WriteAllText(Path.Combine(b07bPacingDirectory, "b07b-gas.csv"),
                "cycle,launchTick,stage,species64,port,cell,requested,before,after\n");
        }
        private void B07bAuditRow(string file, string format, params object[] values)
        {
            File.AppendAllText(Path.Combine(b07bPacingDirectory, file),
                (b07bSynced + 1).ToString(CultureInfo.InvariantCulture) + "," + b07bLaunchTick.ToString(CultureInfo.InvariantCulture)
                + "," + string.Format(CultureInfo.InvariantCulture, format, values) + "\n");
        }
        private static void B07bAuditFinite(double value)
        { B07bNeed(!double.IsNaN(value) && !double.IsInfinity(value), "nonfinite accounting value"); }
        private void B07bAuditArray(string stage, string field, float[] values)
        {
            B07bNeed(values != null && values.Length == engine.Size, "source array shape");
            double total = 0;
            foreach (float value in values) { B07bAuditFinite(value); total += value; }
            var bytes = new byte[checked(values.Length * sizeof(float))];
            Buffer.BlockCopy(values, 0, bytes, 0, bytes.Length);
            string digest;
            using (var sha = System.Security.Cryptography.SHA256.Create())
                digest = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
            var sums = new double[4];
            for (int r = 0; r < sums.Length; r++) foreach (int i in b07bAuditRegions[r]) sums[r] += values[i];
            B07bAuditRow("b07b-sources.csv", "{0},{1},{2},{3},{4:R},{5:R},{6:R},{7:R},{8:R}",
                stage, field, digest, values.Length, total, sums[0], sums[1], sums[2], sums[3]);
        }
        private void B07bAuditSources(string stage)
        {
            if (!b07bAuditCycle) return;
            B07bAuditArray(stage, "temperature", pendingTemperatureDeltas);
            B07bAuditArray(stage, "moisture", pendingMoistureDeltas);
            B07bAuditArray(stage, "divergence", pendingDivergenceDeltas);
        }
        private void B07bAuditState(string stage)
        {
            if (!b07bAuditCycle) return;
            for (int r = 0; r < b07bAuditRegions.Length; r++)
            {
                double p = 0, t = 0, m = 0;
                foreach (int i in b07bAuditRegions[r])
                {
                    double pi = engine.StoredPressureAt(i), ti = engine.Temperature.Read[i], mi = engine.Moisture.Read[i];
                    B07bAuditFinite(pi); B07bAuditFinite(ti); B07bAuditFinite(mi);
                    p += pi; t += ti; m += mi;
                }
                B07bAuditRow("b07b-state.csv", "{0},{1},{2},{3:R},{4:R},{5:R}", stage, B07bAuditRegionNames[r],
                    b07bAuditRegions[r].Length, p, t, m);
            }
        }
        private void B07bAuditUse(string stage, int elapsed, float sun)
        {
            if (!b07bAuditCycle) return;
            B07bAuditRow("b07b-use.csv", "{0},{1},{2:R},{3:R},{4:R},{5:R},{6:R},{7:R},{8:R},{9:R},{10},{11},{12}",
                stage, elapsed, settings.TimeStep, engine.AmbientSurfacePressurePa, settings.AmbientTemperatureCelsius,
                settings.AmbientRelativeHumidity, settings.AmbientWindSpeed, settings.AmbientWindNorthSpeed,
                settings.PressureAccelerationScale, sun, preparedBeamCount, preparedShaftCount, preparedAirMovers.Length);
        }
        private void B07bAuditQueue(string stage, DuctGasStep step, int speciesCount)
        {
            B07bNeed(step != null && step.GrilleQ.Length == 2 && step.PortAbs.Length == 2 && step.Dt > 0 && step.Substeps > 0,
                "unexpected queue shape");
            double amount = 0;
            foreach (double value in step.Amount) { B07bAuditFinite(value); amount += value; }
            for (int g = 0; g < step.GrilleQ.Length; g++)
                B07bAuditRow("b07b-queue.csv", "{0},{1},{2:R},{3},{4:R},{5:R},{6:R},{7}", stage, g,
                    step.Dt, step.Substeps, step.GrilleQ[g], step.PortAbs[g], amount, speciesCount);
        }
        // Read the actual accepted Record before wall/duct transport. The
        // recorded affine flow is in solver units; FinishStep uses FPerQ.
        private void B10AuditRecordedFlow()
        {
            if (!b10SelectedAccounting || !b07bAuditCycle) return;
            var net=engine.Ducts;
            B07bNeed(net!=null && net.Recorded && net.Grilles.Length==2
                && net.FRecorded.Length==2 && net.FPerQ>0, "ordinary accounting missing Record");
            B07bAuditFinite(net.FPerQ);
            for(int g=0;g<2;g++)
            {
                double flow=net.FRecorded[g], q=flow/net.FPerQ;
                B07bAuditFinite(flow); B07bAuditFinite(q);
                B07bAuditRow("b10-record-flow.csv", "{0},{1},{2:R},{3:R},{4:R}",
                    g,net.Grilles[g].Port,flow,net.FPerQ,q);
            }
        }
        // Only the already authenticated SelectedOrdinaryV1 regression may
        // observe wall producer/consumer boundaries. Historical paced schemas stay unchanged.
        internal static AtmosphereMapComponent B10WallAuditOwner(LocalAtmosphereEngine candidate)
        {
            var owner = regressionOwner;
            if (owner == null || !owner.b10SelectedAccounting || !owner.b07bAuditCycle) return null;
            B07bNeed(ReferenceEquals(owner.engine, candidate), "wall engine identity");
            return owner;
        }
        internal void B10WallAuditLine(StringBuilder rows, string kind, int pair, int cell,
            float proposal, float before, float after, float pending, float denominator, float mask)
        {
            B07bAuditFinite(proposal); B07bAuditFinite(before); B07bAuditFinite(after);
            B07bAuditFinite(pending); B07bAuditFinite(denominator); B07bAuditFinite(mask);
            rows.AppendFormat(CultureInfo.InvariantCulture, "{0},{1},{2},{3},{4},{5:R},{6:R},{7:R},{8:R},{9:R},{10:R}\n",
                b07bSynced + 1, b07bLaunchTick, kind, pair, cell, proposal, before, after, pending, denominator, mask);
        }
        internal void B10AppendWallAudit(StringBuilder rows)
        {
            File.AppendAllText(Path.Combine(b07bPacingDirectory, "b10-wall-ledger.csv"), rows.ToString());
        }
        // Separate source-stage owner: the existing wall and duct accounting
        // authorities remain restricted to authenticated SelectedOrdinaryV1 runs.
        internal static AtmosphereMapComponent B10SourceAuditOwner(LocalAtmosphereEngine candidate)
        {
            var owner = regressionOwner;
            if (owner == null || !(owner.b10SelectedAccounting && owner.b07bAuditCycle
                || owner.b10JetCandidate && owner.b10JetStageCycle
                || owner.B10BathroomWitness && owner.b07bLaunchTick >= 0)) return null;
            B07bNeed(ReferenceEquals(owner.engine, candidate), "source stage engine identity");
            return owner;
        }
        // Exact authenticated C-v1 real-Jet arm only. Cover the sealed room
        // and all possible westward path cells on the three exhaust rows.
        // Offline verification checks actual pump footprints and paths.
        private void B10InitJetStages(string directory)
        {
            var center = FixturePosition(new RegressionFixture.Cell(1, 5));
            B07bNeed(engine.Width == 250 && engine.Height == 250 && center.x == 72 && center.z == 10,
                "Jet stage fixture identity");
            var room = B07bAuditIndices(autoFixture.DuctRoom);
            var exhaust = new List<int>();
            for (int z = center.z - 1; z <= center.z + 1; z++)
                for (int x = 1; x <= center.x - 2; x++) exhaust.Add(z * engine.Width + x);
            B07bNeed(room.Length == 35 && exhaust.Count == 210, "Jet stage support");
            // The outdoor grille supplies the incoming duct temperature independently of the Jet exhaust.
            int outside = FixtureIndex(autoFixture.Outside);
            B07bNeed(outside == 2585, "Jet exterior grille identity");
            b07bAuditRegions = new[] { room, exhaust.ToArray(), new[] { outside } };
            b07bPacingDirectory = directory;
            File.WriteAllText(Path.Combine(directory, "b10-jet-source-stages.csv"),
                "cycle,launchTick,stage,region,cell,mask,divergence,pendingThermal,thermalStep,tempC,vapor,gaugePa,aux0,aux1,aux2,vx,vz\n");
            File.WriteAllText(Path.Combine(directory, "b10-jet-stage-cycles.csv"),
                "cycle,launchTick,syncTick,elapsedTicks,dt,ambientTempC,ambientHumidity,ambientWindX,ambientWindZ,pendingDuctGasAfterSync\n");
            File.WriteAllText(Path.Combine(directory, "b10-jet-source-law.csv"),
                "cycle,launchTick,index,inlet,outlet,requestedRate,rate,requestedVolume,scaledVolume,acceptedVolume,sourceTempC,scaledWater,acceptedWater,speed,dt,acceleration,minimumTempC\n");
            File.WriteAllText(Path.Combine(directory, "b10-jet-duct-temperature.csv"),
                "cycle,launchTick,port,cell,standardFlow,dt,sourceTempC,outTemperatureContent,enclosureMeanTempC,targetTempC,proposedContent,acceptedContent,portBeforeTempC,portAfterTempC\n");
        }
        internal static AtmosphereMapComponent B10JetStageOwner(LocalAtmosphereEngine candidate)
        {
            var owner = regressionOwner;
            if (owner == null || !owner.b10JetStageCycle) return null;
            B07bNeed(owner.b10JetCandidate && ReferenceEquals(owner.engine, candidate), "Jet duct stage owner");
            return owner;
        }
        internal void B10AppendJetDuctTemperature(int port, int cell, double flow, double dt, double source,
            double output, double mean, double target, double proposed, double accepted, double before, double after)
        {
            foreach (double value in new[] { flow, dt, source, output, mean, target, proposed, accepted, before, after })
                B07bAuditFinite(value);
            B07bAuditRow("b10-jet-duct-temperature.csv",
                "{0},{1},{2:R},{3:R},{4:R},{5:R},{6:R},{7:R},{8:R},{9:R},{10:R},{11:R}",
                port, cell, flow, dt, source, output, mean, target, proposed, accepted, before, after);
        }
        // Observe the grouped source and accepted transfer before clearing the
        // pump objects or requested-volume scratch. No new transport law.
        private void B10AppendJetSourceLaw(LocalAtmosphereSettings stepSettings)
        {
            if (!b10JetStageCycle) return;
            B07bNeed(b10JetCandidate && nozzleSources.Count == nozzlePumpStates.Count
                && nozzleSources.Count == requestedVolumesScratch.Count, "Jet source law membership");
            var rows = new StringBuilder();
            for (int n = 0; n < nozzleSources.Count; n++)
            {
                var s = nozzleSources[n]; var p = nozzlePumpStates[n];
                B07bNeed(s.Inlet == p.Inlet && s.Outlet == p.Outlet, "Jet source law endpoint");
                foreach (float v in new[] { p.Requested, p.Rate, requestedVolumesScratch[n], s.Volumes,
                    s.AcceptedVolumes, s.Temperature, s.Water, s.AcceptedWater, s.Speed,
                    stepSettings.TimeStep, stepSettings.PressureAccelerationScale, stepSettings.MinimumTemperatureCelsius })
                    B07bAuditFinite(v);
                rows.AppendFormat(CultureInfo.InvariantCulture,
                    "{0},{1},{2},{3},{4},{5:R},{6:R},{7:R},{8:R},{9:R},{10:R},{11:R},{12:R},{13:R},{14:R},{15:R},{16:R}\n",
                    b07bSynced + 1, b07bLaunchTick, n, s.Inlet, s.Outlet, p.Requested, p.Rate,
                    requestedVolumesScratch[n], s.Volumes, s.AcceptedVolumes, s.Temperature, s.Water,
                    s.AcceptedWater, s.Speed, stepSettings.TimeStep, stepSettings.PressureAccelerationScale,
                    stepSettings.MinimumTemperatureCelsius);
            }
            File.AppendAllText(Path.Combine(b07bPacingDirectory, "b10-jet-source-law.csv"), rows.ToString());
        }
        // Selected R10 or exact independent Jet. Null pending/step arrays
        // represent not-yet-allocated zero state. Historical R10 schema stays intact.
        internal void B10AppendSourceStage(string stage, float[] divergence, float[] pending,
            float[] heat, Func<int, float> aux0 = null, Func<int, float> aux1 = null, float aux2 = 0f)
        {
            if (B10BathroomWitness && stage != "afterOddity" && stage != "afterThermal" &&
                stage != "afterWallSource" && stage != "rhs" && stage != "afterProjection") return;
            var primary = new StringBuilder();
            var disjoint = B10BathroomWitness && b07bAuditRegions.Length == 2 ? new StringBuilder() : null;
            for (int r = 0; r < b07bAuditRegions.Length; r++)
                foreach (int i in b07bAuditRegions[r])
                {
                    var rows = r == 1 && disjoint != null ? disjoint : primary;
                    float a = aux0 == null ? 0f : aux0(i), b = aux1 == null ? 0f : aux1(i);
                    float d = divergence[i], v = pending == null ? 0f : pending[i];
                    float h = heat == null ? 0f : heat[i], mask = engine.ObstacleMask[i];
                    float t = engine.Temperature.Read[i], m = engine.Moisture.Read[i], p = engine.StoredPressureAt(i);
                    B07bAuditFinite(a); B07bAuditFinite(b); B07bAuditFinite(aux2);
                    B07bAuditFinite(d); B07bAuditFinite(v); B07bAuditFinite(h); B07bAuditFinite(mask);
                    B07bAuditFinite(t); B07bAuditFinite(m); B07bAuditFinite(p);
                    rows.AppendFormat(CultureInfo.InvariantCulture,
                        "{0},{1},{2},{3},{4},{5:R},{6:R},{7:R},{8:R},{9:R},{10:R},{11:R},{12:R},{13:R},{14:R}",
                        b07bSynced + 1, b07bLaunchTick, stage, b10JetStageCycle && r == 1 ? "exhaustPath" :
                            b10JetStageCycle && r == 2 ? "exteriorGrille" : B10BathroomWitness ? (r == 0 ? "bathroom" : "disjoint") : B07bAuditRegionNames[r], i,
                        mask, d, v, h, t, m, p, a, b, aux2);
                    if (b10JetStageCycle)
                    {
                        float vx = engine.VelocityX.Read[i], vz = engine.VelocityZ.Read[i];
                        B07bAuditFinite(vx); B07bAuditFinite(vz);
                        rows.AppendFormat(CultureInfo.InvariantCulture, ",{0:R},{1:R}", vx, vz);
                    }
                    rows.Append('\n');
                }
            File.AppendAllText(Path.Combine(b07bPacingDirectory, b10JetStageCycle ? "b10-jet-source-stages.csv" : "b10-source-stages.csv"), primary.ToString());
            if (disjoint != null)
                File.AppendAllText(Path.Combine(b07bPacingDirectory, "b10-disjoint-stages.csv"), disjoint.ToString());
        }
        private void B07bAuditEnqueue(DuctGasStep step)
        {
            if (!b07bAuditCycle) return;
            B07bNeed(b07bAuditQueued == null && !b07bAuditDrained, "duplicate queue publication");
            B07bAuditQueue("enqueue", step, -1);
            b07bAuditQueued = step;
        }
        internal static AtmosphereMapComponent B07bDuctAuditOwner(LocalAtmosphereEngine candidate)
        {
            var owner = regressionOwner;
            if (owner == null || !owner.b07bAuditCycle) return null;
            B07bNeed(ReferenceEquals(owner.engine, candidate), "duct engine identity");
            return owner;
        }
        internal void B07bAuditThermal(int port, int field, bool eligible, double source, double output,
            double proposed, double accepted)
        {
            B07bAuditFinite(source); B07bAuditFinite(output); B07bAuditFinite(proposed); B07bAuditFinite(accepted);
            B07bAuditRow("b07b-thermal.csv", "{0},{1},{2},{3:R},{4:R},{5:R},{6:R}", port, field == 0 ? "temperature" : "moisture",
                eligible ? 1 : 0, source, output, proposed, accepted);
        }
        internal static AtmosphereMapComponent B07bGasAuditOwner(AtmosphereOverhaul.Gases.AtmosphereGasManager manager)
        {
            var owner = regressionOwner;
            if (owner == null || !owner.b07bAuditCycle) return null;
            B07bNeed(ReferenceEquals(owner.gasManager, manager), "gas manager identity");
            return owner;
        }
        internal void B07bAuditDrain(DuctGasStep step, bool completed, int speciesCount)
        {
            B07bNeed(ReferenceEquals(step, b07bAuditQueued) && !b07bAuditDrained, "queue identity or duplicate drain");
            B07bAuditQueue(completed ? "drained" : "drainBegin", step, speciesCount);
            if (completed) b07bAuditDrained = true;
        }
        internal void B07bAuditGas(DuctGasStep step, string stage, string species, int port, int cell,
            double requested, float before, float after)
        {
            B07bNeed(ReferenceEquals(step, b07bAuditQueued) && !b07bAuditDrained, "gas write outside matching queue");
            B07bAuditFinite(requested); B07bAuditFinite(before); B07bAuditFinite(after);
            B07bAuditRow("b07b-gas.csv", "{0},{1},{2},{3},{4:R},{5:R},{6:R}", stage,
                Convert.ToBase64String(Encoding.UTF8.GetBytes(species)), port, cell, requested, before, after);
        }

        // Bounded tracer control only, attached to the already authenticated queue.
        internal void B09TracerReceipt(DuctGasStep step, string stage, int index, int cell, params double[] values)
        {
            B07bNeed(b09TracerArmed && b07bAuditCycle && ReferenceEquals(step, b07bAuditQueued)
                && !b07bAuditDrained && (b07bSynced == 0 || B09TracerRepeat) && values.Length == 8, "tracer receipt scope");
            foreach (double v in values) B07bAuditFinite(v);
            B07bAuditRow("b09-tracer.csv", "{0},{1},{2},{3:R},{4:R},{5:R},{6:R},{7:R},{8:R},{9:R},{10:R}",
                stage, index, cell, values[0], values[1], values[2], values[3], values[4], values[5], values[6], values[7]);
        }
        internal void B09TracerSeedOnce(DuctGasStep step)
        {
            B07bNeed(b09TracerArmed && b07bAuditCycle && ReferenceEquals(step, b07bAuditQueued)
                && !b07bAuditDrained && b07bSynced == 0 && !b09TracerSeeded, "tracer seed scope");
            b09TracerSeeded = true;
        }

        private static void B07bInitTickLog(string directory)
        {
            File.WriteAllText(Path.Combine(directory, "b07b-ticks.csv"),
                "beforeTick,localCompleted,gasCompleted,pendingDuctGas,holdMs\n");
        }

        private void B09InitTracer(string directory, bool tracer)
        {
            b09TracerArmed = tracer;
            b09TracerSeeded = false;
            if (tracer) File.WriteAllText(Path.Combine(directory, "b09-tracer.csv"),
                "cycle,launchTick,stage,index,cell,a,b,c,d,e,f,g,h\n");
        }

        private void B07bPreparePacing(string directory, bool replay, ExperimentalDuctSolverMode solver,
            LocalAtmosphereProfileMode profile, int warmup, int measure, string preparedHash)
        {
#if !AO_B10_BOUNDED || !AO_B10_INTERVAL
            B07bNeed(B07bRequest("B10_POWERED_SERVICE")=="", "powered service not compiled");
#endif
            string request = B07bRequest("B07B_PACING");
            string accounting = B07bRequest("B07B_ACCOUNTING");
            var b05 = B05RegressionRequest;
            bool tracer = b05.Tracer;
            bool highSeedTracer = b05.IsHighSeedTracer;
            bool tracerRepeat = b05.Repeat;
            B07bNeed(!tracerRepeat || (highSeedTracer && tracer), "repeat tracer scope");
            B07bNeed(!highSeedTracer || tracer, "high seed tracer requires tracer flag");
            B07bNeed(!tracer || (request == "PreTickV1" && accounting == "SelectedV1" && b05.IsRecordEnvelope && measure == (tracerRepeat ? 40 : 1)), "tracer request scope");
            bool ordinaryAccounting = accounting == "SelectedOrdinaryV1";
            B07bNeed(accounting == "" || accounting == "Off" || (accounting == "SelectedV1" && request == "PreTickV1")
                || (ordinaryAccounting && request == "Off"), "unsupported accounting request");
            string cycleFault = B07bRequest("B10_CYCLE_FAULT");
            bool unsupported = cycleFault == "OrdinaryUnsupported";
            bool skyDirect = cycleFault == "OrdinaryDirectSky";
            bool fanDirect = cycleFault == "OrdinaryDirectFan";
            bool fanDirectLong = fanDirect && B07bRequest("FAN_SCHEDULE") == "0:0,50:10,100:50,150:100,250:0";
            bool jetDirect = cycleFault == "OrdinaryDirectJet";
            bool direct = cycleFault == "OrdinaryDirect" || skyDirect || fanDirect || jetDirect;
            bool directInactive = cycleFault == "OrdinaryDirect" && FixtureInactive;
            bool directNoCoarse = cycleFault == "OrdinaryDirect" && FixtureNoCoarse;
            bool directNoCoarseLow = directNoCoarse && autoFixture.DuctPressurePa == 20 && autoFixture.LobePressureDifferencePa == 20;
            string stagedRequest = B07bRequest("B10_SCHEDULE");
            bool stagedNoCoarse = stagedRequest == "DetachedNoCoarse192Then100";
            var immediateFault=B07bRequest("B10_IMMEDIATE_FAULT");
            bool immediate=false;
#if AO_B10_GMRES
            immediate=stagedRequest=="ImmediateGmres";
#endif
            bool interiorMic=false;
#if AO_B10_INTERIOR
            interiorMic=stagedRequest==InteriorReplaySchedule && B07bRequest("B06_PROJECTION")=="";
#endif
#if AO_B10_INTERVAL
            B07bNeed(B07bRequest("B10_MIC_INTERVAL") == "" ||
                (interiorMic && B07bRequest("B10_MIC_INTERVAL") == "1"), "unsupported interval gate request");
#else
            B07bNeed(B07bRequest("B10_MIC_INTERVAL") == "", "interval gate not compiled");
#endif
            string micTimingRequest = B07bRequest("B10_MIC_TIMING");
            B07bNeed(micTimingRequest == "" || (micTimingRequest == "1" && interiorMic),
                "MIC timing requires the exact InteriorMic replay");
            if ((immediate
#if AO_B10_BOUNDED
                || stagedRequest=="BoundedInterior"
#endif
                ) && B07bRequest("B06_PROJECTION") == "v1")
            {
                B07bNeed(request == "Off" && accounting == "Off" && cycleFault == "None" && immediateFault == ""
                    && autoFixture != null && autoFixture.Name == "C" && fixtureScenario == "Default"
                    && solver == ExperimentalDuctSolverMode.RhsOnly && autoFixture.DuctPressurePa == 1
                    && autoFixture.LobePressureDifferencePa == 1600 && measure == 1 && warmup == 0
                    && profile == LocalAtmosphereProfileMode.Off && !b05.IsAffine, "invalid isolated projection");
                return;
            }
            B07bNeed(immediateFault=="" || (immediate && (immediateFault=="AfterUpdate" || immediateFault=="AfterRecord")),
                "invalid immediate fault");
            bool directR01 = cycleFault == "OrdinaryDirect" && fixtureScenario=="R10"
                && (autoFixture.DuctPressurePa==600 || autoFixture.DuctPressurePa==1600 || autoFixture.DuctPressurePa==4000);
            bool directR02=autoFixture!=null && autoFixture.PassiveV1;
            bool boundedR01=directR01 && interiorMic && ordinaryAccounting && BoundedR01Replay;
            bool boundedR02=interiorMic && BoundedR02Replay;
            B07bNeed(!directR02 || (cycleFault=="OrdinaryDirect" && (immediate || boundedR02) && immediateFault=="" &&
                !ordinaryAccounting && fixtureScenario=="Default" && (autoFixture.Name=="B2" || autoFixture.Name=="B")),
                "passive v1 requires isolated R02");
            string r02Hash=autoFixture?.Name=="B2"
                ? "EB3B805BE4F9889ACB9996D81194DCD68B35518E9B6D9DA9B2FBC0C2A67D158C"
                : "82DC17A332FDEFC785F0BE09B3E6D1426C1325719671126A0389CF4F4BFBE385";
            bool stoppedFan=immediate && fanDirect && !directR02 && autoFixture.Partitioned &&
                !ordinaryAccounting && immediateFault=="" && B07bRequest("FAN_SCHEDULE")=="0:0";
            bool poweredDoor=B07bRequest("DOOR_SCHEDULE")=="0:0,10:1,30:0" &&
                B07bRequest("GRILLE_PORT")=="insideA" && B07bRequest("GRILLE_SCHEDULE")=="0:1";
            bool poweredGrille=B07bRequest("DOOR_SCHEDULE")=="0:0" &&
                (B07bRequest("GRILLE_PORT")=="insideA" || B07bRequest("GRILLE_PORT")=="outside") &&
                B07bRequest("GRILLE_SCHEDULE")=="0:1,10:0,30:1";
            bool fanRamp=B07bRequest("FAN_SCHEDULE")=="0:0,8:10,16:50,24:100,32:0" &&
                B07bRequest("DOOR_SCHEDULE")=="0:0" && B07bRequest("GRILLE_PORT")=="insideA" &&
                B07bRequest("GRILLE_SCHEDULE")=="0:1";
            bool boundedPower=false;
#if AO_B10_BOUNDED
            boundedPower=interiorMic && !fanRamp && micTimingRequest=="" &&
                (B07bRequest("B10_MIC_INTERVAL")=="" || (fanDirectLong && StagedFanReplay) || HeldCoastReplay);
#endif
            bool coast=boundedPower && CoastReplay && measure==150;
            B07bNeed(B07bRequest("B10_FRAME_CLOCK")!="Coast" || (coast && fanDirect),
                "invalid coast replay");
            bool stagedFan=boundedPower && fanDirectLong && measure==350 && StagedFanReplay;
            bool poweredFan=(immediate || boundedPower) && fanDirect && !directR02 && autoFixture.Partitioned &&
                !ordinaryAccounting && immediateFault=="" &&
                B07bRequest("VENT_SCHEDULE")=="0:0" && B07bRequest("DUCT_SCHEDULE")=="0:1" &&
                B07bRequest("B10_SPEED")=="" && B07bRequest("B10_PORT_FLOOR")!="1" &&
                B07bRequest("B10_COMPLETED_MIST")!="1" &&
                (stagedFan || coast || fanRamp || (B07bRequest("FAN_SCHEDULE")=="0:100" && (poweredDoor || poweredGrille)));
            string delivery = B07bRequest("B10_DELIVERY");
#if AO_B10_BOUNDED && AO_B10_INTERVAL
            partialCapture=B07bRequest("B10_PARTIAL")=="1";
            B07bNeed(B07bRequest("B10_PARTIAL")=="" || (partialCapture &&
                (delivery=="R07Bridge" || (coast && poweredFan && IndependentCheckpoint && CoastDeliveryCapture && HeldCoastReplay)) &&
                B07bRequest("B10_SAVE")=="Capture" && B07bRequest("B10_RESUME")==""), "partial scope");
            B07bNeed(B07bRequest("B10_SAVE")=="" || (B07bRequest("B10_SAVE")=="Capture" &&
                ((delivery=="R07Bridge" && B07bRequest("B10_FRAME_CLOCK")=="") ||
                    (coast && poweredFan && IndependentCheckpoint && (delivery=="" || CoastDeliveryCapture)))), "invalid checkpoint capture");
#else
            B07bNeed(B07bRequest("B10_SAVE")=="", "checkpoint trial unavailable");
#endif
            bool immediateVent=stoppedFan && B07bRequest("VENT_SCHEDULE")=="0:0,10:1,30:0";
            bool boundedSplit=false;
#if AO_B10_BOUNDED
            boundedSplit=boundedPower && fanDirect && !directR02 && !ordinaryAccounting && immediateFault=="" &&
                IsBoundedSplitReplay() && B07bRequest("B10_SPEED")=="" &&
                B07bRequest("B10_PORT_FLOOR")=="" && B07bRequest("B10_COMPLETED_MIST")=="";
#endif
            B07bNeed(delivery == "" || (delivery == "R08Bridge" && boundedSplit) ||
                ((delivery == "CoastBridge" || CoastDeliveryCapture) && coast && HeldCoastReplay && poweredFan && !tracer) ||
                ((delivery == "R07Bridge" || delivery == "R07Release" ||
                  (delivery == "R07Replace" && B07bRequest("B10_MAP_OWNER") == "FullFan")) && boundedPower && poweredFan &&
                poweredGrille && autoFixture.Name == "B" && B07bRequest("GRILLE_PORT") == "outside"),
                "unsupported delivery replay");
            bool immediateSplit=stoppedFan && B07bRequest("VENT_SCHEDULE")=="0:0" &&
                B07bRequest("DUCT_SCHEDULE")=="0:1,10:0,30:1";
            // The replay loader verified this descriptor against the saved map and launcher hash.
            bool independent = autoFixture?.IndependentLayout == true && boundedPower && fanDirect;
            bool interiorMicVent=interiorMic && fanDirect && autoFixture!=null && (autoFixture.Name=="B" || independent) &&
                autoFixture.Partitioned && fixtureScenario=="Default" && request=="Off" && accounting=="Off" &&
                !ordinaryAccounting && immediateFault=="" && !b05.IsAffine && !tracer &&
                solver==ExperimentalDuctSolverMode.RhsOnly && autoFixture.DuctPressurePa==200 &&
                autoFixture.LobePressureDifferencePa==200 && profile==LocalAtmosphereProfileMode.Off &&
                warmup==0 && measure==(ExtendedStoppedReplay ? 150 : 40) && (B07bRequest("B10_SPEED")=="" ||
                (FasterVentClock && micTimingRequest=="1" && !independent)) &&
                B07bRequest("B10_PORT_FLOOR")=="" && B07bRequest("B10_COMPLETED_MIST")=="" &&
                B07bRequest("FAN_SCHEDULE")=="0:0" && B07bRequest("VENT_SCHEDULE")=="0:0,10:1,30:0" &&
                B07bRequest("DOOR_SCHEDULE")=="0:0" && B07bRequest("GRILLE_PORT")=="insideA" &&
                B07bRequest("GRILLE_SCHEDULE")=="0:1" && B07bRequest("DUCT_SCHEDULE")=="0:1";
            bool boundedOpen=interiorMic && directNoCoarse && ordinaryAccounting && BoundedOpenReplay;
            bool boundedMatched=interiorMic && ordinaryAccounting && BoundedMatchedReplay;
            string mapOwner=B07bRequest("B10_MAP_OWNER");
            B07bNeed(mapOwner=="" || (mapOwner=="StagedFan" && stagedFan && poweredFan) ||
                (mapOwner=="EndpointFan" && coast && poweredFan && (B07bRequest("B10_SAVE")=="" || CoastDeliveryCapture
#if AO_B10_RECOVERY
                    || (PendingTrial && B07bRequest("B10_POWERED_SERVICE")=="1")
#endif
                    )) ||
                (mapOwner=="StoppedFan" && interiorMicVent && !independent &&
                    ((micTimingRequest=="1" && B07bRequest("B10_MIC_INTERVAL")=="1") ||
                     (micTimingRequest=="" && B07bRequest("B10_MIC_INTERVAL")=="" &&
                      B07bRequest("B10_POWERED_SERVICE")=="StoppedFan")) &&
                    B07bRequest("B10_FRAME_CLOCK")=="ElapsedVent" &&
                    B07bRequest("B10_SPEED")=="" && B07bRequest("B10_SAVE")=="" && delivery=="") ||
                (mapOwner=="PassivePair" && boundedMatched) ||
                (mapOwner=="FullFan" && (B07bRequest("B10_SAVE")=="" ||
                     (delivery=="R07Bridge" && B07bRequest("B10_SAVE")=="Capture" &&
                      B07bRequest("B10_PARTIAL")=="1" && B07bRequest("B10_MIC_INTERVAL")=="")) &&
                    (delivery=="R07Bridge" ||
#if AO_B10_INTERVAL
                    delivery=="R07Release" || delivery=="R07Replace" ||
#endif
                    (delivery=="" && (poweredDoor || (poweredGrille && B07bRequest("GRILLE_PORT")=="insideA")) &&
                     poweredFan && boundedPower &&
                     autoFixture.Name=="B" && !independent && !tracer && B07bRequest("B10_FRAME_CLOCK")=="" &&
                     B07bRequest("B10_MIC_INTERVAL")=="" && B07bRequest("B10_PAUSE")==""))),
                "unsupported bounded map request");
            B07bNeed(!interiorMic || boundedR01 || boundedR02 || boundedOpen || boundedMatched || interiorMicVent || boundedSplit || (boundedPower && poweredFan), "unsupported InteriorMic request");
            string matchedRequest = B07bRequest("B10_MATCHED_R10");
            bool matched = matchedRequest == "1";
            B07bNeed(matchedRequest == "" || (matched && (immediate || boundedMatched) && immediateFault == "" && ordinaryAccounting
                && request == "Off" && cycleFault == "OrdinaryDirect" && fixtureScenario == "R10"
                && autoFixture != null && autoFixture.Name == "C" && autoFixture.LobePressureDifferencePa == 200
                && (autoFixture.DuctPressurePa == 200 || autoFixture.DuctPressurePa == 4000)
                && !tracer && !b05.IsAffine && warmup == 0 && measure == 40), "invalid matched R10 arm");
            bool openNominal=directNoCoarse && immediate && ordinaryAccounting && immediateFault=="" &&
                autoFixture.DuctPressurePa==200 && autoFixture.LobePressureDifferencePa==200;
            bool immediateAccounting=immediate && (directNoCoarseLow || openNominal || directR01 || matched) && immediateFault=="";
            B07bNeed(stagedRequest=="" || stagedRequest=="Off" || (request=="Off" &&
                (((stagedNoCoarse || immediate) && directNoCoarseLow && (!ordinaryAccounting || immediateAccounting))
                || boundedR01 || boundedOpen || boundedMatched || openNominal || directR02 || poweredFan || immediateVent || boundedSplit || immediateSplit || interiorMicVent || ((directR01 || matched) && immediateAccounting && ordinaryAccounting))), "unsupported B10 schedule or accounting");
            B07bNeed(!ordinaryAccounting || (cycleFault=="OrdinaryDirect"
                && ((fixtureScenario=="R10" && autoFixture.DuctPressurePa==200) || immediateAccounting || boundedR01 || boundedOpen)
                && autoFixture.Name=="C" && !tracer && !b05.IsAffine
                && solver==ExperimentalDuctSolverMode.RhsOnly), "ordinary accounting requires exact R10 or Immediate direct witness");
            bool ordinaryFault = cycleFault == "OrdinaryAfterQueue" || cycleFault == "OrdinaryAfterDrain" || cycleFault == "OrdinaryNominal" || unsupported || direct;
            B07bNeed(cycleFault == "" || cycleFault == "None" ||
                (request == "PreTickV1" && (cycleFault == "AfterQueue" || cycleFault == "AfterDrain")) ||
                (request == "Off" && ordinaryFault), "invalid B10 cycle fault request");
            if ((request == "" || request == "Off") && !ordinaryFault) return;
            bool affine = solver == ExperimentalDuctSolverMode.RhsOnly;
            bool jet = fixtureScenario == "R12Jet";
            bool r01Record = b05.IsRecordEnvelope;
            bool r01Initialization = b05.IsInitialization;
            bool r01Transport = b05.IsTransport;
            B07bNeed(!r01Transport || (affine && fixtureScenario == "R10" && autoFixture.Name == "C"
                && (r01Record ? accounting == "SelectedV1" : (accounting == "" || accounting == "Off"))), "R01 pacing scope");
            bool fanLongCandidate = fixtureScenario == "Default" && autoFixture.Name == "B"
                && B07bRequest("B04_AFFINE") == "v3-b06-vent" && B07bRequest("B04_ARM") == "FanLong";
            // Only the exact ordinary FanLong controls, not another affine protocol.
            bool fanLongControl = fixtureScenario == "Default" && autoFixture.Name == "B"
                && (solver == ExperimentalDuctSolverMode.Legacy || solver == ExperimentalDuctSolverMode.CoupledCoarse)
                && B07bRequest("B04_AFFINE") == "" && B07bRequest("B04_ARM") == "";
            bool fanLong = fanLongCandidate || fanLongControl;
            B07bNeed(!fanLong || ((!fanLongCandidate || affine) && (accounting == "" || accounting == "Off")), "FanLong pacing excludes SelectedV1");
            B07bNeed(!jet || ((accounting == "" || accounting == "Off") && (affine || solver == ExperimentalDuctSolverMode.Legacy)), "Jet pacing is Legacy or affine only, without SelectedV1");
            B07bNeed((request == "PreTickV1" || ordinaryFault) && replay && RegressionAutoload.ReplayLoadReturned
                && B07bRequest("OPERATION") == "run" && (directR02 || fanLong || (fanDirect && (autoFixture.Name == "B" || independent) && fixtureScenario == "Default") || (autoFixture.Name == "C" && (fixtureScenario == "R10" || directInactive || directNoCoarse || jet || (unsupported && fixtureScenario == "R11Sky") || (skyDirect && FixtureSky))))
                && autoFixture.RoomWidth == 12 && autoFixture.RoomHeight == 12
                && autoFixture.CorridorLength == 9 && autoFixture.CorridorWidth == 1
                && (directNoCoarseLow || ((directR01 || autoFixture.DuctPressurePa == (highSeedTracer ? 4000 : r01Record ? 1600 : r01Transport ? 600 : 200)) && autoFixture.LobePressureDifferencePa == 200))
                && string.Equals(B07bRequest("BASE_SHA256"), directR02 ? r02Hash : independent ? preparedHash : (fanLong || fanDirect) ? "989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD" : "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D", StringComparison.OrdinalIgnoreCase)
                && profile == LocalAtmosphereProfileMode.Off && warmup == 0 && measure == (coast || (interiorMicVent && ExtendedStoppedReplay) ? 150 : directR02 ? 100 : fanLong || fanDirectLong ? 350 : tracer && !tracerRepeat ? 1 : 40)
                && b05.Kind == (affine && !fanLong && !direct ? (unsupported ? AffineRegressionProtocol.Boundary : jet ? AffineRegressionProtocol.Jet : highSeedTracer ? AffineRegressionProtocol.HighSeedTracer : r01Record ? AffineRegressionProtocol.RecordEnvelope : r01Initialization ? AffineRegressionProtocol.InitialCoarse : r01Transport ? AffineRegressionProtocol.FirstTransport : AffineRegressionProtocol.R10) : AffineRegressionProtocol.None)
                && B07bRequest("MATRIX_TRACE") == (affine || jet || fanLong ? "0" : "1")
                && B07bRequest("B05_CONTROL_ROWS") == (solver == ExperimentalDuctSolverMode.CoupledCoarse && !fanLong ? "v2-r10" : "")
                && B07bRequest("B07_TIMING") == "Off" && B07bRequest("NATIVE_PROBE") == "None"
                && (fanDirect ? (poweredFan || boundedSplit || immediateSplit || (B07bRequest("FAN_SCHEDULE") == "0:0,8:10,16:50,24:100,32:0" && B07bRequest("VENT_SCHEDULE") == "0:0")
                    || (B07bRequest("FAN_SCHEDULE") == "0:0" && B07bRequest("VENT_SCHEDULE") == "0:0,10:1,30:0")
                    || (fanDirectLong && B07bRequest("VENT_SCHEDULE") == "0:0"))
                    : B07bRequest("FAN_SCHEDULE") == (fanLong ? "0:0,50:10,100:50,150:100,250:0" : "0:0") && B07bRequest("VENT_SCHEDULE") == "0:0")
                && (poweredFan || (B07bRequest("DOOR_SCHEDULE") == "0:0" && B07bRequest("GRILLE_PORT") == "insideA"
                    && B07bRequest("GRILLE_SCHEDULE") == "0:1")) && (boundedSplit || immediateSplit || B07bRequest("DUCT_SCHEDULE") == "0:1")
                && regressionJacobiSweeps == 0 && B07bRequest("STIFFNESS_DIVISOR") == "0"
                && !b03bLiveOwned && !regressionTemporalProbe && !temporalPatchManager.Active
                && !temporalPatchManager.UseGlobalSubcycling, "unsupported replay request");
            foreach (string flag in new[] { "TEMPORAL_PROBE", "FROZEN_PRESSURE", "FROZEN_COUPLED", "FROZEN_POST_SMOOTH",
                "FROZEN_TERMINAL_PROJECTION", "ATMOSPHERIC_CORRECTION", "VENT_TRANSITION", "MULTI_AGGREGATE", "E4_TIMING",
                "C_BASE_SWEEP", "GUARDED_PORT", "B03B_OBSERVE", "B03B_MANUFACTURED", "B03B_LIVE", "B03B_TRANSPORT",
                "B03B_WEIGHTED_JACOBI", "DYNAMIC_PORT", "B06_AGGREGATE_OVERFLOW" })
                B07bNeed(B07bRequest(flag) == "0", "conflicting flag " + flag);
            B07bNeed(fanLongCandidate || (B07bRequest("B04_AFFINE") == "" && B07bRequest("B04_ARM") == ""), "conflicting affine protocol");
            foreach (string flag in new[] { "B04_FAULT", "B04_CONTROL_ROWS", "B06_PROJECTION", "B05_JET_FAULT" })
                B07bNeed(B07bRequest(flag) == "", "conflicting protocol " + flag);
            B07bNeed(simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null
                && !gasManager.HasPendingDuctGas && regressionOwner == null, "nonidle arm");
            B07bCheckPacingSettings();
            // This is not another solver protocol. All existing authentication,
            // fixture identity, and conflict checks above must succeed first.
            if (cycleFault == "AfterQueue" || cycleFault == "AfterDrain" || ordinaryFault)
                B07bNeed((unsupported ? affine && b05.Kind == AffineRegressionProtocol.Boundary && fixtureScenario == "R11Sky"
                    : (affine && (direct ? b05.Kind == AffineRegressionProtocol.None : B07bRequest("B05_AFFINE") == "v6-r10-aggregate")
                    || cycleFault == "OrdinaryNominal" && solver == ExperimentalDuctSolverMode.Legacy
                        && b05.Kind == AffineRegressionProtocol.None) && (skyDirect ? FixtureSky : fixtureScenario == (jetDirect ? "R12Jet" : directR02 || fanDirect ? "Default" : directInactive ? "R09" : directNoCoarse ? "R10OpenPassive" : "R10"))) && (directR02 || independent || autoFixture.Name == (fanDirect ? "B" : "C"))
                    && (directNoCoarseLow || directR01 || autoFixture.DuctPressurePa == 200) && !r01Transport && !r01Record && !r01Initialization
                    && !tracer && (accounting == "" || accounting == "Off" || ordinaryAccounting)
                    && measure == (coast || (interiorMicVent && ExtendedStoppedReplay) ? 150 : directR02 ? 100 : fanDirectLong ? 350 : 40) && warmup == 0,
                    "B10 fault requires exact admitted ordinary replay");
            if (ordinaryFault)
            {
                B07bNeed(ordinaryCycleFailure == null && !b07bPaced && !b07bQuarantined
                    && !b03bLiveQuarantined, "ordinary fault probe requires healthy owner");
                b10OrdinaryFault = cycleFault == "OrdinaryNominal" || unsupported || direct ? "None"
                    : cycleFault == "OrdinaryAfterQueue" ? "AfterQueue" : "AfterDrain";
                if(immediateFault!="") b10OrdinaryFault=immediateFault;
                b10OrdinaryNominalCollections = 0;
                b10JetBacktracks.Clear();
                b10SeedObservations.Clear();
                b10R01SeedPa=directR01?(int)autoFixture.DuctPressurePa:0;
                b10DirectAffine=direct;
                b10StagedNoCoarse=stagedNoCoarse; b10Immediate=immediate; b10InteriorMic=interiorMic;
                b10MicTimingOnly = micTimingRequest == "1";
                b10SkyCandidate=skyDirect;
                b10FanCandidate=fanDirect;
                b10PoweredFan=poweredFan;
                b10CoastOwner=null;
                if (coast)
                {
                    int cell=FixtureIndex(autoFixture.InsideA);
                    foreach (var grille in fixtureFanNetwork.Grilles)
                    {
                        if (grille.Port!=cell) continue;
                        B07bNeed(!b10CoastOwner.HasValue, "ambiguous coast grille");
                        b10CoastOwner=grille.Id;
                    }
                    B07bNeed(poweredFan && b10CoastOwner>0, "missing coast grille");
                }
                b10BoundedSplit=boundedSplit;
                b10FanRamp=poweredFan && fanRamp;
                b10JetCandidate=jetDirect;
                if (jetDirect) B10InitJetStages(directory);
                if (B10BathroomWitness)
                {
                    // The sealed bathroom has no grille. Observe its forcing independently of port transport.
                    b07bPacingDirectory=directory;
#if AO_B10_BOUNDED
                    b10DeliveryMode = delivery;
                    if (b10DeliveryRequested) B10InitDelivery(directory);
#endif
                    b07bAuditRegions=new[] { B07bAuditIndices(autoFixture.Bathroom) };
                    B07bNeed(b07bAuditRegions[0].Length==autoFixture.Bathroom.Count, "powered bathroom support");
                    const string sourceHeader = "cycle,launchTick,stage,region,cell,mask,divergence,pendingThermal,thermalStep,tempC,vapor,gaugePa,aux0,aux1,aux2\n";
                    File.WriteAllText(Path.Combine(directory,"b10-source-stages.csv"),sourceHeader);
                    if (coast && independent && mapOwner=="EndpointFan")
                    {
                        var room = B07bAuditIndices(autoFixture.DisjointRoom);
                        B07bNeed(room.Length==24 && !room.Intersect(b07bAuditRegions[0]).Any(), "independent sealed room");
                        b07bAuditRegions = new[] { b07bAuditRegions[0], room };
                        File.WriteAllText(Path.Combine(directory,"b10-disjoint-stages.csv"),sourceHeader);
                    }
                    File.WriteAllText(Path.Combine(directory,"b10-powered-cycles.csv"),
                        "cycle,launchTick,syncTick,elapsedTicks,dt,ambientTempC,ambientHumidity,ambientWindX,ambientWindZ,pendingDuctGasAfterSync\n");
                }
                b10IndependentPassiveWitness=affine && (cycleFault=="OrdinaryNominal" || unsupported || direct);
#if AO_B10_BOUNDED
                // Only the multi-target contracts need an explicit future
                // command policy. Fixed profiles are derived at first launch.
                b10ExpectedMapOwner=mapOwner;
                if (mapOwner!="" && (coast || stagedFan))
                    OptInBoundedMap(coast ? AffineCycleAdmission.MapKind.EndpointFan :
                        AffineCycleAdmission.MapKind.StagedFan, b10CoastOwner);
#endif
                if (ordinaryAccounting)
                {
                    b07bPacingDirectory=directory;
                    b10SelectedAccounting=b07bAuditEnabled=true;
                    b10MatchedR10 = matched;
                    if (matched)
                    {
                        B07bInitTickLog(directory);
                        B09InitTracer(directory, b10R01SeedPa == 4000);
                    }
                    B07bInitAccounting();
                    File.WriteAllText(Path.Combine(directory,"b10-accounting-cycles.csv"),
                        "cycle,launchTick,syncTick,elapsedTicks,dt,ambientTempC,ambientHumidity,ambientWindX,ambientWindZ,pendingDuctGasAfterSync\n");
                    File.WriteAllText(Path.Combine(directory,"b10-record-flow.csv"),
                        "cycle,launchTick,port,cell,recordedFlow,fPerQ,standardFlow\n");
                    File.WriteAllText(Path.Combine(directory,"b10-source-stages.csv"),
                        "cycle,launchTick,stage,region,cell,mask,divergence,pendingThermal,thermalStep,tempC,vapor,gaugePa,aux0,aux1,aux2\n");
                    File.WriteAllText(Path.Combine(directory,"b10-wall-ledger.csv"),
                        "cycle,launchTick,kind,pair,cell,proposal,before,after,pending,denominator,mask\n");
                }
                return; // No tick hold, paced fence or paced evidence.
            }
            b07bPacingDirectory = directory;
            B07bInitTickLog(directory);
            File.WriteAllText(Path.Combine(directory, "b07b-cycles.csv"),
                "cycle,launchTick,syncTick,elapsedTicks,dt,ambientTempC,ambientHumidity,ambientWindX,ambientWindZ,pendingDuctGasAfterSync\n");
            b07bAuditEnabled = accounting == "SelectedV1";
            if (b07bAuditEnabled) B07bInitAccounting();
            B09InitTracer(directory, tracer);
            // Exact isolated paced Legacy Jet only; no new production setting.
            if (jet && solver == ExperimentalDuctSolverMode.Legacy)
                engine.B07bEnableLegacyJetRateAudit(directory);
            b07bCycleFence = new AffineCycleFence();
            b10CycleFault = cycleFault == "AfterQueue" || cycleFault == "AfterDrain" ? cycleFault : null;
            b07bPaced = true;
        }

        // Called only before ownership is published (idle arm failure), or
        // by settled FinishRegression under engineLock. Keep evidence files.
        private void B07bClearPreparedPacing()
        {
            b10OrdinaryFault = null;
            b10SelectedAccounting=b10MatchedR10=false;
            b10JetStageCycle=false;
            b10IndependentPassiveWitness=false;
            b10DirectAffine=false;
            b10StagedNoCoarse=false; b10Immediate=false; b10InteriorMic=false;
            b10MicTimingOnly = false;
#if AO_B10_BOUNDED
            boundedMapGraph=null;
            boundedCloseGrilleId=null;
            boundedMapKind=AffineCycleAdmission.MapKind.Off;
            if (b10DeliveryRequested) B10ClearDelivery();
            b10DeliveryMode = b10ExpectedMapOwner = null;
#endif
            b10SkyCandidate=false;
            b10CoastOwner=null;
            b10BoundedSplit=b10FanCandidate=b10PoweredFan=b10FanRamp=false;
            b10JetCandidate=false;
            b10JetBacktracks.Clear();
            b10SeedObservations.Clear();
            b10R01SeedPa=0;
            b10OrdinaryNominalCollections = 0;
            if (b07bPacingDirectory == null) return;
            engine.B07bStopLegacyJetRateAudit();
            b07bPaced = false;
            b07bCycleFence = null;
            b10CycleFault = null;
            b07bAuditEnabled = b07bAuditCycle = b07bAuditDrained = false;
            b07bAuditRegions = null;
            b07bAuditQueued = null;
            b09TracerArmed = b09TracerSeeded = false;
            b07bLaunchTick = -1;
            b07bSynced = 0;
            b07bHoldStarted = 0;
            b07bPacingDirectory = null;
        }

        private void B07bCheckPacingSettings()
        {
            B07bNeed(AtmosphereOverhaulSettings.SimulationIntervalTicks == 6 && settings.PressureIterations == 24
                && settings.CompressibleSolver >= .5f && settings.CompressibleAdaptive < .5f && settings.TimeStep == .2f
                && !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling, "clock or solver settings changed");
        }

        internal static bool B07bHoldGameplayTick(TickManager manager)
        {
            if (b07bQuarantined) { manager.Pause(); return true; }
            var owner = regressionOwner;
            if (owner == null || !owner.RequireSixTickClock) return false;
            if (owner.b10MatchedR10 && owner.ordinaryCycleFailure != null) return true;
            try
            {
                B07bNeed(Find.CurrentMap == owner.map && Find.Maps != null && Find.Maps.Count == 1,
                    "map changed while paced");
                B07bNeed(owner.patchSimulationTask == null, "unexpected temporal task");
                var local = owner.simulationTask;
                var gas = owner.gasManager.B07bPendingTask;
                long now = System.Diagnostics.Stopwatch.GetTimestamp();
                bool busy = (local != null && !local.IsCompleted) || (gas != null && !gas.IsCompleted);
                if (busy)
                {
                    if (owner.b07bHoldStarted == 0) owner.b07bHoldStarted = now;
                    B07bNeed((now - owner.b07bHoldStarted) / (double)System.Diagnostics.Stopwatch.Frequency < 15d,
                        "worker still live after 15 seconds of tick hold");
                    return true;
                }
                B07bNeed(owner.b07bHoldStarted == 0 || (now - owner.b07bHoldStarted) / (double)System.Diagnostics.Stopwatch.Frequency < 15d,
                    "worker hold deadline exceeded before collection");
                // Worker is settled: preserve its actual first exception instead of
                // replacing it with the generic pre-tick status assertion.
                if (local != null && local.IsFaulted && owner.simulationException != null)
                    throw owner.simulationException;
                B07bNeed(local == null || local.Status == System.Threading.Tasks.TaskStatus.RanToCompletion,
                    "local worker fault/cancel before collection");
                B07bNeed(gas == null || gas.Status == System.Threading.Tasks.TaskStatus.RanToCompletion,
                    "gas worker fault/cancel before collection");
                B07bNeed(owner.simulationException == null, "local worker exception");
                double ms = owner.b07bHoldStarted == 0 ? 0d :
                    (now - owner.b07bHoldStarted) * 1000d / System.Diagnostics.Stopwatch.Frequency;
                owner.b07bHoldStarted = 0;
                File.AppendAllText(Path.Combine(owner.b07bPacingDirectory, "b07b-ticks.csv"),
                    string.Format(CultureInfo.InvariantCulture, "{0},{1},{2},{3},{4:R}\n", manager.TicksGame,
                        local == null ? 0 : 1, gas == null ? 0 : 1, owner.gasManager.HasPendingDuctGas ? 1 : 0, ms));
                return false;
            }
            catch (Exception ex)
            {
                // A live worker may still own engineLock/GasLock. Never call
                // FinishRegression, wait, restore or consume from this path.
                if (owner.b10MatchedR10) owner.LatchOrdinaryCycleFailure(ex);
                else owner.B07bQuarantine(ex, "tick_gate");
                return true;
            }
        }

        private bool B07bWorkersSettled => PacedRegressionBoundary.WorkersSettled(
            simulationTask, patchSimulationTask, gasManager.B07bPendingTask);

        private void B07bQuarantine(Exception failure, string stage)
        {
            // Main thread, first failure wins. Do not inspect engine or queue state.
            b07bQuarantined = true;
            Find.TickManager?.Pause();
            if (b07bQuarantineFailure != null) return;
            b07bCycleFence?.Fail(failure);
            b07bQuarantineFailure = b07bCycleFence?.Failure ?? failure;
            b07bQuarantineStage = stage;
            Log.Error("[AtmosphereOverhaul] B07b quarantined at " + stage + ": " + b07bQuarantineFailure);
            // The isolated launcher treats this marker as a failed trial even if
            // a live worker prevents a normal aborted export, or export itself fails.
            try
            {
                File.WriteAllText(Path.Combine(Path.GetDirectoryName(b07bPacingDirectory), "bootstrap-error.txt"),
                    "stage=" + stage + "\n" + b07bQuarantineFailure, Encoding.UTF8);
            }
            catch (Exception io) { Log.Error("[AtmosphereOverhaul] B07b quarantine evidence failed: " + io); }
        }

        private void B07bCollectionFailed(Exception failure)
        {
            regressionLastCycleSucceeded = false;
            B07bQuarantine(failure, "paced_collection");
            // No completion classification, queue replay, or new launch. A settled
            // worker permits the ordinary failed export; otherwise defer cleanup.
            FinishRegression(false, "harness_exception", true, failure, "paced_collection");
        }

        private void B07bLaunchFailed(Exception failure)
        {
            regressionLastCycleSucceeded = false;
            B07bQuarantine(failure, "paced_launch");
            FinishRegression(false, "harness_exception", true, failure, "paced_launch");
        }

        private void B07bFinishQuarantineIfSettled()
        {
            if (b07bQuarantined && regressionOwner == this && b07bPaced && B07bWorkersSettled)
                FinishRegression(false, "paced_quarantined", true);
        }

        private void B10FinishOrdinaryFaultIfSettled()
        {
            if (!B10OrdinaryFaultOwned || ordinaryCycleFailure == null || !B07bWorkersSettled) return;
            var failure = ordinaryCycleFailure;
            var r = regressionRun;
            if(b10JetCandidate || b10Immediate || b10InteriorMic)
            {
                try { B10WriteBlockWitness(r.Directory,failure,r.Window.MeasuredCompleted+1); }
                catch(Exception ex) { Log.Warning("[AtmosphereOverhaul] block witness export failed: "+ex); }
            }
            try
            {
                // Exercise the same save-entry guard called before base.ExposeData.
                // This is not a full Scribe save, cancellation or recovery test.
                bool saveEntryRejected = false;
                try { RequireOrdinarySaveEntry(); }
                catch (InvalidOperationException ex)
                { saveEntryRejected = ReferenceEquals(ex.InnerException, failure); }

                var local = simulationTask;
                var patch = patchSimulationTask;
                var gas = gasManager.B07bPendingTask;
                int steps = completedSteps, launch = lastSimulationLaunchTick, sync = lastSynchronizedSimulationTick;
                bool pending = gasManager.HasPendingDuctGas;
                // One deliberate call of the quarantined map's actual tick entry.
                // Must return before any collection, dispatch or mutation.
                MapComponentTick();
                bool reentryBlocked = ReferenceEquals(local, simulationTask) && ReferenceEquals(patch, patchSimulationTask)
                    && ReferenceEquals(gas, gasManager.B07bPendingTask) && steps == completedSteps
                    && launch == lastSimulationLaunchTick && sync == lastSynchronizedSimulationTick
                    && pending == gasManager.HasPendingDuctGas && ReferenceEquals(failure, ordinaryCycleFailure);
#if AO_B10_GMRES
                if(r.Immediate && r.LegacyTrace?.ImmediateRestoration!=null)
                    File.WriteAllText(Path.Combine(r.Directory,"b10-immediate-restoration.txt"),r.LegacyTrace.ImmediateRestoration);
#endif
                File.WriteAllLines(Path.Combine(r.Directory, "b10-ordinary-fault.txt"), new[] {
                    "schema=ao.b10.ordinary-fault.v1", "fault=" + b10OrdinaryFault,
                    "ordinaryScheduler=" + OrdinaryScheduler, "paced=" + b07bPaced,
                    "settled=" + B07bWorkersSettled, "paused=" + (Find.TickManager != null && Find.TickManager.CurTimeSpeed == TimeSpeed.Paused),
                    "saveEntryRejected=" + saveEntryRejected, "reentryBlocked=" + reentryBlocked,
                    "workerCause=" + ReferenceEquals(failure, simulationException),
                    "completedSteps=" + completedSteps, "observedSteps=" + r.ObservedSteps,
                    "launchTick=" + lastSimulationLaunchTick, "lastSyncTick=" + lastSynchronizedSimulationTick,
                    "pendingGas=" + gasManager.HasPendingDuctGas,
                    "localTask=" + (simulationTask == null ? "null" : simulationTask.Status.ToString()),
                    "patchTask=" + (patchSimulationTask == null ? "null" : patchSimulationTask.Status.ToString()),
                    "gasTask=" + (gasManager.B07bPendingTask == null ? "null" : gasManager.B07bPendingTask.Status.ToString())
                }, Encoding.UTF8);
            }
            catch (Exception ex) { Log.Warning("[AtmosphereOverhaul] B10 ordinary probe evidence failed: " + ex); }
            // Evidence-only cleanup. The actual ordinary failure latch and
            // retained task handles are not cleared by regression export.
            FinishRegression(false, "ordinary_quarantined", true, failure, "ordinary_collection");
        }

        private static void B10WriteBlockWitness(string directory,Exception failure,int cycle)
        {
            var w=failure.Data[GuardedPortBlock.BlockEnergyWitnessKey] as GuardedPortBlock.BlockEnergyWitness;
            if(w==null)return;
            bool extended=w.RowResidualBefore!=null;
            string Number(double v)=>v.ToString("R",CultureInfo.InvariantCulture);
            var lines=new List<string>();
            lines.Add(string.Join(",",new[]{extended?"ao.b10.extended-block.v1":"ao.b10.port-block.v1",Number(w.Width),Number(w.Sweep),
                Number(w.Rows.Length),Number(w.Ports.Length),Number(w.Lower),Number(w.Upper)}));
            for(int i=0;i<w.Rows.Length;i++)
            {
                var row=new List<string>{"row"}; foreach(double v in w.Rows[i])row.Add(Number(v));
                row.Add(Number(w.Before[i]));row.Add(Number(w.After[i]));
                for(int k=0;k<4;k++)row.Add(Number(w.Neighbours[i*4+k]));
                if(extended)
                {
                    row.Add(Number(w.RowResidualBefore[i]));row.Add(Number(w.RowResidualTrial[i]));
                    row.Add(Number(w.RowScaleBefore[i]));row.Add(Number(w.RowScaleTrial[i]));
                }
                lines.Add(string.Join(",",row));
            }
            for(int g=0;g<w.Ports.Length;g++)
            {
                var row=new List<string>{"port",Number(w.Ports[g]),Number(w.F0[g])};
                for(int h=0;h<w.Ports.Length;h++)row.Add(Number(w.Y[g,h]));
                lines.Add(string.Join(",",row));
            }
            if(!extended && w.Components!=null)
                lines.Add("operator,"+w.Generation+","+w.Window+","+w.Epoch+","+string.Join(",",w.Components));
            string name=extended?"b10-extended-block-rejected.csv":
                "b10-port-block-rejected-"+cycle.ToString("D4",CultureInfo.InvariantCulture)+".csv";
            File.WriteAllLines(Path.Combine(directory,name),lines,Encoding.UTF8);
        }

        private float b07bDt, b07bTemp, b07bHumidity, b07bWindX, b07bWindZ;
        private void B07bBeforeLaunch()
        {
            if (!b07bPaced && !b10SelectedAccounting && !b10JetCandidate && !B10BathroomWitness) return;
            B07bCheckPacingSettings();
            int tick = Find.TickManager.TicksGame;
            if (RequireSixTickClock) B07bNeed(map.IsHashIntervalTick(6) && !coarseSimulationPending && !explosionSimulationRequested
                && simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null,
                "unexpected launch or unconsumed handle");
            B07bNeed(b07bLaunchTick < 0 || ((RequireSixTickClock ? tick == b07bLaunchTick + 6 : tick > b07bLaunchTick) && lastSynchronizedSimulationTick == b07bLaunchTick),
                "launch spacing/previous launch mismatch");
            if (b07bAuditEnabled)
            {
                B07bNeed(!b07bAuditCycle && b07bAuditQueued == null, "previous accounting cycle not consumed");
                b07bAuditDrained = false;
                b07bAuditCycle = true;
            }
            if (b10JetCandidate)
            {
                B07bNeed(!b10JetStageCycle, "previous Jet stage cycle not consumed");
                b10JetStageCycle = true;
            }
            b07bLaunchTick = tick;
            b07bDt = settings.TimeStep;
        }

        private void B07bCapturePreparedAmbient()
        {
            if (!b07bPaced && !b10SelectedAccounting && !b10JetCandidate && !B10BathroomWitness) return;
            // Preparation refreshes weather fields. Capture the actual launch
            // values, not the previous cycle's settings.
            b07bTemp = settings.AmbientTemperatureCelsius;
            b07bHumidity = settings.AmbientRelativeHumidity;
            b07bWindX = settings.AmbientWindSpeed;
            b07bWindZ = settings.AmbientWindNorthSpeed;
        }

        private void B07bAfterSynchronization()
        {
            if (!b07bPaced && !b10SelectedAccounting && !b10JetCandidate && !B10BathroomWitness) return;
            int tick = Find.TickManager.TicksGame;
            B07bNeed(b07bLaunchTick >= 0 && lastSynchronizedSimulationTick == b07bLaunchTick
                && (RequireSixTickClock ? tick == b07bLaunchTick + 1 && lastCompletedSimulationElapsedGameTicks == 6
                    : tick >= b07bLaunchTick && lastCompletedSimulationElapsedGameTicks > 0)
                && simulationTask == null && gasManager.B07bPendingTask == null,
                "synchronization/elapsed tick mismatch");
            bool pending = gasManager.HasPendingDuctGas;
            B07bNeed(!pending, "duct gas queue not drained at synchronization");
#if AO_B10_BOUNDED
            if (b10DeliveryRequested) B10DeliverySync();
#endif
            if (b07bAuditEnabled)
            {
                B07bNeed(b07bAuditCycle && b07bAuditQueued != null && b07bAuditDrained, "missing selected accounting receipt");
                B07bNeed(!b09TracerArmed || b09TracerSeeded, "missing tracer seed");
                b07bAuditCycle = false;
                b07bAuditQueued = null;
            }
            if (b10JetCandidate)
            {
                B07bNeed(b10JetStageCycle, "missing Jet stage cycle");
                b10JetStageCycle = false;
            }
            File.AppendAllText(Path.Combine(b07bPacingDirectory, b10JetCandidate ? "b10-jet-stage-cycles.csv"
                : B10BathroomWitness ? "b10-powered-cycles.csv" : b10SelectedAccounting ? "b10-accounting-cycles.csv" : "b07b-cycles.csv"),
                string.Format(CultureInfo.InvariantCulture, "{0},{1},{2},{3},{4:R},{5:R},{6:R},{7:R},{8:R},{9}\n",
                    ++b07bSynced, b07bLaunchTick, tick, lastCompletedSimulationElapsedGameTicks,
                    b07bDt, b07bTemp, b07bHumidity, b07bWindX, b07bWindZ, pending ? 1 : 0));
            if (b07bPaced) b07bCycleFence.Observed();
        }

        private sealed class RegressionRun
        {
            internal RegressionWindow Window;
            internal LocalAtmosphereEngine Engine;
            internal ExperimentalDuctSolverMode Solver;
            internal LocalAtmosphereProfileMode Profile;
            internal int ObservedSteps, ArmTick, StartTick = -1;
#if AO_B10_GMRES
            internal long MistWaitTicks;
            internal int MistCalls;
            internal CompletedMistView MistView;
            internal readonly List<string> MistChecks = new List<string>();
#endif
            internal int ProfileGeneration = -1;
            internal object DiagnosticIdentity;
            internal LocalAtmosphereEngine.RegressionSolveTrace LegacyTrace;
            internal List<string> LegacySamples;
            internal readonly List<(string Path, LocalAtmosphereEngine.TerminalFields Fields, string Tail)> References =
                new List<(string, LocalAtmosphereEngine.TerminalFields, string)>();
            internal LocalAtmosphereProfileContext StartContext;
            internal string Directory;
            internal bool ProgressWriteWarning;
            internal bool Coast, StagedFan = false;
            internal bool SelectedAccounting, DirectAffine, OrdinarySelectedAccounting, StagedNoCoarse, Immediate, InteriorMic, MatchedR10;
            internal bool MicTimingOnly;
#if AO_B10_BOUNDED
            internal string Delivery, MapOwner, IssuedMapOwner;
            internal bool InsideGrille;
            internal bool InflightGrille => MapOwner=="FullFan" && (InsideGrille || Delivery=="R07Bridge");
            internal bool? NextGrilleOpen;
            internal bool MapDoor => MapOwner=="FullFan" && !InsideGrille && string.IsNullOrEmpty(Delivery);
#if AO_B10_INTERVAL
            internal PoweredService Service;
            internal PlaybackClock Cadence;
            internal bool FrameClock, ElapsedVent, PauseProbe;
            internal bool ObserveStructures => ElapsedVent || Coast || Service!=null;
#endif
#endif
#if AO_B10_INTERVAL
            internal TimeSpeed FrameSpeed = TimeSpeed.Normal;
            internal IsolatedIntervalGate Gate;
            internal long LastFrame;
            internal readonly List<long> FrameTimes = new List<long>();
#endif
            internal bool MatrixTrace, FrozenPressure, FrozenCoupled, RuntimeAtmospheric;
            internal bool VentTransition, MultiAggregate;
        }

        internal bool ArmRegressionWindow(LocalAtmosphereProfileMode profile, int warmup, int measure, string outputDirectory = null)
        {
            if (b07bQuarantined || !Prefs.DevMode || Find.TickManager == null || Find.TickManager.CurTimeSpeed != TimeSpeed.Paused
                || Find.CurrentMap != map || Find.Maps == null || Find.Maps.Count != 1 || engine == null)
            {
                Log.Warning("[AtmosphereOverhaul] Regression requires developer mode, a paused disposable save, and exactly one loaded map.");
                return false;
            }
            if (regressionOwner != null && regressionOwner != this && !Find.Maps.Contains(regressionOwner.map))
                regressionOwner.FinishRegression(false, "map_changed", false);
            if (regressionOwner != null)
            {
                Log.Warning("[AtmosphereOverhaul] A regression window is already armed; cancel it first.");
                return false;
            }
            var ctx = CaptureProfileContext();
            if (!ctx.CompressibleActive || ctx.TemporalPatchesActive || ctx.GlobalSubcyclingActive
                || ctx.DiagnoseCompressibleSolve)
            {
                Log.Warning("[AtmosphereOverhaul] Regression window v1 requires compressible pressure, no temporal patches/subcycling, and legacy residual diagnostics off.");
                return false;
            }
            var solver = LocalAtmosphereEngine.ExperimentalDuctMode;
            if (profile == LocalAtmosphereProfileMode.Off && solver == ExperimentalDuctSolverMode.Legacy
                && (autoFixture == null || warmup != 0))
            {
                Log.Warning("[AtmosphereOverhaul] Legacy numerical controls require an isolated fixture and zero warm-up.");
                return false;
            }
            try
            {
                string dir = outputDirectory ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "AO-DuctDiagnostics", "regression", DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff", CultureInfo.InvariantCulture)
                    + "_" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(dir);
                engine.StopCoupledDiagnostics();
                LocalAtmosphereProfiler.SetMode(LocalAtmosphereProfileMode.Off, ctx);
                var run = new RegressionRun { Window = new RegressionWindow(warmup, measure), Engine = engine,
                    Solver = solver, Profile = profile, ObservedSteps = completedSteps, ArmTick = Find.TickManager.TicksGame,
                    Directory = dir, Coast=b10CoastOwner.HasValue, SelectedAccounting = b07bAuditEnabled, DirectAffine = b10DirectAffine, OrdinarySelectedAccounting=b10SelectedAccounting, StagedNoCoarse=b10StagedNoCoarse, Immediate=b10Immediate, InteriorMic=b10InteriorMic, MatchedR10=b10MatchedR10, MicTimingOnly=b10MicTimingOnly };
#if AO_B10_INTERVAL
                if (run.InteriorMic && B07bRequest("B10_MIC_INTERVAL") == "1")
                    run.Gate = new IsolatedIntervalGate(15L * System.Diagnostics.Stopwatch.Frequency);
#endif
#if AO_B10_BOUNDED
                run.Delivery = b10DeliveryMode;
                run.MapOwner = b10ExpectedMapOwner ?? "";
                run.InsideGrille = run.MapOwner=="FullFan" && string.IsNullOrEmpty(run.Delivery) &&
                    B07bRequest("GRILLE_SCHEDULE")=="0:1,10:0,30:1";
                run.StagedFan = boundedMapKind==AffineCycleAdmission.MapKind.StagedFan;
#if AO_B10_INTERVAL
                run.FrameClock = FrameClockRequest(run);
                if (B07bRequest("B10_PAUSE") != "")
                {
                    B07bNeed(B07bRequest("B10_PAUSE") == "1" && run.Gate != null && !run.MicTimingOnly &&
                        !run.FrameClock && run.DirectAffine && b10FanCandidate && !b10PoweredFan && !b10BoundedSplit &&
                        autoFixture?.Name == "B" && autoFixture.GeometryVersion == 4 && !b07bPaced && !regressionTemporalProbe
                        && B07bRequest("B10_SPEED") == "" && B07bRequest("B10_SAVE") == "" &&
                        B07bRequest("VENT_SCHEDULE") == "0:0,10:1,30:0" && B07bRequest("FAN_SCHEDULE") == "0:0",
                        "unsupported pause collector");
                    run.PauseProbe = true;
                }
#endif
#endif
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                if (B07bRequest("B10_POWERED_SERVICE")!="") ArmPoweredService(run);
#endif
                WriteRegressionProgress(run, "armed", required: true);
                regressionRun = run;
                regressionOwner = this;
                Log.Message("[AtmosphereOverhaul] Regression armed: " + solver + ", " + profile + ", warmup " + warmup
                    + ", measurement " + measure + " completed cycles. "
                    + (autoFixture != null ? "Automatic run; supervise physical conditions. " : "Unpause manually; supervise physical conditions. ")
                    + "Output: " + dir);
                return true;
            }
            catch (Exception ex)
            {
                if (regressionOwner == this) { regressionOwner = null; regressionRun = null; }
                Log.Warning("[AtmosphereOverhaul] Regression arm failed: " + ex);
                return false;
            }
        }

        // Called after native task synchronization from the map tick or the
        // isolated paused collector. A save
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
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                if (regressionLastCycleSucceeded && r.Service!=null) FinishPoweredService(r);
                if (regressionLastCycleSucceeded) r.Cadence?.Sync(this);
#endif
                if (regressionLastCycleSucceeded) B07bAfterSynchronization();
                int previousMeasured = r.Window.MeasuredCompleted;
                var transition = r.Window.AfterCompletion(regressionLastCycleSucceeded);
                if (autoFixture != null && r.Profile == LocalAtmosphereProfileMode.Off && r.Window.MeasuredCompleted > previousMeasured)
                {
                    if (regressionTemporalProbe)
                        lock (engineLock)
                            temporalPatchManager.ObserveRegression("synchronized", "global", lastSynchronizedSimulationTick,
                                elapsedTicks: lastCompletedSimulationElapsedGameTicks, cycle: r.Window.MeasuredCompleted, snapshot: true);
                    if (r.LegacyTrace != null) CaptureLegacySolve(r);
                    CaptureFixtureRows(r.Window.MeasuredCompleted);
                }
                if (transition == RegressionWindow.Transition.Failed)
                { FinishRegression(false, "simulation_failed", true); return true; }
                if (transition == RegressionWindow.Transition.Complete)
                {
                    if (autoFixture != null && r.Profile != LocalAtmosphereProfileMode.Off)
                    { engine.EnsureAirMoverConnectivity(); ValidateFixtureTopology(); if (FixtureInactive) CaptureAdvancedScenario(r.Window.MeasuredCompleted); }
#if AO_B10_BOUNDED
#if AO_B10_INTERVAL
                    if ((r.Delivery == "R07Bridge" || r.Coast) && B07bRequest("B10_SAVE") == "Capture")
                    {
                        try { CaptureCheckpointDebt(); }
                        catch (Exception failure) { LatchOrdinaryCycleFailure(failure); throw; }
                    }
#endif
                    if (r.Delivery == "R07Release" || r.Delivery == "R07Replace")
                    {
                        try { B10ReleaseDelivery(r.Directory); }
                        catch (Exception failure) { LatchOrdinaryCycleFailure(failure); throw; }
                    }
#endif
                    FinishRegression(true, "target_reached", true); return true;
                }
                if (transition == RegressionWindow.Transition.StartMeasurement) BeginRegressionMeasurement(r);
                else if (r.Window.Started)
                {
                    int count = r.Window.Measuring ? r.Window.MeasuredCompleted : r.Window.WarmupCompleted;
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                    if (r.Service!=null) return false;
#endif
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
            bool splitCommandIssued = false;
            try
            {
                var r = regressionRun;
                if (!RegressionConditions(r)) { FinishRegression(false, "conditions_changed", true); return false; }
#if AO_B10_BOUNDED
                // Defer a new opt-in until the normal collector has consumed
                // any outstanding gas handle. No fixture commands have run yet.
                if (!r.Window.Started && !string.IsNullOrEmpty(r.MapOwner) &&
                    boundedMapGraph==null && gasManager.B07bPendingTask!=null)
                {
#if AO_B10_INTERVAL
                    B07bNeed(r.Gate==null, "pending gas at aligned map opt-in");
#endif
                    return false;
                }
#endif
                if (!FixtureTopologyReady(r.Window.MeasuredCompleted)) return false;
#if AO_B10_INTERVAL
                if (r.Gate != null) BeginIntervalLaunch(r);
#endif
                if (r.Coast)
                {
                    B07bNeed(ReferenceEquals(ductNetwork,fixtureFanNetwork) && !ductTopologyDirty, "coast graph changed");
                    splitCommandIssued = fixtureGrilleSchedule.OpenAt(r.Window.MeasuredCompleted)!=fixtureGrilleOpen ||
                        r.Window.MeasuredCompleted==8 || r.Window.MeasuredCompleted==40;
                }
#if AO_B10_BOUNDED
                if (r.InflightGrille)
                {
                    bool next=fixtureGrilleSchedule.OpenAt(r.Window.MeasuredCompleted);
                    B07bNeed(next==(r.NextGrilleOpen ?? fixtureGrilleOpen), "missing in-flight grille edit");
                    fixtureGrilleOpen=next;
                    r.NextGrilleOpen=null;
                    ValidateFixtureTopology();
                }
                else if (r.MapDoor)
                {
                    splitCommandIssued = r.Window.MeasuredCompleted==10 || r.Window.MeasuredCompleted==30;
                    B07bNeed(!masksDirty && fixtureDoorOpen==fixtureDoorSchedule.OpenAt(r.Window.MeasuredCompleted)
                        && GetFixtureDoor().Open==fixtureDoorOpen, "map door refresh or state");
                }
                else
#endif
                    ApplyFixtureTopologyCommands(r.Window.MeasuredCompleted, ref splitCommandIssued);
                int ventSlot = r.Window.MeasuredCompleted;
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                if (r.FrameClock && r.Cadence == null)
                {
                    r.Cadence = new PlaybackClock(r.Window.MeasureTarget, r.FrameSpeed);
                    if (r.ObserveStructures) BeginPlayDamage();
                }
                if (r.ElapsedVent)
                {
                    int? inputEnd = null;
#if AO_B10_RECOVERY
                    if (r.Service != null) inputEnd = (recovery?.Committed ?? 0) + PartialInterval;
#endif
                    ventSlot = r.Cadence.VentSlot(r.Service!=null && coarseSimulationPending, inputEnd);
                    // Once a world edit starts, a partial failure must remain contained.
                    splitCommandIssued |= fixtureVentOpen != fixtureVentSchedule.OpenAt(ventSlot);
                }
#endif
#if AO_B10_BOUNDED
                if (!r.MapDoor && !r.InflightGrille)
#endif
                    ApplyFixtureVentCommand(ventSlot);
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                if (r.ElapsedVent) r.Cadence.VentServiced(fixtureVentOpen, ventSlot);
#endif
                ApplyFixtureFanCommand(r.Window.MeasuredCompleted);
                bool first = !r.Window.Started;
#if AO_B10_BOUNDED
                if (first && !string.IsNullOrEmpty(r.MapOwner))
                {
                    if (boundedMapGraph==null) OptInSettledMap();
                    r.IssuedMapOwner=boundedMapKind.ToString();
                    B07bNeed(r.IssuedMapOwner==r.MapOwner, "unexpected settled map profile");
#if AO_B10_RECOVERY
                    if (r.Service != null)
                    {
                        OptInNormalRecovery();
                        ArmRecoveryObservers();
                    }
#endif
                }
#endif
                if (r.Window.BeforeLaunch() == RegressionWindow.Transition.StartMeasurement) BeginRegressionMeasurement(r);
                else if (first) WriteRegressionProgress(r, "warmup");
                B07bBeforeLaunch();
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                if (r.FrameClock) r.Cadence.Launch(this);
#endif
                return true;
            }
            catch (Exception ex)
            {
                // Neither an applied world edit nor an installed recovery map
                // can be rolled back by discarding the measurement window.
#if AO_B10_RECOVERY
                bool installedService = boundedMapGraph != null && regressionRun?.Service != null;
                if (installedService || splitCommandIssued) LatchOrdinaryCycleFailure(ex);
#else
                if (splitCommandIssued) LatchOrdinaryCycleFailure(ex);
#endif
                Log.Warning("[AtmosphereOverhaul] Regression launch failed: " + ex);
                FinishRegression(false, "harness_exception", true, ex, "before_launch");
                return false;
            }
        }

        private bool RegressionConditions(RegressionRun r)
        {
            return r != null && Prefs.DevMode && r.Engine == engine && Find.CurrentMap == map
                && Find.Maps != null && Find.Maps.Count == 1 && settings.CompressiblePressure > 0f
                && !temporalPatchManager.UseGlobalSubcycling && !regressionTemporalFault
                && (!temporalPatchManager.Active || regressionTemporalProbe)
                && (!regressionTemporalProbe || (settings.EnableTemporalPatches > 0f
                    && settings.PatchSubstepTicks == 3 && settings.PatchActivationIntervalTicks == 6))
                && !LocalAtmosphereEngine.DiagnoseCompressibleSolve
                && r.Engine.ActiveCoupledDiagnosticsIdentity == r.DiagnosticIdentity
                && r.Engine.ActiveRegressionSolveTrace == r.LegacyTrace
                && (!r.InteriorMic || (b10InteriorMic && B07bRequest("B10_SCHEDULE") == InteriorReplaySchedule
#if AO_B10_BOUNDED
                    && B07bRequest("B10_MAP_OWNER") == r.MapOwner
                    && B07bRequest("B10_DELIVERY") == (b10DeliveryMode ?? "")
#endif
                    && B07bRequest("B10_MIC_TIMING") == (r.MicTimingOnly ? "1" : "")
                    && r.DirectAffine && !r.Immediate && !r.StagedNoCoarse))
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
            if (regressionJacobiSweeps > 0 && (r.StartContext.PressureIterations != regressionJacobiSweeps
                || r.StartContext.CompressibleSolver >= 0.5f || r.StartContext.CompressibleAdaptive >= 0.5f))
                throw new InvalidOperationException("Jacobi replay settings differ from request.");
            r.StartTick = r.StartContext.GameTick;
#if AO_B10_BOUNDED && AO_B10_INTERVAL
            if (r.Service!=null) return;
#endif
            StartRegressionTemporalObservation();
            if (Environment.GetEnvironmentVariable("AO_REGRESSION_E4_TIMING") == "1")
            {
                if (autoFixture == null || r.Profile != LocalAtmosphereProfileMode.Off)
                    throw new InvalidOperationException("E4 timing requires an isolated numerical fixture.");
                E4Timing.Start();
            }
            if (r.Profile == LocalAtmosphereProfileMode.Off)
            {
                if (autoFixture != null && Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_PRESSURE") == "1")
                {
                    var cells = new List<int>();
                    foreach (var c in autoFixture.A) cells.Add(FixtureIndex(c));
                    foreach (var c in autoFixture.B) cells.Add(FixtureIndex(c));
                    foreach (var c in autoFixture.Corridor) cells.Add(FixtureIndex(c));
                    cells.Sort();
                    r.FrozenPressure = true;
                    r.FrozenCoupled = Environment.GetEnvironmentVariable("AO_REGRESSION_FROZEN_COUPLED") == "1";
                    int[] ductCells = null;
                    if (r.FrozenCoupled)
                    {
                        var duct = new List<int>();
                        foreach (var c in autoFixture.DuctRoom) duct.Add(FixtureIndex(c));
                        duct.Sort();
                        ductCells = duct.ToArray();
                    }
                    r.Engine.StartFrozenPressure(r.StartTick, cells.ToArray(), ductCells,
                        r.FrozenCoupled && Environment.GetEnvironmentVariable("AO_REGRESSION_ATMOSPHERIC_CORRECTION") == "1");
                }
                if (autoFixture != null && !r.FrozenPressure
                    && Environment.GetEnvironmentVariable("AO_REGRESSION_ATMOSPHERIC_CORRECTION") == "1")
                {
                    r.Engine.StartRuntimeAtmosphericCorrection();
                    r.RuntimeAtmospheric = true;
                }
                if (autoFixture != null && Environment.GetEnvironmentVariable("AO_REGRESSION_VENT_TRANSITION") == "1")
                {
                    var cells = new List<int>();
                    foreach (var c in autoFixture.B) cells.Add(FixtureIndex(c));
                    foreach (var c in autoFixture.Bathroom) cells.Add(FixtureIndex(c));
                    int vent = FixtureIndex(autoFixture.InteriorVent);
                    cells.Add(vent); cells.Sort();
                    r.Engine.StartVentTransition(vent, cells.ToArray());
                    r.VentTransition = true;
                }
                if (autoFixture != null && Environment.GetEnvironmentVariable("AO_REGRESSION_MULTI_AGGREGATE") == "1")
                {
                    r.MultiAggregate = true;
                    r.Engine.ExperimentalMultiAggregateBasis = true;
                }
                if (autoFixture != null && Environment.GetEnvironmentVariable("AO_REGRESSION_MATRIX_TRACE") == "1")
                {
                    r.Engine.StartMatrixTrace(r.StartTick, AdvancedTraceRegions());
                    r.MatrixTrace = true;
                }
                if (r.DirectAffine || r.Solver == ExperimentalDuctSolverMode.Legacy || (autoFixture != null && FixtureInactive))
                {
                    r.LegacySamples = new List<string>();
                    r.LegacyTrace = new LocalAtmosphereEngine.RegressionSolveTrace {
                        DirectReference = r.DirectAffine && !FixtureInactive && (r.Window.MeasureTarget==40 || r.Coast || r.StagedFan || autoFixture.PassiveV1),
                        R02Rooms=autoFixture!=null && autoFixture.PassiveV1 ? (autoFixture.Name=="B2" ? 2 : 3) : 0,
                        ImmediateStoppedFan=(r.Immediate || r.InteriorMic) && b10FanCandidate && !b10PoweredFan,
                        ImmediatePoweredFan=(r.Immediate || r.InteriorMic) && b10PoweredFan,
                        Coast=r.Coast, StagedFan=r.StagedFan, ImmediateFanRamp=r.Immediate && b10FanRamp,
                        ImmediateNominalR10=r.MatchedR10 && autoFixture.DuctPressurePa==200,
                        StagedNoCoarse = r.StagedNoCoarse, Immediate=r.Immediate, InteriorMic=r.InteriorMic,
                        MicTimingOnly=r.MicTimingOnly
                    };
#if AO_B10_GMRES || AO_B10_INTERIOR
                    r.LegacyTrace.MeasureVentCost = (r.InteriorMic && (FixtureNoCoarse || r.MatchedR10 || b10R01SeedPa!=0 || autoFixture?.PassiveV1==true)) || autoFixture != null && (autoFixture.Name == "B" || (autoFixture.IndependentLayout && r.InteriorMic)) &&
                        autoFixture.Partitioned && (r.Window.MeasureTarget == 40 || r.Coast || r.StagedFan) &&
                        (r.Immediate || r.InteriorMic || r.Solver == ExperimentalDuctSolverMode.Legacy) &&
                        ((r.InteriorMic && B10BathroomWitness) || (B07bRequest("VENT_SCHEDULE") == "0:0,10:1,30:0" && B07bRequest("FAN_SCHEDULE") == "0:0"));
#endif
#if AO_B10_GMRES
                    if (!string.IsNullOrEmpty(B07bRequest("B10_SPEED")))
                    {
                        B07bNeed(r.LegacyTrace.MeasureVentCost, "Speed probe requires VentCycle");
                        r.LegacyTrace.SpeedStart = System.Diagnostics.Stopwatch.GetTimestamp();
                        if (B07bRequest("B10_COMPLETED_MIST") == "1")
                        {
                            B07bNeed(r.Immediate && !regressionTemporalProbe, "Completed mist requires ordinary Immediate");
                            r.MistView = new CompletedMistView();
                            PublishCompletedMist(r, r.StartTick);
                        }
                    }
                    if (B07bRequest("B10_PORT_FLOOR") == "1")
                    {
                        B07bNeed(r.MistView != null && r.LegacyTrace.ImmediateStoppedFan &&
                            B07bRequest("B10_SPEED") == "Normal", "Port floor requires Normal C1 VentCycle");
                        r.LegacyTrace.ImmediatePortFloor = true;
                    }
                    if(r.Immediate && b10OrdinaryFault!="None") r.LegacyTrace.ImmediateFault=b10OrdinaryFault;
#endif
                    r.Engine.ActiveRegressionSolveTrace = r.LegacyTrace;
                }
                else
                {
                    r.Engine.StartCoupledDiagnostics(r.StartTick);
                    r.DiagnosticIdentity = r.Engine.ActiveCoupledDiagnosticsIdentity;
                }
            }
            else
            {
                r.Engine.StopCoupledDiagnostics();
                LocalAtmosphereProfiler.SetMode(r.Profile, r.StartContext);
                r.ProfileGeneration = LocalAtmosphereProfiler.ActiveGeneration;
            }
        }

        private void CaptureLegacySolve(RegressionRun r)
        {
            var trace = r.LegacyTrace;
            int cycle = r.Window.MeasuredCompleted;
            if (trace.Completed != cycle || r.LegacySamples.Count != cycle - 1)
                throw new InvalidOperationException("Legacy solve count differs from synchronized cycle count.");
            var path = trace.Path;
            if (r.DirectAffine && !FixtureInactive ? path != LocalAtmosphereSolverPath.CoupledRhsSor
                : path != LocalAtmosphereSolverPath.Sor && path != LocalAtmosphereSolverPath.PackedSor
                && path != LocalAtmosphereSolverPath.AdaptiveSor && path != LocalAtmosphereSolverPath.Jacobi)
                throw new InvalidOperationException("Unexpected pressure solver dispatch: " + path);
            int minSweeps = Math.Max(1, r.StartContext.CompressibleMinSweeps);
            int maxSweeps = Math.Max(minSweeps, r.StartContext.CompressibleMaxSweeps);
            if (path == LocalAtmosphereSolverPath.AdaptiveSor
                ? trace.Sweeps < minSweeps || trace.Sweeps > maxSweeps
                : trace.Sweeps <= 0 || trace.Sweeps != (r.Immediate ? 7 : r.InteriorMic ? 24 : r.StartContext.PressureIterations))
                throw new InvalidOperationException("Unexpected Legacy sweep count: " + trace.Sweeps);
            if(trace.MeasureImmediate)
            {
                if(trace.ImmediateSolveEnd<=0 || trace.ImmediateWork==null) throw new InvalidOperationException("Missing experimental timing.");
                double elapsed=(System.Diagnostics.Stopwatch.GetTimestamp()-trace.ImmediateSolveEnd)*1000d/System.Diagnostics.Stopwatch.Frequency;
                trace.ImmediateWork+=",\"solveToSyncMs\":"+elapsed.ToString("R",CultureInfo.InvariantCulture);
                trace.ImmediateSolveEnd=0;
            }
            if (trace.MicTimingOnly)
            {
                if (trace.DirectReferenceRows != null || trace.DirectReferenceError != null)
                    throw new InvalidOperationException("Unexpected MIC timing-only reference capture.");
            }
            else if (trace.DirectReference && trace.SpeedStart == 0)
            {
                if(trace.DirectReferenceError!=null) throw new InvalidOperationException("Direct reference evidence: "+trace.DirectReferenceError);
                bool selected=b10FanCandidate
                    ? trace.SelectFanReference(cycle)
                    : cycle==1 || cycle==20 || cycle==40 || (trace.R02Rooms>0 && cycle==100);
                if(selected!=(trace.DirectReferenceRows!=null))throw new InvalidOperationException("Direct reference selection mismatch.");
                if (selected)
                {
                    string pathName = Path.Combine(r.Directory,
                        "b10-direct-terminal-"+cycle.ToString("D4",CultureInfo.InvariantCulture)+".json");
                    if (trace.DeferredFields == null) File.WriteAllText(pathName, trace.DirectReferenceRows);
                    else r.References.Add((pathName, trace.DeferredFields, trace.DirectReferenceRows));
                }
                trace.DeferredFields = null;
                trace.DirectReferenceRows=null;
            }
            if(trace.StagedNoCoarse && trace.StagedCompleted!=cycle)
                throw new InvalidOperationException("Staged no-coarse synchronized receipt count.");
            string sample=string.Format(CultureInfo.InvariantCulture,
                "{{\"cycle\":{0},\"gameTick\":{1},\"path\":\"{2}\",\"sweeps\":{3}}}",
                cycle, Find.TickManager.TicksGame, path, trace.Sweeps);
            if(trace.StagedNoCoarse) sample=sample.Substring(0,sample.Length-1)+",\"numericalSchedule\":\"DetachedNoCoarse192Then100\"}";
            if(r.Immediate || r.InteriorMic)
            {
                if(trace.ImmediateWork==null) throw new InvalidOperationException("Missing schedule receipt.");
                sample=sample.Substring(0,sample.Length-1)+trace.ImmediateWork+"}";
            }
#if AO_B10_INTERIOR
            if (r.InteriorMic)
            {
#if AO_B10_BOUNDED
                if(r.MicTimingOnly || r.Coast)
                    sample=sample.Substring(0,sample.Length-1)+",\"workerStages\":{\"ticks\":["+
                        string.Join(",",trace.StageTicks)+"],\"allocated\":["+string.Join(",",trace.StageBytes)+
                        "],\"interior\":["+string.Join(",",trace.InteriorTicks)+"],\"heapBytes\":"+
                        GC.GetTotalMemory(false).ToString(CultureInfo.InvariantCulture)+"}}";
#endif
                long solveEnd = trace.SolveStart + trace.SolveTicks;
                B07bNeed(trace.MicLaunch > 0 && trace.MicLaunchTick == lastSynchronizedSimulationTick
                    && trace.MicSyncTick >= trace.MicLaunchTick && trace.MicSyncTick <= Find.TickManager.TicksGame
                    && lastCompletedSimulationElapsedGameTicks > 0 && float.IsFinite(trace.MicSolverDt) && trace.MicSolverDt > 0
                    && trace.MicLaunch <= trace.MicTaskQueued && trace.MicTaskQueued <= trace.MicTaskStart
                    && trace.MicTaskStart <= trace.SolveStart && trace.SolveTicks > 0
                    && solveEnd <= trace.MicTaskEnd && trace.MicTaskEnd <= trace.MicSync, "MIC timing receipt");
                sample = sample.Substring(0, sample.Length-1) + string.Format(CultureInfo.InvariantCulture,
                    ",\"micTiming\":{{\"frequency\":{0},\"launchTick\":{1},\"syncTick\":{2},\"sourceElapsedTicks\":{3},\"solverDt\":{4:R},"
                    + "\"launch\":{5},\"taskQueued\":{6},\"taskStart\":{7},\"solveStart\":{8},\"solveEnd\":{9},\"taskEnd\":{10},\"sync\":{11}}}}}",
                    System.Diagnostics.Stopwatch.Frequency, trace.MicLaunchTick, trace.MicSyncTick,
                    lastCompletedSimulationElapsedGameTicks, trace.MicSolverDt, trace.MicLaunch,
                    trace.MicTaskQueued, trace.MicTaskStart, trace.SolveStart, solveEnd, trace.MicTaskEnd, trace.MicSync);
#if AO_B10_INTERVAL
                if (r.Gate != null) sample = CommitIntervalSample(r, sample, cycle);
#endif
            }
#endif
#if AO_B10_GMRES || AO_B10_INTERIOR
            if (trace.MeasureVentCost)
            {
                sample = sample.Substring(0, sample.Length-1) + string.Format(CultureInfo.InvariantCulture,
                    ",\"cost\":{{\"frequency\":{0},\"solve\":{1},\"gen0\":{2},\"collectCalls\":{3},\"collectTotal\":{4},\"collectPeak\":{5}}}}}",
                    System.Diagnostics.Stopwatch.Frequency, trace.SolveTicks, trace.Gen0DuringSolve,
                    trace.CollectCalls, trace.CollectTotalTicks, trace.CollectPeakTicks);
                trace.CollectTotalTicks = trace.CollectPeakTicks = trace.SolveTicks = 0;
                trace.CollectCalls = 0;
#if AO_B10_GMRES
                if (trace.SpeedStart != 0)
                {
                    if (r.MistView != null) PublishCompletedMist(r, Find.TickManager.TicksGame);
                    double wallMs = (System.Diagnostics.Stopwatch.GetTimestamp() - trace.SpeedStart) * 1000d / System.Diagnostics.Stopwatch.Frequency;
                    sample = sample.Substring(0, sample.Length-1) + string.Format(CultureInfo.InvariantCulture,
                        ",\"speed\":\"{0}\",\"wallMs\":{1:R},\"mistCalls\":{2},\"mistWaitMs\":{3:R},\"mistChecks\":[{4}]}}",
                        Find.TickManager.CurTimeSpeed, wallMs, r.MistCalls,
                        r.MistWaitTicks * 1000d / System.Diagnostics.Stopwatch.Frequency, string.Join(",", r.MistChecks));
                    r.MistChecks.Clear();
                    r.MistWaitTicks = 0;
                    r.MistCalls = 0;
                }
#endif
            }
#endif
            r.LegacySamples.Add(sample);
        }

        private string ExportLegacyTrace(RegressionRun r, int tick)
        {
            // Only synchronized samples are exported, even on an abort with
            // an in-flight worker. Never label these as coupled residuals.
            return string.Format(CultureInfo.InvariantCulture,
                "{{\"schema\":\"{7}\",\"mapId\":{0},\"startGameTick\":{1},\"exportGameTick\":{2},"
                + "\"completedSolves\":{3},\"minAdaptiveSweeps\":{4},\"maxAdaptiveSweeps\":{5},\"samples\":[{6}]}}",
                map.uniqueID, r.StartTick, tick, r.LegacySamples.Count,
                r.StartContext.CompressibleMinSweeps, r.StartContext.CompressibleMaxSweeps,
                string.Join(",", r.LegacySamples), r.DirectAffine ? "ao.b10.independent-dispatch.v1" : "ao.legacy-regression.v1");
        }

        // Append-only milestone log, outside solver/profiler scopes. Retain the
        // last completed milestone even if the client is closed before export.
        // The initial arm milestone is required for an automatic replay;
        // subsequent progress is best effort and must not abort a numerical window.
        private void WriteRegressionProgress(RegressionRun r, string phase, bool required = false)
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
                if (required)
                {
                    RecordNativeArmWriteError(ex);
                    throw;
                }
                if (!r.ProgressWriteWarning)
                {
                    r.ProgressWriteWarning = true;
                    Log.Warning("[AtmosphereOverhaul] Regression progress write failed (continuing): " + ex);
                }
            }
        }

        internal bool StartManualMatrixTrace()
        {
            if (!Prefs.DevMode || Find.TickManager == null || Find.TickManager.CurTimeSpeed != TimeSpeed.Paused
                || regressionOwner != null || engine == null) return false;
            lock (engineLock)
            {
                if ((simulationTask != null && !simulationTask.IsCompleted)
                    || temporalPatchManager.Active || temporalPatchManager.UseGlobalSubcycling
                    || LocalAtmosphereProfiler.Mode != LocalAtmosphereProfileMode.Off) return false;
                engine.StartMatrixTrace(Find.TickManager.TicksGame);
                return true;
            }
        }

        internal string StopExportManualMatrixTrace()
        {
            if (Find.TickManager == null || Find.TickManager.CurTimeSpeed != TimeSpeed.Paused
                || regressionOwner != null || engine == null) return null;
            lock (engineLock)
            {
                if (simulationTask != null && !simulationTask.IsCompleted) return null;
                engine.StopMatrixTrace();
                return engine.ExportMatrixTrace(map.uniqueID, Find.TickManager.TicksGame);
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
            if (B10OrdinaryFaultOwned && !B07bWorkersSettled)
            {
                LatchOrdinaryCycleFailure(failure ?? new InvalidOperationException("B10 ordinary probe finish deferred: " + reason));
                return;
            }
            // A paced cancellation (including map removal) must not wait for a
            // worker holding engineLock. Keep ownership for settled-only cleanup.
            if (b07bPaced && !B07bWorkersSettled)
            {
                B07bQuarantine(failure ?? new InvalidOperationException("Paced finish deferred: " + reason),
                    stage ?? reason);
                return;
            }
            if (b07bPaced && b07bQuarantineFailure != null)
            {
                completed = false;
                failure = b07bQuarantineFailure;
                stage = b07bQuarantineStage;
                pause = true;
            }
            if (b07bPaced && completed && !b07bCycleFence.Idle)
            {
                completed = false;
                reason = "cycle_fence_incomplete";
                failure = new InvalidOperationException("Paced completion without an idle cycle fence.");
                stage = "paced_finish";
                pause = true;
            }
            if (b07bPaced && !completed)
                b07bCycleFence.Fail(failure ?? new InvalidOperationException("Paced run ended: " + reason));
            bool ordinaryNominal = B10OrdinaryFaultOwned && b10OrdinaryFault == "None";
            int ordinaryNominalCollections = b10OrdinaryNominalCollections;
            if (ordinaryNominal && completed && (b10OrdinaryNominalCollections != r.Window.MeasureTarget
                || !OrdinaryScheduler || ordinaryCycleFailure != null || simulationTask != null
                || patchSimulationTask != null || gasManager.B07bPendingTask != null || gasManager.HasPendingDuctGas))
            {
                completed = false;
                reason = "ordinary_nominal_incomplete";
                failure = new InvalidOperationException("B10 ordinary nominal completion without target owned collections.");
                stage = "ordinary_collection";
                pause = true;
                LatchOrdinaryCycleFailure(failure);
            }
#if AO_B10_BOUNDED && AO_B10_INTERVAL
            try
            {
                if (r.Service!=null)
                {
                    bool full=completed && r.Service.Count==r.Window.MeasureTarget && r.Service.Start==0;
                    string name=full ? "b10-powered-service.csv" : "b10-powered-incomplete.csv";
                    try { File.WriteAllText(Path.Combine(r.Directory,name),r.Service.Rows.ToString()); }
                    catch (Exception io) when (!completed) { Log.Warning("[AtmosphereOverhaul] Incomplete service export failed: "+io); }
#if AO_B10_RECOVERY
                    if (recovery != null)
                    {
                        File.WriteAllText(Path.Combine(r.Directory, "b10-recovery.csv"), recovery.Rows.ToString());
                        if (r.ElapsedVent)
                        {
                            File.WriteAllText(Path.Combine(r.Directory, "b10-recovery-vent.csv"), recoveryVentRows.ToString());
                            File.WriteAllLines(Path.Combine(r.Directory, "b10-served-vent.csv"),
                                new[] { "cycle,tick,observed,committed,limit" }.Concat(servedVentRows ?? Enumerable.Empty<string>()));
                        }
                        File.WriteAllText(Path.Combine(r.Directory, "b10-recovery-door.csv"), recoveryDoorRows.ToString());
                        File.WriteAllText(Path.Combine(r.Directory, "b10-recovery-map.csv"), recoveryMapRows.ToString());
                        File.WriteAllText(Path.Combine(r.Directory, "b10-recovery-resets.csv"), recoveryResetRows.ToString());
#if AO_B10_RECOVERY_AMOUNTS
                        File.WriteAllText(Path.Combine(r.Directory, "b10-recovery-amounts.csv"), RecoveryAmountRows());
                        File.WriteAllText(Path.Combine(r.Directory, "b10-recovery-notifications.txt"), recoveryNotifications.ToString());
#endif
                        File.WriteAllText(Path.Combine(r.Directory, "b10-recovery-environment.csv"),
                            $"skin,canopy\n{recovery.SkinSamples},{recovery.CanopySamples}\n");
                        File.WriteAllText(Path.Combine(r.Directory, "b10-recovery-end.csv"),
                            "tick,observed,committed,queued,active,completed\n" +
                            string.Format(System.Globalization.CultureInfo.InvariantCulture, "{0},{1},{2},{3},{4},{5}\n",
                                CurrentGameTick, recovery.Observed, recovery.Committed,
                                recovery.Inputs.Count, recovery.Active ? 1 : 0, completed ? 1 : 0));
                    }
#endif
                    B07bNeed(!completed || full,"powered service count");
                }
                try { r.Cadence?.Finish(r.Directory, completed); }
                finally { if (r.ObserveStructures) PublishPlayDamage(r.Directory, completed); }
            }
            catch (Exception ex)
            {
                failure = ex;
                stage = reason = "frame_clock_export";
                completed = false;
                pause = true;
            }
#endif
            // Clear ownership before logging/export, even if output fails.
            regressionRun = null;
            regressionOwner = null;
            if (b07bPaced && !completed) b07bQuarantined = true;
            b07bPaced = false;
            if (b03bLiveOwned) b03bLiveQuarantined = true;
            if (r.Engine.ActiveRegressionSolveTrace == r.LegacyTrace)
                r.Engine.ActiveRegressionSolveTrace = null;
            ObserveNativeFinishEntry(r);
            try
            {
                if (pause && Find.TickManager != null) Find.TickManager.Pause();
                int tick = Find.TickManager != null ? Find.TickManager.TicksGame : -1;
                // Probe evidence is read only after all owned workers settled.
                // Keep this read outside quarantine itself (no locks/waits there).
                if (b10CycleFault != null && !completed)
                {
                    try { File.WriteAllLines(Path.Combine(r.Directory, "b10-cycle-fault.txt"), new[] {
                        "schema=ao.b10.cycle-fault.v1", "fault=" + b10CycleFault,
                        "quarantined=" + b07bQuarantined, "settled=" + B07bWorkersSettled,
                        "firstCause=" + ReferenceEquals(failure, b07bCycleFence.Failure),
                        "disposition=" + b07bCycleFence.Disposition(true),
                        "completedSteps=" + completedSteps, "observedSteps=" + r.ObservedSteps,
                        "launchTick=" + b07bLaunchTick, "lastSyncTick=" + lastSynchronizedSimulationTick,
                        "synced=" + b07bSynced, "pendingGas=" + gasManager.HasPendingDuctGas,
                        "localTask=" + (simulationTask == null ? "null" : simulationTask.Status.ToString()),
                        "patchTask=" + (patchSimulationTask == null ? "null" : patchSimulationTask.Status.ToString()),
                        "gasTask=" + (gasManager.B07bPendingTask == null ? "null" : gasManager.B07bPendingTask.Status.ToString())
                    }, Encoding.UTF8); }
                    catch (Exception io) { Log.Warning("[AtmosphereOverhaul] B10 fault evidence failed: " + io); }
                }
                // Stop run-owned capture before any fallible file write. Stopped
                // sessions retain their evidence for export.
                if(b10R01SeedPa!=0)
                {
                    try { File.WriteAllLines(Path.Combine(r.Directory,"b10-r01-seeds.csv"),b10SeedObservations,Encoding.UTF8); }
                    catch(Exception ex) { Log.Warning("[AtmosphereOverhaul] R01 seed export failed: "+ex); }
                }
                if(b10JetCandidate)
                {
                    try { File.WriteAllLines(Path.Combine(r.Directory,"b10-jet-backtracks.csv"),b10JetBacktracks,Encoding.UTF8); }
                    catch(Exception ex) { Log.Warning("[AtmosphereOverhaul] Jet backtrack export failed: "+ex); }
                }
                string e4Timing = null;
                lock (engineLock)
                {
                    B07bClearPreparedPacing();
                    r.Engine.StopCoupledDiagnostics();
                    if (r.MatrixTrace) r.Engine.StopMatrixTrace();
                    if (r.FrozenPressure) r.Engine.StopFrozenPressure();
                    if (r.RuntimeAtmospheric) r.Engine.StopRuntimeAtmosphericCorrection();
                    if (r.VentTransition) r.Engine.StopVentTransition();
                    if (r.MultiAggregate) r.Engine.ExperimentalMultiAggregateBasis = false;
                    if (temporalPatchManager != null) temporalPatchManager.RegressionObservation = null;
                    if (Environment.GetEnvironmentVariable("AO_REGRESSION_E4_TIMING") == "1")
                        e4Timing = E4Timing.StopAndExport(System.IO.Directory.GetParent(r.Directory).Name, map.uniqueID);
                }
                if (ordinaryNominal && completed)
                    File.WriteAllLines(Path.Combine(r.Directory, "b10-ordinary-nominal.txt"), new[] {
                        "schema=ao.b10.ordinary-nominal.v1", "collections=" + ordinaryNominalCollections,
                        "pendingGas=" + gasManager.HasPendingDuctGas, "localConsumed=" + (simulationTask == null),
                        "gasConsumed=" + (gasManager.B07bPendingTask == null), "failure=" + (ordinaryCycleFailure != null)
                    }, Encoding.UTF8);
                if (e4Timing != null)
                    File.WriteAllText(Path.Combine(r.Directory, "e4-timing.json"), e4Timing, Encoding.UTF8);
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
                int deferredTerminalCount = r.References.Count;
                foreach (var reference in r.References)
                    File.WriteAllText(reference.Path, reference.Fields.Render(reference.Tail));
                r.References.Clear();
                if (regressionObservation != null)
                {
                    lock (engineLock)
                    {
                        temporalPatchManager.RegressionObservation = null;
                        string observationJson = regressionObservation.Export(map.uniqueID, map.Size.x, map.Size.z,
                            typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D"));
                        PrepareNativeExportProbe(r.Directory);
                        File.WriteAllText(Path.Combine(r.Directory, "simulation-observation.json"), observationJson, Encoding.UTF8);
                        nativeProbeExportAttempt = false;
                    }
                }
                if (r.MatrixTrace)
                {
                    lock (engineLock)
                    {
                        File.WriteAllText(Path.Combine(r.Directory, "matrix-trace.json"), r.Engine.ExportMatrixTrace(map.uniqueID, tick), Encoding.UTF8);
                    }
                }
                if (r.FrozenPressure)
                {
                    lock (engineLock)
                    {
                        string runId = System.IO.Directory.GetParent(r.Directory).Name;
                        File.WriteAllText(Path.Combine(r.Directory, "frozen-pressure.json"),
                            r.Engine.ExportFrozenPressure(runId, map.uniqueID, tick), Encoding.UTF8);
                        if (r.FrozenCoupled)
                            File.WriteAllText(Path.Combine(r.Directory, "frozen-coupled.json"),
                                r.Engine.ExportFrozenCoupled(runId, map.uniqueID, tick), Encoding.UTF8);
                    }
                }
                if (r.RuntimeAtmospheric)
                {
                    lock (engineLock)
                    {
                        string runId = System.IO.Directory.GetParent(r.Directory).Name;
                        File.WriteAllText(Path.Combine(r.Directory, "runtime-atmospheric.json"),
                            r.Engine.ExportRuntimeAtmosphericCorrection(runId, map.uniqueID), Encoding.UTF8);
                    }
                }
                if (r.VentTransition)
                {
                    lock (engineLock)
                    {
                        string runId = System.IO.Directory.GetParent(r.Directory).Name;
                        File.WriteAllText(Path.Combine(r.Directory, "vent-transition.json"),
                            r.Engine.ExportVentTransition(runId, map.uniqueID), Encoding.UTF8);
                    }
                }
                if (r.StartTick >= 0
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                    && r.Service==null
#endif
                    )
                {
                    string data = r.LegacyTrace != null ? ExportLegacyTrace(r, tick)
                        : r.Profile == LocalAtmosphereProfileMode.Off
                            ? r.Engine.ExportCoupledDiagnostics(map.uniqueID, tick)
                            : LocalAtmosphereProfiler.ExportJson(tick);
                    if (data != null) File.WriteAllText(Path.Combine(r.Directory, "evidence.json"), data, Encoding.UTF8);
                }
                if (autoFixture != null && fixtureRows.Count > 1)
                {
                    File.WriteAllLines(Path.Combine(r.Directory, "trajectory.csv"), fixtureRows, Encoding.UTF8);
                    File.WriteAllLines(Path.Combine(r.Directory, "flows.csv"), fixtureFlowRows, Encoding.UTF8);
                }
                if (fixtureFanRows.Count > 1) File.WriteAllLines(Path.Combine(r.Directory, "fan.csv"), fixtureFanRows, Encoding.UTF8);
                if (fixtureVentRows.Count > 1) File.WriteAllLines(Path.Combine(r.Directory, "vent.csv"), fixtureVentRows, Encoding.UTF8);
                if (fixtureTopologyRows.Count > 1) File.WriteAllLines(Path.Combine(r.Directory, "topology.csv"), fixtureTopologyRows, Encoding.UTF8);
                if (fixtureScenarioRows.Count > 1) File.WriteAllLines(Path.Combine(r.Directory, "scenario.csv"), fixtureScenarioRows, Encoding.UTF8);
                if (fixtureThermoRows.Count > 1) File.WriteAllLines(Path.Combine(r.Directory, "thermo.csv"), fixtureThermoRows, Encoding.UTF8);
                // Written last; absence means incomplete export, never a pass.
                var b = new StringBuilder();
                b.Append("{\"schema\":\"ao.regression-window.v1\",\"status\":\"").Append(completed ? "completed" : "aborted")
                    .Append("\",\"reason\":\"").Append(reason).Append("\",\"solver\":\"").Append(r.Solver)
                    .Append("\",\"scenario\":\"").Append(fixtureScenario)
                    .Append("\",\"profile\":\"").Append(r.Profile).Append("\",\"assemblyMvid\":\"")
                    .Append(typeof(AtmosphereMapComponent).Assembly.ManifestModule.ModuleVersionId.ToString("D"))
                    .Append("\",\"mapId\":").Append(map.uniqueID).Append(",\"armTick\":").Append(r.ArmTick)
                    .Append(",\"startTick\":").Append(r.StartTick).Append(",\"endTick\":").Append(tick)
                    .Append(",\"warmupTarget\":").Append(r.Window.WarmupTarget).Append(",\"warmupCompleted\":").Append(r.Window.WarmupCompleted)
                    .Append(",\"measurementTarget\":").Append(r.Window.MeasureTarget).Append(",\"measurementCompleted\":").Append(r.Window.MeasuredCompleted)
                    .Append(",\"pressureIterations\":").Append(r.StartContext.PressureIterations)
                    .Append(",\"jacobiConfigured\":").Append(r.StartContext.CompressibleSolver < 0.5f ? "true" : "false")
                    .Append(",\"temporalProbe\":").Append(regressionTemporalProbe ? "true" : "false")
                    .Append(",\"intervalTicks\":").Append(r.StartContext.SimulationIntervalGameTicks)
                    .Append(",\"lastCompletedIntervalAtStart\":").Append(r.StartContext.LastSimulationElapsedGameTicks);
                if (deferredTerminalCount > 0) b.Append(",\"b10DeferredTerminalCount\":").Append(deferredTerminalCount);
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_B06_PROJECTION") == "v1") b.Append(",\"b06Projection\":true");
                if (Environment.GetEnvironmentVariable("AO_REGRESSION_B04_AFFINE") == "v3-b06-vent")
                {
                    string arm = Environment.GetEnvironmentVariable("AO_REGRESSION_B04_ARM");
                    if (arm == "Closed" || arm == "Open" || arm == "Cycle" || arm == "FanRamp" || arm == "OpenAggregate" || arm == "CycleAggregate" || arm == "FanLong")
                        b.Append(",\"b06VentAffine\":\"").Append(arm).Append("\"");
                }
                var b05 = B05RegressionRequest;
                if (r.DirectAffine) b.Append(",\"b10DirectAffine\":true");
#if AO_B10_BOUNDED
                if (B07bRequest("B06_PROJECTION") == "v1" && B07bRequest("B10_SCHEDULE") == "BoundedInterior")
                    b.Append(",\"b10Schedule\":\"BoundedInterior\"");
#endif
                if (r.Immediate) b.Append(",\"b10Schedule\":\"ImmediateGmres\"");
                if (r.InteriorMic) b.Append(",\"b10Schedule\":\"").Append(InteriorReplaySchedule).Append('"');
#if AO_B10_BOUNDED
#if AO_B10_INTERVAL
                if (r.Service!=null) b.Append(r.ElapsedVent ? ",\"b10StoppedService\":true" : ",\"b10PoweredService\":true");
#if AO_B10_RECOVERY
                if (recovery != null) b.Append(",\"b10NormalRecovery\":true,\"b10RecoveryDeviceClock\":true,\"b10RecoveryMapClock\":true");
                if (recovery != null && r.ElapsedVent) b.Append(",\"b10VentInputClock\":true");
#endif
                if (r.PauseProbe) b.Append(",\"b10PauseCollector\":true");
                if (r.FrameClock) b.Append(",\"b10FrameClock\":true");
                if (r.FrameClock && r.FrameSpeed != TimeSpeed.Normal)
                    b.Append(",\"b10FrameSpeed\":\"").Append(r.FrameSpeed).Append('"');
                if (r.ElapsedVent) b.Append(",\"b10ElapsedVent\":true");
                if (r.Coast) b.Append(",\"b10Coast\":true");
#endif
#if AO_B10_INTERVAL
                if (checkpointPayload != null) b.Append(",\"b10Save\":\"Capture\"");
#endif
                if (!string.IsNullOrEmpty(r.IssuedMapOwner)) b.Append(",\"b10MapOwner\":\"").Append(r.IssuedMapOwner).Append('"');
                if (!string.IsNullOrEmpty(r.Delivery)) b.Append(",\"b10Delivery\":\"").Append(r.Delivery).Append('"');
#endif
                if (r.MicTimingOnly) b.Append(",\"b10MicTimingOnly\":true");
#if AO_B10_INTERVAL
                if (r.Gate != null)
                    b.Append(",\"b10MicIntervalGate\":true,\"micFrameTicks\":[")
                        .Append(string.Join(",",r.FrameTimes)).Append(']');
#endif
                if (r.MatchedR10) b.Append(",\"b10MatchedR10\":true");
                if (r.StagedNoCoarse) b.Append(",\"b10Schedule\":\"DetachedNoCoarse192Then100\"");
                if (b05.IsAffine) b.Append(",\"b05Affine\":true");
                if (b05.IsR10) b.Append(",\"b06R10Affine\":true,\"b06R10Aggregate\":true");
                if (b05.IsAdmission) b.Append(",\"b08R01Admission\":true");
                if (b05.IsDetached) b.Append(",\"b08R01Detached\":true");
                if (b05.IsTransport) b.Append(",\"b08R01Transport\":true");
                if (b05.IsInitialization) b.Append(",\"b09R01Initialization\":true");
                if (b05.IsHighSeedDetached) b.Append(",\"b09R01HighSeedDetached\":true");
                if (b05.IsRecordEnvelope) b.Append(",\"b09R01RecordEnvelope\":true");
                if (r.SelectedAccounting) b.Append(",\"b07bAccounting\":\"").Append(r.OrdinarySelectedAccounting?"SelectedOrdinaryV1":"SelectedV1").Append('"');
                if (!string.IsNullOrEmpty(r.Engine.B07TimingCaptureId))
                    b.Append(",\"b07TimingCaptureId\":\"").Append(r.Engine.B07TimingCaptureId).Append('"');
                if (b05.IsHighSeedTracer) b.Append(",\"b09R01HighSeedTracer\":true");
                if (b05.Tracer) b.Append(",\"b09TracerControl\":true");
                if (b05.Repeat) b.Append(",\"b09TracerRepeat\":true");
                if (b05.IsJet) b.Append(",\"b05Jet\":true");
                string jetFault = Environment.GetEnvironmentVariable("AO_REGRESSION_B05_JET_FAULT");
                if (b05.IsJet && (jetFault=="AfterUpdate" || jetFault=="AfterRecord"))
                    b.Append(",\"b05JetFault\":\"").Append(jetFault).Append("\"");
                if (b05.IsZero) b.Append(",\"b05Zero\":true");
                if (b05.IsSource) b.Append(",\"b05Positive\":true");
                if (r.FrozenPressure) b.Append(",\"frozenPressure\":true");
                if (r.FrozenCoupled) b.Append(",\"frozenCoupled\":true");
                if (r.RuntimeAtmospheric || (r.FrozenCoupled && r.Engine.FrozenAtmosphericCorrectionRequested))
                    b.Append(",\"atmosphericCorrection\":true");
                if (r.VentTransition) b.Append(",\"ventTransition\":true");
                if (r.MultiAggregate) b.Append(",\"multiAggregate\":true");
                b.Append('}');
                string tmp = Path.Combine(r.Directory, "run.json.tmp");
                File.WriteAllText(tmp, b.ToString(), Encoding.UTF8);
                File.Move(tmp, Path.Combine(r.Directory, "run.json"));
#if AO_B10_BOUNDED && AO_B10_INTERVAL
                checkpointPending = completed && checkpointPayload != null;
#endif
                Log.Message("[AtmosphereOverhaul] Regression " + (completed ? "completed" : "aborted") + ": " + reason + "; " + r.Directory);
            }
            catch (Exception ex)
            {
                if (nativeProbeExportAttempt) nativeProbeError = ex.GetType().Name;
                Log.Warning("[AtmosphereOverhaul] Regression export failed: " + ex);
            }
            finally
            {
                autoFixture = null; fixtureRows.Clear(); fixtureFlowRows.Clear(); ClearFixtureFan();
                regressionJacobiSweeps = 0;
                regressionTemporalProbe = false;
                regressionTemporalFault = false;
                regressionObservation = null;
                if (temporalPatchManager != null) temporalPatchManager.RegressionObservation = null;
                LocalAtmosphereProfiler.SetMode(LocalAtmosphereProfileMode.Off, default(LocalAtmosphereProfileContext));
                if (nativeProbe == "FineFault" || nativeProbe == "Export")
                    WriteNativeProbeResult(reason, completed, r.Window.MeasuredCompleted);
                else if (nativeProbe == "WallLeak") nativeProbe = null;
            }
        }
    }
}
