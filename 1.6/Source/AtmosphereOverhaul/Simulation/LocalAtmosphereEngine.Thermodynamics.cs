using System;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Threading;
using AtmosphereOverhaul.RimWorld;
using UnityEngine;

namespace AtmosphereOverhaul.Simulation
{
    public sealed partial class LocalAtmosphereEngine
    {
        private void UpdateHumidityAndThermodynamics(LocalAtmosphereSettings settings)
        {
            if (!TryBurstThermodynamics(settings, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    if (ObstacleMask[index] <= 0f)
                    {
                        Moisture.Read[index] = 0f;
                        Mist.Read[index] = 0f;
                        RelativeHumidity.Read[index] = 0f;
                        localRainfall[index] = 0f;
                        continue;
                    }

                    AtmosphereThermodynamicKernel.Result result = AtmosphereThermodynamicKernel.Advance(
                        Temperature.Read[index], Moisture.Read[index], Mist.Read[index],
                        VelocityX.Read[index], VelocityZ.Read[index], Pressure.Read[index],
                        WaterMask[index], RoofMask[index] <= 0.5f, settings);
                    Temperature.Read[index] = result.Temperature;
                    Moisture.Read[index] = result.Vapor;
                    Mist.Read[index] = result.Mist;
                    RelativeHumidity.Read[index] = result.RelativeHumidity;
                    localRainfall[index] = result.RainGenerated;
                }
            });
        }

                private void ApplyCoriolis(float f, float dt)
        {
            if (f == 0f || dt <= 0f)
            {
                return;
            }

            float angle = f * dt;
            float cosA = Mathf.Cos(angle);
            float sinA = Mathf.Sin(angle);
            float[] vx = VelocityX.Read;
            float[] vz = VelocityZ.Read;
            float[] mask = ObstacleMask;
            int size = Size;

            if (!TryBurstCoriolis(vx, vz, mask, cosA, sinA, 0, size))
            Parallel.For(0, size, i =>
            {
                if (mask[i] <= 0f)
                {
                    return;
                }

                float ox = vx[i];
                float oz = vz[i];
                vx[i] = cosA * ox + sinA * oz;
                vz[i] = -sinA * ox + cosA * oz;
            });
        }

        private void DampVelocity(float damping)
        {
            if (damping <= 0f)
            {
                return;
            }

            float retainedVelocity = 1f - damping;
            if (retainedVelocity < 0f)
            {
                retainedVelocity = 0f;
            }

            if (!TryBurstDamping(damping, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    float mask = ObstacleMask[index];
                    float dampingScale = DampingMask[index];
                    if (dampingScale < 0f)
                    {
                        dampingScale = 0f;
                    }

                    float cellRetainedVelocity = 1f - damping * dampingScale;
                    if (cellRetainedVelocity < 0f)
                    {
                        cellRetainedVelocity = 0f;
                    }

                    VelocityX.Read[index] *= cellRetainedVelocity * mask;
                    VelocityZ.Read[index] *= cellRetainedVelocity * mask;
                }
            });
        }

        private void ClampVelocityMagnitude(float maxWindSpeed)
        {
            if (maxWindSpeed <= 0f)
            {
                return;
            }

            float maxWindSpeedSquared = maxWindSpeed * maxWindSpeed;
            if (!TryBurstWindClamp(maxWindSpeed, maxWindSpeedSquared, 0, Size))
            Parallel.For(0, Size, index =>
            {
                float velocityX = VelocityX.Read[index];
                float velocityZ = VelocityZ.Read[index];
                float speedSquared = velocityX * velocityX + velocityZ * velocityZ;
                if (speedSquared <= maxWindSpeedSquared)
                {
                    return;
                }

                float scale = maxWindSpeed / Mathf.Sqrt(speedSquared);
                VelocityX.Read[index] = velocityX * scale;
                VelocityZ.Read[index] = velocityZ * scale;
            });
        }

        private void ClampThermodynamicFields(LocalAtmosphereSettings settings)
        {
            for (int index = 0; index < Size; index++)
            {
            Temperature.Read[index] = ClampTemperature(Temperature.Read[index], settings);
                Moisture.Read[index] = ClampNonNegative(Moisture.Read[index]);
                Mist.Read[index] = ClampNonNegative(Mist.Read[index]);
                RelativeHumidity.Read[index] = Clamp01(RelativeHumidity.Read[index]);
            }
        }

        private const float MinAbsolutePressurePascalsBaseline = 0f;

                public float AmbientSurfacePressurePa = 101325f;

        private void ApplyThermodynamicPressureBaseline(LocalAtmosphereSettings settings)
        {
            float ambientKelvin = settings.AmbientTemperatureCelsius + 273.15f;
            float solverPressureToPascals = AtmosphereColorUtility.CurrentSolverPressureToPascals();
            if (ambientKelvin <= 0.01f)
            {
                ambientKelvin = 273.15f;
            }

            for (int index = 0; index < Size; index++)
            {
                if (ObstacleMask[index] <= 0f)
                {

                    Pressure.Read[index] = compressibleActive
                        ? (AmbientSurfacePressurePa - AtmosphereColorUtility.StandardPressurePascals) / solverPressureToPascals : 0f;
                    continue;
                }

                float dynamicPressurePascals = compressibleActive
                    ? StoredPressurePa[index]
                    : Pressure.Read[index] * solverPressureToPascals + SealedPressurePa[index] + PressureOddityPa[index];
                float ambientPa = AmbientSurfacePressurePa;
                float totalPressurePascals = ambientPa + dynamicPressurePascals;
                if (RoofMask[index] > 0.5f && !compressibleActive)
                {
                    float temperatureKelvin = ClampTemperature(Temperature.Read[index], settings) + 273.15f;
                    if (temperatureKelvin < 1f)
                    {
                        temperatureKelvin = 1f;
                    }

                    float absolutePressurePascals = ambientPa * (temperatureKelvin / ambientKelvin);
                    totalPressurePascals = absolutePressurePascals + dynamicPressurePascals;
                }

                if (totalPressurePascals < MinAbsolutePressurePascalsBaseline)
                {
                    totalPressurePascals = MinAbsolutePressurePascalsBaseline;
                }

                Pressure.Read[index] = (totalPressurePascals - AtmosphereColorUtility.StandardPressurePascals) / solverPressureToPascals;
            }
        }
    }
}
