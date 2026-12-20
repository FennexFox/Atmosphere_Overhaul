using System;
using System.Collections.Generic;
using UnityEngine;

namespace AtmosphereOverhaul.Simulation
{
        public sealed class JetTransport
    {
        public sealed class Source
        {
            public int Inlet, Outlet;
            public float Volumes, Speed, Temperature, Oxygen, Water, PressureHead;
            public Vector2 Direction;

            internal LocalAtmosphereEngine.NozzleEnd InletEnd, OutletEnd;
            internal int InletComponent, OutletComponent;
            internal int[] Path;
            public float AcceptedVolumes, AcceptedWater;
        }

        private readonly Dictionary<int, float> demand = new Dictionary<int, float>();
        private readonly Dictionary<int, int> slots = new Dictionary<int, int>();
        private readonly Dictionary<long, int> faces = new Dictionary<long, int>();
        public readonly HashSet<int> Touched = new HashSet<int>();

        public readonly Dictionary<long, float> GasExchanges = new Dictionary<long, float>();
        public int LastSubsteps { get; private set; }

        public void Advance(LocalAtmosphereEngine engine, LocalAtmosphereSettings settings, IList<Source> sources, bool applyMomentumAndVolume = true)
        {
            Touched.Clear(); demand.Clear(); GasExchanges.Clear();
            float maxSpeed = 0f;
            foreach (Source s in sources)
            {
                s.AcceptedVolumes = s.AcceptedWater = 0f;
                AddDemand(s.Inlet, s.Volumes); AddDemand(s.Outlet, s.Volumes);
                maxSpeed = Mathf.Max(maxSpeed, s.Speed);
                s.Path = BuildPath(engine, s.Outlet, s.Direction,
                    Math.Min(128, Math.Max(2, (int)Math.Ceiling(s.Speed * settings.TimeStep) + 2)));
                foreach (int i in s.Path) Touched.Add(i);
                Touched.Add(s.Inlet);
            }
            float maxDemand = 0f;
            foreach (float d in demand.Values) maxDemand = Mathf.Max(maxDemand, d);

            LastSubsteps = Math.Min(512, Math.Max(1, (int)Math.Ceiling(Math.Max(
                maxSpeed * settings.TimeStep * 2f, maxDemand * 2f))));
            // Number the touched cells and crossed faces once. Looking them up
            // for every path cell of every substep cost more than the mixing.
            slots.Clear();
            foreach (int i in Touched) slots[i] = slots.Count;
            var oxygen = new float[slots.Count];
            foreach (int i in Touched) oxygen[slots[i]] = engine.Oxygen.Read[i];
            faces.Clear();
            var pathSlots = new int[sources.Count][];
            var pathFaces = new int[sources.Count][];
            var accepted = new float[sources.Count];
            for (int j = 0; j < sources.Count; j++)
            {
                Source s = sources[j];
                if (s.Path.Length < 2 || s.Volumes <= 0f) continue;
                accepted[j] = AirMoverTransport.LimitedVolumes(s.Volumes / LastSubsteps,
                    demand[s.Inlet] / LastSubsteps, demand[s.Outlet] / LastSubsteps);
                int[] cells = pathSlots[j] = new int[s.Path.Length], crossed = pathFaces[j] = new int[s.Path.Length - 1];
                cells[crossed.Length] = slots[s.Path[crossed.Length]];
                for (int k = crossed.Length - 1; k >= 0; k--)
                {
                    int a = s.Path[k], c = s.Path[k + 1], face;
                    cells[k] = slots[a];
                    long key = ((long)Math.Min(a, c) << 32) | (uint)Math.Max(a, c);
                    if (!faces.TryGetValue(key, out face)) faces[key] = face = faces.Count;
                    crossed[k] = face;
                }
            }
            var exchanged = new float[faces.Count];
            float[] temperature = engine.Temperature.Read, moisture = engine.Moisture.Read, mist = engine.Mist.Read,
                velocityX = engine.VelocityX.Read, velocityZ = engine.VelocityZ.Read;
            for (int n = 0; n < LastSubsteps; n++)
            {
                for (int j = 0; j < sources.Count; j++)
                {
                    if (pathSlots[j] == null) continue;
                    Source s = sources[j];
                    int[] path = s.Path, cells = pathSlots[j], crossed = pathFaces[j];
                    float v = accepted[j];
                    float f = AirMoverTransport.MixingFraction(v);
                    int b = s.Outlet;
                    temperature[b] = AirMoverTransport.Mix(temperature[b], s.Temperature, f);
                    moisture[b] = AirMoverTransport.Mix(moisture[b], moisture[s.Inlet], f);
                    mist[b] = AirMoverTransport.Mix(mist[b], mist[s.Inlet], f);
                    oxygen[cells[0]] = AirMoverTransport.Mix(oxygen[cells[0]], s.Oxygen, f);
                    if (applyMomentumAndVolume)
                    {
                        velocityX[b] = AirMoverTransport.Mix(velocityX[b], s.Direction.x * s.Speed, f);
                        velocityZ[b] = AirMoverTransport.Mix(velocityZ[b], s.Direction.y * s.Speed, f);
                    }
                    float water = s.Water * (v / s.Volumes);
                    moisture[b] += water;
                    s.AcceptedVolumes += v; s.AcceptedWater += water;
                    float exchange = Mathf.Min(0.5f, s.Speed * settings.TimeStep / LastSubsteps);

                    for (int k = crossed.Length - 1; k >= 0; k--)
                    {
                        int a = path[k], c = path[k + 1];
                        Exchange(temperature, a, c, exchange);
                        Exchange(moisture, a, c, exchange);
                        Exchange(mist, a, c, exchange);
                        if (applyMomentumAndVolume)
                        {
                            Exchange(velocityX, a, c, exchange);
                            Exchange(velocityZ, a, c, exchange);
                        }
                        Exchange(oxygen, cells[k], cells[k + 1], exchange);
                        float previous = exchanged[crossed[k]];
                        exchanged[crossed[k]] = 0.5f * (1f - (1f - 2f * previous) * (1f - 2f * exchange));
                    }
                }
            }
            foreach (var face in faces) GasExchanges.Add(face.Key, exchanged[face.Value]);
            foreach (int i in Touched)
            {
                engine.Oxygen.Read[i] = (byte)Mathf.Clamp(Mathf.RoundToInt(oxygen[slots[i]]), 0, 100);
                engine.RelativeHumidity.Read[i] = Mathf.Clamp01(engine.Moisture.Read[i]
                    / AtmosphereThermodynamicKernel.VaporCapacity(engine.Temperature.Read[i], settings));
            }
            if (applyMomentumAndVolume && settings.TimeStep > 0f && settings.PressureAccelerationScale > 0f)
                foreach (Source s in sources)
                    engine.AddAirMoverVolumeRate(s.Inlet, s.Outlet,
                        s.AcceptedVolumes / (settings.TimeStep * settings.PressureAccelerationScale));
        }

