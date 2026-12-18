using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using AtmosphereOverhaul.Gases;
using AtmosphereOverhaul.Debugging;
using HarmonyLib;
using RimWorld;
using AtmosphereOverhaul.Simulation;
using AtmosphereOverhaul.Simulation.Global;
using AtmosphereOverhaul.Simulation.Patches;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private const float BlastInjectionScaledDistance = 6f;
        private const float BlastInjectionPeakCapKPa = 4000f;
        private const float BlastInjectionMaxRadius = 60f;

        private void BuildAcousticSource(IntVec3 center, float cubeRootBlast, float maxOverpressureKPa, float explosionRadius, float courant, float pressureScale,
            float[] obstacle, List<AcousticInjectionCell> output, ref int minX, ref int maxX, ref int minZ, ref int maxZ)
        {
            LocalAtmosphereEngine localEngine = engine;
            int width = localEngine.Width, height = localEngine.Height;
            float reach = Mathf.Clamp(BlastInjectionScaledDistance * cubeRootBlast, Mathf.Max(1f, explosionRadius), BlastInjectionMaxRadius);
            float reachSq = reach * reach;
            float cap = Mathf.Min(BlastInjectionPeakCapKPa, maxOverpressureKPa);
            bool[] seen = new bool[localEngine.Size];
            Queue<int> queue = new Queue<int>();
            int start = center.z * width + center.x;
            seen[start] = true;
            queue.Enqueue(start);
            while (queue.Count > 0)
            {
                int index = queue.Dequeue();
                int x = index % width, z = index / width;
                float dx = x - center.x, dz = z - center.z;
                float distance = Mathf.Sqrt(dx * dx + dz * dz);
                float scaled = Mathf.Max(0.15f, Mathf.Max(0.5f, distance) / cubeRootBlast);
                float z2 = scaled * scaled;
                float peak = Mathf.Clamp((1772f / (z2 * scaled) - 114f / z2 + 108f / scaled) * pressureScale, 0f, cap);
                if (peak > 0f)
                {
                    int delay = distance <= explosionRadius ? 0 : Mathf.CeilToInt((distance - explosionRadius) / Mathf.Max(0.05f, courant));
                    output.Add(new AcousticInjectionCell { Index = index, PressureKPa = peak, DelayTicks = delay });
                    if (x < minX) minX = x;
                    if (x > maxX) maxX = x;
                    if (z < minZ) minZ = z;
                    if (z > maxZ) maxZ = z;
                }
                for (int d = 0; d < 4; d++)
                {
                    int nx = d == 0 ? x - 1 : d == 1 ? x + 1 : x, nz = d == 2 ? z - 1 : d == 3 ? z + 1 : z;
                    if (nx <= 0 || nz <= 0 || nx >= width - 1 || nz >= height - 1) continue;
                    int n = nz * width + nx;
                    if (seen[n] || obstacle[n] <= 0f) continue;
                    float ex = nx - center.x, ez = nz - center.z;
                    if (ex * ex + ez * ez > reachSq) continue;
                    seen[n] = true;
                    queue.Enqueue(n);
                }
            }
        }

        private void PrepareTemperatureSources()
        {
            lock (engineLock)
            {
                EnsureEngine();
#if RW17
                if (recovery != null && recovery.Inputs.Peek().OxygenOperations is List<OxygenOperation> operations)
                {
                    RequireOxygenReceivers(operations);
                    engine.EnsureOxygenResiduals();
                }
#endif
                InitializeAmbientFieldsIfNeeded();
                EnsureTemperatureDeltaBuffer();
                EnsureMoistureDeltaBuffer();
                EnsureDivergenceDeltaBuffer();
                EnsureExplosionVelocityBuffers();
                Array.Clear(pendingTemperatureDeltas, 0, pendingTemperatureDeltas.Length);
                Array.Clear(pendingMoistureDeltas, 0, pendingMoistureDeltas.Length);
                Array.Clear(pendingDivergenceDeltas, 0, pendingDivergenceDeltas.Length);
                Array.Clear(pendingExplosionVelocityX, 0, pendingExplosionVelocityX.Length);
                Array.Clear(pendingExplosionVelocityZ, 0, pendingExplosionVelocityZ.Length);

                int coarseInterval = AtmosphereOverhaulSettings.SimulationIntervalTicks;
                temporalPatchManager.BeginDetection(settings, coarseInterval);
                PreparePendingFieldDeltasUnsafe();

#if RW17
                if (recovery != null)
                {
                    ApplyRecoveryEnvironment();
                    pendingGroundSunPower = LaunchSample.Sun;
                    temporalPatchManager.CommitDetection(engine, settings, coarseInterval, CurrentGameTick,
                        lastSimulationLaunchTick, pendingGroundSunPower, pendingMeanOutdoorTemperature, pendingDivergenceDeltas);
                    ApplyRecovery();
                    return;
                }
#endif
                RebuildPlantStatsUnsafe();
                pendingGroundSunPower = ComputeCurrentSunPower();

                int currentTick;
#if RW17
                if (boundedLaunchActive)
                    currentTick=DrainBoundedIncoming(coarseInterval);
                else
#endif
                {
                    DrainIncomingTemperatureDeltasUnsafe();
                    DrainExternalIncomingDeltasUnsafe();
                    currentTick=CommitDetectedSourcesUnsafe(coarseInterval);
                }
                temporalPatchManager.AdvanceTo(engine, settings, currentTick, pendingGroundSunPower, ApplyPatchTargetWindAfterSolverUnsafe);
                PrepareAirMovers(currentTick);
            }
        }

        private int CommitDetectedSourcesUnsafe(int coarseInterval)
        {
            int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            ConsiderContinuousSourcesForPatchUnsafe(currentTick, coarseInterval);
            temporalPatchManager.CommitDetection(engine, settings, coarseInterval,
                currentTick, lastSimulationLaunchTick, pendingGroundSunPower,
                pendingMeanOutdoorTemperature, pendingDivergenceDeltas);
            ApplyContinuousSourcesUnsafe();
            return currentTick;
        }

