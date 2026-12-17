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
        private void TraceBackward(int x, int z, float velocityX, float velocityZ, float dt, out float pastX, out float pastZ)
        {
            pastX = x - dt * velocityX;
            pastZ = z - dt * velocityZ;

            if (pastX < 0.5f)
            {
                pastX = 0.5f;
            }
            else if (pastX > Width - 1.5f)
            {
                pastX = Width - 1.5f;
            }

            if (pastZ < 0.5f)
            {
                pastZ = 0.5f;
            }
            else if (pastZ > Height - 1.5f)
            {
                pastZ = Height - 1.5f;
            }
        }

        private static void TraceBackwardUnbounded(int x, int z, float velocityX, float velocityZ, float dt, out float pastX, out float pastZ)
        {
            pastX = x - dt * velocityX;
            pastZ = z - dt * velocityZ;
        }

        private float BilinearSample(float[] source, float x, float z)
        {
            int x0 = (int)x;
            int x1 = x0 + 1;
            int z0 = (int)z;
            int z1 = z0 + 1;

            float s1 = x - x0;
            float s0 = 1f - s1;
            float t1 = z - z0;
            float t0 = 1f - t1;

            return
                s0 * (t0 * source[Index(x0, z0)] + t1 * source[Index(x0, z1)]) +
                s1 * (t0 * source[Index(x1, z0)] + t1 * source[Index(x1, z1)]);
        }

        private float BilinearSampleOpenAir(float[] source, float x, float z, float fallback)
        {
            int x0 = (int)x;
            int x1 = x0 + 1;
            int z0 = (int)z;
            int z1 = z0 + 1;

            float s1 = x - x0;
            float s0 = 1f - s1;
            float t1 = z - z0;
            float t0 = 1f - t1;

            int index00 = Index(x0, z0);
            int index01 = Index(x0, z1);
            int index10 = Index(x1, z0);
            int index11 = Index(x1, z1);
            float weight00 = s0 * t0 * ObstacleMask[index00];
            float weight01 = s0 * t1 * ObstacleMask[index01];
            float weight10 = s1 * t0 * ObstacleMask[index10];
            float weight11 = s1 * t1 * ObstacleMask[index11];
            float totalWeight = weight00 + weight01 + weight10 + weight11;
            if (totalWeight <= 0.0001f)
            {
                return fallback;
            }

            return
                (source[index00] * weight00 +
                source[index01] * weight01 +
                source[index10] * weight10 +
                source[index11] * weight11) / totalWeight;
        }

        private void EnforceBoundaries(LocalAtmosphereSettings settings)
        {

            EnforceVelocityBoundary(VelocityX.Read, VelocityZ.Read, settings.AmbientWindSpeed, settings.AmbientWindNorthSpeed);

            ZeroPressureBoundary(Pressure.Read);

            CopyOpenBoundary(Temperature.Read);
            CopyOpenBoundary(Moisture.Read);

            CopyOpenBoundary(Mist.Read);
            CopyOpenBoundary(RelativeHumidity.Read);
            SetOxygenBorder(ClampOxygenPercent(settings.OxygenPercent));

            if (GroundTemperature != null)
            {
                CopyOpenBoundary(GroundTemperature);
            }
        }

                private void EnforceVelocityBoundary(float[] velocityX, float[] velocityZ, float ambientEast, float ambientNorth)
        {
            for (int z = 0; z < Height; z++)
            {
                int leftIndex      = Index(0,         z);
                int leftInner      = Index(1,         z);
                int rightIndex     = Index(Width - 1, z);
                int rightInner     = Index(Width - 2, z);

                velocityX[leftIndex]  = OpenEdge(leftIndex) ? ambientEast : 0f;
                velocityZ[leftIndex]  = velocityZ[leftInner];
                velocityX[rightIndex] = OpenEdge(rightIndex) ? ambientEast : 0f;
                velocityZ[rightIndex] = velocityZ[rightInner];
            }

            for (int x = 1; x < Width - 1; x++)
            {
                int botIndex  = Index(x, 0);
                int botInner  = Index(x, 1);
                int topIndex  = Index(x, Height - 1);
                int topInner  = Index(x, Height - 2);

                velocityX[botIndex] = velocityX[botInner];
                velocityZ[botIndex] = OpenEdge(botIndex) ? ambientNorth : 0f;
                velocityX[topIndex] = velocityX[topInner];
                velocityZ[topIndex] = OpenEdge(topIndex) ? ambientNorth : 0f;
            }

            SetCorner(velocityX, velocityZ, Index(0, 0), ambientEast, ambientNorth);
            SetCorner(velocityX, velocityZ, Index(Width - 1, 0), ambientEast, ambientNorth);
            SetCorner(velocityX, velocityZ, Index(0, Height - 1), ambientEast, ambientNorth);
            SetCorner(velocityX, velocityZ, Index(Width - 1, Height - 1), ambientEast, ambientNorth);
        }

        private void SetCorner(float[] velocityX, float[] velocityZ, int corner, float ambientEast, float ambientNorth)
        {
            bool open = OpenEdge(corner);
            velocityX[corner] = open ? ambientEast : 0f;
            velocityZ[corner] = open ? ambientNorth : 0f;
        }

        private bool OpenEdge(int index) => ObstacleMask[index] > 0f && RoofMask[index] <= 0.5f;

        private void ZeroPressureBoundary(float[] pressure)
        {
            for (int x = 0; x < Width; x++)
            {
                pressure[Index(x, 0)] = 0f;
                pressure[Index(x, Height - 1)] = 0f;
            }

            for (int z = 0; z < Height; z++)
            {
                pressure[Index(0, z)] = 0f;
                pressure[Index(Width - 1, z)] = 0f;
            }
        }

        private void ZeroBoundary(float[] field)
        {
            if (field == null || Width < 1 || Height < 1)
            {
                return;
            }

            for (int x = 0; x < Width; x++)
            {
                field[Index(x, 0)] = 0f;
                field[Index(x, Height - 1)] = 0f;
            }

            for (int z = 0; z < Height; z++)
            {
                field[Index(0, z)] = 0f;
                field[Index(Width - 1, z)] = 0f;
            }
        }

        private float SampleVelocityXWithOpenBoundary(float[] source, float x, float z, float ambientWindSpeed)
        {

            return BilinearSample(source, ClampToDomainX(x), ClampToDomainZ(z));
        }

        private float SampleVelocityZWithOpenBoundary(float[] source, float x, float z)
        {
            return BilinearSample(source, ClampToDomainX(x), ClampToDomainZ(z));
        }

        private float ClampToDomainX(float x)
        {
            if (x < 0.5f)
            {
                return 0.5f;
            }

            if (x > Width - 1.5f)
            {
                return Width - 1.5f;
            }

            return x;
        }

        private float ClampToDomainZ(float z)
        {
            if (z < 0.5f)
            {
                return 0.5f;
            }

            if (z > Height - 1.5f)
            {
                return Height - 1.5f;
            }

            return z;
        }

        private void ApplyOpenBoundarySponge(LocalAtmosphereSettings settings)
        {

        }

        private void CopyOpenBoundary(float[] field)
        {
            if (Width < 2 || Height < 2)
            {
                return;
            }

            for (int x = 1; x < Width - 1; x++)
            {
                field[Index(x, 0)] = field[Index(x, 1)];
                field[Index(x, Height - 1)] = field[Index(x, Height - 2)];
            }

            for (int z = 1; z < Height - 1; z++)
            {
                field[Index(0, z)] = field[Index(1, z)];
                field[Index(Width - 1, z)] = field[Index(Width - 2, z)];
            }

            field[Index(0, 0)] = field[Index(1, 1)];
            field[Index(Width - 1, 0)] = field[Index(Width - 2, 1)];
            field[Index(0, Height - 1)] = field[Index(1, Height - 2)];
            field[Index(Width - 1, Height - 1)] = field[Index(Width - 2, Height - 2)];
        }

        private void CopyOpenBoundary(byte[] field)
        {
            if (field == null || Width < 2 || Height < 2) return;
            for (int x = 1; x < Width - 1; x++)
            {
                field[Index(x, 0)] = field[Index(x, 1)];
                field[Index(x, Height - 1)] = field[Index(x, Height - 2)];
            }
            for (int z = 1; z < Height - 1; z++)
            {
                field[Index(0, z)] = field[Index(1, z)];
                field[Index(Width - 1, z)] = field[Index(Width - 2, z)];
            }
            field[Index(0, 0)] = field[Index(1, 1)];
            field[Index(Width - 1, 0)] = field[Index(Width - 2, 1)];
            field[Index(0, Height - 1)] = field[Index(1, Height - 2)];
            field[Index(Width - 1, Height - 1)] = field[Index(Width - 2, Height - 2)];
        }
    }
}
