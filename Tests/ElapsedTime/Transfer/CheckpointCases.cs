using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using AtmosphereOverhaul.Simulation;

partial class BoundaryTransfer
{
    const int CheckpointMap = 7, CheckpointTick = 240;

    static double[] CheckpointPrivateHistory(DuctNetwork graph, string name)
        => (double[])typeof(DuctNetwork).GetField(name, BindingFlags.Instance | BindingFlags.NonPublic).GetValue(graph);

    static IEnumerable<double[]> CheckpointHistoryRows(DuctNetwork graph)
    {
        foreach (var row in Fields(graph)) yield return row;
        yield return graph.GrilleQ;
        yield return graph.ChainQ;
        yield return Spins(graph);
        foreach (string name in new[] { "grilleQPrev", "chainQPrev", "grilleThrottle", "chainThrottle" })
            yield return CheckpointPrivateHistory(graph, name);
        yield return graph.GasAmountRef;
        foreach (var fields in new[] { graph.GasConc, graph.GasTakeCarry, graph.GasGiveCarry })
            foreach (var entry in fields.OrderBy(pair => pair.Key, StringComparer.Ordinal))
                yield return entry.Value;
    }

    static long[] CheckpointBits(double[] row) => row?.Select(BitConverter.DoubleToInt64Bits).ToArray();

    static bool SameCheckpointBits(double[] a, double[] b)
        => a == null ? b == null : b != null && CheckpointBits(a).SequenceEqual(CheckpointBits(b));

    static string[][] CheckpointKeys(DuctNetwork graph)
        => new[] { graph.GasConc, graph.GasTakeCarry, graph.GasGiveCarry }
            .Select(map => map.Keys.OrderBy(key => key, StringComparer.Ordinal).ToArray()).ToArray();

    static Action UnchangedCheckpointReceiver(DuctNetwork graph, string context)
    {
        var rows = CheckpointHistoryRows(graph).ToArray();
        var copies = rows.Select(row => row == null ? null : (double[])row.Clone()).ToArray();
        var keys = CheckpointKeys(graph);
        var nodes = (int[])graph.NodeCell.Clone();
        var layers = (byte[])graph.NodeLayer.Clone();
        var grilles = (DuctNetwork.GrilleSpec[])graph.Grilles.Clone();
        var fans = (DuctNetwork.FanSpec[])graph.Fans.Clone();
        var pending = graph.PendingGas.ToArray();
        var openings = (float[])graph.GrilleOpening.Clone();
        var fanSpeed = (float[])graph.FanSpeed.Clone();
        bool prepared = graph.Prepared, recorded = graph.Recorded;
        return () => {
            var actual = CheckpointHistoryRows(graph).ToArray();
            Need(rows.Length == actual.Length && actual.Select((row, i) => ReferenceEquals(row, rows[i]) &&
                 SameCheckpointBits(copies[i], row)).All(v => v), context + " changed live numeric history");
            Need(keys.Zip(CheckpointKeys(graph), (a, b) => a.SequenceEqual(b)).All(v => v)
                 && nodes.SequenceEqual(graph.NodeCell) && layers.SequenceEqual(graph.NodeLayer)
                 && grilles.SequenceEqual(graph.Grilles) && fans.SequenceEqual(graph.Fans)
                 && pending.SequenceEqual(graph.PendingGas) && openings.SequenceEqual(graph.GrilleOpening)
                 && fanSpeed.SequenceEqual(graph.FanSpeed) && prepared == graph.Prepared && recorded == graph.Recorded,
                 context + " changed live identity or ownership");
        };
    }

    static void RejectCheckpoint(DuctNetwork graph, Action action, string context)
    {
        var unchanged = UnchangedCheckpointReceiver(graph, context);
        bool rejected = false;
        try { action(); }
        catch (InvalidOperationException) { rejected = true; }
        Need(rejected, context + " accepted");
        unchanged();
    }

