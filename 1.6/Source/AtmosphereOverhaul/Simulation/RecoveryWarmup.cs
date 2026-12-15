using System;
using System.Globalization;
using System.Text;

namespace AtmosphereOverhaul.Simulation
{
    // Owner decision TR-0001d. A fresh GeneralDuct activation inherits the
    // Legacy duct flow. For at most Cuts cuts the Record screen may use the
    // working-set limit while the largest terminal flow strictly falls; it
    // ends for the session once a cut is within the normal screen.
    // Session-local: never saved, never armed by a cold load.
    internal sealed class RecoveryWarmup
    {
        internal const int Cuts = 10;

        // TR-0001d fan-rated Record screen for GeneralDuct. A duct fan's free
        // delivery is DuctNetwork.FanMaxFlow per fan at full speed; a grille
        // may carry at most what all fans drive plus pressure relaxation, so
        // allow FanRatedFactor x the summed rating. Never below the default
        // screen, never above the working-set limit or GuardedPortBlock.MaxQ.
        internal const double FanRatedFactor = 1.5;
        internal static double FanRatedLimit(double defaultQ, double workingQ, int fans)
        {
            if (fans <= 0 || !(defaultQ > 0) || !(workingQ >= defaultQ)) return defaultQ;
            double rated = FanRatedFactor * DuctNetwork.FanMaxFlow * fans;
            return Math.Max(defaultQ, Math.Min(Math.Min(workingQ, GuardedPortBlock.MaxQ), rated));
        }

        private string basis = "default";
        internal void NoteBasis(double limitQ, double defaultQ)
        {
            lock (gate) basis = limitQ > defaultQ ? "fan-rated " + limitQ.ToString("R", CultureInfo.InvariantCulture) + " Q"
                : "default " + defaultQ.ToString("R", CultureInfo.InvariantCulture) + " Q";
        }
        internal string Basis() { lock (gate) return basis; }
        private readonly object gate = new object();
        private int used = -1; // -1 unarmed, otherwise completed warm-up cuts
        private bool settled;
        private readonly StringBuilder log = new StringBuilder();

        internal void Arm()
        {
            lock (gate) { used = 0; settled = false; log.Clear(); }
        }

        // Main thread: the per-cut lines since the last call.
        internal string TakeLog()
        {
            lock (gate)
            {
                if (log.Length == 0) return null;
                string text = log.ToString();
                log.Clear();
                return text;
            }
        }

        internal string State()
        {
            lock (gate)
                return used < 0 ? (settled ? "settled" : "none") : "active " + used + "/" + Cuts;
        }

        // Worker, before Record. Returns the screen for this cut, or throws
        // (and so quarantines) when the rule fails. Nothing is written yet.
        internal double Limit(double[] exact, double[] prior, double fPerQ, double normalQ, double workingQ)
        {
            lock (gate)
            {
                if (used < 0) return normalQ;
                var culture = CultureInfo.InvariantCulture;
                double now = MaxAbs(exact, fPerQ), before = MaxAbs(prior, 1d);
                int cut = used + 1;
                if (now <= normalQ)
                {
                    log.AppendFormat(culture, "warm-up cut {0}: max|Q| {1:0.###} <= {2:R} Q, settled; normal screen from now on.\n",
                        cut, now, normalQ);
                    used = -1;
                    settled = true;
                    return normalQ;
                }
                string failure = cut > Cuts ? "did not settle within " + Cuts + " cuts"
                    : !(now < before) ? "max|Q| did not decrease"
                    : !(now <= workingQ) ? "max|Q| above the working limit " + workingQ.ToString("R", culture) + " Q" : null;
                log.AppendFormat(culture, "warm-up cut {0}: max|Q| {1:0.###} (prior {2:0.###}), normal screen {3:R} Q{4}\n",
                    cut, now, before, normalQ, failure == null ? "" : "; FAILED: " + failure);
                if (failure != null)
                {
                    used = -1;
                    throw new InvalidOperationException(string.Format(culture,
                        "AffineDynamicSolve: recovery warm-up {0} (cut {1}, max|Q| {2:0.###}, prior {3:0.###}, screen {4:R} Q)",
                        failure, cut, now, before, normalQ));
                }
                used = cut;
                return workingQ;
            }
        }

        private static double MaxAbs(double[] values, double scale)
        {
            double max = 0;
            if (values != null) foreach (double v in values) max = Math.Max(max, Math.Abs(v / scale));
            return max;
        }
    }
}