#if RW17
        // Registration and removal flush several channels in this order.
        // Keep the registry stable through rate application. Subsequent
        // one-shots may enter the next batch once both drains finish.
        private int DrainBoundedIncoming(int coarseInterval)
        {
            lock (continuousSourcesLock)
            {
                lock (incomingDeltasLock)
                {
                    RequireBoundedIncomingTargets();
                    RequireBoundedRateTargets(CurrentGameTick);
                    if (boundedWindInputs!=null)
                        throw new InvalidOperationException("Unclaimed bounded wind inputs.");
                    boundedWindInputs=CaptureBoundedWind(CurrentGameTick);
                    DrainIncomingTemperatureDeltasUnsafe();
                    DrainExternalIncomingDeltasUnsafe();
                }
                int tick=CommitDetectedSourcesUnsafe(coarseInterval);
                foreach (var source in continuousSources.Values)
                    if (source.RatesPerTick.MaintainTargetWind && source.RatesPerTick.TargetWindBlendPerTick>0f)
                        source.LastApplicationDeltaTicks=0;
                return tick;
            }
        }

        private BoundedWindInputs boundedWindInputs;

        // Standalone fan slots only carry target wind. Other channels retain
        // their normal receiver and edit guards.
        private static bool IsFanWindOnly(ContinuousSource source)
        {
            if (source?.SourceKey == null || !source.SourceKey.StartsWith("singleFieldFan:", StringComparison.Ordinal) ||
                source.Owner?.def == null || !source.Owner.def.HasComp(typeof(AtmosphereOverhaul.Buildings.CompSingleFieldFan))) return false;
            var r = source.RatesPerTick;
            return r.MaintainTargetWind && r.TemperaturePerTick == 0 && r.GroundTemperaturePerTick == 0 &&
                r.MoisturePerTick == 0 && r.MistPerTick == 0 && r.WindPerTick.x == 0 && r.WindPerTick.y == 0 &&
                r.PressurePerTick == 0 && r.OxygenPercentPerTick == 0;
        }

        // Command order matters when several owners target the same cell.
        // Nothing in the worker references a mutable registration or owner.
        private sealed class BoundedWindInputs
        {
            private readonly int size;
            private readonly List<(int cell,Vector2 target,float blend)> inputs;
            private bool applied;

            internal BoundedWindInputs(int size,List<(int cell,Vector2 target,float blend)> inputs)
            {
                this.size=size;
                this.inputs=inputs;
            }

            internal void Apply(float[] vx,float[] vz,float[] mask = null)
            {
                if (applied || vx?.Length!=size || vz?.Length!=size || ReferenceEquals(vx,vz) ||
                    (mask != null && mask.Length != size))
                    throw new InvalidOperationException("Invalid bounded wind receiver.");
                applied=true;
                if (inputs==null) return;
                foreach (var item in inputs)
                {
                    int i=item.cell;
                    if (mask != null && mask[i] <= 0f) continue;
                    vx[i]+=(item.target.x-vx[i])*item.blend;
                    vz[i]+=(item.target.y-vz[i])*item.blend;
                }
            }
        }

        private BoundedWindInputs CaptureBoundedWind(int tick) =>
            new BoundedWindInputs(engine.Size,SourceWindCommands(tick));

        // Shared by the bounded launch and Recovery cuts.
        private List<(int cell,Vector2 target,float blend)> SourceWindCommands(int tick)
        {
            List<(int cell,Vector2 target,float blend)> inputs=null;
            foreach (var source in continuousSources.Values)
            {
                var rates=source.RatesPerTick;
                // A registration update may already have flushed the previous
                // span to queued velocity. Its elapsed stamp is not fresh work.
                int dt=tick-source.LastAppliedTick;
                if (!rates.MaintainTargetWind || rates.TargetWindBlendPerTick<=0f || dt<=0) continue;
                float blend=1f-Mathf.Pow(1f-rates.TargetWindBlendPerTick,dt);
                Vector2 target=Vector2.ClampMagnitude(rates.TargetWind,Mathf.Max(0f,settings.MaxWindSpeed));
                if (!IsFinite(blend) || !IsFinite(target.x) || !IsFinite(target.y))
                    throw new InvalidOperationException("Invalid bounded wind command.");
                if (inputs==null) inputs=new List<(int,Vector2,float)>();
                inputs.Add((source.CellIndex,target,blend));
            }
            return inputs;
        }

        private void RequireBoundedRateTargets(int tick)
        {
            Dictionary<int,(float heat,float water)> totals=null;
            foreach (var src in continuousSources.Values)
            {
                if (src==null || src.LastAppliedTick<0 || src.LastAppliedTick>tick ||
                    !AreSourceRatesFinite(src.RatesPerTick))
                    throw new InvalidOperationException("Invalid bounded source cursor or rate.");
                if (src.LastAppliedTick==tick) continue;
                var r=src.RatesPerTick;
                bool air=r.TemperaturePerTick!=0 || r.MoisturePerTick!=0 || r.MistPerTick!=0 ||
                    r.PressurePerTick!=0 || r.OxygenPercentPerTick!=0 || r.WindPerTick.x!=0 ||
                    r.WindPerTick.y!=0 || r.MaintainTargetWind;
                if (!air && r.GroundTemperaturePerTick==0) continue;
                int c=src.CellIndex;
                var owner=src.Owner;
                if (owner==null || owner.Destroyed || !owner.Spawned || owner.Map!=map ||
                    (uint)c>=(uint)engine.Size || (long)owner.Position.x+src.OwnerOffsetX!=c%engine.Width ||
                    (long)owner.Position.z+src.OwnerOffsetZ!=c/engine.Width ||
                    (air && (!(engine.ObstacleMask[c]>0f) || !IsFinite(engine.ObstacleMask[c]))))
                    throw new InvalidOperationException("Unsettled bounded source target.");
                int dt=tick-src.LastAppliedTick;
                if (!IsFinite(r.GroundTemperaturePerTick*dt) || !IsFinite(r.MistPerTick*dt) ||
                    !IsFinite(r.WindPerTick.x*dt) || !IsFinite(r.WindPerTick.y*dt) ||
                    !IsFinite(r.PressurePerTick*dt) || !IsFinite(r.OxygenPercentPerTick*dt))
                    throw new InvalidOperationException("Nonfinite elapsed bounded source.");
                if (r.TemperaturePerTick==0f && r.MoisturePerTick==0f) continue;
                // Mirror the one-shot addition and registry order before
                // consuming either queue. Two finite rates can overflow together.
                if (totals==null) totals=new Dictionary<int,(float,float)>();
                if (!totals.TryGetValue(c,out var sum))
                {
                    sum.heat=pendingTemperatureDeltas[c]+(incomingTemperatureDeltas?[c] ?? 0f);
                    sum.water=pendingMoistureDeltas[c]+(incomingMoistureDeltas?[c] ?? 0f);
                }
                sum.heat+=r.TemperaturePerTick*dt;
                sum.water+=r.MoisturePerTick*dt;
                if (!IsFinite(sum.heat) || !IsFinite(sum.water))
                    throw new InvalidOperationException("Nonfinite accumulated bounded source.");
                totals[c]=sum;
            }
        }

        private void RequireBoundedTarget(float[] values)
        {
            if (values==null) return;
            if (values.Length!=engine.Size)
                throw new InvalidOperationException("Bounded input grid size changed.");
            var mask=engine.ObstacleMask;
            for (int i=0;i<values.Length;i++)
                if (values[i]!=0f && (!IsFinite(values[i]) || !(mask[i]>0f) || !IsFinite(mask[i])))
                    throw new InvalidOperationException("Invalid or blocked bounded air input at "+i);
        }

        private void RequireBoundedIncomingTargets()
        {
            if (engine.ObstacleMask?.Length!=engine.Size)
                throw new InvalidOperationException("Missing bounded input mask.");
            RequireBoundedTarget(incomingTemperatureDeltas);
            RequireBoundedTarget(incomingMoistureDeltas);
            RequireBoundedTarget(incomingMistDeltas);
            RequireBoundedTarget(incomingVelocityXDeltas);
            RequireBoundedTarget(incomingVelocityZDeltas);
            RequireBoundedTarget(incomingPressureDeltas);
            RequireBoundedTarget(incomingOxygenDeltas);
#if RW17
            RequireOxygenReceivers(incomingOxygenOperations);
#endif
            RequireBoundedTarget(incomingExplosionVelocityX);
            RequireBoundedTarget(incomingExplosionVelocityZ);
            RequireBoundedTarget(incomingExplosionPressureResidue);
            RequireBoundedTarget(incomingMixWeight);
            RequireBoundedTarget(incomingMixHeat);
            if ((incomingMixWeight==null)!=(incomingMixHeat==null))
                throw new InvalidOperationException("Incomplete bounded heat mix.");
            if (incomingMixWeight!=null)
                for (int i=0;i<engine.Size;i++)
                    if (incomingMixWeight[i]<0f || (incomingMixWeight[i]==0f && incomingMixHeat[i]!=0f))
                        throw new InvalidOperationException("Invalid bounded heat mix at "+i);
        }
