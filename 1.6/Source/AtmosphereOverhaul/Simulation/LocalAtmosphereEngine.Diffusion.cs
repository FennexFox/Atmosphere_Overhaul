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
        private void DiffuseVelocity(float diffusion)
        {
            if (diffusion <= 0f)
            {
                return;
            }

            float clampedDiffusion = diffusion;
            if (clampedDiffusion > 0.24f)
            {
                clampedDiffusion = 0.24f;
            }

            float[] sourceX = VelocityX.Read;
            float[] sourceZ = VelocityZ.Read;
            float[] targetX = VelocityX.Write;
            float[] targetZ = VelocityZ.Write;

            if (!TryBurstVelocityDiffusion(sourceX, sourceZ, targetX, targetZ, clampedDiffusion, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    float mask = ObstacleMask[index];
                    if (mask <= 0f)
                    {
                        targetX[index] = 0f;
                        targetZ[index] = 0f;
                        continue;
                    }

                    int rightIndex = Index(x + 1, z);
                    int leftIndex = Index(x - 1, z);
                    int upIndex = Index(x, z + 1);
                    int downIndex = Index(x, z - 1);
                    float faceRight = FaceOpenX[index];
                    float faceLeft = FaceOpenX[leftIndex];
                    float faceUp = FaceOpenZ[index];
                    float faceDown = FaceOpenZ[downIndex];
                    float neighborWeight = faceLeft + faceRight + faceDown + faceUp;
                    if (neighborWeight <= 0f)
                    {
                        targetX[index] = sourceX[index];
                        targetZ[index] = sourceZ[index];
                        continue;
                    }

                    float neighborAverageX =
                        (sourceX[leftIndex] * faceLeft +
                        sourceX[rightIndex] * faceRight +
                        sourceX[downIndex] * faceDown +
                        sourceX[upIndex] * faceUp) / neighborWeight;
                    float neighborAverageZ =
                        (sourceZ[leftIndex] * faceLeft +
                        sourceZ[rightIndex] * faceRight +
                        sourceZ[downIndex] * faceDown +
                        sourceZ[upIndex] * faceUp) / neighborWeight;

                    targetX[index] = (sourceX[index] + (neighborAverageX - sourceX[index]) * clampedDiffusion) * mask;
                    targetZ[index] = (sourceZ[index] + (neighborAverageZ - sourceZ[index]) * clampedDiffusion) * mask;
                }
            });

            VelocityX.SwapReadWrite();
            VelocityZ.SwapReadWrite();
        }

        private void DiffuseScalar(AtmosphereField field, float diffusion, int iterations)
        {
            if (diffusion <= 0f || iterations <= 0)
            {
                return;
            }

            float clampedDiffusion = diffusion;
            if (clampedDiffusion > 0.24f)
            {
                clampedDiffusion = 0.24f;
            }

            for (int iteration = 0; iteration < iterations; iteration++)
            {
                if (!TryBurstScalarDiffusion(clampedDiffusion, field, 1, Height - 1))
                Parallel.For(1, Height - 1, z =>
                {
                    for (int x = 1; x < Width - 1; x++)
                    {
                        int index = Index(x, z);
                        float mask = ObstacleMask[index];
                        if (mask <= 0f)
                        {
                            field.Write[index] = field.Read[index];
                            continue;
                        }

                        int rightIndex = Index(x + 1, z);
                        int leftIndex = Index(x - 1, z);
                        int upIndex = Index(x, z + 1);
                        int downIndex = Index(x, z - 1);
                        float current = field.Read[index];

                        float faceFlux =
                            (field.Read[leftIndex] - current) * ObstacleMask[leftIndex] +
                            (field.Read[rightIndex] - current) * ObstacleMask[rightIndex] +
                            (field.Read[downIndex] - current) * ObstacleMask[downIndex] +
                            (field.Read[upIndex] - current) * ObstacleMask[upIndex];
                        field.Write[index] = current + faceFlux * mask * clampedDiffusion * 0.25f;
                    }
                });

                field.SwapReadWrite();
            }
        }
    }
}
