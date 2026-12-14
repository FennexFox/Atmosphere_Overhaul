#if AO_B10_RECOVERY
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using AtmosphereOverhaul.Simulation;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public static partial class AtmosphereInterface
    {
        internal static bool RecoveryListeners => StepPreparing != null || StepApplied != null;
    }

    public sealed partial class AtmosphereMapComponent
    {
        // Isolated Normal experiment. Only fixed hardware, verified edits and
        // additive producers. Admission and command checks remain live.
        private sealed class RecoverySample
        {
            internal float Temperature, Humidity, Pressure, Sun, Fan, FanAtCut;
            internal Vector2 Wind;
            internal float? Skin;
            internal float[] Canopy;
            internal LocalAtmosphereEngine.WallLeakPairs Wall;
            internal long Cost, Bytes;
        }

        private sealed class NormalRecovery
        {
            internal const int Limit = 24;
            internal readonly int MainThread = System.Threading.Thread.CurrentThread.ManagedThreadId;
            internal readonly Queue<IntervalOffers> Inputs = new Queue<IntervalOffers>(Limit);
            internal readonly Queue<RecoverySample> Environment = new Queue<RecoverySample>(Limit);
            internal int Committed, Observed, Launch, SkinSamples, CanopySamples, Generation;
            internal int LastCanopy = int.MinValue;
            internal bool Active;
            internal readonly System.Text.StringBuilder Rows = new System.Text.StringBuilder(
                "end,launch,sync,observed,waiting,cells,rates,points,fan,frequency,captureCost,captureBytes,oxygen,mist,mix,heat,water,fanAtCut\n");
        }

        internal void RequireStableReleaseTemperature()
        {
            if (recovery != null && simulationTask != null)
                throw new InvalidOperationException("Relative release during isolated recovery work.");
        }

        private bool normalRecoveryRequested;
        private NormalRecovery recovery;
        private RecoverySample LaunchSample => recovery?.Environment.Peek();

        private void CheckRecoveryDomain()
        {
            bool endpoint = boundedMapKind == AffineCycleAdmission.MapKind.EndpointFan;
            if ((!endpoint && boundedMapKind != AffineCycleAdmission.MapKind.StagedFan &&
                boundedMapKind != AffineCycleAdmission.MapKind.StoppedFan) || !OrdinaryScheduler ||
                AtmosphereInterface.RecoveryListeners || explosionSimulationRequested || masksDirty ||
                !BoundedReceiversIntact() || !FixedBoundedInterval() || patchSimulationTask != null ||
                AtmosphereOverhaulSettings.SimulationIntervalTicks != PartialInterval ||
                beamSources.Count != 0 || shaftSources.Count != 0 || vortexSources.Count != 0 ||
                installedJets.Count != 0 || airMovers.Count != 0 || pendingAirMovers.Count != 0 ||
                completedAirMoverTransfers.Count != 0 ||
                Array.Exists(ductGrilleComps, g => g.EffectiveOpening != 1f &&
                    !(endpoint && g.parent.thingIDNumber == boundedCloseGrilleId && g.EffectiveOpening == 0f)))
                throw new InvalidOperationException(
                    $"Unstable recovery domain {boundedMapKind}, ordinary={OrdinaryScheduler}, listeners={AtmosphereInterface.RecoveryListeners}, " +
                    $"explosion={explosionSimulationRequested}, masks={masksDirty}, receivers={BoundedReceiversIntact()}, " +
                    $"fixed={FixedBoundedInterval()}, patch={patchSimulationTask != null}, interval={AtmosphereOverhaulSettings.SimulationIntervalTicks}, " +
                    $"beam/shaft/vortex={beamSources.Count}/{shaftSources.Count}/{vortexSources.Count}, " +
                    $"jet/movers/pending/transfers={installedJets.Count}/{airMovers.Count}/{pendingAirMovers.Count}/{completedAirMoverTransfers.Count}, " +
                    $"open={string.Join(",", ductGrilleComps.Select(g => g.EffectiveOpening))}");
        }

        // Main thread, before the next producer tick. No engine lock, no use
        // of live pending worker arrays or field-dependent source application.
        private void ObserveRecovery(int tick)
        {
            long start = Stopwatch.GetTimestamp(), bytes = GC.GetAllocatedBytesForCurrentThread();
            CheckRecoveryDomain();
            var r = recovery;
            if (tick != CurrentGameTick || tick - r.Observed != PartialInterval ||
                r.Inputs.Count != r.Environment.Count || r.Inputs.Count >= NormalRecovery.Limit)
                throw new InvalidOperationException("Missed or full Normal recovery boundary at " + tick);
            var sample = new RecoverySample {
                Temperature = GetOutdoorTemperatureSafe(), Humidity = GetAmbientRelativeHumidity(),
                Pressure = ComputeAmbientSurfacePressure(), Sun = ComputeCurrentSunPower(), Skin = SampleGroundSkinExcess(),
                Wind = GetAmbientWind(), FanAtCut = ductFanComps[0].EffectiveSpeed, Wall = engine.WallLeak
            };
            if (r.LastCanopy == int.MinValue || tick - r.LastCanopy >= PlantStatsRebuildIntervalTicks)
            {
                sample.Canopy = new float[engine.Size];
                FillCanopy(sample.Canopy);
            }
            if ((sample.Skin.HasValue && !IsFinite(sample.Skin.Value)) || !IsFinite(sample.Temperature) || !IsFinite(sample.Humidity) || !IsFinite(sample.Pressure) ||
                !IsFinite(sample.Sun) || !IsFinite(sample.Wind.x) || !IsFinite(sample.Wind.y) ||
                !IsFinite(sample.FanAtCut))
                throw new InvalidOperationException("Nonfinite Normal recovery sample.");
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
                if (!ReserveOffers(r.Inputs, NormalRecovery.Limit, r.Observed, r.Generation))
                    throw new InvalidOperationException("Unsupported Normal recovery offer at " + tick + " " +
                        AdditiveRefusal(r.Observed, tick, true));
            r.Environment.Enqueue(sample);
            r.Observed = tick;
            if (sample.Canopy != null) r.LastCanopy = tick;
            sample.Bytes = GC.GetAllocatedBytesForCurrentThread() - bytes;
            sample.Cost = Stopwatch.GetTimestamp() - start;
        }

        private void BeginRecovery(int tick)
        {
            CheckRecoveryDomain();
            var r = recovery;
            if (r.Active || boundedDuctCycle == null || r.Inputs.Count == 0 ||
                r.Inputs.Peek().End != r.Committed + PartialInterval || r.Inputs.Peek().End > tick ||
                r.Inputs.Peek().Claimed || r.Inputs.Count != r.Environment.Count ||
                !IsFinite(ductFanComps[0].EffectiveSpeed) || settings.TimeStep != .2f ||
                boundedWindInputs != null)
                throw new InvalidOperationException("Stale Normal recovery launch at " + tick);
            // Staged commands are issued at actual admission. Preserve the
            // earlier observed speed separately for chronological comparisons.
            LaunchSample.Fan = ductFanComps[0].EffectiveSpeed;
            r.Launch = tick;
            r.Active = true;
        }

        private void ApplyRecoveryEnvironment()
        {
            var sample = LaunchSample;
            SetGroundSkinExcess(sample.Skin);
            if (sample.Skin.HasValue) recovery.SkinSamples++;
            if (sample.Canopy == null) return;
            if (engine.CanopyShade?.Length != sample.Canopy.Length || engine.TranspirationRate?.Length != engine.Size)
                throw new InvalidOperationException("Missing recovery plant receiver.");
            sample.Canopy.CopyTo(engine.CanopyShade, 0);
            Array.Clear(engine.TranspirationRate, 0, engine.Size);
            lastPlantStatsRebuildTick = recovery.Inputs.Peek().End;
            recovery.CanopySamples++;
        }

        private void ApplyRecovery()
        {
            var r = recovery;
            if (!r.Active || !boundedLaunchActive || boundedWindInputs != null ||
                temporalPatchManager.Active || temporalPatchManager.UseGlobalSubcycling)
                throw new InvalidOperationException("Invalid Normal recovery source owner.");
            if (engine.Temperature?.Read?.Length != engine.Size || engine.Temperature.Write?.Length != engine.Size ||
                engine.Temperature.Snapshot?.Length != engine.Size)
                throw new InvalidOperationException("Missing recovery temperature receiver.");
            boundedWindInputs = new BoundedWindInputs(engine.Size, null);
            var cut = r.Inputs.Peek();
            if (cut.PointCells.Length != 0)
            {
                engine.EnsureAirMoverConnectivity();
                foreach (int i in cut.PointCells)
                    if (engine.ComponentCellCount(engine.AirMoverComponentOf(i)) <= 0)
                        throw new InvalidOperationException("Missing recovery point component at " + i);
            }
#if AO_B10_RECOVERY_AMOUNTS
            PreviewRecoveryAmounts(cut);
#endif
            ApplyOffers(cut, r.Committed, r.Generation);
#if AO_B10_RECOVERY_AMOUNTS
            VerifyRecoveryAmounts(cut);
#endif
        }

        // Only called after the ordinary local and gas collectors succeeded.
        private void SettleRecovery()
        {
            var r = recovery;
            if (!r.Active || !regressionLastCycleSucceeded || boundedDuctCycle == null ||
                r.Launch != lastSimulationLaunchTick || !r.Inputs.Peek().Claimed ||
                gasManager.HasPendingDuctGas || gasManager.B07bPendingTask != null)
                throw new InvalidOperationException("Missing Normal recovery receipt.");
#if AO_B10_RECOVERY_AMOUNTS
            if (!recoveryPointsApplied) throw new InvalidOperationException("Missing recovery point application.");
            recoveryPointReceipt = null;
#endif
            var cut = r.Inputs.Dequeue();
            var sample = r.Environment.Dequeue();
            r.Committed = cut.End;
            r.Active = false;
            r.Rows.AppendFormat(System.Globalization.CultureInfo.InvariantCulture,
                "{0},{1},{2},{3},{4},{5},{6},{7},{8:R},{9},{10},{11},{12},{13},{14},{15},{16},{17:R}\n",
                cut.End, r.Launch, CurrentGameTick, r.Observed, r.Inputs.Count,
                cut.Cells.Count, cut.Rates.Count, cut.PointCells.Length, sample.Fan,
                Stopwatch.Frequency, sample.Cost, sample.Bytes, cut.Cells.Count(c => c.oxygen != 0),
                cut.Cells.Count(c => c.mist != 0), cut.Cells.Count(c => c.weight != 0),
                cut.Cells.Count(c => c.heat != 0), cut.Cells.Count(c => c.water != 0), sample.FanAtCut);
        }
    }
}
#endif
