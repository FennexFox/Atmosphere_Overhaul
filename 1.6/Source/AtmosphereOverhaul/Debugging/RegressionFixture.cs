using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace AtmosphereOverhaul.Debugging
{
    // Pure geometry and initial gauge pressures. No RimWorld or simulation dependencies.
    internal sealed class RegressionFixture
    {
        internal struct Cell : IEquatable<Cell>
        {
            internal readonly int X, Z;
            internal Cell(int x, int z) { X = x; Z = z; }
            public bool Equals(Cell other) { return X == other.X && Z == other.Z; }
            public override bool Equals(object value) { return value is Cell && Equals((Cell)value); }
            public override int GetHashCode() { return unchecked(X * 397 ^ Z); }
        }
        internal readonly string Name;
        internal readonly int Width, Height;
        internal readonly int RoomWidth, RoomHeight, CorridorLength, CorridorWidth;
        internal readonly int DuctPressurePa, LobePressureDifferencePa;
        internal float AGaugePa { get { return LobePressureDifferencePa * 0.5f; } }
        internal float BGaugePa { get { return -AGaugePa; } }
        internal readonly HashSet<Cell> DuctRoom = new HashSet<Cell>(), A = new HashSet<Cell>(), B = new HashSet<Cell>(), Corridor = new HashSet<Cell>();
        internal readonly HashSet<Cell> Air = new HashSet<Cell>(), Walls = new HashSet<Cell>();
        internal readonly List<Cell> Ducts = new List<Cell>();
        internal readonly Cell Inside = new Cell(7, 5), Outside = new Cell(14, 5);
        internal RegressionFixture(string name, int roomWidth = 12, int roomHeight = 12, int corridorLength = 9, int corridorWidth = 1,
            int ductPressurePa = 200, int lobePressureDifferencePa = 200)
        {
            if (name != "A" && name != "C") throw new ArgumentException("Supported fixtures: A, C.");
            if (roomWidth < 3 || roomWidth > 30 || roomHeight < 3 || roomHeight > 30 || corridorLength < 1 || corridorLength > 30
                || corridorWidth < 1 || corridorWidth > roomHeight - 2) throw new ArgumentOutOfRangeException();
            if (ductPressurePa < 1 || ductPressurePa > 4000 || lobePressureDifferencePa < 1 || lobePressureDifferencePa > 4000)
                throw new ArgumentOutOfRangeException("Initial gauge pressure difference must be 1..4000 Pa.");
            DuctPressurePa = ductPressurePa; LobePressureDifferencePa = lobePressureDifferencePa;
            Name = name;
            RoomWidth = roomWidth; RoomHeight = roomHeight; CorridorLength = corridorLength; CorridorWidth = corridorWidth;
            Fill(DuctRoom, 3, 3, 7, 5);
            // 35-cell sealed room, distinct from the historical 31-cell reproducer.
            for (int x = Inside.X + 1; x < Outside.X; x++) Ducts.Add(new Cell(x, Inside.Z));
            Air.UnionWith(DuctRoom);
            if (name == "C")
            {
                int aEnd = 3 + roomWidth, bStart = aEnd + corridorLength;
                Fill(A, 3, 13, roomWidth, roomHeight);
                Fill(B, bStart, 13, roomWidth, roomHeight);
                Fill(Corridor, aEnd, 13 + (roomHeight - corridorWidth) / 2, corridorLength, corridorWidth);
                Air.UnionWith(A); Air.UnionWith(B); Air.UnionWith(Corridor);
            }
            foreach (Cell c in Air)
                for (int dz = -1; dz <= 1; dz++) for (int dx = -1; dx <= 1; dx++)
                {
                    var p = new Cell(c.X + dx, c.Z + dz);
                    if (!Air.Contains(p)) Walls.Add(p);
                }
            Width = name == "C" ? Math.Max(18, 3 + roomWidth * 2 + corridorLength + 3) : 18;
            Height = name == "C" ? 13 + roomHeight + 3 : 11;
        }
        internal IEnumerable<Cell> Footprint()
        {
            return Air.Concat(Walls).Concat(Ducts).Concat(new[] { Outside }).Distinct();
        }
        internal string GeometryKey
        {
            get { return string.Join(",", new[] { Name, RoomWidth.ToString(CultureInfo.InvariantCulture), RoomHeight.ToString(CultureInfo.InvariantCulture),
                CorridorLength.ToString(CultureInfo.InvariantCulture), CorridorWidth.ToString(CultureInfo.InvariantCulture) }); }
        }
        internal float InitialGaugePa(Cell c)
        {
            return DuctRoom.Contains(c) ? DuctPressurePa : A.Contains(c) ? AGaugePa : B.Contains(c) ? BGaugePa : 0f;
        }
        private static void Fill(HashSet<Cell> cells, int x0, int z0, int width, int height)
        {
            for (int z = z0; z < z0 + height; z++) for (int x = x0; x < x0 + width; x++) cells.Add(new Cell(x, z));
        }
    }

    // Immutable, versioned sidecar for a prepared save. Pressure and solver are
    // intentionally not geometry identity. Hash covers the actual saved bytes.
    internal sealed class RegressionFixtureBase
    {
        internal const string Schema = "ao.fixture-base.v1";
        internal readonly int OriginX, OriginZ, Tick, MapId, MapWidth, MapHeight;
        internal readonly string SaveHash, GeometryKey;
        internal string MapIdentity { get { return JoinInts(Tick, MapId, MapWidth, MapHeight); } }
        internal RegressionFixtureBase(RegressionFixture f, int x, int z, int tick, int mapId, int width, int height, string hash)
        {
            if (x < 0 || z < 0 || tick < 0 || mapId < 0 || width < f.Width || height < f.Height
                || x > width - f.Width || z > height - f.Height || hash == null || hash.Length != 64
                || hash.Any(c => !Uri.IsHexDigit(c))) throw new ArgumentException("Invalid fixture base identity.");
            GeometryKey = f.GeometryKey; OriginX = x; OriginZ = z; Tick = tick; MapId = mapId;
            MapWidth = width; MapHeight = height; SaveHash = hash.ToUpperInvariant();
        }
        private static string JoinInts(params int[] values)
        { return string.Join(",", values.Select(v => v.ToString(CultureInfo.InvariantCulture))); }
        public override string ToString()
        { return Schema + "," + GeometryKey + "," + JoinInts(OriginX, OriginZ, Tick, MapId, MapWidth, MapHeight) + "," + SaveHash; }
        internal static RegressionFixtureBase Parse(string data, RegressionFixture f)
        {
            var p = data.Trim().Split(',');
            if (p.Length != 13 || p[0] != Schema || string.Join(",", p.Skip(1).Take(5)) != f.GeometryKey)
                throw new ArgumentException("Prepared fixture geometry/schema mismatch.");
            var n = p.Skip(6).Take(6).Select(v => int.Parse(v, NumberStyles.None, CultureInfo.InvariantCulture)).ToArray();
            return new RegressionFixtureBase(f, n[0], n[1], n[2], n[3], n[4], n[5], p[12]);
        }
    }

}