namespace AtmosphereOverhaul.Simulation
{
    // Diagnostic only (trial): wall time per GeneralDuct cut. Session-local,
    // never saved, never read by any admission, solver or scheduling decision.
    internal sealed class RecoveryCutTiming
    {
        internal const int Phases = 5; // coarse basis, support, solve, terminal+Record, worker rest
        internal static readonly string[] Names = { "coarseBasis", "support", "solve", "record", "workerRest" };
        private readonly object gate = new object();
        private readonly double[] phaseMs = new double[Phases], phaseMax = new double[Phases];
        private double workerMs, workerMax, latencyMs, latencyMax, waitMs, waitMax;
        private readonly DateTime started = DateTime.Now;
        private long sweeps, windows; private int cuts, workers, groups, coarseCells, latencies;
        private long[] pending;

        internal static double Ms(long ticks) => ticks * 1000d / System.Diagnostics.Stopwatch.Frequency;

        // Worker: one GeneralDuct transaction (phase stamps, in Stopwatch ticks).
        internal void NoteTransaction(long t0, long t1, long t2, long t3, long t4, int sweepCount, int windowCount, int groupCount, int cells)
        {
            lock (gate) { pending = new[] { t1 - t0, t2 - t1, t3 - t2, t4 - t3, t4 - t0 }; sweeps += sweepCount; windows += windowCount; groups = groupCount; coarseCells = cells; }
        }

        // Worker: the whole worker step that contained it.
        internal void NoteWorker(long ticks)
        {
            lock (gate)
            {
                double total = Ms(ticks);
                workerMs += total; workerMax = Math.Max(workerMax, total); workers++;
                if (pending == null) return;
                double[] values = { Ms(pending[0]), Ms(pending[1]), Ms(pending[2]), Ms(pending[3]), Math.Max(0, total - Ms(pending[4])) };
                for (int i = 0; i < Phases; i++) { phaseMs[i] += values[i]; phaseMax[i] = Math.Max(phaseMax[i], values[i]); }
                cuts++; pending = null; lastBuilds = buildsThisCut; maxBuilds = Math.Max(maxBuilds, buildsThisCut); buildsThisCut = 0;
            }
        }

        // Worker: launch to worker start (thread-pool wait), in Stopwatch ticks.
        internal void NoteWorkerWait(long ticks)
        {
            lock (gate) { double v = Ms(ticks); waitMs += v; waitMax = Math.Max(waitMax, v); }
        }

        // Main thread: launch to collection of one cut, in Stopwatch ticks.
        internal void NoteLatency(long ticks)
        {
            lock (gate) { double v = Ms(ticks); latencyMs += v; latencyMax = Math.Max(latencyMax, v); latencies++; }
        }

        // Worker: packed bounded-interior stage ticks of the same transaction
        // (0 factor setup, 1 entry/exit, 2 exterior smoothing, 3 observe,
        // 4 interior correction, 5 store/energy) and work counters.
        internal static readonly string[] Stages = { "factor", "entry", "exteriorSor", "observe", "interior", "store" };
        private readonly double[] stageMs = new double[6];
        private string work = "";
        private int lastBuilds, maxBuilds;
        internal void NoteInterior(long[] ticks, int rows, int nonzeros, int builds, int micRows, int micSteps, long triangular, long lifts, int cells)
        {
            lock (gate)
            {
                if (ticks != null && ticks.Length == 6) for (int i = 0; i < 6; i++) stageMs[i] += Ms(ticks[i]);
                work = string.Format(CultureInfo.InvariantCulture,
                    "cells={0} interiorRows={1} nonzeros={2} builds={3} micRows={4} micSteps={5} triangular={6} lifts={7}",
                    cells, rows, nonzeros, builds, micRows, micSteps, triangular, lifts);
            }
        }

        // Worker: one interior system build (factor or MIC setup) of a cut.
        // The first one after activation is written to a versioned file for
        // offline analysis. Diagnostic only; failures are swallowed.
        private int builds, buildsThisCut;
        private bool captured;
        internal string CapturePath;
        // Opt-in only: set AO_INTERIOR_CAPTURE=1 before starting RimWorld.
        internal static readonly bool CaptureEnabled = Environment.GetEnvironmentVariable("AO_INTERIOR_CAPTURE") == "1";
        internal void NoteInteriorBuild(GuardedPortBlock.Input input, int[][] rows, int[] ports)
        {
            bool write;
            lock (gate) { builds++; buildsThisCut++; write = CaptureEnabled && !captured; captured = true; }
            if (write)
            {
                try { CapturePath = RecoveryInteriorCapture.Write(input, rows, ports); }
                catch (Exception e) { CapturePath = "failed: " + e.Message; }
            }
        }

        internal int Cuts { get { lock (gate) return cuts; } }

