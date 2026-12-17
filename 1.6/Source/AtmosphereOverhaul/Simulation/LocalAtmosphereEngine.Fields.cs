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
        public void PublishSnapshot()
        {
            VelocityX.PublishSnapshot();
            VelocityZ.PublishSnapshot();
            Pressure.PublishSnapshot();
            Temperature.PublishSnapshot();
            Moisture.PublishSnapshot();
            Mist.PublishSnapshot();
            RelativeHumidity.PublishSnapshot();
            Oxygen.PublishSnapshot();
            Array.Copy(GroundTemperature, GroundTemperatureSnapshot, Size);
        }

        public void AdvectPassiveScalar(float[] source, float[] target, float dt)
        {
            if (source == null || target == null || source.Length < Size || target.Length < Size)
            {
                throw new ArgumentException("Passive scalar buffers must match the engine size.");
            }

            float[] velocityX = VelocityX.Snapshot;
            float[] velocityZ = VelocityZ.Snapshot;
            if (!TryBurstPassiveAdvection(velocityX, velocityZ, source, target, dt, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    if (ObstacleMask[index] <= 0f)
                    {
                        target[index] = 0f;
                        continue;
                    }

                    TraceBackward(x, z, velocityX[index], velocityZ[index], dt, out float pastX, out float pastZ);
                    target[index] = BilinearSampleOpenAir(source, pastX, pastZ, source[index]);
                }
            });

            ZeroBoundary(target);
        }

        public void DiffusePassiveScalarInPlace(float[] source, float[] scratch, float diffusion, int iterations)
        {
            if (source == null || scratch == null || source.Length < Size || scratch.Length < Size)
            {
                throw new ArgumentException("Passive scalar buffers must match the engine size.");
            }

            if (diffusion <= 0f || iterations <= 0)
            {
                return;
            }

            float clampedDiffusion = diffusion;
            if (clampedDiffusion > 0.24f)
            {
                clampedDiffusion = 0.24f;
            }

            float[] readBuffer = source;
            float[] writeBuffer = scratch;
            for (int iteration = 0; iteration < iterations; iteration++)
            {
                if (!TryBurstPassiveDiffusion(readBuffer, writeBuffer, clampedDiffusion, 1, Height - 1))
                Parallel.For(1, Height - 1, z =>
                {
                    for (int x = 1; x < Width - 1; x++)
                    {
                        int index = Index(x, z);
                        float mask = ObstacleMask[index];
                        if (mask <= 0f)
                        {
                            writeBuffer[index] = readBuffer[index];
                            continue;
                        }

                        int rightIndex = Index(x + 1, z);
                        int leftIndex = Index(x - 1, z);
                        int upIndex = Index(x, z + 1);
                        int downIndex = Index(x, z - 1);
                        float current = readBuffer[index];
                        float weightedSum =
                            readBuffer[leftIndex] * ObstacleMask[leftIndex] +
                            readBuffer[rightIndex] * ObstacleMask[rightIndex] +
                            readBuffer[downIndex] * ObstacleMask[downIndex] +
                            readBuffer[upIndex] * ObstacleMask[upIndex];
                        float neighborWeight =
                            ObstacleMask[leftIndex] +
                            ObstacleMask[rightIndex] +
                            ObstacleMask[downIndex] +
                            ObstacleMask[upIndex];

                        if (neighborWeight <= 0f)
                        {
                            writeBuffer[index] = current;
                            continue;
                        }

                        float neighborAverage = weightedSum / neighborWeight;
                        writeBuffer[index] = current + (neighborAverage - current) * clampedDiffusion;
                    }
                });

                float[] swap = readBuffer;
                readBuffer = writeBuffer;
                writeBuffer = swap;
            }

            if (!ReferenceEquals(readBuffer, source))
            {
                Array.Copy(readBuffer, source, Size);
            }

            ZeroBoundary(source);
        }

        public void InjectWestEdgeWind(float speed, int windbandWidth = 1)
        {
            speed = ClampWindSpeed(speed, LocalAtmosphereSettings.Default.MaxWindSpeed);
            int clampedBandWidth = Mathf.Clamp(windbandWidth, 1, Mathf.Max(1, Width - 2));
            if (Mathf.Abs(speed) <= 0.0001f)
            {
                return;
            }

            if (speed >= 0f)
            {
                for (int x = 1; x <= clampedBandWidth; x++)
                {
                    for (int z = 1; z < Height - 1; z++)
                    {
                        int index = Index(x, z);
                        VelocityX.Read[index] = speed * ObstacleMask[index];
                        VelocityZ.Read[index] = 0f;
                    }
                }

                return;
            }

            for (int x = Width - 1 - clampedBandWidth; x < Width - 1; x++)
            {
                for (int z = 1; z < Height - 1; z++)
                {
                    int index = Index(x, z);
                    VelocityX.Read[index] = speed * ObstacleMask[index];
                    VelocityZ.Read[index] = 0f;
                }
            }
        }

        public void ClearFlow()
        {
            VelocityX.Clear();
            VelocityZ.Clear();
            Pressure.Clear();
            Mist.Clear();
            Array.Clear(localRainfall, 0, localRainfall.Length);
        }

        public void SetUniformAmbient(float temperatureCelsius, float humidity01, int oxygenPercent = 21)
        {
            float clampedHumidity = Clamp01(humidity01);
            float clampedTemperature = ClampTemperature(temperatureCelsius);
            float ambientVapor = RelativeHumidityToAbsoluteVapor(clampedTemperature, clampedHumidity, LocalAtmosphereSettings.Default);
            byte oxygen = ClampOxygenPercent(oxygenPercent);
            for (int index = 0; index < Size; index++)
            {
                SetTemperature(index, clampedTemperature);
                Moisture.Read[index] = ambientVapor;
                Moisture.Write[index] = ambientVapor;
                Moisture.Snapshot[index] = ambientVapor;
                Mist.Read[index] = 0f;
                Mist.Write[index] = 0f;
                Mist.Snapshot[index] = 0f;
                RelativeHumidity.Read[index] = clampedHumidity;
                RelativeHumidity.Write[index] = clampedHumidity;
                RelativeHumidity.Snapshot[index] = clampedHumidity;
                Oxygen.Read[index] = oxygen;
                Oxygen.Write[index] = oxygen;
                Oxygen.Snapshot[index] = oxygen;
                localRainfall[index] = 0f;
            }
        }

        public void SetBlockedCellsToAmbient(float temperatureCelsius)
        {
            float clampedTemperature = ClampTemperature(temperatureCelsius);
            for (int index = 0; index < Size; index++)
            {
                if (ObstacleMask[index] > 0f)
                {
                    continue;
                }

                Temperature.Read[index] = clampedTemperature;
                Temperature.Write[index] = clampedTemperature;
                Temperature.Snapshot[index] = clampedTemperature;
                Mist.Read[index] = 0f;
                Mist.Write[index] = 0f;
                Mist.Snapshot[index] = 0f;
                Oxygen.Read[index] = (byte)LocalAtmosphereSettings.DefaultOxygenPercent;
                Oxygen.Write[index] = (byte)LocalAtmosphereSettings.DefaultOxygenPercent;
                Oxygen.Snapshot[index] = (byte)LocalAtmosphereSettings.DefaultOxygenPercent;
                localRainfall[index] = 0f;
            }
        }

        public float GetTemperature(int index)
        {
            return Temperature.Read[index];
        }

        public bool TryGetTemperatureSnapshot(int index, out float value)
        {
            float[] snapshot = Temperature != null ? Temperature.Snapshot : null;
            if (snapshot == null || (uint)index >= (uint)snapshot.Length)
            {
                value = 0f;
                return false;
            }

            value = snapshot[index];
            return true;
        }

        public void SetTemperature(int index, float value)
        {
            float clampedValue = ClampTemperature(value);
            Temperature.Read[index] = clampedValue;
            Temperature.Write[index] = clampedValue;
            Temperature.Snapshot[index] = clampedValue;
        }

        public void AddTemperatureDelta(int index, float delta)
        {
            SetTemperature(index, GetTemperature(index) + delta);
        }

        public float GetMoisture(int index)
        {
            return Moisture.Read[index];
        }

        public float GetMist(int index)
        {
            return Mist.Read[index];
        }

        public void SetMoisture(int index, float value)
        {
            float clampedValue = ClampNonNegative(value);
            Moisture.Read[index] = clampedValue;
            Moisture.Write[index] = clampedValue;
            Moisture.Snapshot[index] = clampedValue;
        }

        public void AddMoistureDelta(int index, float delta)
        {
            SetMoisture(index, GetMoisture(index) + delta);
        }

        public void SetMist(int index, float value)
        {
            float clampedValue = ClampNonNegative(value);
            Mist.Read[index] = clampedValue;
            Mist.Write[index] = clampedValue;
            Mist.Snapshot[index] = clampedValue;
        }

        public void AddMistDelta(int index, float delta)
        {
            SetMist(index, GetMist(index) + delta);
        }

        public LocalAtmosphereSample SampleSnapshot(int x, int z)
        {
            int index = Index(x, z);
            return SampleSnapshot(index);
        }

        public LocalAtmosphereSample SampleSnapshot(int index)
        {
            return new LocalAtmosphereSample
            {
                VelocityX = VelocityX.Snapshot[index],
                VelocityZ = VelocityZ.Snapshot[index],
                Pressure = Pressure.Snapshot[index],
                Temperature = Temperature.Snapshot[index],
                Moisture = RelativeHumidity.Snapshot[index],
                OxygenPercent = Oxygen.Snapshot[index],
                ObstacleMask = ObstacleMask[index]
            };
        }

        public float GetRelativeHumidity(int index)
        {
            return RelativeHumidity.Read[index];
        }

        public float RelativeHumidityToAbsoluteVapor(float temperatureCelsius, float relativeHumidity01, LocalAtmosphereSettings settings)
        {
            return CalculateVaporCapacity(temperatureCelsius, settings) * Clamp01(relativeHumidity01);
        }

        public float CalculateVaporCapacity(float temperatureCelsius, LocalAtmosphereSettings settings)
        {
            return AtmosphereThermodynamicKernel.VaporCapacity(temperatureCelsius, settings);
        }
    }
}
