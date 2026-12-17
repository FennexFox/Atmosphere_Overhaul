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
        private readonly float[] divergence;
        private readonly float[] externalDivergence;

        private readonly float[] localRainfall;
        private AtmosphereField explosionPressureResidue;
        private bool explosionPressureResidueActive;

        public LocalAtmosphereEngine(int width, int height)
        {
            if (width < 3)
            {
                throw new ArgumentOutOfRangeException("width");
            }

            if (height < 3)
            {
                throw new ArgumentOutOfRangeException("height");
            }

            Width = width;
            Height = height;
            Size = width * height;

            VelocityX = new AtmosphereField(Size);
            VelocityZ = new AtmosphereField(Size);
            Pressure = new AtmosphereField(Size);
            Temperature = new AtmosphereField(Size);
            Moisture = new AtmosphereField(Size);
            Mist = new AtmosphereField(Size);
            RelativeHumidity = new AtmosphereField(Size);
            Oxygen = new ByteAtmosphereField(Size, (byte)LocalAtmosphereSettings.DefaultOxygenPercent);
            ObstacleMask = new float[Size];
            RoofMask = new float[Size];
            SealedPressurePa = new float[Size];
            PressureOddityPa = new float[Size];
            WaterMask = new float[Size];
            DampingMask = new float[Size];
            FaceOpenX = new float[Size];
            FaceOpenZ = new float[Size];
            divergence = new float[Size];
            externalDivergence = new float[Size];
            localRainfall = new float[Size];

            GroundTemperature = new float[Size];
            GroundTemperatureSnapshot = new float[Size];
            GroundAlbedo = new float[Size];
            GroundThermalRate = new float[Size];
            GroundMinTemp = new float[Size];
            GroundMaxTemp = new float[Size];
            RoofAlbedo = new float[Size];
            RoofThermalRate = new float[Size];
            CanopyShade = new float[Size];
            TranspirationRate = new float[Size];

            for (int index = 0; index < Size; index++)
            {
                ObstacleMask[index] = 1f;
                RoofMask[index] = 0f;
                WaterMask[index] = 0f;
                DampingMask[index] = 1f;
                FaceOpenX[index] = 1f;
                FaceOpenZ[index] = 1f;
                RelativeHumidity.Read[index] = 0f;
                RelativeHumidity.Write[index] = 0f;
                RelativeHumidity.Snapshot[index] = 0f;
                GroundTemperature[index] = 21f;
                GroundAlbedo[index] = GroundMaterialTable.DefaultGroundAlbedo;
                GroundThermalRate[index] = GroundMaterialTable.DefaultGroundThermalRate;
                GroundMinTemp[index] = GroundMaterialTable.NoLowerBound;
                GroundMaxTemp[index] = GroundMaterialTable.NoUpperBound;
                RoofAlbedo[index] = 0f;
                RoofThermalRate[index] = 0f;
                CanopyShade[index] = 0f;
                TranspirationRate[index] = 0f;
            }
        }

        public int Width { get; private set; }

        public int Height { get; private set; }

        public int Size { get; private set; }

        public AtmosphereField VelocityX { get; private set; }

        public AtmosphereField VelocityZ { get; private set; }

        public AtmosphereField Pressure { get; private set; }

        public AtmosphereField Temperature { get; private set; }

        public AtmosphereField Moisture { get; private set; }

        public AtmosphereField Mist { get; private set; }

        public AtmosphereField RelativeHumidity { get; private set; }

        public ByteAtmosphereField Oxygen { get; private set; }

        public float[] ObstacleMask { get; private set; }

        public float[] RoofMask { get; private set; }

        public float[] WaterMask { get; private set; }

        public float[] DampingMask { get; private set; }

        public float[] FaceOpenX { get; private set; }

        public float[] FaceOpenZ { get; private set; }

                public float[] GroundTemperature { get; private set; }

        public float[] GroundTemperatureSnapshot { get; private set; }

        public float[] GroundAlbedo { get; private set; }

        public float[] GroundThermalRate { get; private set; }

                public float[] GroundMinTemp { get; private set; }

                public float[] GroundMaxTemp { get; private set; }

        public float[] RoofAlbedo { get; private set; }

        public float[] RoofThermalRate { get; private set; }

                public float[] CanopyShade { get; private set; }

                public float[] TranspirationRate { get; private set; }

        public float[] VelocityXSnapshot
        {
            get { return VelocityX.Snapshot; }
        }

        public float[] VelocityZSnapshot
        {
            get { return VelocityZ.Snapshot; }
        }

        public float[] PressureSnapshot
        {
            get { return Pressure.Snapshot; }
        }

        public float[] MoistureSnapshot
        {
            get { return RelativeHumidity.Snapshot; }
        }

        public float[] AbsoluteVaporSnapshot
        {
            get { return Moisture.Snapshot; }
        }

        public float[] MistSnapshot
        {
            get { return Mist.Snapshot; }
        }

        public byte[] OxygenSnapshot { get { return Oxygen.Snapshot; } }

        public float GetExplosionPressureResidue(int index)
        { return explosionPressureResidue != null && (uint)index < (uint)Size ? explosionPressureResidue.Read[index] : 0f; }

        public void SetExplosionPressureResidue(int index, float value)
        {
            if ((uint)index >= (uint)Size) return;
            if (explosionPressureResidue == null) explosionPressureResidue = new AtmosphereField(Size);
            explosionPressureResidue.Read[index] = value;
            if (Mathf.Abs(value) >= 0.001f) explosionPressureResidueActive = true;
        }

        public float[] LocalRainfall
        {

            get { return localRainfall; }
        }

        public void Tick(LocalAtmosphereSettings settings)
        {
                if (settings == null)
                {
                    throw new ArgumentNullException("settings");
                }

                AdvanceProvisional(settings);
                ProjectAndFinalize(settings);
        }

                public void AdvanceProvisional(LocalAtmosphereSettings settings)
        {
            if (settings == null) throw new ArgumentNullException("settings");
            UpdatePressureMode(settings);
            DiffuseVelocity(settings.VelocityDiffusion);
            AdvectVelocity(settings.TimeStep, settings.AmbientWindSpeed,
                settings.AmbientWindNorthSpeed, settings.AmbientWindNudgeFraction);
            ApplyCoriolis(settings.CoriolisParameter, settings.TimeStep);
            if (explosionPressureResidueActive)
            {
                DiffuseExplosionPressureResidueConservative(
                    settings.ExplosionPressureResidueDiffusion);
                DampExplosionPressureResidue(
                    settings.ExplosionPressureResidueDamping,
                    settings.ExplosionUnroofedResidueDecay);
            }

            BeginScalarConservation();
            LimitScalarTraceToWalls(settings.TimeStep);
            AdvectScalar(Temperature, settings.TimeStep);
            AdvectScalar(Moisture, settings.TimeStep);
            AdvectScalar(Mist, settings.TimeStep);
            AdvectOxygen(settings.TimeStep, settings.OxygenPercent, settings.OutdoorOxygenRelaxation);
            RestoreWindAfterScalarTransport();
            EndScalarConservation(settings);
            DiffuseScalar(Temperature, settings.TemperatureDiffusion, settings.ScalarDiffusionIterations);
            DiffuseScalar(Moisture, settings.MoistureDiffusion, settings.ScalarDiffusionIterations);
            DiffuseOxygen(settings.GasDiffusion, settings.GasDiffusionIterations, settings.OxygenPercent);
            BeginPhaseChangeCapture();
            UpdateHumidityAndThermodynamics(settings);
            ClampThermodynamicFields(settings);
            EndPhaseChangeCapture();
        }


        public void ProjectAndFinalize(LocalAtmosphereSettings settings)
        {
            if (settings == null) throw new ArgumentNullException("settings");
                long projectionStart = Stopwatch.GetTimestamp();
                RefreshSealedRoomsIfNeeded();
                AddPressureOdditySources(settings);
                if (compressibleActive) AddThermalExpansionSources(settings);
                if (compressibleActive) AddWallLeakSources(settings);
                Project(settings.PressureIterations, settings.PressureAccelerationScale, settings);
                Interlocked.Add(ref projectionStopwatchTicks, Stopwatch.GetTimestamp() - projectionStart);
            DampVelocity(settings.VelocityDamping);
            ApplyOpenBoundarySponge(settings);
            EnforceBoundaries(settings);
            ApplyThermodynamicPressureBaseline(settings);
            ApplyExplosionPressureResidue(settings.ExplosionPressureResidueWindResponse);
            EnforceBoundaries(settings);
            ClampVelocityMagnitude(settings.MaxWindSpeed);
            ClampVentVelocities();
            if (compressibleActive) ImprintChokedJets(settings.MaxWindSpeed);
            ApplyPressureOddityRealized(settings);
        }

        private long projectionStopwatchTicks;

        public long ConsumeProjectionStopwatchTicks()
        {
            return Interlocked.Exchange(ref projectionStopwatchTicks, 0L);
        }

        private static byte QuantizeOxygen(float value)
        {
            return ClampOxygenPercent(Mathf.RoundToInt(value));
        }

        private static byte ClampOxygenPercent(int value)
        {
            if (value < 0) return 0;
            if (value > 100) return 100;
            return (byte)value;
        }

        private int Index(int x, int z)
        {
            return z * Width + x;
        }

        private static float Clamp01(float value)
        {
            if (value < 0f)
            {
                return 0f;
            }

            if (value > 1f)
            {
                return 1f;
            }

            return value;
        }

        private static float ClampNonNegative(float value)
        {
            return value < 0f ? 0f : value;
        }

        private static float ClampTemperature(float value)
        {
            return ClampTemperature(value, null);
        }

        private static float ClampTemperature(float value, LocalAtmosphereSettings settings)
        {
            float minimumTemperature = settings != null ? settings.MinimumTemperatureCelsius : LocalAtmosphereSettings.Default.MinimumTemperatureCelsius;
            if (value < minimumTemperature)
            {
                return minimumTemperature;
            }

            return value;
        }

        private static float ApplyLatentHeatWithBudget(float currentTemperature, float requestedDelta, ref float remainingBudget, LocalAtmosphereSettings settings)
        {
            if (requestedDelta == 0f || remainingBudget <= 0f)
            {
                return currentTemperature;
            }

            float appliedMagnitude = Mathf.Min(Mathf.Abs(requestedDelta), remainingBudget);
            if (appliedMagnitude <= 0f)
            {
                return currentTemperature;
            }

            remainingBudget -= appliedMagnitude;
            return ClampTemperature(currentTemperature + Mathf.Sign(requestedDelta) * appliedMagnitude, settings);
        }

        private static float ClampHumidityModelTemperature(float value, LocalAtmosphereSettings settings)
        {
            float clampedValue = ClampTemperature(value);
            float maxTemperature = settings != null ? settings.MaxHumidityModelTemperatureCelsius : LocalAtmosphereSettings.Default.MaxHumidityModelTemperatureCelsius;
            if (maxTemperature < -50f)
            {
                maxTemperature = -50f;
            }

            if (clampedValue > maxTemperature)
            {
                clampedValue = maxTemperature;
            }

            return clampedValue;
        }

        private static float ClampWindSpeed(float value, float maxWindSpeed)
        {
            if (maxWindSpeed <= 0f)
            {
                return 0f;
            }

            if (value > maxWindSpeed)
            {
                return maxWindSpeed;
            }

            if (value < -maxWindSpeed)
            {
                return -maxWindSpeed;
            }

            return value;
        }

                private void CompressibleSetupPass(float[] vx, float[] vz, float[] alpha, float[] beta, float[] pn,
            float[] rhs, float[] stored, float alphaBase, float sky, float toSolver, float h)
        {
            if (!TryBurstCompressibleSetup(vx, vz, alpha, beta, pn, rhs, stored, alphaBase, sky, toSolver, h, 0, Height))
            Parallel.For(0, Height, z =>
            {
                for (int x = 0; x < Width; x++)
                {
                    int i = z * Width + x;
                    if (ObstacleMask[i] <= 0f || x == 0 || z == 0 || x == Width - 1 || z == Height - 1)
                    {
                        alpha[i] = 0f; beta[i] = 0f; pn[i] = 0f; rhs[i] = 0f;
                        continue;
                    }
                    alpha[i] = alphaBase;
                    beta[i] = RoofMask[i] <= 0.5f ? sky : 0f;
                    pn[i] = stored[i] * toSolver;
                    float outflow =
                        0.5f * (vx[i] + vx[i + 1]) * FaceOpenX[i] - 0.5f * (vx[i - 1] + vx[i]) * FaceOpenX[i - 1]
                        + 0.5f * (vz[i] + vz[i + Width]) * FaceOpenZ[i] - 0.5f * (vz[i - Width] + vz[i]) * FaceOpenZ[i - Width];
                    rhs[i] = (externalDivergence[i] * ObstacleMask[i] - outflow) / h;
                }
            });
        }

                private void CompressibleSweepPass(float[] read, float[] write, float[] alpha, float[] beta, float[] pn, float[] rhs)
        {
            if (!TryBurstCompressibleSweep(read, write, alpha, beta, pn, rhs, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int i = z * Width + x;
                    if (ObstacleMask[i] <= 0f) { write[i] = 0f; continue; }
                    float fl = FaceOpenX[i - 1], fr = FaceOpenX[i], fd = FaceOpenZ[i - Width], fu = FaceOpenZ[i];
                    float diag = fl + fr + fd + fu + alpha[i] + beta[i];
                    if (diag <= 0f) { write[i] = 0f; continue; }
                    write[i] = (rhs[i] + alpha[i] * pn[i] + read[i - 1] * fl + read[i + 1] * fr
                        + read[i - Width] * fd + read[i + Width] * fu) / diag;
                }
            });
        }

                private void CompressibleSorPass(float[] p, float[] alpha, float[] beta, float[] pn, float[] rhs, float[] omegaMap, float[] rowDelta, int color)
        {
            if (!TryBurstCompressibleSor(p, alpha, beta, pn, rhs, omegaMap, rowDelta, color, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                float rowMax = rowDelta[z];
                for (int x = ((1 + z) & 1) == color ? 1 : 2; x < Width - 1; x += 2)
                {
                    int i = z * Width + x;
                    if (ObstacleMask[i] <= 0f) { p[i] = 0f; continue; }
                    float fl = FaceOpenX[i - 1], fr = FaceOpenX[i], fd = FaceOpenZ[i - Width], fu = FaceOpenZ[i];
                    float diag = fl + fr + fd + fu + alpha[i] + beta[i];
                    if (diag <= 0f) { p[i] = 0f; continue; }
                    float gaussSeidel = (rhs[i] + alpha[i] * pn[i] + p[i - 1] * fl + p[i + 1] * fr
                        + p[i - Width] * fd + p[i + Width] * fu) / diag;
                    float change = omegaMap[i] * (gaussSeidel - p[i]);
                    p[i] = p[i] + change;
                    float magnitude = change < 0f ? -change : change;
                    if (magnitude > rowMax) rowMax = magnitude;
                }
                rowDelta[z] = rowMax;
            });
        }

                private void CompressiblePackedSorPass(float[] p, float[] rec, int color)
        {
            if (!TryBurstCompressiblePackedSor(p, rec, color, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = ((1 + z) & 1) == color ? 1 : 2; x < Width - 1; x += 2)
                {
                    int i = z * Width + x;
                    int r = i * 6;
                    p[i] = rec[r + 5] * p[i] + rec[r + 4] + rec[r] * p[i - 1] + rec[r + 1] * p[i + 1] + rec[r + 2] * p[i - Width] + rec[r + 3] * p[i + Width];
                }
            });
        }
    }
}
