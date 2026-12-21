#if RW17
using System.Diagnostics;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // Diagnostic summary line for Stage 6 measurements, off by default. It
    // only reads state; it never refuses, hands off or changes a cut.
    public sealed partial class AtmosphereMapComponent
    {
        internal const int RecoverySummaryTicks = 2500;
        // Session-only, never saved.
        private RecoverySummaryWindow recoverySummary;
        private long summaryWorkerStart, summaryWorkerElapsed = -1;
        private long summaryResidualSerial;

        private RecoverySummaryWindow SummaryAt(int tick) =>
            recoverySummary ?? (recoverySummary = new RecoverySummaryWindow(tick));

        // Worker thread. One local worker runs at a time per map, and the main
        // thread reads the result only after that worker has completed.
        partial void NoteSummaryWorkerStart()
        {
            summaryWorkerStart = Stopwatch.GetTimestamp();
        }

        partial void NoteSummaryWorkerEnd()
        {
            summaryWorkerElapsed = Stopwatch.GetTimestamp() - summaryWorkerStart;
        }

        // Main thread, after the worker and before a Recovery cut settles.
        partial void NoteSummaryCycle()
        {
            long elapsed = summaryWorkerElapsed;
            summaryWorkerElapsed = -1;
            if (!AtmosphereOverhaulSettings.RecoverySummaryLog) return;
            double ms = elapsed < 0 ? double.NaN : elapsed * 1000d / Stopwatch.Frequency;
            var s = SummaryAt(CurrentGameTick);
            if (recovery == null) { s.NoteLegacy(ms); return; }
            double initial = double.NaN, final = double.NaN;
            if (engine != null && engine.BoundedSolveSerial != summaryResidualSerial)
            {
                summaryResidualSerial = engine.BoundedSolveSerial;
                initial = engine.LastBoundedInitialResidual;
                final = engine.LastBoundedFinalResidual;
            }
            s.NoteCut(ms, recovery.Inputs.Count, initial, final);
        }

        partial void NoteSummaryHandoff(string cause)
        {
            if (AtmosphereOverhaulSettings.RecoverySummaryLog) SummaryAt(CurrentGameTick).NoteHandoff(cause);
        }

        partial void TickRecoverySummary(int tick)
        {
            if (!AtmosphereOverhaulSettings.RecoverySummaryLog) { recoverySummary = null; return; }
            var s = SummaryAt(tick);
            s.Advance(tick, recovery != null, recovery == null && recoveryReentry != null);
            if (tick - s.Start < RecoverySummaryTicks) return;
            Log.Message($"[AtmosphereOverhaul] Recovery summary map {map.uniqueID}, {s.Format(tick)}");
            recoverySummary = new RecoverySummaryWindow(tick);
        }
    }
}
#endif