        internal string Describe()
        {
            lock (gate)
            {
                var c = CultureInfo.InvariantCulture;
                var text = new StringBuilder();
                text.AppendFormat(c, "cutTiming wall={0:HH:mm:ss} (+{1:0.0} s since activation) ", DateTime.Now, (DateTime.Now - started).TotalSeconds);
                text.AppendFormat(c, "cuts={0} workers={1} groups={2} coarseCells={3} sweeps/cut={4:0.#} windows/cut={5:0.#}; worker avg/max {6:0.#}/{7:0.#} ms",
                    cuts, workers, groups, coarseCells, cuts == 0 ? 0 : sweeps / (double)cuts, cuts == 0 ? 0 : windows / (double)cuts,
                    workers == 0 ? 0 : workerMs / workers, workerMax);
                for (int i = 0; i < Phases; i++)
                    text.AppendFormat(c, ", {0} {1:0.#}/{2:0.#}", Names[i], cuts == 0 ? 0 : phaseMs[i] / cuts, phaseMax[i]);
                text.Append("; solve stages avg ms");
                for (int i = 0; i < 6; i++) text.AppendFormat(c, " {0} {1:0.#}", Stages[i], cuts == 0 ? 0 : stageMs[i] / cuts);
                text.Append("; last work ").Append(work);
                text.AppendFormat(c, "; interior builds total={0} perCut avg/last/max {1:0.#}/{2}/{3}; capture={4}",
                    builds, cuts == 0 ? 0 : builds / (double)cuts, lastBuilds, maxBuilds, CapturePath ?? "none");
                text.AppendFormat(c, "; worker wait avg/max {0:0.#}/{1:0.#} ms; launch-to-collect avg/max {2:0.#}/{3:0.#} ms over {4}",
                    workers == 0 ? 0 : waitMs / workers, waitMax, latencies == 0 ? 0 : latencyMs / latencies, latencyMax, latencies);
                return text.ToString();
            }
        }
    }
}

namespace AtmosphereOverhaul.Simulation
{
    // Diagnostic only (TR-0002): one interior system input for offline study.
    // Format "AOIC" v1, little endian: header string, scalars, arrays.
    internal static class RecoveryInteriorCapture
    {
        internal const int Magic = 0x4349414F, Version = 1;
        internal static string Directory()
            => System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "AO-DuctDiagnostics");

        internal static string Write(GuardedPortBlock.Input a, int[][] rows, int[] ports, string directory = null)
        {
            directory = directory ?? Directory();
            System.IO.Directory.CreateDirectory(directory);
            string path = System.IO.Path.Combine(directory, "ao-interior-capture-v1-" + DateTime.Now.ToString("yyyyMMdd-HHmmss-fff", CultureInfo.InvariantCulture) + ".bin");
            using (var w = new System.IO.BinaryWriter(System.IO.File.Create(path)))
            {
                w.Write(Magic); w.Write(Version);
                w.Write("mvid=" + typeof(RecoveryInteriorCapture).Assembly.ManifestModule.ModuleVersionId + " utc=" + DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture));
                w.Write(a.Width); w.Write(a.Height); w.Write(a.Sweeps);
                w.Write(a.PaPerUnit); w.Write(a.FPerQ); w.Write(a.PressureLimitPa); w.Write(a.FlowLimitQ); w.Write(a.JacobiWeight);
                foreach (var f in new[] { a.Pressure, a.Mask, a.Alpha, a.Beta, a.Pn, a.Rhs, a.X, a.Z, a.Omega }) Floats(w, f);
                Ints(w, a.Ports); Ints(w, a.AdditionalBlockCells);
                int m = a.Y == null ? -1 : a.Y.GetLength(0), n = a.Y == null ? -1 : a.Y.GetLength(1);
                w.Write(m); w.Write(n);
                for (int i = 0; i < m; i++) for (int j = 0; j < n; j++) w.Write(a.Y[i, j]);
                Doubles(w, a.F0); Doubles(w, a.InitialFlow);
                w.Write(rows == null ? -1 : rows.Length);
                if (rows != null) foreach (var r in rows) Ints(w, r);
                Ints(w, ports);
            }
            return path;
        }
        private static void Floats(System.IO.BinaryWriter w, float[] v) { w.Write(v == null ? -1 : v.Length); if (v != null) foreach (float x in v) w.Write(x); }
        private static void Doubles(System.IO.BinaryWriter w, double[] v) { w.Write(v == null ? -1 : v.Length); if (v != null) foreach (double x in v) w.Write(x); }
        private static void Ints(System.IO.BinaryWriter w, int[] v) { w.Write(v == null ? -1 : v.Length); if (v != null) foreach (int x in v) w.Write(x); }
    }
}
