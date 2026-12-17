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
        public void RebuildObstacleMask()
        {
#if RW17
            if (recovery != null)
            {
                MarkCachedMapDataDirty();
                return;
            }
#endif
            lock (engineLock)
            {
                EnsureEngine();
                gasManager.NotifyMapDataDirty();
                if (SimulationRunning)
                {
                    masksDirty = true;
                    return;
                }

                RefreshCachedMapDataUnsafe();
                SetOverlayDrawersDirty();
            }
        }

        public void MarkCachedMapDataDirty()
        {

#if RW17
            if (recovery != null && !masksDirty && !recoveryVentRefresh) recoveryDirtyTick = CurrentGameTick;
#endif
            Volatile.Write(ref masksDirty, true);
            gasManager.NotifyMapDataDirty();
        }

        public void ClearFlow()
        {
            lock (engineLock)
            {
                EnsureEngine();
                if (SimulationRunning)
                {
                    return;
                }

                engine.ClearFlow();
                engine.PublishSnapshot();
                SetOverlayDrawersDirty();
            }
        }

        private void RebuildObstacleMaskUnsafe()
        {

            if (previousObstacleMask == null || previousObstacleMask.Length != engine.Size) previousObstacleMask = new float[engine.Size];
            Array.Copy(engine.ObstacleMask, previousObstacleMask, engine.Size);
            maskBuilder.Rebuild(map, engine);
            ApplyApiRegionMasksUnsafe();
            engine.ReconcileOpenedCells(previousObstacleMask);
            engine.InvalidateAirMoverConnectivity();
        }

        private void RefreshCachedMapDataUnsafe()
        {
#if RW17
            if (recovery != null && !recoveryVentRefresh) throw new InvalidOperationException("Changed Normal recovery generation.");
#endif
            RebuildObstacleMaskUnsafe();
            windLoad.Rebuild(map, engine, settings);
            windPassables.RebuildBuildings(map, engine, settings);
            windRoofs.Rebuild(map, engine, settings);
            temporalPatchManager.NotifyTopologyChanged();
            settings.AmbientTemperatureCelsius = GetOutdoorTemperatureSafe();
            engine.SetBlockedCellsToAmbient(settings.AmbientTemperatureCelsius);
            masksDirty = false;
            if (vacuumSeedPending)
            {
                vacuumSeedPending = false;
                engine.AmbientSurfacePressurePa = ComputeAmbientSurfacePressure();
                SeedSealedRoomsFromVanilla();
            }
            bool legacyLoad = legacyLoadSeedPending;
            legacyLoadSeedPending = false;
            if (legacyLoad) SeedLegacyRoomTemperatures();
            if (staleAirSeedPending)
            {
                staleAirSeedPending = false;
                SeedStaleAir(out _, out _, legacyLoad ? BuildHomeAirProtection() : null);
            }
            ApplyPendingShipAir();
        }

        private void EnsureTemperatureDeltaBuffer()
        {
            if (pendingTemperatureDeltas == null || pendingTemperatureDeltas.Length != engine.Size)
            {
                pendingTemperatureDeltas = new float[engine.Size];
            }
        }

        private void EnsureMoistureDeltaBuffer()
        {
            if (pendingMoistureDeltas == null || pendingMoistureDeltas.Length != engine.Size)
            {
                pendingMoistureDeltas = new float[engine.Size];
            }
        }

        private void EnsureDivergenceDeltaBuffer()
        {
            if (pendingDivergenceDeltas == null || pendingDivergenceDeltas.Length != engine.Size)
            {
                pendingDivergenceDeltas = new float[engine.Size];
            }
        }

        private void PreparePendingFieldDeltasUnsafe()
        {
#if RW17
            var sample = LaunchSample;
            float outdoorTemperature = sample?.Temperature ?? GetOutdoorTemperatureSafe();
            float outdoorHumidity = sample?.Humidity ?? GetAmbientRelativeHumidity();
#else
            float outdoorTemperature = GetOutdoorTemperatureSafe();
            float outdoorHumidity = GetAmbientRelativeHumidity();
#endif
            settings.AmbientRelativeHumidity = outdoorHumidity;
            float outdoorVapor = engine.RelativeHumidityToAbsoluteVapor(outdoorTemperature, outdoorHumidity, settings);
            settings.AmbientTemperatureCelsius = outdoorTemperature;
#if RW17
            Vector2 currentAmbientWind = sample?.Wind ?? GetAmbientWind();
            engine.AmbientSurfacePressurePa = sample?.Pressure ?? ComputeAmbientSurfacePressure();
#else
            Vector2 currentAmbientWind = GetAmbientWind();
            engine.AmbientSurfacePressurePa = ComputeAmbientSurfacePressure();
#endif
            settings.AmbientWindSpeed = currentAmbientWind.x;
            settings.AmbientWindNorthSpeed = currentAmbientWind.y;

            float outdoorTempRelax = settings.OutdoorTemperatureRelaxation;
            if (settings.EnableGroundHeating > 0f)
            {
                outdoorTempRelax *= 0.5f;
            }

            int sizeX = map.Size.x;
            int sizeZ = map.Size.z;

            double outdoorTempSum = 0d;
            int outdoorCellCount = 0;

            for (int z = 0; z < sizeZ; z++)
            {
                for (int x = 0; x < sizeX; x++)
                {
                    IntVec3 cell = new IntVec3(x, 0, z);
                    int index = map.cellIndices.CellToIndex(cell);
                    if (engine.ObstacleMask[index] <= 0f)
                    {
                        continue;
                    }

                    if (engine.RoofMask[index] > 0.5f)
                    {
                        continue;
                    }

                    float temperature = engine.GetTemperature(index);
                    float moisture = engine.GetMoisture(index);

                    pendingTemperatureDeltas[index] += (outdoorTemperature - temperature) * outdoorTempRelax;
                    pendingMoistureDeltas[index] += (outdoorVapor - moisture) * settings.OutdoorHumidityRelaxation;

                    outdoorTempSum += temperature;
                    outdoorCellCount++;
                }
            }

            float meanOutdoorTemperature = outdoorCellCount > 0
                ? (float)(outdoorTempSum / outdoorCellCount)
                : outdoorTemperature;
            pendingMeanOutdoorTemperature = meanOutdoorTemperature;

            float threshold = settings.ThermalPressureTemperatureThreshold;
            float unroofedCoef = -settings.UnroofedThermalPressureLoss;
            float confinedCoef = settings.ConfinedThermalPressureGain;
            outdoorThermalSourceIndices.Clear();
            double outdoorDivergenceSum = 0d;

            for (int z = 0; z < sizeZ; z++)
            {
                for (int x = 0; x < sizeX; x++)
                {
                    IntVec3 cell = new IntVec3(x, 0, z);
                    int index = map.cellIndices.CellToIndex(cell);
                    if (engine.ObstacleMask[index] <= 0f)
                    {
                        continue;
                    }

                    float temperature = engine.GetTemperature(index);
                    bool roofed = engine.RoofMask[index] > 0.5f;

                    if (roofed && engine.CompressibleActive) continue;
                    float reference = roofed ? outdoorTemperature : meanOutdoorTemperature;
                    float temperatureDelta = temperature - reference;
                    if (Mathf.Abs(temperatureDelta) < threshold)
                    {
                        continue;
                    }

                    float pressureSource = temperatureDelta * (roofed ? confinedCoef : unroofedCoef);

                    if (pressureSource > MaxPressureSourcePerCell)
                    {
                        pressureSource = MaxPressureSourcePerCell;
                    }
                    else if (pressureSource < -MaxPressureSourcePerCell)
                    {
                        pressureSource = -MaxPressureSourcePerCell;
                    }
                    pendingDivergenceDeltas[index] += pressureSource;
                    if (!roofed)
                    {
                        outdoorThermalSourceIndices.Add(index);
                        outdoorDivergenceSum += pressureSource;
                    }
                    temporalPatchManager.ConsiderCell(index, pressureSource,
                        pendingTemperatureDeltas[index], pendingExplosionVelocityX[index],
                        pendingExplosionVelocityZ[index], engine, settings,
                        AtmosphereOverhaulSettings.SimulationIntervalTicks);
                }
            }

            if (outdoorThermalSourceIndices.Count > 0 && Math.Abs(outdoorDivergenceSum) > 1e-7d)
            {
                float correction = (float)(outdoorDivergenceSum / outdoorThermalSourceIndices.Count);
                for (int n = 0; n < outdoorThermalSourceIndices.Count; n++)
                    pendingDivergenceDeltas[outdoorThermalSourceIndices[n]] -= correction;
            }
        }

        private void AddLocalizedMistUnsafe(IntVec3 origin, float amount)
        {
            if (Mathf.Approximately(amount, 0f))
            {
                return;
            }

            int validCellCount = 0;
            for (int offsetZ = -1; offsetZ <= 1; offsetZ++)
            {
                for (int offsetX = -1; offsetX <= 1; offsetX++)
                {
                    if (Math.Abs(offsetX) + Math.Abs(offsetZ) > 1)
                    {
                        continue;
                    }

                    IntVec3 cell = new IntVec3(origin.x + offsetX, 0, origin.z + offsetZ);
                    if (!cell.InBounds(map))
                    {
                        continue;
                    }

                    int index = map.cellIndices.CellToIndex(cell);
                    if (engine.ObstacleMask[index] <= 0f)
                    {
                        continue;
                    }

                    validCellCount++;
                }
            }

            if (validCellCount == 0)
            {
                return;
            }

            float perCellAmount = amount / validCellCount;
            for (int offsetZ = -1; offsetZ <= 1; offsetZ++)
            {
                for (int offsetX = -1; offsetX <= 1; offsetX++)
                {
                    if (Math.Abs(offsetX) + Math.Abs(offsetZ) > 1)
                    {
                        continue;
                    }

                    IntVec3 cell = new IntVec3(origin.x + offsetX, 0, origin.z + offsetZ);
                    if (!cell.InBounds(map))
                    {
                        continue;
                    }

                    int index = map.cellIndices.CellToIndex(cell);
                    if (engine.ObstacleMask[index] <= 0f)
                    {
                        continue;
                    }

                    engine.AddMistDelta(index, perCellAmount);
                }
            }
        }

        internal Vector2 EffectiveAmbientWind { get { return GetAmbientWind(); } }

        public void SetAmbientWind(Vector2 wind)
        {
            if (!IsFinite(wind.x) || !IsFinite(wind.y)) return;
            lock (engineLock)
            {
                EnsureEngine();
                float max = Mathf.Max(0f, settings.MaxWindSpeed);
                Vector2 clampedWind = Vector2.ClampMagnitude(wind, max);
                ambientWind = clampedWind;
                settings.AmbientWindSpeed = clampedWind.x;
                settings.AmbientWindNorthSpeed = clampedWind.y;
                if (!SimulationRunning)
                {
                    engine.PublishSnapshot();
                    SetOverlayDrawersDirty();
                }
            }
        }

        internal bool TryGetMist(IntVec3 cell, out float mist)
        {
            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null || !cell.InBounds(map) || localEngine.MistSnapshot == null)
            {
                mist = 0f;
                return false;
            }
            int index = cell.z * localEngine.Width + cell.x;
            float[] arr = localEngine.MistSnapshot;
            if (arr == null || (uint)index >= (uint)arr.Length) { mist = 0f; return false; }
            mist = arr[index];
            temporalPatchManager.TryGetMist(index, mist, out mist);
            return true;
        }
    }
}
