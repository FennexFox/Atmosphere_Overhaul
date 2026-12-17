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
        private void AdvectOxygen(float dt, int ambientPercent, float outdoorRelaxation)
        {
            byte ambient = ClampOxygenPercent(ambientPercent);
            float relaxation = Mathf.Clamp01(outdoorRelaxation);
            byte[] source = Oxygen.Read;
            byte[] target = Oxygen.Write;
            float[] velocityX = VelocityX.Read;
            float[] velocityZ = VelocityZ.Read;

            if (!TryBurstOxygenAdvection(velocityX, velocityZ, source, target, ambient, relaxation, dt, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    if (ObstacleMask[index] <= 0f)
                    {
                        target[index] = ambient;
                        continue;
                    }

                    TraceBackward(x, z, velocityX[index], velocityZ[index], dt,
                        out float pastX, out float pastZ);
                    float value = BilinearSampleOxygen(source, pastX, pastZ, source[index]);
                    if (RoofMask[index] <= 0.5f && relaxation > 0f)
                    {
                        value += (ambient - value) * relaxation;
                        byte relaxed = QuantizeOxygen(value);

                        if (relaxed == source[index] && relaxed != ambient)
                            relaxed = (byte)(relaxed < ambient ? relaxed + 1 : relaxed - 1);
                        target[index] = relaxed;
                    }
                    else target[index] = QuantizeOxygen(value);
                }
            });

            Oxygen.SwapReadWrite();
            SetOxygenBorder(ambient);
            DropMovedOxygenResidual();
        }

        private float[] oxygenResidual, oxygenResidualWrite;

                private void SetOxygenBorder(byte ambient)
        {
            byte[] field = Oxygen.Read;
            for (int x = 0; x < Width; x++) { field[Index(x, 0)] = ambient; field[Index(x, Height - 1)] = ambient; }
            for (int z = 0; z < Height; z++) { field[Index(0, z)] = ambient; field[Index(Width - 1, z)] = ambient; }
        }

        private void DiffuseOxygen(float diffusion, int iterations, int ambientPercent)
        {
            float rate = Mathf.Clamp(diffusion, 0f, 0.24f);
            if (rate <= 0f || iterations <= 0) return;

            EnsureOxygenResiduals();
            for (int iteration = 0; iteration < iterations; iteration++)
            {
                byte[] source = Oxygen.Read;
                byte[] target = Oxygen.Write;
                float[] res = oxygenResidual, resOut = oxygenResidualWrite;

                if (!TryBurstOxygenDiffusion(source, target, res, resOut, rate, 1, Height - 1))
                Parallel.For(1, Height - 1, z =>
                {
                    for (int x = 1; x < Width - 1; x++)
                    {
                        int i = Index(x, z);
                        if (ObstacleMask[i] <= 0f)
                        {
                            target[i] = source[i];
                            resOut[i] = 0f;
                            continue;
                        }

                        float center = source[i] + res[i];
                        float flux =
                            (source[i + 1] + res[i + 1] - center) * FaceOpenX[i] +
                            (source[i - 1] + res[i - 1] - center) * FaceOpenX[i - 1] +
                            (source[i + Width] + res[i + Width] - center) * FaceOpenZ[i] +
                            (source[i - Width] + res[i - Width] - center) * FaceOpenZ[i - Width];
                        float value = Mathf.Clamp(center + rate * flux, 0f, 100f);
                        byte whole = QuantizeOxygen(value);
                        target[i] = whole;
                        resOut[i] = value - whole;
                    }
                });
                Oxygen.SwapReadWrite();
                SetOxygenBorder(ClampOxygenPercent(ambientPercent));
                oxygenResidualWrite = res;
                oxygenResidual = resOut;
            }
        }

        private float BilinearSampleOxygen(byte[] source, float x, float z, byte fallback)
        {
            int x0 = (int)x;
            int x1 = x0 + 1;
            int z0 = (int)z;
            int z1 = z0 + 1;
            float sx = x - x0;
            float sz = z - z0;
            int i00 = Index(x0, z0);
            int i01 = Index(x0, z1);
            int i10 = Index(x1, z0);
            int i11 = Index(x1, z1);
            float w00 = (1f - sx) * (1f - sz) * ObstacleMask[i00];
            float w01 = (1f - sx) * sz * ObstacleMask[i01];
            float w10 = sx * (1f - sz) * ObstacleMask[i10];
            float w11 = sx * sz * ObstacleMask[i11];
            float total = w00 + w01 + w10 + w11;
            if (total <= 0.0001f) return fallback;
            return (source[i00] * w00 + source[i01] * w01
                + source[i10] * w10 + source[i11] * w11) / total;
        }

        public byte GetOxygenPercent(int index)
        {
            return Oxygen.Read[index];
        }

        public void SetOxygenPercent(int index, float percent)
        {
            byte value = QuantizeOxygen(percent);
            Oxygen.Read[index] = value;
            Oxygen.Write[index] = value;
            Oxygen.Snapshot[index] = value;
        }

        public void AddOxygenPercent(int index, float deltaPercent)
        {
            EnsureOxygenResiduals();
            StoreOxygenPercent(index, Oxygen.Read[index] + oxygenResidual[index] + deltaPercent);
        }

#if RW17
        internal void MixOxygenPercent(int index, float concentration, float fraction)
        {
            EnsureOxygenResiduals();
            float current = Oxygen.Read[index] + oxygenResidual[index];
            StoreOxygenPercent(index, fraction == 1f ? concentration : current + (concentration - current) * fraction);
        }
#endif

        internal void EnsureOxygenResiduals()
        {
            if (oxygenResidual == null || oxygenResidual.Length != Size)
            {
                var live = new float[Size];
                oxygenResidualWrite = new float[Size];
                oxygenResidual = live;
            }
        }

        private void StoreOxygenPercent(int index, float percent)
        {
            float value = Mathf.Clamp(percent, 0f, 100f);
            byte whole = QuantizeOxygen(value);
            Oxygen.Read[index] = whole;
            oxygenResidual[index] = value - whole;
        }
    }
}
