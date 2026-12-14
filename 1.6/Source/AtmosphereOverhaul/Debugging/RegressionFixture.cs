using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace AtmosphereOverhaul.Debugging
{
    // Pure geometry and initial gauge pressures. No RimWorld or simulation dependencies.
    internal sealed class RegressionFixture
    {
        internal const string IndependentName = "BIndependent";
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
        internal readonly bool PassiveV1;
        internal float AGaugePa { get { return LobePressureDifferencePa * 0.5f; } }
        internal float BGaugePa { get { return -AGaugePa; } }
        internal readonly HashSet<Cell> DuctRoom = new HashSet<Cell>(), A = new HashSet<Cell>(), B = new HashSet<Cell>(), Corridor = new HashSet<Cell>();
        internal readonly HashSet<Cell> Bathroom = new HashSet<Cell>();
        internal readonly HashSet<Cell> DisjointRoom = new HashSet<Cell>();
        internal readonly Cell DisjointRoomProbe = new Cell(26, 12);
        internal readonly Cell InteriorVent = new Cell(6, 25);
        internal readonly Cell ExteriorDoor = new Cell(2, 5), DoorOutside = new Cell(1, 5), SplitDuct = new Cell(13, 10);
        internal bool IndependentLayout => Name == IndependentName;
        internal bool Partitioned => (Name == "B" || IndependentLayout) && !PassiveV1;
        internal int GeometryVersion => IndependentLayout ? 5 : Partitioned ? 4 : MultiDuctRoom && !PassiveV1 ? 2 : 1;
        internal readonly HashSet<Cell> Air = new HashSet<Cell>(), Walls = new HashSet<Cell>();
        internal readonly List<Cell> Ducts = new List<Cell>();
        internal readonly Cell Inside = new Cell(7, 5), Outside = new Cell(14, 5);
        internal readonly Cell Fan = new Cell(15, 5);
        internal readonly Cell InsideA = new Cell(7, 15), InsideB = new Cell(7, 25);
        internal bool MultiDuctRoom => Name == "B" || Name == "B2" || IndependentLayout;
        internal IEnumerable<KeyValuePair<string, Cell>> Ports()
        {
            yield return new KeyValuePair<string, Cell>("inside", Inside);
            yield return new KeyValuePair<string, Cell>("outside", Outside);
            if (MultiDuctRoom) yield return new KeyValuePair<string, Cell>("insideA", InsideA);
            if (Name == "B" || IndependentLayout) yield return new KeyValuePair<string, Cell>("insideB", InsideB);
        }
        internal RegressionFixture(string name, int roomWidth = 12, int roomHeight = 12, int corridorLength = 9, int corridorWidth = 1,
            int ductPressurePa = 200, int lobePressureDifferencePa = 200, bool passiveV1 = false)
        {
            if (name != "A" && name != "B2" && name != "B" && name != "C" && name != IndependentName)
                throw new ArgumentException("Supported fixtures: A, B2, B, C, " + IndependentName + ".");
            if (roomWidth < 3 || roomWidth > 30 || roomHeight < 3 || roomHeight > 30 || corridorLength < 1 || corridorLength > 30
                || corridorWidth < 1 || corridorWidth > roomHeight - 2) throw new ArgumentOutOfRangeException();
            if (ductPressurePa < 1 || ductPressurePa > 4000 || lobePressureDifferencePa < 1 || lobePressureDifferencePa > 4000)
                throw new ArgumentOutOfRangeException("Initial gauge pressure difference must be 1..4000 Pa.");
            DuctPressurePa = ductPressurePa; LobePressureDifferencePa = lobePressureDifferencePa;
            Name = name;
            RoomWidth = roomWidth; RoomHeight = roomHeight; CorridorLength = corridorLength; CorridorWidth = corridorWidth;
            if (IndependentLayout)
            {
                if (passiveV1 || roomWidth != 12 || roomHeight != 12 || corridorLength != 9 || corridorWidth != 1)
                    throw new ArgumentException("The independent fixture uses fixed geometry.");
                Width = 34; Height = 31;
                Outside = new Cell(25, 5);
                Fan = new Cell(24, 5);
                InsideA = new Cell(13, 15);
                SplitDuct = new Cell(20, 10);
                BuildIndependentLayout();
                AddWalls();
                return;
            }
            PassiveV1 = passiveV1 && (name == "B2" || name == "B");
            if (MultiDuctRoom && !PassiveV1) Outside = new Cell(16, 5);
            Fill(DuctRoom, 3, 3, 7, 5);
            // 35-cell sealed room, distinct from the historical 31-cell reproducer.
            for (int x = Inside.X + 1; x < Outside.X; x++)
                if (!MultiDuctRoom || x != Fan.X) Ducts.Add(new Cell(x, Inside.Z));
            Air.UnionWith(DuctRoom);
            if (name == "C")
            {
                int aEnd = 3 + roomWidth, bStart = aEnd + corridorLength;
                Fill(A, 3, 13, roomWidth, roomHeight);
                Fill(B, bStart, 13, roomWidth, roomHeight);
                Fill(Corridor, aEnd, 13 + (roomHeight - corridorWidth) / 2, corridorLength, corridorWidth);
                Air.UnionWith(A); Air.UnionWith(B); Air.UnionWith(Corridor);
            }
            if (MultiDuctRoom)
            {
                // Independent 35-cell sealed rooms; only the duct joins them.
                Fill(A, 3, 13, 7, 5); Air.UnionWith(A);
                if (Partitioned)
                {
                    // Preserve the original floor port at (7,25). Split the
                    // 7x5 room with four walls and an east-facing vanilla Vent.
                    Fill(B, 7, 23, 3, 5); Fill(Bathroom, 3, 23, 3, 5);
                    Air.UnionWith(B); Air.UnionWith(Bathroom); Air.Add(InteriorVent);
                }
                else if (name == "B")
                {
                    // Historical passive-v1 B keeps the full third sealed room.
                    Fill(B, 3, 23, 7, 5); Air.UnionWith(B);
                }
                int lastZ = name == "B" ? InsideB.Z : InsideA.Z;
                // Preserve the original A branch. Extend its exterior trunk
                // perpendicular to it, avoiding duplicate duct/device cells.
                for (int z = Inside.Z + 1; z <= lastZ; z++) Ducts.Add(new Cell(13, z));
                for (int z = InsideA.Z; z <= lastZ; z += 10)
                    for (int x = InsideA.X + 1; x < 13; x++) Ducts.Add(new Cell(x, z));
            }
            AddWalls();
            Width = name == "C" ? Math.Max(18, 3 + roomWidth * 2 + corridorLength + 3) : 18;
            Height = name == "C" ? 13 + roomHeight + 3 : name == "B" ? 31 : name == "B2" ? 21 : 11;
        }
        private void BuildIndependentLayout()
        {
            Fill(DuctRoom, 3, 3, 8, 6);
            Fill(A, 9, 14, 9, 4);
            Fill(B, 7, 23, 4, 5);
            Fill(Bathroom, 2, 23, 4, 5);
            Fill(DisjointRoom, DisjointRoomProbe.X, DisjointRoomProbe.Z, 6, 4);
            Air.UnionWith(DuctRoom);
            Air.UnionWith(A);
            Air.UnionWith(B);
            Air.UnionWith(Bathroom);
            Air.UnionWith(DisjointRoom);
            Air.Add(InteriorVent);

            // The cut interrupts both lower branches but preserves the upper room's exhaust.
            for (int x = Inside.X + 1; x < Fan.X; x++)
                Ducts.Add(new Cell(x, Inside.Z));
            for (int z = Inside.Z + 1; z <= InsideA.Z; z++)
                Ducts.Add(new Cell(SplitDuct.X, z));
            for (int x = InsideA.X + 1; x < SplitDuct.X; x++)
                Ducts.Add(new Cell(x, InsideA.Z));
            const int lowerTrunkX = 23;
            for (int x = SplitDuct.X + 1; x <= lowerTrunkX; x++)
                Ducts.Add(new Cell(x, InsideA.Z));
            for (int z = InsideA.Z + 1; z <= InsideB.Z; z++)
                Ducts.Add(new Cell(lowerTrunkX, z));
            for (int x = InsideB.X + 1; x < lowerTrunkX; x++)
                Ducts.Add(new Cell(x, InsideB.Z));
        }
        private void AddWalls()
        {
            foreach (Cell c in Air)
                for (int dz = -1; dz <= 1; dz++) for (int dx = -1; dx <= 1; dx++)
                {
                    var p = new Cell(c.X + dx, c.Z + dz);
                    if (!Air.Contains(p)) Walls.Add(p);
                }
        }
        internal IEnumerable<Cell> Footprint()
        {
            return Air.Concat(Walls).Concat(Ducts).Concat(Ports().Select(p => p.Value))
                .Concat(MultiDuctRoom && !PassiveV1 ? new[] { Fan } : new Cell[0])
                .Concat(Partitioned ? new[] { DoorOutside } : new Cell[0]).Distinct();
        }
        internal string GeometryKey
        {
            get { return string.Join(",", new[] { Name, RoomWidth.ToString(CultureInfo.InvariantCulture), RoomHeight.ToString(CultureInfo.InvariantCulture),
                CorridorLength.ToString(CultureInfo.InvariantCulture), CorridorWidth.ToString(CultureInfo.InvariantCulture) }); }
        }
        internal float InitialGaugePa(Cell c)
        {
            return DuctRoom.Contains(c) ? DuctPressurePa : A.Contains(c) ? AGaugePa : (B.Contains(c) || Bathroom.Contains(c) || (Partitioned && c.Equals(InteriorVent))) ? BGaugePa : 0f;
        }
        private static void Fill(HashSet<Cell> cells, int x0, int z0, int width, int height)
        {
            for (int z = z0; z < z0 + height; z++) for (int x = x0; x < x0 + width; x++) cells.Add(new Cell(x, z));
        }
    }

    // Each entry is completed cycles before applying a new command. A command
    // at 50 affects cycle 51, not the already recorded cycle 50.
    internal sealed class RegressionFanSchedule
    {
        private readonly int[] starts, percents;
        private RegressionFanSchedule(int[] starts, int[] percents) { this.starts = starts; this.percents = percents; }
        internal static RegressionFanSchedule Parse(string value, int measure)
        {
            if (string.IsNullOrEmpty(value) || measure < 1) throw new ArgumentException("Missing fan schedule.");
            var entries = value.Split(',');
            var starts = new int[entries.Length]; var percents = new int[entries.Length];
            for (int i = 0; i < entries.Length; i++)
            {
                var p = entries[i].Split(':');
                if (p.Length != 2 || !int.TryParse(p[0], NumberStyles.None, CultureInfo.InvariantCulture, out starts[i])
                    || !int.TryParse(p[1], NumberStyles.None, CultureInfo.InvariantCulture, out percents[i])
                    || starts[i] < 0 || starts[i] >= measure || percents[i] < 0 || percents[i] > 100
                    || (i == 0 ? starts[i] != 0 : starts[i] <= starts[i - 1]))
                    throw new ArgumentException("Invalid fan schedule: expected ordered completedCycle:percent entries starting at 0.");
            }
            return new RegressionFanSchedule(starts, percents);
        }
        internal int PercentAt(int completed)
        {
            int i = Array.BinarySearch(starts, completed);
            return percents[i >= 0 ? i : ~i - 1];
        }
    }

    // Same completed-cycle convention as the fan schedule; only 0/1 allowed.
    internal sealed class RegressionVentSchedule
    {
        private readonly RegressionFanSchedule schedule;
        private RegressionVentSchedule(RegressionFanSchedule schedule) { this.schedule = schedule; }
        internal static RegressionVentSchedule Parse(string value, int measure)
        {
            var schedule = RegressionFanSchedule.Parse(value, measure);
            foreach (string entry in value.Split(','))
                if (entry.Split(':')[1] != "0" && entry.Split(':')[1] != "1")
                    throw new ArgumentException("Vent schedule states must be 0 (closed) or 1 (open).");
            return new RegressionVentSchedule(schedule);
        }
        internal bool OpenAt(int completed) { return schedule.PercentAt(completed) == 1; }
    }

    // Immutable, versioned sidecar for a prepared save. Pressure and solver are
    // intentionally not geometry identity. Hash covers the actual saved bytes.
    internal sealed class RegressionFixtureBase
    {
        internal const string Schema = "ao.fixture-base.v1";
        internal const string FanSchema = "ao.fixture-base.v2";
        internal readonly string Version;
        internal const string PartitionSchema = "ao.fixture-base.v4";
        internal const string IndependentSchema = "ao.fixture-base.v5";
        internal static string SchemaFor(RegressionFixture f)
            => f.IndependentLayout ? IndependentSchema : f.Partitioned ? PartitionSchema : f.GeometryVersion == 2 ? FanSchema : Schema;
        internal readonly int OriginX, OriginZ, Tick, MapId, MapWidth, MapHeight;
        internal readonly string SaveHash, GeometryKey;
        internal string MapIdentity { get { return JoinInts(Tick, MapId, MapWidth, MapHeight); } }
        internal RegressionFixtureBase(RegressionFixture f, int x, int z, int tick, int mapId, int width, int height, string hash)
        {
            if (x < 0 || z < 0 || tick < 0 || mapId < 0 || width < f.Width || height < f.Height
                || x > width - f.Width || z > height - f.Height || hash == null || hash.Length != 64
                || hash.Any(c => !Uri.IsHexDigit(c))) throw new ArgumentException("Invalid fixture base identity.");
            Version = SchemaFor(f); GeometryKey = f.GeometryKey; OriginX = x; OriginZ = z; Tick = tick; MapId = mapId;
            MapWidth = width; MapHeight = height; SaveHash = hash.ToUpperInvariant();
        }
        private static string JoinInts(params int[] values)
        { return string.Join(",", values.Select(v => v.ToString(CultureInfo.InvariantCulture))); }
        public override string ToString()
        { return Version + "," + GeometryKey + "," + JoinInts(OriginX, OriginZ, Tick, MapId, MapWidth, MapHeight) + "," + SaveHash; }
        internal static RegressionFixtureBase Parse(string data, RegressionFixture f)
        {
            var p = data.Trim().Split(',');
            if (p.Length != 13 || p[0] != SchemaFor(f) || string.Join(",", p.Skip(1).Take(5)) != f.GeometryKey)
                throw new ArgumentException("Prepared fixture geometry/schema mismatch.");
            var n = p.Skip(6).Take(6).Select(v => int.Parse(v, NumberStyles.None, CultureInfo.InvariantCulture)).ToArray();
            return new RegressionFixtureBase(f, n[0], n[1], n[2], n[3], n[4], n[5], p[12]);
        }
    }

}
