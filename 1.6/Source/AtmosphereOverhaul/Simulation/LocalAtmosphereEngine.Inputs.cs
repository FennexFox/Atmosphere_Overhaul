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
        public void ApplyTemperatureDeltas(float[] deltas)
        {
            ApplyTemperatureDeltas(deltas, 1f);
        }

        public void ApplyTemperatureDeltas(float[] deltas, float scale)
        {
            if (deltas == null || scale == 0f)
            {
                return;
            }

            int length = deltas.Length < Size ? deltas.Length : Size;
            for (int index = 0; index < length; index++)
            {
                if (deltas[index] != 0f && ObstacleMask[index] > 0f)
                {
                    if (compressibleActive && RoofMask[index] > 0.5f) NoteThermalExpansion(index, deltas[index] * scale);
                    AddTemperatureDelta(index, deltas[index] * scale);
                }
            }
        }

                public void ApplyGroundEnergy(float[] tempDeltas, float[] moistureDeltas, LocalAtmosphereSettings s, float sunPowerEffective)
        {
            if (tempDeltas == null || s == null)
            {
                return;
            }

            if (s.EnableGroundHeating <= 0f)
            {
                return;
            }

            float dt = s.TimeStep;
            if (dt <= 0f)
            {
                return;
            }

            int length = tempDeltas.Length < Size ? tempDeltas.Length : Size;
            if (moistureDeltas != null && moistureDeltas.Length < length)
            {
                length = moistureDeltas.Length;
            }
            float[] obstacle = ObstacleMask;
            float[] roofMask = RoofMask;
            float[] groundT = GroundTemperature;
            float[] groundA = GroundAlbedo;
            float[] groundK = GroundThermalRate;
            float[] groundMin = GroundMinTemp;
            float[] groundMax = GroundMaxTemp;
            float[] roofA = RoofAlbedo;
            float[] roofK = RoofThermalRate;
            float[] canopy = CanopyShade;
            float[] airT = Temperature.Read;

            float maxSun = s.MaxSolarPower;
            float transpActivity = (maxSun > 0f) ? (sunPowerEffective / maxSun) : 0f;
            if (transpActivity < 0f) transpActivity = 0f;
            if (transpActivity > 1f) transpActivity = 1f;
            bool doEvap = moistureDeltas != null && transpActivity > 0f;
            float[] transp = TranspirationRate;

            if (!TryBurstGroundEnergy(obstacle, roofMask, groundT, groundA, groundK, groundMin, groundMax, roofA, roofK, canopy, airT, transp, tempDeltas, moistureDeltas, sunPowerEffective, doEvap, s, 0, length))
            Parallel.For(0, length, i =>
            {
                if (obstacle[i] <= 0f)
                {
                    return;
                }

                bool isRoofed = roofMask[i] > 0.5f;

                AtmosphereGroundEnergyKernel.Result energy = AtmosphereGroundEnergyKernel.Advance(
                    groundT[i], airT[i], isRoofed, groundA[i], groundK[i],
                    groundMin[i], groundMax[i], roofA[i], roofK[i], canopy[i],
                    doEvap ? transp[i] : 0f, s, sunPowerEffective);

                groundT[i] = energy.GroundTemperature;
                tempDeltas[i] += energy.AirTemperatureDelta;
                if (moistureDeltas != null) moistureDeltas[i] += energy.MoistureDelta;
            });
        }

                public void SeedGroundTemperatureUniform(float temperatureCelsius)
        {
            if (GroundTemperature == null)
            {
                return;
            }

            for (int i = 0; i < GroundTemperature.Length; i++)
            {
                float v = temperatureCelsius;

                float gMin = GroundMinTemp != null ? GroundMinTemp[i] : GroundMaterialTable.NoLowerBound;
                float gMax = GroundMaxTemp != null ? GroundMaxTemp[i] : GroundMaterialTable.NoUpperBound;
                if (v < gMin) v = gMin;
                else if (v > gMax) v = gMax;
                GroundTemperature[i] = v;
            }
        }

        public void ApplyMoistureDeltas(float[] deltas)
        {
            ApplyMoistureDeltas(deltas, 1f);
        }

        public void ApplyMoistureDeltas(float[] deltas, float scale)
        {
            if (deltas == null || scale == 0f)
            {
                return;
            }

            int length = deltas.Length < Size ? deltas.Length : Size;
            for (int index = 0; index < length; index++)
            {
                if (deltas[index] != 0f && ObstacleMask[index] > 0f)
                {

                    if (compressibleActive && RoofMask[index] > 0.5f) NoteVaporVolume(index, deltas[index] * scale);
                    AddMoistureDelta(index, deltas[index] * scale);
                }
            }
        }

        public void ApplyDivergenceDeltas(float[] deltas)
        {
            ApplyDivergenceDeltas(deltas, 1f);
        }

        public void ApplyDivergenceDeltas(float[] deltas, float scale)
        {
            Array.Clear(externalDivergence, 0, externalDivergence.Length);
            if (deltas == null || scale == 0f)
            {
                return;
            }

            int length = deltas.Length < Size ? deltas.Length : Size;
            for (int index = 0; index < length; index++)
            {
                if (ObstacleMask[index] > 0f)
                {
                    externalDivergence[index] = deltas[index] * scale;
                }
            }
        }

        public void AddExplosionPressureResidue(
            float[] deltas,
            float maxOverpressureKPa,
            float maxRarefactionKPa)
        {
            if (deltas == null) return;
            if (compressibleActive)
            {

                float toPa = AtmosphereColorUtility.CurrentSolverPressureToPascals();
                int n = Math.Min(Size, deltas.Length);
                for (int i = 0; i < n; i++)
                    if (deltas[i] != 0f) AddStoredPressurePa(i, deltas[i] * toPa);
                return;
            }
            if (explosionPressureResidue == null) explosionPressureResidue = new AtmosphereField(Size);
            int length = Math.Min(Size, deltas.Length);
            float maxPositive = 0f;
            float minNegative = 0f;
            for (int i = 0; i < length; i++)
            {
                float value = deltas[i];
                if (ObstacleMask[i] <= 0f) continue;
                if (Mathf.Abs(value) > 0.000001f)
                {
                    explosionPressureResidue.Read[i] += value;
                    explosionPressureResidueActive = true;
                }
                float accumulated = explosionPressureResidue.Read[i];
                if (accumulated > maxPositive) maxPositive = accumulated;
                if (accumulated < minNegative) minNegative = accumulated;
            }

            float positiveCap = Mathf.Max(0.01f, maxOverpressureKPa);
            float negativeCap = Mathf.Clamp(maxRarefactionKPa, 0.01f, 99f);
            float scale = 1f;
            if (maxPositive > positiveCap) scale = positiveCap / maxPositive;
            if (minNegative < -negativeCap)
                scale = Mathf.Min(scale, negativeCap / -minNegative);
            if (scale < 1f)
            {

                for (int i = 0; i < Size; i++) explosionPressureResidue.Read[i] *= scale;
            }
        }

                public void ApplyVelocityDeltasAfterSolver(float[] deltaX, float[] deltaZ, float maxSpeed)
        {
            if (deltaX == null && deltaZ == null) return;
            float cap = Mathf.Max(0f, maxSpeed);
            for (int i = 0; i < Size; i++)
            {
                if (ObstacleMask[i] <= 0f) continue;
                float vx = VelocityX.Read[i] + (deltaX != null && i < deltaX.Length ? deltaX[i] : 0f);
                float vz = VelocityZ.Read[i] + (deltaZ != null && i < deltaZ.Length ? deltaZ[i] : 0f);
                float speedSq = vx * vx + vz * vz;
                if (cap > 0f && speedSq > cap * cap)
                {
                    float scale = cap / Mathf.Sqrt(speedSq);
                    vx *= scale;
                    vz *= scale;
                }
                VelocityX.Read[i] = vx;
                VelocityZ.Read[i] = vz;
            }
        }
    }
}
