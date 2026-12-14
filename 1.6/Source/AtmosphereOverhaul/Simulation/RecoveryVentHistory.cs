#if AO_B10_RECOVERY
using System;
using System.Buffers.Text;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    // A closed vent has effective limit zero. Its actual user setting is
    // already saved by CompAirVent. After is the last sealed end at issue.
    internal sealed class RecoveryVentHistory
    {
        internal readonly List<(int Id, int Cell, bool X, float Limit, float Left, float Right)> Open =
            new List<(int, int, bool, float, float, float)>();
        internal readonly List<(int Tick, int After, int Id, int Cell, bool X, float Limit)> Changes =
            new List<(int, int, int, int, bool, float)>();

        static void Need(bool ok)
        {
            if (!ok) throw new InvalidDataException("Invalid recovery vent history.");
        }

        internal void Record(int tick, int after, int id, int cell, bool x, float limit)
        {
            Need(tick >= after && after >= 0 && id > 0 && cell >= 0 && float.IsFinite(limit) && limit >= 0);
            foreach (var prev in Changes)
            {
                Need(prev.Tick <= tick && prev.After <= after);
                if (prev.Id == id || prev.Cell == cell)
                    Need(prev.Id == id && prev.Cell == cell && prev.X == x);
            }
            // Only the effective setting at the next observation is sampled.
            Changes.RemoveAll(prev => prev.Id == id && prev.After == after);
            Changes.Add((tick, after, id, cell, x, limit));
        }

        private int savedStart = -1, savedEnd;

        // Join to the actual ordered observations, including a possible
        // command after the final seal. No step length in the wire format.
        internal void CheckTimeline(int committed, int observed, IEnumerable<int> ends)
        {
            if (savedStart < 0) return; // bare R2
            Need(committed == savedStart && observed == savedEnd);
            int index = 0, start = committed;
            foreach (int end in ends)
            {
                Need(end > start && end <= observed);
                while (index < Changes.Count && Changes[index].After == start)
                    Need(Changes[index++].Tick <= end);
                start = end;
            }
            Need(start == observed && (index == Changes.Count || Changes[index].After == observed));
        }

        private void Validate(int size, int tick, int committed, int observed)
        {
            Need(size > 0 && committed >= 0 && committed <= observed && observed <= tick);
            var ids = new Dictionary<int, (int cell, bool x)>();
            var cells = new HashSet<int>();
            void Owner(int id, int cell, bool x, bool baseline)
            {
                Need(id > 0 && (uint)cell < size);
                if (ids.TryGetValue(id, out var prior)) Need(!baseline && prior == (cell, x));
                else { Need(cells.Add(cell)); ids.Add(id, (cell, x)); }
            }
            foreach (var s in Open)
            {
                Owner(s.Id, s.Cell, s.X, true);
                Need(s.Limit > 0 && float.IsFinite(s.Limit) && s.Left >= 1e-4f && s.Left <= 1f &&
                    s.Right >= 1e-4f && s.Right <= 1f);
            }
            int last = -1, boundary = committed;
            var batch = new HashSet<int>();
            foreach (var e in Changes)
            {
                Owner(e.Id, e.Cell, e.X, false);
                if (e.After != boundary) batch.Clear();
                Need(e.Tick >= last && e.Tick <= tick && e.After <= e.Tick && e.After >= boundary &&
                    e.After <= observed && batch.Add(e.Id) && e.Limit >= 0 && float.IsFinite(e.Limit));
                boundary = e.After;
                last = e.Tick;
            }
        }

        // Hash the existing interval directly in chunks. Do not duplicate
        // the potentially large R2 payload inside the vent section.
        private static byte[] Binding(string interval)
        {
            Need(interval != null && interval.StartsWith("R2|", StringComparison.Ordinal));
            int start = 3;
            for (int i = 0; i < 3; i++)
            {
                int end = i == 2 ? interval.Length : interval.IndexOf('|', start);
                Need(end > start && Base64.IsValid(interval.AsSpan(start, end - start)));
                start = end + 1;
            }
            using (var sha = IncrementalHash.CreateHash(HashAlgorithmName.SHA256))
            {
                var bytes = new byte[4096];
                for (int i = 0; i < interval.Length; i += bytes.Length)
                {
                    int count = Encoding.UTF8.GetBytes(interval, i, Math.Min(bytes.Length, interval.Length - i), bytes, 0);
                    sha.AppendData(bytes, 0, count);
                }
                return sha.GetHashAndReset();
            }
        }

        internal string Wrap(string interval, int size, int tick, int committed, int observed)
        {
            Validate(size, tick, committed, observed);
            if (Open.Count == 0 && Changes.Count == 0) return interval;
            using (var stream = new MemoryStream())
            using (var w = new BinaryWriter(stream))
            {
                w.Write(Binding(interval));
                w.Write(size); w.Write(tick); w.Write(committed); w.Write(observed);
                w.Write(Open.Count);
                foreach (var s in Open)
                {
                    w.Write(s.Id); w.Write(s.Cell); w.Write(s.X);
                    w.Write(s.Limit); w.Write(s.Left); w.Write(s.Right);
                }
                w.Write(Changes.Count);
                foreach (var e in Changes)
                {
                    w.Write(e.Tick); w.Write(e.After); w.Write(e.Id);
                    w.Write(e.Cell); w.Write(e.X); w.Write(e.Limit);
                }
                w.Write(SHA256.HashData(stream.GetBuffer().AsSpan(0, checked((int)stream.Length))));
                return "R3|" + Convert.ToBase64String(stream.GetBuffer(), 0, checked((int)stream.Length)) + "|" + interval;
            }
        }

        internal static RecoveryVentHistory Unwrap(ref string interval, int size, int tick)
        {
            var result = new RecoveryVentHistory();
            Need(size > 0 && tick >= 0 && interval != null);
            if (interval.StartsWith("R2|", StringComparison.Ordinal)) return result;
            Need(interval.StartsWith("R3|", StringComparison.Ordinal));
            int split = interval.IndexOf('|', 3);
            // 88 fixed bytes. Each active baseline and command uses 21.
            long maxItems = Math.Min(int.MaxValue, size * (tick + 2L));
            Need(split > 3 && split - 3 <= 4 * ((90 + 21 * maxItems) / 3) &&
                Base64.IsValid(interval.AsSpan(3, split - 3)));
            var bytes = Convert.FromBase64String(interval.Substring(3, split - 3));
            int length = bytes.Length - 32;
            Need(length >= 56 && SHA256.HashData(bytes.AsSpan(0, length)).AsSpan().SequenceEqual(bytes.AsSpan(length)));
            string inner = interval.Substring(split + 1);
            using (var stream = new MemoryStream(bytes, 0, length, false))
            using (var r = new BinaryReader(stream))
            {
                bool Axis() { byte b = r.ReadByte(); Need(b <= 1); return b != 0; }
                Need(r.ReadBytes(32).AsSpan().SequenceEqual(Binding(inner)) && r.ReadInt32() == size && r.ReadInt32() == tick);
                int committed = r.ReadInt32(), observed = r.ReadInt32(), count = r.ReadInt32();
                Need((uint)count <= size && 21L * count + 4 <= length - stream.Position);
                for (int i = 0; i < count; i++)
                    result.Open.Add((r.ReadInt32(), r.ReadInt32(), Axis(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle()));
                int commands = r.ReadInt32();
                Need(commands >= 0 && (commands > 0 || count > 0) && commands <= size * (observed - (long)committed + 1) &&
                    21L * commands == length - stream.Position);
                for (int i = 0; i < commands; i++)
                    result.Changes.Add((r.ReadInt32(), r.ReadInt32(), r.ReadInt32(), r.ReadInt32(), Axis(), r.ReadSingle()));
                result.Validate(size, tick, committed, observed);
                result.savedStart = committed;
                result.savedEnd = observed;
                interval = inner;
                return result;
            }
        }
    }
}
#endif