        public static void Exchange(float[] field, int a, int b, float fraction)
        {
            float delta = (field[a] - field[b]) * fraction;
            field[a] -= delta; field[b] += delta;
        }

        private void AddDemand(int i, float v)
        { float old; demand.TryGetValue(i, out old); demand[i] = old + v; }

        internal static bool HasOpenPath(LocalAtmosphereEngine engine, int start, Vector2 direction)
        { return BuildPath(engine, start, direction, 2).Length > 1; }

        private static int[] BuildPath(LocalAtmosphereEngine engine, int start, Vector2 direction, int length)
        {
            int dx = Math.Abs(direction.x) >= Math.Abs(direction.y) ? Math.Sign(direction.x) : 0;
            int dz = dx == 0 ? Math.Sign(direction.y) : 0;
            var cells = new List<int> { start };
            if (dx == 0 && dz == 0) return cells.ToArray();
            int previous = start;
            for (int n = 1; n < length; n++)
            {
                int x = previous % engine.Width + dx, z = previous / engine.Width + dz;
                if (x <= 0 || z <= 0 || x >= engine.Width - 1 || z >= engine.Height - 1) break;
                int next = z * engine.Width + x;
                if (!engine.IsAirMoverPortOpen(next)) break;
                float face = dx > 0 ? engine.FaceOpenX[previous] : dx < 0 ? engine.FaceOpenX[next]
                    : dz > 0 ? engine.FaceOpenZ[previous] : engine.FaceOpenZ[next];
                if (face <= 0f) break;
                cells.Add(next); previous = next;
            }
            return cells.ToArray();
        }
    }
}
