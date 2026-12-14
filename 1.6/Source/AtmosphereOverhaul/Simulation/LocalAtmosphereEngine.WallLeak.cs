using AtmosphereOverhaul.RimWorld;
using System.Text;
using UnityEngine;

namespace AtmosphereOverhaul.Simulation
{
        public sealed partial class LocalAtmosphereEngine
    {
        public sealed class WallLeakPairs
        {
            public int Count;
            public int[] A, B;
            public float[] AirConductance, HeatConductance;
        }

                public WallLeakPairs WallLeak;

                public const float WallLeakAirPerTick = 8e-5f;
                public const float WallLeakHeatPerTick = 1.7e-4f;
        private const float WallLeakMaxFractionPerStep = 0.25f;

        private float[] wallLeakVolume;
        private bool wallLeakAny;

        // Regression-only receipt buffer. The ordinary wall arithmetic below is
        // unchanged; no per-pair file IO and no allocation on unobserved maps.
        private sealed class SelectedWallAudit
        {
            private readonly AtmosphereMapComponent owner;
            private readonly StringBuilder rows = new StringBuilder();
            private int count;

            internal SelectedWallAudit(AtmosphereMapComponent owner) { this.owner = owner; }
            internal void Record(string kind, int pair, int cell, float proposal,
                float before, float after, float pending = 0f, float denominator = 0f, float mask = 0f)
            {
                owner.B10WallAuditLine(rows, kind, pair, cell, proposal, before, after, pending, denominator, mask);
                count++;
            }
            internal void Complete(string kind, int elapsed)
            {
                owner.B10WallAuditLine(rows, kind, count, -1, elapsed, 0f, 0f, 0f, 0f, 0f);
                owner.B10AppendWallAudit(rows);
            }
        }

        private SelectedWallAudit BeginSelectedWallAudit()
        {
            var owner = AtmosphereMapComponent.B10WallAuditOwner(this);
            return owner == null ? null : new SelectedWallAudit(owner);
        }

        private void AddWallLeakSources(LocalAtmosphereSettings settings)
        {
            var audit = BeginSelectedWallAudit();
            if (!wallLeakAny || wallLeakVolume == null)
            {
                audit?.Complete("consumeEnd", 0);
                return;
            }
            float denominator = settings.TimeStep * settings.PressureAccelerationScale;
            for (int i = 0; i < Size; i++)
            {
                float v = wallLeakVolume[i];
                if (v == 0f) continue;
                float before = audit == null ? 0f : externalDivergence[i];
                if (denominator > 0f && ObstacleMask[i] > 0f) externalDivergence[i] += v / denominator / ObstacleMask[i];
                wallLeakVolume[i] = 0f;
                if (audit != null)
                    audit.Record("consume", -1, i, denominator > 0f && ObstacleMask[i] > 0f
                        ? v / denominator / ObstacleMask[i] : 0f, before, externalDivergence[i], v, denominator, ObstacleMask[i]);
            }
            wallLeakAny = false;
            audit?.Complete("consumeEnd", 0);
        }

        public void ApplyWallLeakage(int elapsedTicks) => ApplyWallLeakage(elapsedTicks, WallLeak);

        internal void ApplyWallLeakage(int elapsedTicks, WallLeakPairs pairs)
        {
            var audit = BeginSelectedWallAudit();
            if (pairs == null || pairs.Count == 0 || elapsedTicks <= 0)
            {
                audit?.Complete("produceEnd", elapsedTicks);
                return;
            }
            float[] t = Temperature.Read, vapor = Moisture.Read, stored = StoredPressurePa;
            float heatStep = WallLeakHeatPerTick * elapsedTicks;
            float airStep = WallLeakAirPerTick * elapsedTicks;
            bool air = compressibleActive && stored != null;
            float standard = AtmosphereColorUtility.StandardPressurePascals;
            for (int n = 0; n < pairs.Count; n++)
            {
                int a = pairs.A[n], b = pairs.B[n];
                if (ObstacleMask[a] <= 0f || ObstacleMask[b] <= 0f) continue;

                float gh = pairs.HeatConductance[n];
                if (gh > 0f)
                {
                    float k = Mathf.Min(WallLeakMaxFractionPerStep, gh * heatStep);
                    float dt = (t[b] - t[a]) * k;
                    if (dt != 0f)
                    {
                        if (compressibleActive && RoofMask[a] > 0.5f) NoteThermalExpansion(a, dt);
                        if (compressibleActive && RoofMask[b] > 0.5f) NoteThermalExpansion(b, -dt);
                        float beforeA = audit == null ? 0f : t[a], beforeB = audit == null ? 0f : t[b];
                        t[a] += dt; t[b] -= dt;
                        audit?.Record("heat", n, a, dt, beforeA, t[a]);
                        audit?.Record("heat", n, b, -dt, beforeB, t[b]);
                    }
                }

                float ga = pairs.AirConductance[n];
                if (!air || ga <= 0f) continue;
                float flow = Mathf.Min(WallLeakMaxFractionPerStep, ga * airStep) * (stored[a] - stored[b]);
                if (flow == 0f) continue;
                if (wallLeakVolume == null || wallLeakVolume.Length != Size) wallLeakVolume = new float[Size];
                float volumeA = audit == null ? 0f : wallLeakVolume[a], volumeB = audit == null ? 0f : wallLeakVolume[b];
                wallLeakVolume[a] -= flow / standard;
                wallLeakVolume[b] += flow / standard;
                audit?.Record("volume", n, a, -flow / standard, volumeA, wallLeakVolume[a]);
                audit?.Record("volume", n, b, flow / standard, volumeB, wallLeakVolume[b]);
                wallLeakAny = true;
                int from = flow > 0f ? a : b, to = flow > 0f ? b : a;
                float share = Mathf.Min(1f, Mathf.Abs(flow) / standard);
                float carried = vapor[from] * share;
                float vaporFrom = audit == null ? 0f : vapor[from], vaporTo = audit == null ? 0f : vapor[to];
                vapor[from] -= carried; vapor[to] += carried;
                audit?.Record("vapor", n, from, -carried, vaporFrom, vapor[from]);
                audit?.Record("vapor", n, to, carried, vaporTo, vapor[to]);
                int dOxygen = Oxygen.Read[from] - Oxygen.Read[to];
                if (dOxygen != 0)
                {
                    float oxygenBefore = audit == null ? 0f : Oxygen.Read[to];
                    AddOxygenPercent(to, dOxygen * share);
                    audit?.Record("oxygen", n, to, dOxygen * share, oxygenBefore, Oxygen.Read[to]);
                }
            }
            audit?.Complete("produceEnd", elapsedTicks);
        }
    }
}