#endif

        private void DrainIncomingTemperatureDeltasUnsafe()
        {
            float[] incoming;
            lock (incomingDeltasLock)
            {
                incoming = incomingTemperatureDeltas;
                if (incoming == null)
                {
                    return;
                }

                int length = Math.Min(incoming.Length, pendingTemperatureDeltas.Length);
                for (int i = 0; i < length; i++)
                {
                    float v = incoming[i];
                    if (v != 0f)
                    {
                        pendingTemperatureDeltas[i] += v;
                        incoming[i] = 0f;
                    }
                }
            }
        }

        public sealed class ContinuousSource : IExposable
        {
            public ContinuousSource() { }
            public int Id;
            public int CellIndex;
            public Thing Owner;
            public string SourceKey;
            public int OwnerOffsetX;
            public int OwnerOffsetZ;
            public AtmosphereSourceRates RatesPerTick;
            public int LastAppliedTick;
            public int PatchLastAppliedTick;
            public int LastApplicationDeltaTicks;

            public void ExposeData()
            {
                Scribe_Values.Look(ref Id, "id", 0);
                Scribe_Values.Look(ref CellIndex, "cellIndex", 0);
                Scribe_References.Look(ref Owner, "owner");
                Scribe_Values.Look(ref SourceKey, "sourceKey");
                Scribe_Values.Look(ref OwnerOffsetX, "ownerOffsetX", 0);
                Scribe_Values.Look(ref OwnerOffsetZ, "ownerOffsetZ", 0);
                Scribe_Values.Look(ref LastAppliedTick, "lastAppliedTick", 0);
                Scribe_Values.Look(ref PatchLastAppliedTick, "patchLastAppliedTick", LastAppliedTick);
                Scribe_Values.Look(ref RatesPerTick.TemperaturePerTick, "temperaturePerTick", 0f);
                Scribe_Values.Look(ref RatesPerTick.GroundTemperaturePerTick, "groundTemperaturePerTick", 0f);
                Scribe_Values.Look(ref RatesPerTick.MoisturePerTick, "moisturePerTick", 0f);
                Scribe_Values.Look(ref RatesPerTick.MistPerTick, "mistPerTick", 0f);
                Scribe_Values.Look(ref RatesPerTick.WindPerTick.x, "windEastPerTick", 0f);
                Scribe_Values.Look(ref RatesPerTick.WindPerTick.y, "windNorthPerTick", 0f);
                Scribe_Values.Look(ref RatesPerTick.PressurePerTick, "pressurePerTick", 0f);
                Scribe_Values.Look(ref RatesPerTick.OxygenPercentPerTick, "oxygenPercentPerTick", 0f);
                Scribe_Values.Look(ref RatesPerTick.MaintainTargetWind, "maintainTargetWind", false);
                Scribe_Values.Look(ref RatesPerTick.TargetWind.x, "targetWindEast", 0f);
                Scribe_Values.Look(ref RatesPerTick.TargetWind.y, "targetWindNorth", 0f);
                Scribe_Values.Look(ref RatesPerTick.TargetWindBlendPerTick, "targetWindBlendPerTick", 0f);
            }
        }

        internal void EnqueueTemperatureExternalDelta(int index, float deltaCelsius)
        {
            int size = engine != null ? engine.Size : 0;
            if (size <= 0 || (uint)index >= (uint)size || deltaCelsius == 0f)
            {
                return;
            }
            lock (incomingDeltasLock)
            {
                EnsureIncomingTemperatureDeltaBufferLocked(size);
                incomingTemperatureDeltas[index] += deltaCelsius;
            }
            temporalPatchManager.RecordImpulse(CurrentGameTick, index, temperature: deltaCelsius);
        }

#if RW17
        internal bool QueueCondensation(IntVec3 cell, float available, float droplets, ref float vapor, ref float mist)
        {
            if (engine == null || !cell.InBounds(map)) return false;
            int index = cell.z * engine.Width + cell.x;
            if (!IntervalCellOpen(index) || !CanAcceptRecoveryOffer(index)) return false;
            lock (incomingDeltasLock)
            {
                // Other coolers may still see the same snapshot before the next input cut.
                vapor = Mathf.Min(vapor, Mathf.Max(0f, available + (incomingMoistureDeltas?[index] ?? 0f)));
                mist = Mathf.Min(mist, Mathf.Max(0f, droplets + (incomingMistDeltas?[index] ?? 0f)));
                if (!IsFinite(vapor) || !IsFinite(mist) || (vapor <= 0f && mist <= 0f)) return false;
                EnqueueExternalDeltas(index, new AtmosphereDeltas { Moisture = -vapor, Mist = -mist }, 1f);
                return true;
            }
        }
