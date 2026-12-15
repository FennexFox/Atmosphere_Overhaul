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
            internal AffineCycleAdmission.PoweredLayout Layout;
            internal float SpeedFor(int id) => Layout.SpeedFor(id, FanAtCut);
            internal Vector2 Wind;
            internal float? Skin;
            internal float[] Canopy;
            internal LocalAtmosphereEngine.WallLeakPairs Wall;
            internal long Cost, Bytes;
        }

        private sealed class NormalRecovery
        {
            internal const int Limit = 24;
            internal const string RowHeader =
                "end,launch,sync,observed,waiting,cells,rates,points,fan,frequency,captureCost,captureBytes,oxygen,mist,mix,heat,water,fanAtCut\n";
            internal readonly int MainThread = System.Threading.Thread.CurrentThread.ManagedThreadId;
            internal readonly Queue<IntervalOffers> Inputs = new Queue<IntervalOffers>(Limit);
            internal readonly Queue<RecoverySample> Environment = new Queue<RecoverySample>(Limit);
            internal int Committed, Observed, Launch, CompletedAt, SkinSamples, CanopySamples, Generation;
            internal int LastCanopy = int.MinValue;
            internal bool Active;

            internal void RebindWalls(System.Func<int, LocalAtmosphereEngine.WallLeakPairs> atStart)
            {
                int start = Committed;
                foreach (var sample in Environment)
                {
                    if (!Active || start != Committed) sample.Wall = atStart(start);
                    start += PartialInterval;
                }
            }
            internal System.Text.StringBuilder Rows;
        }

        internal void RequireStableReleaseTemperature()
        {
            if (recovery != null && simulationTask != null)
                throw new InvalidOperationException("Relative release during isolated recovery work.");
        }

        private NormalRecovery recovery;
        private RecoverySample admittingSample;
        private RecoverySample LaunchSample => recovery != null && recovery.Environment.Count != 0
            ? recovery.Environment.Peek() : admittingSample;

        private (AffineCycleAdmission.MapKind Kind, int? CloseId)? requestedRecovery;

        internal void RequestMapRecovery(AffineCycleAdmission.MapKind kind, int? closeId = null)
        {
            if (recovery != null || boundedMapGraph != null || requestedRecovery.HasValue || recoveryLoadPending)
            {
                Log.Warning("[AtmosphereOverhaul] Map already has a recovery request or owner.");
                return;
            }
            requestedRecovery = (kind, closeId);
            Log.Message("[AtmosphereOverhaul] Isolated recovery requested. Use Normal and a disposable save. " +
                "New recovery saves require this build.");
        }

        private void ConsumeMapRecoveryRequest()
        {
            var request = requestedRecovery.Value;
            requestedRecovery = null;
            if (regressionOwner != null || regressionRun != null)
            {
                Log.Warning("[AtmosphereOverhaul] This map is reserved for regression.");
                return;
            }
            try
            {
                lock (engineLock) StartMapRecovery(request.Kind, request.CloseId);
            }
            catch (InvalidOperationException reason)
            {
                Log.Warning("[AtmosphereOverhaul] Recovery request declined before activation. " + reason.Message);
                return;
            }
            Log.Message($"[AtmosphereOverhaul] Isolated {request.Kind} recovery enabled on map {map.uniqueID} at {CurrentGameTick}.");
        }

        // Seal idle commands before both admission reads. Producer buffers
        // remain untouched until the dispatch has passed preflight.
        private RecoverySample ReadRecoveryDevices()
        {
            var sample = new RecoverySample { FanAtCut = ductFanComps[0].EffectiveSpeed };
            sample.Layout = CaptureRecoveryDevices(sample.FanAtCut);
            return sample;
        }

        // Explicit isolated opt-in on a due tick, before the first input claim.
        // An existing map must have paid the preceding interval. A new map may
        // start at zero only when this is the first full boundary.
        private int RecoveryOrigin(int tick)
        {
            int origin = lastSynchronizedSimulationTick;
            if (origin == -1 && completedSteps == 0 && lastSimulationLaunchTick == -1)
                origin = 0;
            else if (completedSteps <= 0 || origin != lastSimulationLaunchTick ||
                lastCompletedSimulationElapsedGameTicks != PartialInterval)
                throw new InvalidOperationException("Unsettled Normal recovery origin.");
            if (origin < 0 || tick - (long)origin != PartialInterval ||
                !map.IsHashIntervalTick(PartialInterval) || Find.TickManager.CurTimeSpeed != TimeSpeed.Normal ||
                recovery != null || admittingSample != null || boundedLaunchActive ||
                gasManager.B07bPendingTask != null)
                throw new InvalidOperationException("Missing Normal recovery boundary.");
            return origin;
        }

        internal void OptInNormalRecovery()
        {
            int tick = CurrentGameTick;
            int origin = RecoveryOrigin(tick);
            if (boundedMapGraph == null) throw new InvalidOperationException("Missing recovery owner.");
            RequireBoundedLaunchOwner(boundedMapKind, PartialInterval, tick);
            CheckRecoveryDomain();
            RequireFreshRecoverySave(tick);
            PublishRecovery(origin, tick);
        }

        // Isolated fresh entry. Do not infer the permitted commands from one
        // fan sample. Validate both owners before publishing either of them.
        private void StartMapRecovery(AffineCycleAdmission.MapKind kind, int? closeId)
        {
            int tick = CurrentGameTick;
            int origin = RecoveryOrigin(tick);
            bool stopped = kind == AffineCycleAdmission.MapKind.StoppedFan;
            bool endpoint = kind == AffineCycleAdmission.MapKind.EndpointFan;
            if ((!stopped && !endpoint && kind != AffineCycleAdmission.MapKind.StagedFan) ||
                endpoint != closeId.HasValue || boundedMapGraph != null || boundedDuctCycle != null ||
                engine == null || !SettledPartialInputs() || !RecoveryInputsReady() ||
                !BoundedHardwareMatches(ductNetwork) || stopped && !StoppedFanCommandsIntact())
                throw new InvalidOperationException("Unsupported fresh recovery owner.");

            var dispatch = engine.CaptureAffineDispatch();
            var request = AffineRequest.Bounded(true, !stopped, closeId);
            if (!TrySelectAffineLaunch(request, ref dispatch, out bool inactive, out _, out var decision,
                out string stage, mapOwner: kind) || inactive || dispatch == null ||
                dispatch.MapOwner != kind || !MatchesIndependentGraph(dispatch))
                throw new InvalidOperationException("Recovery preflight at " + stage + ": " + decision.Reason);
            RequireFreshRecoverySave(tick);
            engine.RequireBoundedSupportBudget(ductNetwork, kind, settings);
            PublishRecovery(origin, tick, kind, closeId);
        }

        private void PublishRecovery(int origin, int tick, AffineCycleAdmission.MapKind? kind = null, int? closeId = null)
        {
            var next = new NormalRecovery { Committed = origin, Observed = origin };
            lock (continuousSourcesLock)
            lock (incomingDeltasLock)
            {
                RequireFirstRecoveryInputs(origin, tick);
                if (kind.HasValue) OptInBoundedMap(kind.Value, closeId);
                ActivateRecoveryOxygen();
                recovery = next;
            }
        }

        private void StageRecoveryDevices(int tick, bool due)
        {
            if (admittingSample != null || recovery.Active || recovery.Inputs.Count != recovery.Environment.Count)
                throw new InvalidOperationException("Unexpected recovery admission owner.");
            if (recovery.Inputs.Count != 0) return;
            if (!due || tick - recovery.Observed != PartialInterval)
                throw new InvalidOperationException("Missing idle recovery boundary.");
            CheckRecoveryDomain();
            admittingSample = ReadRecoveryDevices();
        }

        private AffineCycleAdmission.PoweredLayout CaptureRecoveryDevices(float target)
        {
            int mask = 0, count = 0;
            var ids = new int[4];
            if (ductGrilleComps.Length != ids.Length || ductFanComps.Length != 1)
                throw new InvalidOperationException("Changed recovery device count.");
            for (int i = 0; i < ids.Length; i++)
            {
                var grille = ductGrilleComps[i];
                ids[i] = grille.parent.thingIDNumber;
                if (grille.EffectiveOpening == 1f) { mask |= 1 << i; count++; }
                else if (grille.EffectiveOpening != 0f) throw new InvalidOperationException("Invalid opening.");
            }
            var layout = new AffineCycleAdmission.PoweredLayout(ductFanComps[0].parent.thingIDNumber, ids, mask);
            if (!ValidRecoveryCommand(boundedMapKind, boundedCloseGrilleId, layout, count, target))
                throw new InvalidOperationException("Ineligible recovery device command.");
            return layout;
        }

        private bool RecoveryInputsReady(bool observing = false) => OrdinaryScheduler && !AtmosphereInterface.RecoveryListeners &&
            !explosionSimulationRequested && (observing || !masksDirty) && FixedBoundedInterval() && settings.TimeStep == .2f &&
            patchSimulationTask == null &&
            AtmosphereOverhaulSettings.SimulationIntervalTicks == PartialInterval &&
            beamSources.Count == 0 && shaftSources.Count == 0 && vortexSources.Count == 0 &&
            installedJets.Count == 0 && airMovers.Count == 0 && pendingAirMovers.Count == 0 &&
            completedAirMoverTransfers.Count == 0;

        private void CheckRecoveryDomain(bool observing = false)
        {
            bool endpoint = boundedMapKind == AffineCycleAdmission.MapKind.EndpointFan;
            if ((!endpoint && boundedMapKind != AffineCycleAdmission.MapKind.StagedFan &&
                boundedMapKind != AffineCycleAdmission.MapKind.StoppedFan) || !RecoveryInputsReady(observing) ||
                !BoundedReceiversIntact() ||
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
            bool observe = recovery?.Rows != null;
            long start = observe ? Stopwatch.GetTimestamp() : 0;
            long bytes = observe ? GC.GetAllocatedBytesForCurrentThread() : 0;
            CheckRecoveryDomain(observing: true);
            var r = recovery;
            if (tick != CurrentGameTick || tick - r.Observed != PartialInterval ||
                r.Inputs.Count != r.Environment.Count || r.Inputs.Count >= NormalRecovery.Limit)
                throw new InvalidOperationException("Missed or full Normal recovery boundary at " + tick);
            var sample = admittingSample ?? ReadRecoveryDevices();
            sample.Temperature = GetOutdoorTemperatureSafe();
            sample.Humidity = GetAmbientRelativeHumidity();
            sample.Pressure = ComputeAmbientSurfacePressure();
            sample.Sun = ComputeCurrentSunPower();
            sample.Skin = SampleGroundSkinExcess();
            sample.Wind = GetAmbientWind();
            sample.Wall = WallAtCut();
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
            admittingSample = null;
            r.Observed = tick;
            if (sample.Canopy != null) r.LastCanopy = tick;
            if (observe)
            {
                sample.Bytes = GC.GetAllocatedBytesForCurrentThread() - bytes;
                sample.Cost = Stopwatch.GetTimestamp() - start;
            }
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
            LaunchSample.Fan = LaunchSample.SpeedFor(ductFanComps[0].parent.thingIDNumber);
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

        // Reject a mismatched worker before gas publication or completion counters.
        private void RequireRecoveryWorker()
        {
            var r = recovery;
            if (!r.Active || boundedDuctCycle == null || r.Launch != lastSimulationLaunchTick ||
                !r.Inputs.Peek().Claimed || !BoundedReceiversIntact() || simulationException != null ||
                simulationTask.Status != System.Threading.Tasks.TaskStatus.RanToCompletion)
                throw new InvalidOperationException("Missing Normal recovery worker.");
#if AO_B10_RECOVERY_AMOUNTS
            if (!recoveryPointsApplied) throw new InvalidOperationException("Missing recovery point application.");
#endif
            if (ductNetwork.FanSpeed[0] != LaunchSample.FanAtCut)
                throw new InvalidOperationException("Recovery fan target was not applied.");
            for (int i = 0; i < ductNetwork.Grilles.Length; i++)
                if (ductNetwork.GrilleOpening[i] != LaunchSample.Layout.OpeningFor(ductNetwork.Grilles[i].Id))
                    throw new InvalidOperationException("Recovery grille command was not applied.");
        }

        private void SettleRecovery()
        {
            if (gasManager.HasPendingDuctGas || gasManager.B07bPendingTask != null)
                throw new InvalidOperationException("Missing Normal recovery delivery.");
#if AO_B10_RECOVERY_AMOUNTS
            recoveryPointReceipt = null;
#endif
            var r = recovery;
            var cut = r.Inputs.Dequeue();
            var sample = r.Environment.Dequeue();
            r.Committed = cut.End;
            r.CompletedAt = CurrentGameTick;
            r.Active = false;
            if (r.Rows == null) return;
            int cells = cut.Cells.Count, oxygen = cut.Cells.Count(c => c.oxygen != 0);
            if (cut.OxygenOperations != null)
            {
                var targets = cut.OxygenOperations.Select(op => op.Cell);
                cells = cut.Cells.Select(c => c.cell).Union(targets).Count();
                oxygen = cut.Cells.Where(c => c.oxygen != 0).Select(c => c.cell).Union(targets).Count();
            }
            r.Rows.AppendFormat(System.Globalization.CultureInfo.InvariantCulture,
                "{0},{1},{2},{3},{4},{5},{6},{7},{8:R},{9},{10},{11},{12},{13},{14},{15},{16},{17:R}\n",
                cut.End, r.Launch, CurrentGameTick, r.Observed, r.Inputs.Count,
                cells, cut.Rates.Count, cut.PointCells.Length, sample.Fan,
                Stopwatch.Frequency, sample.Cost, sample.Bytes, oxygen,
                cut.Cells.Count(c => c.mist != 0), cut.Cells.Count(c => c.weight != 0),
                cut.Cells.Count(c => c.heat != 0), cut.Cells.Count(c => c.water != 0), sample.FanAtCut);
        }
    }
}
#endif
