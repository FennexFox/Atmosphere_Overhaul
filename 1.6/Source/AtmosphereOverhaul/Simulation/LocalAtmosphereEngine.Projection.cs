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
        private void Project(int iterations, float pressureAccelerationScale, LocalAtmosphereSettings settings)
        {
            foreach (var pump in nozzlePumps) pump.Rate = 0f;
            Array.Clear(Pressure.Read, 0, Pressure.Length);
            Array.Clear(Pressure.Write, 0, Pressure.Length);
            Array.Clear(divergence, 0, divergence.Length);

            float acceleration = pressureAccelerationScale;
            if (acceleration < 0f)
            {
                acceleration = 0f;
            }

            if (!TryBurstDivergence(1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    int rightIndex = Index(x + 1, z);
                    int leftIndex = Index(x - 1, z);
                    int upIndex = Index(x, z + 1);
                    int downIndex = Index(x, z - 1);

                    float faceRight = FaceOpenX[index];
                    float faceLeft = FaceOpenX[leftIndex];
                    float faceUp = FaceOpenZ[index];
                    float faceDown = FaceOpenZ[downIndex];

                    float right = VelocityX.Read[rightIndex] * faceRight;
                    float left = VelocityX.Read[leftIndex] * faceLeft;
                    float up = VelocityZ.Read[upIndex] * faceUp;
                    float down = VelocityZ.Read[downIndex] * faceDown;

                    divergence[index] = (-0.5f * (right - left + up - down) + externalDivergence[index]) * ObstacleMask[index];
                }
            });

            if (compressibleActive) SolveCompressible(iterations, acceleration, settings);
            else for (int iteration = 0; iteration < iterations; iteration++)
            {
                if (!TryBurstJacobi(1, Height - 1))
                Parallel.For(1, Height - 1, z =>
                {
                    for (int x = 1; x < Width - 1; x++)
                    {
                        int index = Index(x, z);
                        int rightIndex = Index(x + 1, z);
                        int leftIndex = Index(x - 1, z);
                        int upIndex = Index(x, z + 1);
                        int downIndex = Index(x, z - 1);

                        float mask = ObstacleMask[index];
                        if (mask <= 0f)
                        {
                            Pressure.Write[index] = 0f;
                            continue;
                        }

                        float faceRight = FaceOpenX[index];
                        float faceLeft = FaceOpenX[leftIndex];
                        float faceUp = FaceOpenZ[index];
                        float faceDown = FaceOpenZ[downIndex];
                        float neighborWeight = faceLeft + faceRight + faceDown + faceUp;
                        if (neighborWeight <= 0f)
                        {
                            Pressure.Write[index] = 0f;
                            continue;
                        }

                        Pressure.Write[index] = (
                            divergence[index] +
                            Pressure.Read[leftIndex] * faceLeft +
                            Pressure.Read[rightIndex] * faceRight +
                            Pressure.Read[downIndex] * faceDown +
                            Pressure.Read[upIndex] * faceUp) / neighborWeight;
                    }
                });

                SolveNozzlePressureEdges();
                if (skyPinCells.Count > 0) PinSkyPressure();
                Pressure.SwapReadWrite();
            }

            if (!TryBurstPressureGradient(acceleration, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    int rightIndex = Index(x + 1, z);
                    int leftIndex = Index(x - 1, z);
                    int upIndex = Index(x, z + 1);
                    int downIndex = Index(x, z - 1);
                    float mask = ObstacleMask[index];
                    if (mask <= 0f)
                    {
                        VelocityX.Write[index] = 0f;
                        VelocityZ.Write[index] = 0f;
                        continue;
                    }

                    float faceRight = FaceOpenX[index];
                    float faceLeft = FaceOpenX[leftIndex];
                    float faceUp = FaceOpenZ[index];
                    float faceDown = FaceOpenZ[downIndex];
                    float pressureCenter = Pressure.Read[index];
                    float gradientX = 0f;
                    float gradientZ = 0f;
                    float gradientXWeight = 0f;
                    float gradientZWeight = 0f;

                    if (faceRight > 0f)
                    {
                        gradientX += (Pressure.Read[rightIndex] - pressureCenter) * faceRight;
                        gradientXWeight += faceRight;
                    }

                    if (faceLeft > 0f)
                    {
                        gradientX += (pressureCenter - Pressure.Read[leftIndex]) * faceLeft;
                        gradientXWeight += faceLeft;
                    }

                    if (faceUp > 0f)
                    {
                        gradientZ += (Pressure.Read[upIndex] - pressureCenter) * faceUp;
                        gradientZWeight += faceUp;
                    }

                    if (faceDown > 0f)
                    {
                        gradientZ += (pressureCenter - Pressure.Read[downIndex]) * faceDown;
                        gradientZWeight += faceDown;
                    }

                    if (gradientXWeight > 0f)
                    {
                        gradientX /= gradientXWeight;
                    }

                    if (gradientZWeight > 0f)
                    {
                        gradientZ /= gradientZWeight;
                    }

                    VelocityX.Write[index] = (VelocityX.Read[index] - acceleration * gradientX) * mask;
                    VelocityZ.Write[index] = (VelocityZ.Read[index] - acceleration * gradientZ) * mask;
                }
            });

            VelocityX.SwapReadWrite();
            VelocityZ.SwapReadWrite();
            if (compressibleActive) CancelWallNormalOneSidedGradient(acceleration);
            if (compressibleActive) StoreCompressiblePressure(acceleration, settings);
            if (compressibleActive) EndChoke();
        }
    }
}
