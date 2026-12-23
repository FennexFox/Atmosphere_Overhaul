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
        private void EnsureEngine()
        {
            if (engine != null)
            {
                return;
            }

            engine = new LocalAtmosphereEngine(map.Size.x, map.Size.z);

            engine.AmbientSurfacePressurePa = ComputeAmbientSurfacePressure();
            gasManager.EnsureInitialized(engine.Size);
        }

                private void RestoreEngineSnapshot()
        {
            bool restoredAirField = false, restoredOxygen = false, restoredPressure = false;

            if (savedTemperatureBytes != null && savedTemperatureBytes.Length >= engine.Size * 2)
            {
                AtmosphereScribeUtility.DecodeInt16(
                    savedTemperatureBytes, engine.Temperature.Read, -100f, 120f);
                Array.Copy(engine.Temperature.Read, engine.Temperature.Write, engine.Size);
                savedTemperatureBytes = null;
                restoredAirField = true;
            }

            if (savedMoistureBytes != null && savedMoistureBytes.Length >= engine.Size * 2)
            {
                AtmosphereScribeUtility.DecodeInt16(
                    savedMoistureBytes, engine.Moisture.Read, 0f, 20f);
                Array.Copy(engine.Moisture.Read, engine.Moisture.Write, engine.Size);
                savedMoistureBytes = null;
                restoredAirField = true;
            }

            if (savedMistBytes != null && savedMistBytes.Length >= engine.Size * 2)
            {
                AtmosphereScribeUtility.DecodeInt16(
                    savedMistBytes, engine.Mist.Read,
                    0f, LocalAtmosphereSettings.DefaultMaxMistDensity);
                Array.Copy(engine.Mist.Read, engine.Mist.Write, engine.Size);
                savedMistBytes = null;
                restoredAirField = true;
            }

            if (savedGroundTemperatureBytes != null
                && savedGroundTemperatureBytes.Length >= engine.Size * 2)
            {
                AtmosphereScribeUtility.DecodeInt16(
                    savedGroundTemperatureBytes, engine.GroundTemperature, -100f, 150f);
                savedGroundTemperatureBytes = null;
                groundTemperatureSeeded = true;
            }

            if (savedOxygenBytes != null && savedOxygenBytes.Length >= engine.Size)
            {
                Array.Copy(savedOxygenBytes, engine.Oxygen.Read, engine.Size);
                Array.Copy(savedOxygenBytes, engine.Oxygen.Write, engine.Size);
                savedOxygenBytes = null;
                restoredOxygen = true;
            }

            if (savedSealedPressureBytes != null && savedSealedPressureBytes.Length >= engine.Size * 2)
            {
                AtmosphereScribeUtility.DecodeInt16(savedSealedPressureBytes, engine.SealedPressurePa, -101325f, 303975f);
                savedSealedPressureBytes = null;
                if (savedPressureOddityBytes != null && savedPressureOddityBytes.Length >= engine.Size * 2)
                    AtmosphereScribeUtility.DecodeInt16(savedPressureOddityBytes, engine.PressureOddityPa, -303975f, 303975f);
                savedPressureOddityBytes = null;
                engine.NotifySealedPressureRestored();
            }
            if (savedCompressibleBytes != null && savedCompressibleBytes.Length >= engine.Size * 2)
            {
                AtmosphereScribeUtility.DecodeInt16(savedCompressibleBytes, engine.EnsureStoredPressure(), -303975f, 303975f);
                savedCompressibleBytes = null;
                engine.NotifyCompressiblePressureRestored();
                restoredPressure = true;
            }

            if (restoredAirField)
            {
                // Field access before FinalizeInit can arm seeding for a new map or
                // an old save. The saved air must not be overwritten by it. A save
                // without oxygen, or without pressure in vacuum, still needs it.
                if (restoredOxygen) staleAirSeedPending = legacyLoadSeedPending = false;
                if (restoredOxygen && restoredPressure) vacuumSeedPending = false;
                ambientInitialized = true;
            }
        }

        private void RefreshRuntimeSettings() => RefreshRuntimeSettings(out _, out _);

        private void RefreshRuntimeSettings(out int interval, out int currentTick)
        {
            lock (engineLock)
            {
                currentTick = CurrentGameTick;
                interval = AtmosphereOverhaulSettings.SimulationIntervalTicks;
                AtmosphereTuningManager.ApplyScaledSettings(settings, interval, currentTick);

                Vector2 currentAmbientWind = GetAmbientWind();
                settings.AmbientWindSpeed = currentAmbientWind.x;
                settings.AmbientWindNorthSpeed = currentAmbientWind.y;
                settings.AmbientTemperatureCelsius = GetOutdoorTemperatureSafe(settings.AmbientTemperatureCelsius);
                RefreshGroundSkinExcess();
                ApplyMapAmbientOverrides();
            }
        }

        private float? SampleGroundSkinExcess()
        {
            if (!VacuumEnvironment.IsVacuumMap(map) && TryGetCachedGlobalSample(out var sample) && sample.IsGpuAutodrive)
                return Mathf.Clamp(sample.GroundTemperatureCelsius - sample.LowerTemperatureCelsius, -30f, 50f);
            return null;
        }

        private void RefreshGroundSkinExcess()
        {
            SetGroundSkinExcess(SampleGroundSkinExcess());
        }

        private void SetGroundSkinExcess(float? excess)
        {
            if (excess.HasValue) settings.GroundSkinExcessCelsius = excess.Value;
            settings.GroundSkinExcessValid = excess.HasValue ? 1f : 0f;
        }

        private void InitializeAmbientFieldsIfNeeded()
        {
            if (ambientInitialized)
            {
                return;
            }

            float temperature = GetOutdoorTemperatureSafe();
            float humidity = GetAmbientRelativeHumidity();
            engine.SetUniformAmbient(temperature, humidity, settings.OxygenPercent);
            ambientInitialized = true;

            if (VacuumEnvironment.IsVacuumMap(map)) vacuumSeedPending = true;

            else
            {
                staleAirSeedPending = true;

                if (loadedFromSave) legacyLoadSeedPending = true;
            }

            if (!groundTemperatureSeeded)
            {
                engine.SeedGroundTemperatureUniform(temperature);
                groundTemperatureSeeded = true;
            }
        }

        private void EnsureLatitudeCached()
        {
            if (latitudeCached)
            {
                return;
            }

            float factor = 1f;
            float latSin = 0f;
            try
            {
                if (Find.WorldGrid != null)
                {
                    Vector2 longLat = Find.WorldGrid.LongLatOf(map.Tile);
                    float latRad = longLat.y * Mathf.Deg2Rad;
                    factor = Mathf.Max(settings.MinLatitudeFactor, Mathf.Cos(latRad));
                    latSin = Mathf.Sin(latRad);
                }
            }
            catch (Exception ex)
            {
                Log.Warning("[AtmosphereOverhaul] Failed to read map latitude, defaulting to 1.0: " + ex.Message);
                factor = 1f;
                latSin = 0f;
            }

            cachedLatitudeFactor = factor;
            cachedLatitudeSin = latSin;
            latitudeCached = true;
        }

        private float ComputeCurrentSunPower()
        {
            EnsureLatitudeCached();
            if (settings.EnableGroundHeating <= 0f || settings.MaxSolarPower <= 0f)
            {
                return 0f;
            }

            float solar = 0f;
            try
            {
                int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
                GlobalSolarSample solarSample;
                if (GlobalSolarUtility.TrySample(map.Tile, currentTick, out solarSample))
                {
                    solar = solarSample.SolarIrradiance01;
                }
            }
            catch
            {
                solar = 0f;
            }

            float weatherDim = 1f;
            try
            {
                if (map.weatherManager != null)
                {
                    weatherDim = map.weatherManager.CurWeatherAccuracyMultiplier;
                }
            }
            catch
            {
                weatherDim = 1f;
            }

            float cloudLight;
            if (GroundLight.TryCloudFactor(map, out cloudLight))
            {
                float blocker = 1f;
                float celestial = GenCelestial.CurCelestialSunGlow(map);
                if (celestial > 0.3f && map.skyManager != null)
                    blocker = Mathf.Clamp01(map.skyManager.CurSkyGlow / Mathf.Max(0.01f, celestial * cloudLight));
                return settings.MaxSolarPower * solar * cloudLight * blocker;
            }

            float cloudDim = 1f;
            GlobalAtmosphereSample globalSample;
            if (TryGetCachedGlobalSample(out globalSample))
            {
                cloudDim = Mathf.Clamp01(1f - globalSample.CloudCoverage01 * 0.45f);
            }

            return settings.MaxSolarPower * solar * weatherDim * cloudDim;
        }

        private void FillCanopy(float[] canopy)
        {
            List<Thing> plants = map.listerThings.ThingsInGroup(ThingRequestGroup.Plant);
            if (plants == null)
            {
                return;
            }

            CellIndices indices = map.cellIndices;
            int cellCount = canopy.Length;
            int plantCount = plants.Count;
            for (int pi = 0; pi < plantCount; pi++)
            {
                Plant plant = plants[pi] as Plant;
                if (plant == null)
                {
                    continue;
                }

                PlantStatsTable.PlantAtmosphereStats stats = PlantStatsTable.Lookup(plant.def);
                if (stats.CanopyShade <= 0f && stats.Transpiration <= 0f)
                {
                    continue;
                }

                float growth = plant.Growth;
                if (growth <= 0f)
                {
                    continue;
                }

                int idx = indices.CellToIndex(plant.Position);
                if ((uint)idx >= (uint)cellCount)
                {
                    continue;
                }

                float addShade = stats.CanopyShade * growth;
                if (addShade > 0f)
                {
                    float total = canopy[idx] + addShade;
                    canopy[idx] = total > 1f ? 1f : total;
                }

            }
        }

        private float GetAmbientRelativeHumidity()
        {
            if (VacuumEnvironment.IsVacuumMap(map)) return 0f;
            GlobalAtmosphereSample globalSample;
            if (TryGetCachedGlobalSample(out globalSample))
            {
                return Mathf.Clamp01(globalSample.LowerHumidity01);
            }

            float humidity = Mathf.Clamp01(GetOutdoorRainfallSafe() / 3000f);
            if (!WeatherEngineChoice.UsesSimulator && map.weatherManager != null)
            {

                float dry = humidity * settings.NonRainAmbientHumidityScale;
                float precipitation = Mathf.Clamp01(Mathf.Max(map.weatherManager.RainRate, map.weatherManager.SnowRate) * 2f);
                float derived = Mathf.Lerp(dry, 0.95f, precipitation);
                WeatherDef current = map.weatherManager.curWeather;
                return current != null && current.defName.Contains("Fog") ? Mathf.Max(derived, 0.97f) : derived;
            }
            if (map.weatherManager != null && map.weatherManager.RainRate > settings.RainHumidityThreshold)
            {
                return humidity;
            }

            return humidity * settings.NonRainAmbientHumidityScale;
        }

        private void EnsureExplosionVelocityBuffers()
        {
            if (pendingExplosionVelocityX == null || pendingExplosionVelocityX.Length != engine.Size)
                pendingExplosionVelocityX = new float[engine.Size];
            if (pendingExplosionVelocityZ == null || pendingExplosionVelocityZ.Length != engine.Size)
                pendingExplosionVelocityZ = new float[engine.Size];
        }

        private Vector2 GetAmbientWind()
        {

            if (VacuumEnvironment.IsVacuumMap(map) || (map != null && map.Biome != null && map.Biome.noAmbientWind)) return Vector2.zero;
            GlobalAtmosphereSample globalSample;
            if (TryGetCachedGlobalSample(out globalSample))
            {
                return Vector2.ClampMagnitude(
                    new Vector2(globalSample.LowerWindEast, globalSample.LowerWindNorth),
                    Mathf.Max(0f, settings.MaxWindSpeed));
            }

            if (!WeatherEngineChoice.UsesSimulator && ambientWind.sqrMagnitude < 1e-6f)
                return VanillaWeatherDerivation.AmbientWind(map, settings.MaxWindSpeed);
            return ambientWind;
        }

        private float GetOutdoorTemperatureSafe()
        {
            return GetOutdoorTemperatureSafe(20f);
        }

        private float GetOutdoorTemperatureSafe(float fallback)
        {
            if (VacuumEnvironment.IsVacuumMap(map)) return VacuumEnvironment.AmbientFor(map);
            GlobalAtmosphereSample globalSample;
            if (TryGetCachedGlobalSample(out globalSample))
            {
                return globalSample.LowerTemperatureCelsius;
            }

            if (map == null || map.mapTemperature == null)
            {
                return fallback;
            }

            try
            {
                return map.mapTemperature.OutdoorTemp;
            }
            catch (ArgumentOutOfRangeException)
            {
                return fallback;
            }
            catch (NullReferenceException)
            {
                return fallback;
            }
        }

        private bool TryGetCachedGlobalSample(out GlobalAtmosphereSample sample)
        {
            int currentTick = Find.TickManager != null ? Find.TickManager.TicksGame : 0;
            if (lastGlobalSampleQueryTick == int.MinValue
                || currentTick < lastGlobalSampleQueryTick
                || currentTick - lastGlobalSampleQueryTick >= GlobalClimateConstants.GlobalFrameIntervalTicks)
            {
                lastGlobalSampleQueryTick = currentTick;
                hasCachedGlobalSample = GlobalAtmosphereInterface.TryGetSample(map, currentTick, out cachedGlobalSample);
            }

            if (hasCachedGlobalSample)
            {
                sample = cachedGlobalSample;
                return true;
            }

            sample = default(GlobalAtmosphereSample);
            return false;
        }

        private float GetOutdoorRainfallSafe()
        {
            if (map == null)
            {
                return 0f;
            }

            try
            {
                return map.TileInfo.rainfall;
            }
            catch (ArgumentOutOfRangeException)
            {
                return 0f;
            }
            catch (NullReferenceException)
            {
                return 0f;
            }
        }

        private CellRect ClampViewRect(CellRect viewRect)
        {
            int minX = Mathf.Clamp(viewRect.minX, 0, map.Size.x - 1);
            int minZ = Mathf.Clamp(viewRect.minZ, 0, map.Size.z - 1);
            int maxX = Mathf.Clamp(viewRect.maxX, 0, map.Size.x - 1);
            int maxZ = Mathf.Clamp(viewRect.maxZ, 0, map.Size.z - 1);
            return new CellRect(minX, minZ, maxX - minX + 1, maxZ - minZ + 1);
        }

    }
}
