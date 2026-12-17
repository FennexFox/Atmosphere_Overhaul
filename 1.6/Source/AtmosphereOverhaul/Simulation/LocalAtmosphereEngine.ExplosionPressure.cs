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
        private void DampExplosionPressureResidue(float damping, float unroofedDecay)
        {
            if (!explosionPressureResidueActive || explosionPressureResidue == null) return;
            float retained = 1f - Mathf.Clamp01(damping);
            float unroofedRetained = 1f - Mathf.Clamp01(unroofedDecay);
            bool any = false;
            float[] field = explosionPressureResidue.Read;
            for (int i = 0; i < Size; i++)
            {
                if (ObstacleMask[i] <= 0f)
                {
                    field[i] = 0f;
                    continue;
                }

                float value = RoofMask[i] <= 0.5f ? field[i] * retained * unroofedRetained : field[i];
                if (Mathf.Abs(value) < 0.001f) value = 0f;
                else any = true;
                field[i] = value;
            }
            explosionPressureResidueActive = any;
        }

        private void DiffuseExplosionPressureResidueConservative(float diffusion)
        {
            if (explosionPressureResidue == null) return;
            float rate = Mathf.Clamp(diffusion, 0f, 0.24f);
            if (rate <= 0f) return;
            float[] read = explosionPressureResidue.Read;
            float[] write = explosionPressureResidue.Write;
            Array.Copy(read, write, Size);
            if (!TryBurstResidueDiffusion(read, write, rate, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int i = Index(x, z);
                    if (ObstacleMask[i] <= 0f) { write[i] = 0f; continue; }
                    float center = read[i];
                    float flux = 0f;

                    if (x < Width - 2) flux += (read[i + 1] - center) * FaceOpenX[i];
                    if (x > 1) flux += (read[i - 1] - center) * FaceOpenX[i - 1];
                    if (z < Height - 2) flux += (read[i + Width] - center) * FaceOpenZ[i];
                    if (z > 1) flux += (read[i - Width] - center) * FaceOpenZ[i - Width];
                    write[i] = center + rate * flux;
                }
            });
            explosionPressureResidue.SwapReadWrite();
        }

        private void ApplyExplosionPressureResidue(float windResponse)
        {
            if (!explosionPressureResidueActive || explosionPressureResidue == null) return;
            float[] residue = explosionPressureResidue.Read;
            float response = Mathf.Max(0f, windResponse);
            for (int z = 1; z < Height - 1; z++)
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int i = Index(x, z);
                    if (ObstacleMask[i] <= 0f) continue;
                    int left = i - 1;
                    int right = i + 1;
                    int down = i - Width;
                    int up = i + Width;
                    float center = residue[i];
                    Pressure.Read[i] += center;
                    if (response <= 0f) continue;

                    float gx = 0.5f * ((residue[right] - center) * FaceOpenX[i]
                        + (center - residue[left]) * FaceOpenX[left]);
                    float gz = 0.5f * ((residue[up] - center) * FaceOpenZ[i]
                        + (center - residue[down]) * FaceOpenZ[down]);
                    VelocityX.Read[i] -= response * gx;
                    VelocityZ.Read[i] -= response * gz;
                }
            }
        }
    }
}