    static double[] PrepareCheckpointStep(DuctNetwork graph, float fanCommand)
    {
        graph.FanSpeed[0] = fanCommand;
        Array.Copy(new[] { .625f, 1f, .375f, .875f }, graph.GrilleOpening, graph.Grilles.Length);
        var stored = Enumerable.Range(0, 55).Select(i => (i - 25) * 3.625f).ToArray();
        var temperature = Enumerable.Range(0, 55).Select(i => 15f + i * .125f).ToArray();
        var zero = new float[55];
        graph.PrepareStep(stored, 101325, temperature, zero, zero, Enumerable.Repeat(1f, 55).ToArray(), .37, 8, .125);
        Need(graph.Prepared, "checkpoint control prepared");
        var flows = new double[graph.Grilles.Length];
        graph.EvaluateFlows(stored.Select(p => p / 8).ToArray(), flows, null);
        Need(flows.All(double.IsFinite) && flows.Any(q => q != 0), "checkpoint control affine response");
        return flows;
    }

    static DuctNetwork CheckpointSource()
    {
        var graph = Line();
        var flows = PrepareCheckpointStep(graph, .82f);
        graph.Record(flows, new double[graph.Grilles.Length]);
        graph.FinishStep(101325);
        Need(!graph.Prepared && graph.RegressionFanSpin(0) > 0, "settled fan history control");

        for (int i = 0; i < graph.NodeCount; i++)
        {
            graph.NodeT[i] = 17.1923 + .067 * i;
            graph.NodeVapor[i] = .004166066 + .00013 * i;
            graph.NodeMist[i] = .0001066 + .00007 * i;
            graph.NodeOxygen[i] = 20.613 + .012 * i;
            graph.NodePressureAbs[i] = 101123.2314 + .14 * i;
            graph.NodeAmount[i] = .4827 + .0123 * i;
        }
        graph.GasAmountRef = graph.NodeAmount.Select(amount => amount + 1e-11).ToArray();
        graph.GasConc.Add("tracer", graph.NodeAmount.Select(amount => (amount - .4) * .9375).ToArray());
        graph.GasConc.Add("vapor", graph.NodeVapor.Select(value => value * .953125).ToArray());
        graph.GasTakeCarry.Add("vapor", new[] { .031, .061, .091, .121 });
        graph.GasTakeCarry.Add("tracer", new[] { .4, 0, .125, .375 });

        // Keep previous/current flow and throttle distinct so the next solve uses retained history.
        for (int i = 0; i < graph.ChainCount; i++) graph.ChainQ[i] = -.36 + i * .019;
        for (int i = 0; i < graph.GrilleQ.Length; i++) graph.GrilleQ[i] = i % 2 == 0 ? .41 : -.41;
        double start = .651;
        foreach (string field in new[] { "grilleQPrev", "chainQPrev", "grilleThrottle", "chainThrottle" })
        {
            var history = CheckpointPrivateHistory(graph, field);
            for (int i = 0; i < history.Length; i++) history[i] = start + .013 * i;
            start += .037;
        }
        return graph;
    }

    void CheckBoundedHistory()
    {
        var source = CheckpointSource();
        string payload = source.CaptureBoundedHistory(CheckpointMap, CheckpointTick, true);
        string saved = Persist(payload);
        Need(!string.IsNullOrEmpty(payload) && payload == saved, "checkpoint payload string round trip");

        ductSaved = CaptureDuctCells(source);
        ductGrilleFlowSaved = source.Grilles.Select((g, i) => (g.Id, Q: (float)source.GrilleQ[i]))
            .ToDictionary(pair => pair.Id, pair => pair.Q);
        var receiver = Line(reverse: true);
        TransferDuctState(null, receiver);
        receiver.GasAmountRef = (double[])receiver.NodeAmount.Clone();
        Need(!SameLayout(source, receiver) && receiver.GasConc.Count == source.GasConc.Count
             && receiver.GasTakeCarry.Count == 0 && receiver.GasGiveCarry.Count == 0, "reordered Legacy receiver control");
        var unchanged = UnchangedCheckpointReceiver(receiver, "successful detached restore");
        var restored = receiver.RestoreBoundedHistory(CheckpointMap, CheckpointTick, true, saved);
        unchanged();
        Need(!ReferenceEquals(restored, receiver) && !ReferenceEquals(restored, source) && SameLayout(source, restored),
             "restored original graph order as a detached object");
        Need(restored.CaptureBoundedHistory(CheckpointMap, CheckpointTick, true) == payload, "exact checkpoint recapture");
        var before = CheckpointHistoryRows(source).ToArray();
        var after = CheckpointHistoryRows(restored).ToArray();
        Need(before.Length == after.Length && before.Zip(after, (a, b) => !ReferenceEquals(a, b) &&
             SameCheckpointBits(a, b)).All(v => v) && CheckpointKeys(source).Zip(CheckpointKeys(restored),
             (a, b) => a.SequenceEqual(b)).All(v => v), "restored independent lossless history arrays and species");

        var uninterrupted = PrepareCheckpointStep(source, .375f);
        var resumed = PrepareCheckpointStep(restored, .375f);
        Need(SameCheckpointBits(source.Ys, restored.Ys) && SameCheckpointBits(source.F0s, restored.F0s)
             && SameCheckpointBits(uninterrupted, resumed) && SameCheckpointBits(Spins(source), Spins(restored)),
             "restored next PrepareStep and flow differ from uninterrupted history");

        CheckCheckpointRejections(payload);
        Console.WriteLine("PASS settled duct checkpoint ordering, bitwise next response, and detached rejection");
    }