#endif

        internal void EnqueueMoistureExternalDelta(int index, float deltaVapor)
        {
            int size = engine != null ? engine.Size : 0;
            if (size <= 0 || (uint)index >= (uint)size || deltaVapor == 0f) return;
            lock (incomingDeltasLock)
            {
                EnsureBufferLocked(ref incomingMoistureDeltas, size);
                incomingMoistureDeltas[index] += deltaVapor;
            }
            temporalPatchManager.RecordImpulse(CurrentGameTick, index, moisture: deltaVapor);
        }

        internal void EnqueueMistExternalDelta(int index, float deltaMist)
        {
            int size = engine != null ? engine.Size : 0;
            if (size <= 0 || (uint)index >= (uint)size || deltaMist == 0f) return;
            lock (incomingDeltasLock)
            {
                EnsureBufferLocked(ref incomingMistDeltas, size);
                incomingMistDeltas[index] += deltaMist;
            }
            temporalPatchManager.RecordImpulse(CurrentGameTick, index, mist: deltaMist);
        }

        internal void EnqueueGroundTemperatureExternalDelta(int index, float deltaCelsius)
        {
            int size = engine != null ? engine.Size : 0;
            if (size <= 0 || (uint)index >= (uint)size || deltaCelsius == 0f) return;
            lock (incomingDeltasLock)
            {
                EnsureBufferLocked(ref incomingGroundTemperatureDeltas, size);
                incomingGroundTemperatureDeltas[index] += deltaCelsius;
            }
            temporalPatchManager.RecordImpulse(CurrentGameTick, index, groundTemperature: deltaCelsius);
        }

        internal void EnqueueVelocityExternalDelta(int index, float dvx, float dvz)
        {
            int size = engine != null ? engine.Size : 0;
            if (size <= 0 || (uint)index >= (uint)size) return;
            if (dvx == 0f && dvz == 0f) return;
            lock (incomingDeltasLock)
            {
                if (dvx != 0f)
                {
                    EnsureBufferLocked(ref incomingVelocityXDeltas, size);
                    incomingVelocityXDeltas[index] += dvx;
                }
                if (dvz != 0f)
                {
                    EnsureBufferLocked(ref incomingVelocityZDeltas, size);
                    incomingVelocityZDeltas[index] += dvz;
                }
            }
            temporalPatchManager.RecordImpulse(CurrentGameTick, index, velocityX: dvx, velocityZ: dvz);
        }

        internal void EnqueuePressureExternalDelta(int index, float deltaSolver)
        {
            int size = engine != null ? engine.Size : 0;
            if (size <= 0 || (uint)index >= (uint)size || deltaSolver == 0f) return;
            lock (incomingDeltasLock)
            {
                EnsureBufferLocked(ref incomingPressureDeltas, size);
                incomingPressureDeltas[index] += deltaSolver;
            }
            temporalPatchManager.RecordImpulse(CurrentGameTick, index, pressure: deltaSolver);
        }

        internal void EnqueueOxygenExternalDelta(int index, float deltaPercent)
        {
            int size = engine != null ? engine.Size : 0;
            if (size <= 0 || (uint)index >= (uint)size || deltaPercent == 0f) return;
            lock (incomingDeltasLock)
            {
#if RW17
                QueueOxygenDeltaLocked(index, deltaPercent, size);
#else
                EnsureBufferLocked(ref incomingOxygenDeltas, size);
                incomingOxygenDeltas[index] += deltaPercent;
#endif
            }
            temporalPatchManager.RecordImpulse(CurrentGameTick, index, oxygen: deltaPercent);
        }

        private static void EnsureBufferLocked(ref float[] buffer, int size)
        {
            if (buffer == null || buffer.Length != size)
            {
                buffer = new float[size];
            }
        }

        private void DrainExternalIncomingDeltasUnsafe()
        {
            if (engine == null) return;
            lock (incomingDeltasLock)
            {
                int size = engine.Size;

                float[] mixW = incomingMixWeight, mixH = incomingMixHeat;
                if (mixW != null && mixW.Length == size)
                {
                    for (int i = 0; i < size; i++)
                    {
                        float w = mixW[i];
                        if (w <= 0f) continue;
                        float gas = mixH[i] / w, f = Math.Min(1f, w);
                        engine.AddTemperatureDelta(i, (gas - engine.GetTemperature(i)) * f);
                        mixW[i] = 0f; mixH[i] = 0f;
                    }
                }

                float[] moist = incomingMoistureDeltas;
                if (moist != null)
                {
                    int len = Math.Min(moist.Length, pendingMoistureDeltas.Length);
                    for (int i = 0; i < len; i++)
                    {
                        float v = moist[i];
                        if (v != 0f) { pendingMoistureDeltas[i] += v; moist[i] = 0f; }
                    }
                }

                float[] mist = incomingMistDeltas;
                float[] mistField = engine.Mist != null ? engine.Mist.Read : null;
                if (mist != null && mistField != null)
                {
                    int len = Math.Min(mist.Length, mistField.Length);
                    for (int i = 0; i < len; i++)
                    {
                        float v = mist[i];
                        if (v != 0f)
                        {
                            float next = mistField[i] + v;
                            if (next < 0f) next = 0f;
                            mistField[i] = next;
                            mist[i] = 0f;
                        }
                    }
                }

                float[] gt = incomingGroundTemperatureDeltas;
                float[] gtField = engine.GroundTemperature;
                if (gt != null && gtField != null)
                {
                    int len = Math.Min(gt.Length, gtField.Length);
                    for (int i = 0; i < len; i++)
                    {
                        float v = gt[i];
                        if (v != 0f) { gtField[i] += v; gt[i] = 0f; }
                    }
                }

                float[] vx = incomingVelocityXDeltas;
                float[] vxField = engine.VelocityX != null ? engine.VelocityX.Read : null;
                float[] mask = engine.ObstacleMask;
                if (vx != null && vxField != null)
                {
                    int len = Math.Min(vx.Length, vxField.Length);
                    for (int i = 0; i < len; i++)
                    {
                        float v = vx[i];
                        if (v != 0f)
                        {
                            float m = mask != null && i < mask.Length ? mask[i] : 1f;
                            vxField[i] += v * m;
                            vx[i] = 0f;
                        }
                    }
                }

                float[] vz = incomingVelocityZDeltas;
                float[] vzField = engine.VelocityZ != null ? engine.VelocityZ.Read : null;
                if (vz != null && vzField != null)
                {
                    int len = Math.Min(vz.Length, vzField.Length);
                    for (int i = 0; i < len; i++)
                    {
                        float v = vz[i];
                        if (v != 0f)
                        {
                            float m = mask != null && i < mask.Length ? mask[i] : 1f;
                            vzField[i] += v * m;
                            vz[i] = 0f;
                        }
                    }
                }

                float[] pr = incomingPressureDeltas;
                float[] prField = engine.Pressure != null ? engine.Pressure.Read : null;
                if (pr != null && prField != null)
                {
                    int len = Math.Min(pr.Length, prField.Length);
                    for (int i = 0; i < len; i++)
                    {
                        float v = pr[i];
                        if (v == 0f) continue;

                        if (engine.CompressibleActive) engine.AddStoredPressurePa(i, v * AtmosphereColorUtility.CurrentSolverPressureToPascals());
                        else prField[i] += v;
                        pr[i] = 0f;
                    }
                }

                float[] oxygen = incomingOxygenDeltas;
                if (oxygen != null)
                {
                    int len = Math.Min(oxygen.Length, engine.Size);
                    for (int i = 0; i < len; i++)
                    {
                        float value = oxygen[i];
                        if (value == 0f) continue;
                        engine.AddOxygenPercent(i, value);
                        oxygen[i] = 0f;
                    }
                }

#if RW17
                ApplyOxygenOperations(incomingOxygenOperations);
                incomingOxygenOperations = null;
#if RW17
                firstCutOxygen?.Clear();
#endif
#endif
                // Held explosion inputs wait for the Legacy launch.
#if RW17
                if (!heldExplosion)
#endif
                {
                DrainIntoPending(incomingExplosionVelocityX, pendingExplosionVelocityX);
                DrainIntoPending(incomingExplosionVelocityZ, pendingExplosionVelocityZ);
                }
                if (incomingExplosionPressureResidue != null
#if RW17
                    && !heldExplosion
#endif
                    )
                {
                    temporalPatchManager.RouteExplosionResidueHandoff(
                        incomingExplosionPressureResidue,
                        settings.ExplosionMaxOverpressureKPa,
                        settings.ExplosionMaxRarefactionKPa);
                    engine.AddExplosionPressureResidue(
                        incomingExplosionPressureResidue,
                        settings.ExplosionMaxOverpressureKPa,
                        settings.ExplosionMaxRarefactionKPa);
                    Array.Clear(incomingExplosionPressureResidue, 0, incomingExplosionPressureResidue.Length);
                }
            }
        }

        internal int RegisterContinuousSource(Thing owner, string sourceKey, int cellIndex, AtmosphereSourceRates ratesPerTick)
        {
            int size = engine != null ? engine.Size : 0;
            if (owner == null || owner.Destroyed || owner.Map != map
                || string.IsNullOrEmpty(sourceKey) || !AreSourceRatesFinite(ratesPerTick)
                || size <= 0 || (uint)cellIndex >= (uint)size) return 0;
            ratesPerTick = CanonicalZeroRates(ratesPerTick);
            int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            int id;
            lock (continuousSourcesLock)
            {
                foreach (ContinuousSource existing in continuousSources.Values)
                {
                    if (existing.Owner != owner || existing.SourceKey != sourceKey) continue;
                    FlushContinuousIntervalToQueues(existing, currentTick);
                    existing.CellIndex = cellIndex;
                    existing.OwnerOffsetX = cellIndex % engine.Width - owner.Position.x;
                    existing.OwnerOffsetZ = cellIndex / engine.Width - owner.Position.z;
                    existing.RatesPerTick = ratesPerTick;
                    existing.LastAppliedTick = currentTick;
                    existing.PatchLastAppliedTick = currentTick;
                    return existing.Id;
                }
                id = nextContinuousSourceId++;
                continuousSources[id] = new ContinuousSource
                {
                    Id = id,
                    CellIndex = cellIndex,
                    Owner = owner,
                    SourceKey = sourceKey,
                    OwnerOffsetX = cellIndex % engine.Width - owner.Position.x,
                    OwnerOffsetZ = cellIndex / engine.Width - owner.Position.z,
                    RatesPerTick = ratesPerTick,
                    LastAppliedTick = currentTick,
                    PatchLastAppliedTick = currentTick,
                };
            }
            return id;
        }

        internal bool UpdateContinuousSource(Thing owner, int sourceId, int? cellIndex, AtmosphereSourceRates ratesPerTick)
        {
            lock (continuousSourcesLock)
            {
                ContinuousSource src;
                if (!continuousSources.TryGetValue(sourceId, out src) || src.Owner != owner) return false;
                int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
                FlushContinuousIntervalToQueues(src, currentTick);
                src.RatesPerTick = CanonicalZeroRates(ratesPerTick);
                src.LastAppliedTick = currentTick;
                src.PatchLastAppliedTick = currentTick;
                if (cellIndex.HasValue)
                {
                    int i = cellIndex.Value;
                    if ((uint)i >= (uint)(engine != null ? engine.Size : 0)) return false;
                    if (temporalPatchManager.OwnsCore(src.CellIndex)
                        && !temporalPatchManager.OwnsCore(i)) temporalPatchManager.RequestExpansion(i);
                    src.CellIndex = i;
                    src.OwnerOffsetX = i % engine.Width - owner.Position.x;
                    src.OwnerOffsetZ = i / engine.Width - owner.Position.z;
                }
                return true;
            }
        }

        internal bool UnregisterContinuousSource(Thing owner, int sourceId)
        {
            lock (continuousSourcesLock)
            {
                ContinuousSource source;
                if (!continuousSources.TryGetValue(sourceId, out source) || source.Owner != owner) return false;
                int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
                FlushContinuousIntervalToQueues(source, currentTick);
                return continuousSources.Remove(sourceId);
            }
        }

        internal int UnregisterContinuousSources(Thing owner)
        {
            lock (continuousSourcesLock)
            {
                List<int> ids = new List<int>();
                foreach (KeyValuePair<int, ContinuousSource> pair in continuousSources)
                    if (pair.Value.Owner == owner)
                    {
                        int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
                        FlushContinuousIntervalToQueues(pair.Value, currentTick);
                        ids.Add(pair.Key);
                    }
                for (int i = 0; i < ids.Count; i++) continuousSources.Remove(ids[i]);
                return ids.Count;
            }
        }

        internal bool TryGetContinuousSourceId(Thing owner, string sourceKey, out int sourceId)
        {
            sourceId = 0;
            lock (continuousSourcesLock)
            {
                foreach (KeyValuePair<int, ContinuousSource> pair in continuousSources)
                    if (pair.Value.Owner == owner && pair.Value.SourceKey == sourceKey)
                    { sourceId = pair.Key; return true; }
                return false;
            }
        }

        private void ApplyContinuousSourcesUnsafe()
        {
            if (engine == null) return;
            int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            int size = engine.Size;
            float[] mistField = engine.Mist != null ? engine.Mist.Read : null;
            float[] gtField = engine.GroundTemperature;
            float[] vxField = engine.VelocityX != null ? engine.VelocityX.Read : null;
            float[] vzField = engine.VelocityZ != null ? engine.VelocityZ.Read : null;
            float[] prField = engine.Pressure != null ? engine.Pressure.Read : null;
            float[] mask = engine.ObstacleMask;

            lock (continuousSourcesLock)
            {
                if (continuousSources.Count == 0) return;
                List<int> expiredIds = null;
                foreach (ContinuousSource src in continuousSources.Values)
                {
                    if (src.Owner == null || src.Owner.Destroyed || !src.Owner.Spawned || src.Owner.Map != map
                        || !AreSourceRatesFinite(src.RatesPerTick))
                    {
                        if (expiredIds == null) expiredIds = new List<int>();
                        expiredIds.Add(src.Id);
                        continue;
                    }
                    int cellX = src.Owner.Position.x + src.OwnerOffsetX;
                    int cellZ = src.Owner.Position.z + src.OwnerOffsetZ;
                    if ((uint)cellX >= (uint)engine.Width || (uint)cellZ >= (uint)engine.Height)
                        continue;
                    int i = cellZ * engine.Width + cellX;
                    src.CellIndex = i;
                    if ((uint)i >= (uint)size) continue;
                    AtmosphereSourceRates r = src.RatesPerTick;
                    float m = mask != null && i < mask.Length ? mask[i] : 1f;
                    int dt = currentTick - src.LastAppliedTick;
                    if (temporalPatchManager.OwnsCore(i))
                    {
                        int patchDt = currentTick - src.PatchLastAppliedTick;
                        if (patchDt > 0)
                        {
                            temporalPatchManager.ApplyOwnedSource(i,
                                r.TemperaturePerTick * patchDt, r.MoisturePerTick * patchDt,
                                r.MistPerTick * patchDt, r.GroundTemperaturePerTick * patchDt,
                                r.WindPerTick.x * patchDt * m, r.WindPerTick.y * patchDt * m,
                                r.PressurePerTick * patchDt, r.OxygenPercentPerTick * patchDt);
                        }
                        src.PatchLastAppliedTick = currentTick;
                        src.LastAppliedTick = currentTick;
                        src.LastApplicationDeltaTicks = patchDt;
                        continue;
                    }
                    src.PatchLastAppliedTick = currentTick;
                    if (dt <= 0) continue;
                    src.LastAppliedTick = currentTick;
                    src.LastApplicationDeltaTicks = dt;

                    if (r.TemperaturePerTick != 0f && i < pendingTemperatureDeltas.Length)
                        pendingTemperatureDeltas[i] += r.TemperaturePerTick * dt;
                    if (r.MoisturePerTick != 0f && i < pendingMoistureDeltas.Length)
                        pendingMoistureDeltas[i] += r.MoisturePerTick * dt;
                    if (r.GroundTemperaturePerTick != 0f && gtField != null && i < gtField.Length)
                        gtField[i] += r.GroundTemperaturePerTick * dt;
                    if (r.MistPerTick != 0f && mistField != null && i < mistField.Length)
                    {
                        float next = mistField[i] + r.MistPerTick * dt;
                        if (next < 0f) next = 0f;
                        mistField[i] = next;
                    }
                    if (r.WindPerTick.x != 0f && vxField != null && i < vxField.Length)
                        vxField[i] += r.WindPerTick.x * dt * m;
                    if (r.WindPerTick.y != 0f && vzField != null && i < vzField.Length)
                        vzField[i] += r.WindPerTick.y * dt * m;
                    if (r.PressurePerTick != 0f && prField != null && i < prField.Length)
                        prField[i] += r.PressurePerTick * dt;
                    if (r.OxygenPercentPerTick != 0f)
                        engine.AddOxygenPercent(i, r.OxygenPercentPerTick * dt);
                }
                if (expiredIds != null)
                    for (int i = 0; i < expiredIds.Count; i++) continuousSources.Remove(expiredIds[i]);
            }
        }

        private void FlushContinuousIntervalToQueues(ContinuousSource source, int currentTick)
        {
            bool patchOwned = temporalPatchManager.OwnsCore(source.CellIndex);
            int startTick = patchOwned ? source.PatchLastAppliedTick : source.LastAppliedTick;
            int elapsed = currentTick - startTick;
            if (elapsed <= 0) return;
            AtmosphereSourceRates rates = source.RatesPerTick;
            EnqueueTemperatureExternalDelta(source.CellIndex, rates.TemperaturePerTick * elapsed);
            EnqueueMoistureExternalDelta(source.CellIndex, rates.MoisturePerTick * elapsed);
            EnqueueMistExternalDelta(source.CellIndex, rates.MistPerTick * elapsed);
            EnqueueGroundTemperatureExternalDelta(source.CellIndex, rates.GroundTemperaturePerTick * elapsed);
            EnqueueVelocityExternalDelta(source.CellIndex,
                rates.WindPerTick.x * elapsed, rates.WindPerTick.y * elapsed);
            if (rates.MaintainTargetWind && engine != null
                && (uint)source.CellIndex < (uint)engine.Size)
            {
                LocalAtmosphereSample sample = engine.SampleSnapshot(source.CellIndex);
                temporalPatchManager.TryBlendSample(source.CellIndex, ref sample);
                Vector2 target = Vector2.ClampMagnitude(rates.TargetWind, settings.MaxWindSpeed);
                float blend = 1f - Mathf.Pow(1f - Mathf.Clamp01(rates.TargetWindBlendPerTick), elapsed);
                EnqueueVelocityExternalDelta(source.CellIndex,
                    (target.x - sample.VelocityX) * blend,
                    (target.y - sample.VelocityZ) * blend);
            }
            EnqueuePressureExternalDelta(source.CellIndex, rates.PressurePerTick * elapsed);
            EnqueueOxygenExternalDelta(source.CellIndex, rates.OxygenPercentPerTick * elapsed);
            source.LastAppliedTick = currentTick;
            source.PatchLastAppliedTick = currentTick;
            source.LastApplicationDeltaTicks = elapsed;
        }

        private void ApplyPatchContinuousSourcesUnsafe(int currentTick)
        {
            if (!temporalPatchManager.Active || engine == null) return;
            lock (continuousSourcesLock)
            {
                foreach (ContinuousSource src in continuousSources.Values)
                {
                    if (src.Owner == null || src.Owner.Destroyed || !src.Owner.Spawned || src.Owner.Map != map) continue;
                    int x = src.Owner.Position.x + src.OwnerOffsetX;
                    int z = src.Owner.Position.z + src.OwnerOffsetZ;
                    if ((uint)x >= (uint)engine.Width || (uint)z >= (uint)engine.Height) continue;
                    int i = z * engine.Width + x;
                    if (!temporalPatchManager.OwnsCore(i))
                    {
                        if (temporalPatchManager.OwnsCore(src.CellIndex))
                            temporalPatchManager.RequestExpansion(i);
                        src.CellIndex = i;
                        continue;
                    }
                    src.CellIndex = i;
                    int dt = currentTick - src.PatchLastAppliedTick;
                    if (dt <= 0) continue;
                    AtmosphereSourceRates r = src.RatesPerTick;
                    float mask = engine.ObstacleMask[i];
                    temporalPatchManager.ApplyOwnedSource(i,
                        r.TemperaturePerTick * dt, r.MoisturePerTick * dt,
                        r.MistPerTick * dt, r.GroundTemperaturePerTick * dt,
                        r.WindPerTick.x * dt * mask, r.WindPerTick.y * dt * mask,
                        r.PressurePerTick * dt, r.OxygenPercentPerTick * dt);
                    src.PatchLastAppliedTick = currentTick;
                    src.LastAppliedTick = currentTick;
                    src.LastApplicationDeltaTicks = dt;
                }
            }
        }

        private void ConsiderContinuousSourcesForPatchUnsafe(int currentTick, int coarseInterval)
        {
            lock (continuousSourcesLock)
            {
                foreach (ContinuousSource src in continuousSources.Values)
                {
                    if (src.Owner == null || src.Owner.Destroyed || !src.Owner.Spawned || src.Owner.Map != map) continue;
                    int x = src.Owner.Position.x + src.OwnerOffsetX;
                    int z = src.Owner.Position.z + src.OwnerOffsetZ;
                    if ((uint)x >= (uint)engine.Width || (uint)z >= (uint)engine.Height) continue;
                    int i = z * engine.Width + x;
                    AtmosphereSourceRates r = src.RatesPerTick;
                    int elapsed = Math.Max(1, currentTick - src.LastAppliedTick);
                    temporalPatchManager.ConsiderCell(i, r.PressurePerTick * elapsed,
                        r.TemperaturePerTick * elapsed, r.WindPerTick.x * elapsed,
                        r.WindPerTick.y * elapsed, engine, settings, coarseInterval);
                }
            }
        }

        private void ApplyPatchTargetWindAfterSolverUnsafe(int elapsedTicks)
        {
            lock (continuousSourcesLock)
            {
                foreach (ContinuousSource source in continuousSources.Values)
                {
                    AtmosphereSourceRates rates = source.RatesPerTick;
                    int i = source.CellIndex;
                    if (!rates.MaintainTargetWind || (uint)i >= (uint)engine.Size
                        || engine.ObstacleMask[i] <= 0f) continue;
                    temporalPatchManager.ApplyOwnedTargetWind(i, rates.TargetWind,
                        rates.TargetWindBlendPerTick, elapsedTicks, settings.MaxWindSpeed);
                }
            }
        }

        private void ApplyTargetWindSourcesAfterSolverUnsafe()
        {
            if (engine == null) return;
            float[] vx = engine.VelocityX != null ? engine.VelocityX.Read : null;
            float[] vz = engine.VelocityZ != null ? engine.VelocityZ.Read : null;
            if (vx == null || vz == null) return;
            float[] mask = engine.ObstacleMask;
            lock (continuousSourcesLock)
            {
                foreach (ContinuousSource source in continuousSources.Values)
                {
                    AtmosphereSourceRates rates = source.RatesPerTick;
                    int i = source.CellIndex;
                    int dt = source.LastApplicationDeltaTicks;
                    if (!rates.MaintainTargetWind || rates.TargetWindBlendPerTick <= 0f || dt <= 0
                        || (uint)i >= (uint)vx.Length || (uint)i >= (uint)vz.Length) continue;
                    float m = mask != null && i < mask.Length ? mask[i] : 1f;
                    if (m <= 0f) continue;
                    float blend = 1f - Mathf.Pow(1f - rates.TargetWindBlendPerTick, dt);
                    Vector2 target = Vector2.ClampMagnitude(rates.TargetWind, Mathf.Max(0f, settings.MaxWindSpeed));
                    vx[i] += (target.x - vx[i]) * blend;
                    vz[i] += (target.y - vz[i]) * blend;
                    source.LastApplicationDeltaTicks = 0;
                }
            }
        }

        // The source registry is saved as XML values, which drop the
        // sign of zero, while the Recovery partial window stores raw bits. Keep
        // live rates free of negative zero so both records agree after a load.
        // Adding +0 maps -0 to +0 and leaves every other value unchanged.
        private static AtmosphereSourceRates CanonicalZeroRates(AtmosphereSourceRates r)
        {
            r.TemperaturePerTick += 0f; r.GroundTemperaturePerTick += 0f;
            r.MoisturePerTick += 0f; r.MistPerTick += 0f;
            r.WindPerTick.x += 0f; r.WindPerTick.y += 0f;
            r.PressurePerTick += 0f; r.OxygenPercentPerTick += 0f;
            r.TargetWind.x += 0f; r.TargetWind.y += 0f; r.TargetWindBlendPerTick += 0f;
            return r;
        }

        private static bool AreSourceRatesFinite(AtmosphereSourceRates rates)
        {
            return IsFinite(rates.TemperaturePerTick) && IsFinite(rates.GroundTemperaturePerTick)
                && IsFinite(rates.MoisturePerTick) && IsFinite(rates.MistPerTick)
                && IsFinite(rates.WindPerTick.x) && IsFinite(rates.WindPerTick.y)
                && IsFinite(rates.PressurePerTick) && IsFinite(rates.TargetWind.x)
                && IsFinite(rates.OxygenPercentPerTick)
                && IsFinite(rates.TargetWind.y) && IsFinite(rates.TargetWindBlendPerTick)
                && rates.TargetWindBlendPerTick >= 0f && rates.TargetWindBlendPerTick <= 1f;
        }

        private void QueueLocalizedTemperatureDelta(IntVec3 origin, Room preferredRoom, float delta)
        {
            if (Mathf.Approximately(delta, 0f))
            {
                return;
            }

            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null)
            {
                return;
            }

            float[] obstacleMask = localEngine.ObstacleMask;
            if (obstacleMask == null)
            {
                return;
            }

            CellIndices cellIndices = map.cellIndices;
            int width = map.Size.x;
            int height = map.Size.z;

            int validCellCount = 0;
            int[] validIndices = QueueValidIndicesScratch;
            for (int offsetZ = -1; offsetZ <= 1; offsetZ++)
            {
                for (int offsetX = -1; offsetX <= 1; offsetX++)
                {
                    if (Math.Abs(offsetX) + Math.Abs(offsetZ) > 1)
                    {
                        continue;
                    }

                    int cx = origin.x + offsetX;
                    int cz = origin.z + offsetZ;
                    if (cx < 0 || cz < 0 || cx >= width || cz >= height)
                    {
                        continue;
                    }

                    int idx = cellIndices.CellToIndex(cx, cz);
                    if ((uint)idx >= (uint)obstacleMask.Length || obstacleMask[idx] <= 0f)
                    {
                        continue;
                    }

                    if (preferredRoom != null)
                    {
                        IntVec3 cell = new IntVec3(cx, 0, cz);
                        if (cell.GetRoom(map) != preferredRoom)
                        {
                            continue;
                        }
                    }

                    validIndices[validCellCount++] = idx;
                }
            }

            if (validCellCount == 0)
            {
                return;
            }

            float perCellDelta = delta / validCellCount;
            lock (incomingDeltasLock)
            {
                EnsureIncomingTemperatureDeltaBufferLocked(obstacleMask.Length);
                float[] buffer = incomingTemperatureDeltas;
                for (int i = 0; i < validCellCount; i++)
                {
                    int idx = validIndices[i];
                    if ((uint)idx < (uint)buffer.Length)
                    {
                        buffer[idx] += perCellDelta;
                        temporalPatchManager.RecordImpulse(CurrentGameTick, idx, temperature: perCellDelta);
                    }
                }
            }
        }

        public bool PushHeat(IntVec3 cell, float energy)
        {

            if (!cell.InBounds(map))
            {
                return false;
            }

            Room room = cell.GetRoom(map);
            if (room != null)
            {
                QueueLocalizedTemperatureDelta(cell, room, energy);
                return true;
            }

            List<Room> adjacentRooms = PushHeatRoomsScratch;
            adjacentRooms.Clear();
            for (int i = 0; i < 8; i++)
            {
                IntVec3 adjacent = cell + GenAdj.AdjacentCells[i];
                if (!adjacent.InBounds(map))
                {
                    continue;
                }

                Room adjacentRoom = adjacent.GetRoom(map);
                if (adjacentRoom != null && !adjacentRooms.Contains(adjacentRoom))
                {
                    adjacentRooms.Add(adjacentRoom);
                }
            }

            if (adjacentRooms.Count == 0)
            {
                return false;
            }

            float splitEnergy = energy / adjacentRooms.Count;
            for (int i = 0; i < adjacentRooms.Count; i++)
            {
                QueueLocalizedTemperatureDelta(cell, adjacentRooms[i], splitEnergy);
            }

            adjacentRooms.Clear();
            return true;
        }

        internal void EnqueueExternalDeltas(int index, AtmosphereDeltas deltas, float scale)
        {
            if (scale <= 0f) return;
            int size = engine != null ? engine.Size : 0;
            if (size <= 0 || (uint)index >= (uint)size) return;
            lock (incomingDeltasLock)
            {
                if (deltas.Temperature != 0f)
                {
                    EnsureIncomingTemperatureDeltaBufferLocked(size);
                    incomingTemperatureDeltas[index] += deltas.Temperature * scale;
                }
                if (deltas.GroundTemperature != 0f)
                {
                    EnsureBufferLocked(ref incomingGroundTemperatureDeltas, size);
                    incomingGroundTemperatureDeltas[index] += deltas.GroundTemperature * scale;
                }
                if (deltas.Moisture != 0f)
                {
                    EnsureBufferLocked(ref incomingMoistureDeltas, size);
                    incomingMoistureDeltas[index] += deltas.Moisture * scale;
                }
                if (deltas.Mist != 0f)
                {
                    EnsureBufferLocked(ref incomingMistDeltas, size);
                    incomingMistDeltas[index] += deltas.Mist * scale;
                }
                if (deltas.Wind.x != 0f)
                {
                    EnsureBufferLocked(ref incomingVelocityXDeltas, size);
                    incomingVelocityXDeltas[index] += deltas.Wind.x * scale;
                }
                if (deltas.Wind.y != 0f)
                {
                    EnsureBufferLocked(ref incomingVelocityZDeltas, size);
                    incomingVelocityZDeltas[index] += deltas.Wind.y * scale;
                }
                if (deltas.Pressure != 0f)
                {
                    EnsureBufferLocked(ref incomingPressureDeltas, size);
                    incomingPressureDeltas[index] += deltas.Pressure * scale;
                }
                if (deltas.OxygenPercent != 0f)
                {
#if RW17
                    QueueOxygenDeltaLocked(index, deltas.OxygenPercent * scale, size);
#else
                    EnsureBufferLocked(ref incomingOxygenDeltas, size);
                    incomingOxygenDeltas[index] += deltas.OxygenPercent * scale;
#endif
                }
            }
            temporalPatchManager.RecordImpulse(CurrentGameTick, index,
                temperature: deltas.Temperature * scale,
                moisture: deltas.Moisture * scale,
                mist: deltas.Mist * scale,
                groundTemperature: deltas.GroundTemperature * scale,
                velocityX: deltas.Wind.x * scale,
                velocityZ: deltas.Wind.y * scale,
                pressure: deltas.Pressure * scale,
                oxygen: deltas.OxygenPercent * scale);
        }
    }
}
