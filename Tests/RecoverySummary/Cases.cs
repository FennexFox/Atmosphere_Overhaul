using System;
using System.Collections.Generic;
using AtmosphereOverhaul.Simulation;

// Source-linked checks of the diagnostic Recovery summary window.
internal static class Cases
{
    private static void Need(bool condition, string message)
    {
        if (!condition) throw new Exception("FAIL " + message);
    }

    private static int Main()
    {
        Need(double.IsNaN(RecoverySummaryWindow.Percentile(new List<double>(), 0.95)), "empty percentile");
        var values = new List<double>();
        for (int i = 1; i <= 20; i++) values.Add(21 - i);
        Need(RecoverySummaryWindow.Percentile(values, 0.95) == 19d, "p95 nearest rank");
        Need(RecoverySummaryWindow.Percentile(values, 1d) == 20d, "p100");
        Need(values[0] == 20d, "percentile keeps input order");

        var w = new RecoverySummaryWindow(1000);
        w.Advance(1000, true, false);
        w.Advance(1600, true, false);
        w.Advance(2500, false, true);
        w.Advance(2400, true, false); // time does not run back
        w.Advance(3500, false, false);
        Need(w.RecoveryTicks == 600 && w.LegacyTicks == 1900 && w.WaitingTicks == 900, "tick ownership");

        w.NoteCut(60d, 2, 1e-2, 1e-4);
        w.NoteCut(80d, 5, 1e-3, 1e-4);
        w.NoteCut(double.NaN, 1, double.NaN, double.NaN);
        w.NoteCut(-1d, 0, 0d, 2e-4);
        w.NoteLegacy(20d);
        w.NoteLegacy(double.PositiveInfinity);
        w.NoteHandoff("game speed above 1x");
        w.NoteHandoff("game speed above 1x");
        w.NoteHandoff(null);
        Need(w.Cuts == 2 && w.LegacyCycles == 1, "counts drop nonfinite and negative cost");

        string line = w.Format(3500);
        Console.WriteLine(line);
        Need(line.StartsWith("ticks 1000-3500: recovery 600 (24%), legacy 1900, waiting 900", StringComparison.Ordinal), "ticks text");
        Need(line.Contains("cuts 2, ms mean 70.0 p95 80.0 max 80.0, queue max 5"), "cut text");
        Need(line.Contains("legacy cycles 1, ms mean 20.0"), "legacy text");
        Need(line.Contains("residual max 2E-4 p95 2E-4 ratio max 1E-1"), "residual text");
        Need(line.Contains("handoffs game speed above 1x x2, unknown x1"), "handoff text");

        string empty = new RecoverySummaryWindow(0).Format(2500);
        Need(empty == "ticks 0-2500: recovery 0 (0%), legacy 0, waiting 0; cuts 0, queue max 0; residual none; handoffs 0", "empty text: " + empty);
        Console.WriteLine("PASS recovery summary window: ownership, percentiles, nonfinite samples, text");
        return 0;
    }
}