    static void CheckCheckpointRejections(string payload)
    {
        var receiver = Line();
        RejectCheckpoint(receiver, () => receiver.RestoreBoundedHistory(CheckpointMap+1, CheckpointTick, true, payload), "wrong map");
        RejectCheckpoint(receiver, () => receiver.RestoreBoundedHistory(CheckpointMap, CheckpointTick+1, true, payload), "wrong tick");
        RejectCheckpoint(receiver, () => receiver.RestoreBoundedHistory(CheckpointMap, CheckpointTick, false, payload), "unsettled receiver");

        var data = Convert.FromBase64String(payload);
        var body = data.Take(data.Length - 32 - 3).ToArray();
        string checkedTruncation = Convert.ToBase64String(body.Concat(SHA256.HashData(body)).ToArray());
        data[data.Length - 33] ^= 1;
        string corrupted = Convert.ToBase64String(data);
        foreach (var (label, invalid) in new[] { ("malformed payload", "?"), ("checksum tamper", corrupted),
                                               ("valid checksum over truncated body", checkedTruncation) })
            RejectCheckpoint(receiver, () => receiver.RestoreBoundedHistory(CheckpointMap, CheckpointTick, true, invalid), label);

        var changed = new (string label, Action<DuctNetwork> edit)[] {
            ("replaced grille", g => g.Grilles[0].Id += 100),
            ("replaced fan", g => g.Fans[0].Id += 100),
            ("changed fan direction", g => g.Fans[0].DirX *= -1),
            ("prepared receiver", g => g.Prepared = true),
            ("pending receiver", g => g.PendingGas.Add(new DuctGasStep())),
            ("overlapping receiver takes", g => g.GasTakeCarry.Add("tracer", new[] { .1, 0, 0, 0 })),
            ("overlapping receiver gives", g => g.GasGiveCarry.Add("tracer", new[] { .1, 0, 0, 0 })),
        };
        foreach (var (label, edit) in changed)
        {
            var candidate = Line();
            edit(candidate);
            RejectCheckpoint(candidate, () => candidate.RestoreBoundedHistory(CheckpointMap, CheckpointTick, true, payload), label);
        }
        var split = Line(split: true);
        RejectCheckpoint(split, () => split.RestoreBoundedHistory(CheckpointMap, CheckpointTick, true, payload), "split topology");
        var extended = new DuctNetwork(receiver.Width, receiver.Height, receiver.NodeCell.Concat(new[] {35}).ToArray(),
                                       receiver.Grilles, receiver.Fans);
        Need(extended.ComponentCount == 1, "connected changed topology control");
        RejectCheckpoint(extended, () => extended.RestoreBoundedHistory(CheckpointMap, CheckpointTick, true, payload), "changed connected topology");

        var capture = Line();
        RejectCheckpoint(capture, () => capture.CaptureBoundedHistory(CheckpointMap, CheckpointTick, false), "unsettled capture");
        foreach (var (label, edit) in new (string, Action<DuctNetwork>)[] {
            ("pending capture", g => g.PendingGas.Add(new DuctGasStep())),
            ("prepared capture", g => g.Prepared = true),
            ("give balance still carried at capture", g => g.GasGiveCarry.Add("tracer", new[] { 0d, 0, .25, 0 })),
        })
        {
            capture = Line();
            edit(capture);
            RejectCheckpoint(capture, () => capture.CaptureBoundedHistory(CheckpointMap, CheckpointTick, true), label);
        }
    }
}
