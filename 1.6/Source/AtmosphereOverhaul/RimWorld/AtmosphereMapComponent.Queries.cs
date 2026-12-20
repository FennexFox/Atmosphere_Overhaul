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
                internal float AmbientSurfacePressurePa { get { return engine != null ? engine.AmbientSurfacePressurePa : ComputeAmbientSurfacePressure(); } }

                internal static float AmbientPressureRatio(Map map)
        {
            AtmosphereMapComponent c = map != null ? map.GetComponent<AtmosphereMapComponent>() : null;
            return c != null ? c.AmbientSurfacePressurePa / AtmosphereColorUtility.StandardPressurePascals : 1f;
        }

                private float ComputeAmbientSurfacePressure()
        {
            if (VacuumEnvironment.IsVacuumMap(map)) return 0f;
            GlobalAtmosphereSample globalSample;
            if (TryGetCachedGlobalSample(out globalSample) && globalSample.IsGpuAutodrive)
                return Mathf.Max(1000f, AtmosphereColorUtility.PressurePascalsFromSolver(globalSample.LowerPressureSolver));
            float elevation = 0f;
            try
            {
                global::RimWorld.Planet.Tile tile = Find.WorldGrid != null && map != null ? Find.WorldGrid[map.Tile] : null;
                if (tile != null && !tile.WaterCovered) elevation = Mathf.Max(0f, tile.elevation);
            }
            catch (Exception)
            {
                elevation = 0f;
            }
            return AtmosphereColorUtility.StandardPressurePascals * Mathf.Exp(-elevation / 8434f);
        }

                internal bool TryGetStaticPressurePascals(IntVec3 cell, out float pascals)
        {
            pascals = 0f;
            if (engine == null || map == null || !cell.InBounds(map)) return false;
            int i = map.cellIndices.CellToIndex(cell);
            if (engine.SealedPressurePa == null || i >= engine.SealedPressurePa.Length) return false;
            pascals = Mathf.Max(0f, engine.AmbientSurfacePressurePa + engine.StoredPressureAt(i));
            return true;
        }

        public bool TryGetSample(IntVec3 cell, out LocalAtmosphereSample sample)
        {

            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null || !cell.InBounds(map))
            {
                sample = default(LocalAtmosphereSample);
                return false;
            }

            int index = cell.z * localEngine.Width + cell.x;
            sample = localEngine.SampleSnapshot(index);
            temporalPatchManager.TryBlendSample(index, ref sample);
            acousticLayer.AddToSample(index, ref sample);
            return true;
        }

        public bool TryGetSample(int index, out LocalAtmosphereSample sample)
        {
            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null || (uint)index >= (uint)localEngine.Size)
            {
                sample = default(LocalAtmosphereSample);
                return false;
            }

            sample = localEngine.SampleSnapshot(index);
            temporalPatchManager.TryBlendSample(index, ref sample);
            acousticLayer.AddToSample(index, ref sample);
            return true;
        }

        public bool TryGetGroundTemperature(IntVec3 cell, out float groundTemp)
        {
            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null || !cell.InBounds(map) || localEngine.GroundTemperatureSnapshot == null)
            {
                groundTemp = 0f;
                return false;
            }

            int index = cell.z * localEngine.Width + cell.x;
            if ((uint)index >= (uint)localEngine.GroundTemperatureSnapshot.Length)
            {
                groundTemp = 0f;
                return false;
            }

            groundTemp = localEngine.GroundTemperatureSnapshot[index];
            temporalPatchManager.TryGetGroundTemperature(index, groundTemp, out groundTemp);
            return true;
        }

#if RW17
        private readonly object groundPublicationLock = new object();

        // Worker. The result and the note that it holds the cut's ground heat
        // appear together. The main thread removes the cut only later.
        private void PublishCycle(IntervalOffers launched)
        {
            lock (groundPublicationLock)
            {
                engine.PublishSnapshot();
                if (launched != null) launched.GroundPublished = true;
            }
        }

        // Main thread. The published ground temperature plus the heat that it
        // does not show yet. False when Recovery does not own the map.
        internal bool TryGetGroundWithQueuedHeat(int index, out float ground)
        {
            ground = 0f;
            if (recovery == null || engine == null || (uint)index >= (uint)engine.Size) return false;
            lock (incomingDeltasLock) ground = incomingGroundTemperatureDeltas?[index] ?? 0f;
            lock (groundPublicationLock)
            {
                ground += engine.GroundTemperatureSnapshot[index];
                foreach (var cut in recovery.Inputs)
                    if (cut.Ground != null && !cut.GroundPublished)
                        foreach (var item in cut.Ground)
                            if (item.cell == index) { ground += item.heat; break; }
            }
            return true;
        }
