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
        private void TickTemporalPatch(int currentTick, bool coarseSimulationTick)
        {
            if (!temporalPatchManager.Active || SimulationRunning || coarseSimulationTick
                || settings.EnableTemporalPatches <= 0f) return;
            if (!temporalPatchManager.IsFineStepDue(currentTick)) return;
            // A task may have completed since the tick-start synchronization.
            // Do not replace an unconsumed handle or clear its exception.
            CompleteFinishedPatchSimulation();
            if (!AffineCycleFence.LocalHandlesConsumed(simulationTask, patchSimulationTask)) return;
            float sunPower = ComputeCurrentSunPower();
            lock (engineLock)
            {
                if (engine == null) return;
                if (masksDirty)
                {
                    RefreshCachedMapDataUnsafe();
                    SetOverlayDrawersDirty();
                }
                if (!temporalPatchManager.RefreshTopologyBeforeFineStep(engine, settings)) return;
                RoutePendingAcousticResidueToPatchUnsafe();
                ApplyPatchContinuousSourcesUnsafe(currentTick);
            }
            patchSimulationException = null;
            patchSimulationTask = Task.Factory.StartNew(() =>
            {
                try
                {
                    lock (engineLock)
                        temporalPatchManager.AdvanceTo(engine, settings, currentTick, sunPower, ApplyPatchTargetWindAfterSolverUnsafe);
                }
                catch (Exception ex) { patchSimulationException = ex; throw; }
            }, TaskCreationOptions.DenyChildAttach);
        }

        private void CompleteFinishedPatchSimulation()
        {
            if (patchSimulationTask == null || !patchSimulationTask.IsCompleted) return;
            RequireOrdinaryWorkersHealthy();
            if (patchSimulationException != null)
                Log.Error("[AtmosphereOverhaul] Temporal atmosphere patch simulation failed: " + patchSimulationException);
            else
            {
                TemporalPatchSnapshot snapshot = temporalPatchManager.PublishedSnapshot;
                gasManager.SetTemporalPatchSnapshot(snapshot);
                gasManager.AdvanceTemporalPatchGases(snapshot, settings, engine,
                    temporalPatchManager.LastPublishedCadenceTicks);
            }
            patchSimulationTask = null;
            patchSimulationException = null;
        }

        private void RoutePendingAcousticResidueToPatchUnsafe()
        {
            if (!temporalPatchManager.Active) return;
            lock (incomingDeltasLock)
            {
                temporalPatchManager.RouteExplosionResidueHandoff(
                    incomingExplosionPressureResidue,
                    settings.ExplosionMaxOverpressureKPa,
                    settings.ExplosionMaxRarefactionKPa);
            }
        }

        private void TickAcousticLayer(int currentTick)
        {
            if (!acousticLayer.Active || engine == null)
            {
                acousticHandoffStarted = false;
                TrackBlastExposure(currentTick);
                return;
            }
            bool handedOff;
            bool changed;
            lock (incomingDeltasLock)
            {
                EnsureBufferLocked(ref incomingExplosionPressureResidue, engine.Size);
                changed = acousticLayer.Tick(
                    engine,
                    currentTick,
                    settings.ExplosionAcousticPressureCutoffKPa,
                    incomingExplosionPressureResidue,
                    out handedOff);
            }
            if (handedOff && !acousticHandoffStarted)
            {
                acousticHandoffStarted = true;
                explosionSimulationRequested = true;
            }
            if (changed) SetOverlayDrawersDirty();
            TrackBlastExposure(currentTick);
        }

        private static void DrainIntoPending(float[] incoming, float[] pending)
        {
            if (incoming == null || pending == null) return;
            int length = Math.Min(incoming.Length, pending.Length);
            for (int i = 0; i < length; i++)
            {
                float value = incoming[i];
                if (value == 0f) continue;
                pending[i] += value;
                incoming[i] = 0f;
            }
        }

                internal bool TryQueueExplosionAtmosphere(Explosion explosion, List<IntVec3> affectedCells)
        {
            if (explosion == null || explosion.Map != map) return false;
            return TryQueueExplosionAtmosphere(explosion.Position, explosion.radius, explosion.damType, explosion.damAmount, affectedCells);
        }

                internal bool TryQueueExplosionAtmosphere(IntVec3 center, float explosionRadius, DamageDef damType, int damAmount, List<IntVec3> affectedCells)
        {
            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null || damType == null || affectedCells == null || affectedCells.Count == 0)
                return false;

            ResolvedExplosionAtmosphere resolved;
            if (!ExplosionAtmosphereResolver.TryResolve(
                damType,
                explosionRadius,
                damAmount,
                affectedCells.Count,
                settings,
                out resolved))
                return false;

            float supportSq = resolved.SupportRadius * resolved.SupportRadius;
            float sigmaSq2 = 2f * resolved.CoreRadius * resolved.CoreRadius;
            float[] obstacle = localEngine.ObstacleMask;
            List<int> indices = new List<int>();
            List<int> fireballIndices = new List<int>();
            List<float> weights = new List<float>();
            float weightSum = 0f;
            int minX = center.x;
            int maxX = center.x;
            int minZ = center.z;
            int maxZ = center.z;

            for (int n = 0; n < affectedCells.Count; n++)
            {
                IntVec3 cell = affectedCells[n];
                if (!cell.InBounds(map)) continue;
                if (cell.x <= 0 || cell.z <= 0
                    || cell.x >= localEngine.Width - 1 || cell.z >= localEngine.Height - 1)
                    continue;
                float dx = cell.x - center.x;
                float dz = cell.z - center.z;
                float distanceSq = dx * dx + dz * dz;
                int index = cell.z * localEngine.Width + cell.x;
                if ((uint)index >= (uint)localEngine.Size || obstacle[index] <= 0f) continue;
                if (distanceSq <= explosionRadius * explosionRadius)
                    fireballIndices.Add(index);
                if (distanceSq > supportSq) continue;
                float weight = Mathf.Exp(-distanceSq / sigmaSq2);
                indices.Add(index);
                weights.Add(weight);
                weightSum += weight;
                if (cell.x < minX) minX = cell.x;
                if (cell.x > maxX) maxX = cell.x;
                if (cell.z < minZ) minZ = cell.z;
                if (cell.z > maxZ) maxZ = cell.z;
            }

            if (indices.Count == 0 || weightSum <= 0f) return false;

            const float airDensity = 1.2f;
            const float speedOfSound = 343f;
            const float ambientPressurePa = 101325f;
            float airCellHeatCapacity = airDensity * 1005f
                * Mathf.Max(0.1f, settings.ExplosionAirColumnHeight);
            float blastTntKg = resolved.EquivalentTntKg * resolved.BlastFactor;
            float cubeRootBlast = blastTntKg > 0f ? Mathf.Pow(blastTntKg, 1f / 3f) : 0f;
            float heatPerWeight = resolved.HeatEnergyJoules / weightSum;
            List<AcousticInjectionCell> acousticCells = resolved.BlastFactor > 0f
                ? new List<AcousticInjectionCell>(indices.Count) : null;
            bool queuedSolverImpulse = false;
            int sourceTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;

            lock (incomingDeltasLock)
            {
                if (resolved.HeatEnergyJoules > 0f)
                    EnsureIncomingTemperatureDeltaBufferLocked(localEngine.Size);
                if (resolved.BlastFactor > 0f && resolved.ResidualWindFraction > 0f)
                {
                    EnsureBufferLocked(ref incomingExplosionVelocityX, localEngine.Size);
                    EnsureBufferLocked(ref incomingExplosionVelocityZ, localEngine.Size);
                }

                for (int n = 0; n < indices.Count; n++)
                {
                    int index = indices[n];
                    float weight = weights[n];
                    int x = index % localEngine.Width;
                    int z = index / localEngine.Width;
                    float dx = x - center.x;
                    float dz = z - center.z;
                    float distance = Mathf.Sqrt(dx * dx + dz * dz);

                    if (resolved.HeatEnergyJoules > 0f)
                    {
                        float deltaT = heatPerWeight * weight / airCellHeatCapacity;
                        incomingTemperatureDeltas[index] += Mathf.Min(
                            resolved.MaxTemperatureDelta, deltaT);
                        temporalPatchManager.RecordImpulse(sourceTick, index,
                            temperature: Mathf.Min(resolved.MaxTemperatureDelta, deltaT));
                        queuedSolverImpulse = true;
                    }

                    if (resolved.BlastFactor <= 0f) continue;
                    float effectiveDistance = Mathf.Max(0.5f, distance);
                    float scaledDistance = Mathf.Max(0.15f, effectiveDistance / cubeRootBlast);
                    float z2 = scaledDistance * scaledDistance;
                    float peakPressure = (1772f / (z2 * scaledDistance)
                        - 114f / z2 + 108f / scaledDistance) * weight * resolved.BlastPressureScale;
                    peakPressure = Mathf.Clamp(peakPressure, 0f, resolved.MaxOverpressureKPa);
                    if (peakPressure <= 0f) continue;

                    if (distance > 0.001f && resolved.ResidualWindFraction > 0f)
                    {
                        float pressurePa = peakPressure * 1000f;
                        float particleSpeed = pressurePa / (airDensity * speedOfSound)
                            / Mathf.Sqrt(1f + pressurePa / (2f * ambientPressurePa));
                        float residualSpeed = Mathf.Min(resolved.MaxWindSpeed,
                            particleSpeed * resolved.ResidualWindFraction);
                        incomingExplosionVelocityX[index] += residualSpeed * dx / distance;
                        incomingExplosionVelocityZ[index] += residualSpeed * dz / distance;
                        temporalPatchManager.RecordImpulse(sourceTick, index,
                            velocityX: residualSpeed * dx / distance,
                            velocityZ: residualSpeed * dz / distance);
                        queuedSolverImpulse = true;
                    }
                }
            }

            if (acousticCells != null)
                BuildAcousticSource(center, cubeRootBlast, resolved.MaxOverpressureKPa, explosionRadius, resolved.AcousticCourant, resolved.BlastPressureScale, obstacle, acousticCells, ref minX, ref maxX, ref minZ, ref maxZ);
            if (acousticCells != null && acousticCells.Count > 0)
            {
                int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
                acousticLayer.Inject(
                    acousticCells,
                    fireballIndices,
                    minX,
                    maxX,
                    minZ,
                    maxZ,
                    currentTick,
                    resolved.AcousticLifetimeTicks,
                    resolved.AcousticHandoffDelayTicks,
                    resolved.AcousticHandoffRatePerTick,
                    resolved.AirMassFactor,
                    center.x,
                    center.z,
                    explosionRadius,
                    obstacle,
                    resolved.AcousticCourant,
                    resolved.AcousticDamping,
                    settings.ExplosionUnroofedAcousticDecayPerTick,
                    resolved.AcousticWindGain,
                    resolved.MaxOverpressureKPa,
                    resolved.MaxRarefactionKPa,
                    resolved.MaxWindSpeed);
                SetOverlayDrawersDirty();
            }

            if (queuedSolverImpulse) explosionSimulationRequested = true;
            return queuedSolverImpulse || (acousticCells != null && acousticCells.Count > 0);
        }
    }
}
