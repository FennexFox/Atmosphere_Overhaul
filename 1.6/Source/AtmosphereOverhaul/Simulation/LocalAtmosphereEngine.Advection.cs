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
        private void AdvectVelocity(float dt, float ambientWindEast, float ambientWindNorth,
            float ambientNudgeFraction)
        {
            float[] sourceX = VelocityX.Read;
            float[] sourceZ = VelocityZ.Read;
            float[] targetX = VelocityX.Write;
            float[] targetZ = VelocityZ.Write;

            ambientNudgeFraction = Mathf.Clamp01(ambientNudgeFraction);

            if (!TryBurstVelocityAdvection(sourceX, sourceZ, targetX, targetZ, dt, ambientWindEast, ambientWindNorth, ambientNudgeFraction, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    float mask = ObstacleMask[index];
                    TraceBackwardUnbounded(x, z, sourceX[index], sourceZ[index], dt, out float pastX, out float pastZ);
                    float advX = SampleVelocityXWithOpenBoundary(sourceX, pastX, pastZ, ambientWindEast);
                    float advZ = SampleVelocityZWithOpenBoundary(sourceZ, pastX, pastZ);

                    if ((ambientWindEast != 0f || ambientWindNorth != 0f) && RoofMask[index] <= 0.5f)
                    {
                        advX += (ambientWindEast - advX) * ambientNudgeFraction;
                        advZ += (ambientWindNorth - advZ) * ambientNudgeFraction;
                    }
                    targetX[index] = advX * mask;
                    targetZ[index] = advZ * mask;
                }
            });

            VelocityX.SwapReadWrite();
            VelocityZ.SwapReadWrite();
        }

        private void AdvectScalar(AtmosphereField field, float dt)
        {
            float[] velocityX = VelocityX.Read;
            float[] velocityZ = VelocityZ.Read;
            float[] source = field.Read;
            float[] target = field.Write;

            if (!TryBurstScalarAdvection(velocityX, velocityZ, source, target, dt, 1, Height - 1))
            Parallel.For(1, Height - 1, z =>
            {
                for (int x = 1; x < Width - 1; x++)
                {
                    int index = Index(x, z);
                    if (ObstacleMask[index] <= 0f)
                    {
                        target[index] = source[index];
                        continue;
                    }

                    TraceBackward(x, z, velocityX[index], velocityZ[index], dt, out float pastX, out float pastZ);
                    target[index] = BilinearSampleOpenAir(source, pastX, pastZ, source[index]);
                }
            });

            field.SwapReadWrite();
        }
    }
}