#endif

        public bool TryGetWindSnapshotData(out float[] velocityX, out float[] velocityZ, out float[] obstacleMask)
        {

            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null)
            {
                velocityX = null;
                velocityZ = null;
                obstacleMask = null;
                return false;
            }

            velocityX = localEngine.VelocityXSnapshot;
            velocityZ = localEngine.VelocityZSnapshot;
            obstacleMask = localEngine.ObstacleMask;
            return velocityX != null && velocityZ != null && obstacleMask != null;
        }

        public bool TryGetMistSnapshotData(out float[] mist, out float[] obstacleMask)
        {
            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null)
            {
                mist = null;
                obstacleMask = null;
                return false;
            }

            mist = localEngine.MistSnapshot;
            obstacleMask = localEngine.ObstacleMask;
            return mist != null && obstacleMask != null;
        }

        public float GetMistObscuranceFactor(ShootLine shootLine)
        {

            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null)
            {
                return 1f;
            }

            float[] mist = localEngine.MistSnapshot;
            float[] obstacleMask = localEngine.ObstacleMask;
            if (mist == null || mist.Length == 0 || obstacleMask == null)
            {
                return 1f;
            }

            float threshold = settings.MaxMistDensity * settings.MistVisibilityThresholdRatio;
            if (threshold <= 0f)
            {
                return 1f;
            }

            EnsureMistGameplayStateBuffers(localEngine.Size);
            float releaseThreshold = threshold * Mathf.Clamp01(settings.MistGameplayReleaseRatio);
            float strongestMist = 0f;
            foreach (IntVec3 cell in shootLine.Points())
            {
                if (!cell.InBounds(map))
                {
                    continue;
                }

                int index = map.cellIndices.CellToIndex(cell);
                if ((uint)index >= (uint)obstacleMask.Length || obstacleMask[index] <= 0.5f)
                {
                    continue;
                }

                float mistDensity = mist[index];
                temporalPatchManager.TryGetMist(index, mistDensity, out mistDensity);
                bool active = UpdateHysteresis(
                    mistVisibilityActive[index], mistDensity, threshold, releaseThreshold);
                mistVisibilityActive[index] = active;
                if (active && mistDensity > strongestMist)
                {
                    strongestMist = mistDensity;
                }
            }

            if (strongestMist <= releaseThreshold)
            {
                return 1f;
            }

            float normalizedMist = Mathf.InverseLerp(releaseThreshold, settings.MaxMistDensity, strongestMist);
            return Mathf.Lerp(1f, settings.MinimumMistVisibilityFactor, normalizedMist);
        }

        private void EnsureMistGameplayStateBuffers(int size)
        {
            if (mistVisibilityActive == null || mistVisibilityActive.Length != size)
                mistVisibilityActive = new bool[size];
            if (mistDenseGameplayActive == null || mistDenseGameplayActive.Length != size)
                mistDenseGameplayActive = new bool[size];
        }

        private static bool UpdateHysteresis(bool active, float value, float activation, float release)
        {
            return active ? value > release : value >= activation;
        }

        public float GetGasObscuranceFactor(ShootLine shootLine)
        {

            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null)
            {
                return 1f;
            }
            return gasManager.GetShootLineObscuranceFactor(shootLine);
        }

        public bool TryGetAuthoritativeTemperature(IntVec3 cell, out float temperature)
        {

            LocalAtmosphereEngine localEngine = engine;
            if (localEngine != null && cell.InBounds(map))
            {
                int idx = map.cellIndices.CellToIndex(cell);
                if (localEngine.TryGetTemperatureSnapshot(idx, out float snapshotTemp))
                {
                    temporalPatchManager.TryGetTemperature(idx, snapshotTemp, out temperature);
                    return true;
                }
            }

            lock (engineLock)
            {
                EnsureEngine();
                InitializeAmbientFieldsIfNeeded();
                if (!cell.InBounds(map))
                {
                    temperature = 21f;
                    return false;
                }

                temperature = engine.GetTemperature(map.cellIndices.CellToIndex(cell));
                return true;
            }
        }

        public float GetAverageAuthoritativeTemperature(Room room)
        {
            if (room == null)
            {
                return GetOutdoorTemperatureSafe();
            }

            float cached;
            lock (roomTempCacheLock)
            {
                if (roomTempCache.TryGetValue(room, out cached))
                {
                    return cached;
                }
            }

            float value;

            if (UseLockFreePath && engine != null)
            {
                if (room.CellCount == 0)
                {
                    value = GetOutdoorTemperatureSafe();
                }
                else
                {
                    float sum = 0f;
                    int count = 0;
                    foreach (IntVec3 cell in room.Cells)
                    {
                        int idx = map.cellIndices.CellToIndex(cell);
                        if (engine.TryGetTemperatureSnapshot(idx, out float snapshotTemp))
                        {
                            temporalPatchManager.TryGetTemperature(idx, snapshotTemp, out snapshotTemp);
                            sum += snapshotTemp;
                            count++;
                        }
                    }

                    value = count == 0 ? GetOutdoorTemperatureSafe() : sum / count;
                }
            }
            else
            {
                lock (engineLock)
                {
                    EnsureEngine();
                    InitializeAmbientFieldsIfNeeded();
                    if (room.CellCount == 0)
                    {
                        value = GetOutdoorTemperatureSafe();
                    }
                    else
                    {
                        float sum = 0f;
                        int count = 0;
                        foreach (IntVec3 cell in room.Cells)
                        {
                            sum += engine.GetTemperature(map.cellIndices.CellToIndex(cell));
                            count++;
                        }

                        value = count == 0 ? GetOutdoorTemperatureSafe() : sum / count;
                    }
                }
            }

            lock (roomTempCacheLock)
            {
                roomTempCache[room] = value;
            }

            return value;
        }

        public void AddAtmosphereGas(IntVec3 origin, AtmosphereGasType gasType, float amount)
        {
            lock (engineLock)
            {
                EnsureEngine();
                InitializeAmbientFieldsIfNeeded();
                if (!origin.InBounds(map) || amount <= 0f)
                {
                    return;
                }

                switch (gasType)
                {
                    case AtmosphereGasType.WaterMist:
                        AddLocalizedMistUnsafe(origin, amount);
                        engine.PublishSnapshot();
                        break;
                    default:
                        gasManager.AddGas(origin, gasType, amount);
                        break;
                }

                SetOverlayDrawersDirty();
            }
        }

        public void FillMapAtmosphereGasPercentage(AtmosphereGasType gasType, float densityPercent)
        {
            lock (engineLock)
            {
                EnsureEngine();
                InitializeAmbientFieldsIfNeeded();

                float clampedPercent = Mathf.Clamp01(densityPercent);
                int size = map.cellIndices.NumGridCells;

                switch (gasType)
                {
                    case AtmosphereGasType.WaterMist:
                    {
                        float mistDensity = settings.MaxMistDensity * clampedPercent;
                        for (int index = 0; index < size; index++)
                        {
                            if (engine.ObstacleMask[index] <= 0f)
                            {
                                engine.SetMist(index, 0f);
                                continue;
                            }

                            engine.SetMist(index, mistDensity);
                        }

                        engine.PublishSnapshot();
                        break;
                    }
                    default:
                    {
                        if (!gasManager.FillGasPercentage(gasType, clampedPercent))
                        {
                            return;
                        }

                        break;
                    }
                }

                SetOverlayDrawersDirty();
            }
        }

        public bool TryGetAtmosphereGasDensity(IntVec3 cell, AtmosphereGasType gasType, out float density)
        {

            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null || !cell.InBounds(map))
            {
                density = 0f;
                return false;
            }

            int index = map.cellIndices.CellToIndex(cell);
            switch (gasType)
            {
                case AtmosphereGasType.WaterMist:
                {
                    float[] mist = localEngine.MistSnapshot;
                    if (mist == null || (uint)index >= (uint)mist.Length)
                    {
                        density = 0f;
                        return false;
                    }
                    density = mist[index];
                    temporalPatchManager.TryGetMist(index, density, out density);
                    return true;
                }
                default:
                    return gasManager.TryGetDensity(cell, gasType, out density);
            }
        }

                public void AppendWindLoadReadoutLine(IntVec3 cell, List<string> lines)
        {
            if (engine == null || !cell.InBounds(map)) return;
            if (windTransport.TryGetReadout(map, engine, cell, settings, out string transportLine))
                lines.Add(transportLine);
        }

        public void AppendAtmosphereGasReadoutLines(IntVec3 cell, List<string> lines)
        {

            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null)
            {
                return;
            }
            gasManager.AppendReadoutLines(cell, lines);
        }

        internal bool TryGetMoistureAbsolute(IntVec3 cell, out float vapor)
        {
            LocalAtmosphereEngine localEngine = engine;
            if (localEngine == null || !cell.InBounds(map) || localEngine.AbsoluteVaporSnapshot == null)
            {
                vapor = 0f;
                return false;
            }
            int index = cell.z * localEngine.Width + cell.x;
            float[] arr = localEngine.AbsoluteVaporSnapshot;
            if (arr == null || (uint)index >= (uint)arr.Length) { vapor = 0f; return false; }
            vapor = arr[index];
            temporalPatchManager.TryGetMoisture(index, vapor, out vapor);
            return true;
        }

                private void RebuildPlantStatsUnsafe()
        {
            if (engine == null)
            {
                return;
            }

            int now = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            if (lastPlantStatsRebuildTick != int.MinValue
                && (now - lastPlantStatsRebuildTick) < PlantStatsRebuildIntervalTicks)
            {
                return;
            }
            lastPlantStatsRebuildTick = now;

            float[] canopy = engine.CanopyShade;
            float[] transp = engine.TranspirationRate;
            if (canopy == null || transp == null)
            {
                return;
            }

            Array.Clear(canopy, 0, canopy.Length);
            Array.Clear(transp, 0, transp.Length);
            FillCanopy(canopy);
        }
    }
}
