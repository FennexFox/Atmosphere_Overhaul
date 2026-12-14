using System;
using System.Linq;
using System.Text;
using AtmosphereOverhaul.Simulation;
using Kind = AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind;

partial class Cases
{
    static void CheckPendingEnvironment()
    {
        const int size = 250 * 250, tick = 613, target = 4829;
        const string species = "AO_BlindSmoke";
        var graph = StoppedBranch(false);
        graph.GasAmountRef = (double[])graph.NodeAmount.Clone();
        graph.GasConc.Add(species, new double[graph.NodeCount]);
        graph.GasTakeCarry.Add(species, new double[4]);
        graph.GasGiveCarry.Add(species, new[] { 1.5, .125, .375, .5 });
        var preview = graph.PreviewBoundedCheckpoint(0, tick, true, new DuctDeliveries(0, 250, 250));
        var graphBytes = Encoding.UTF8.GetBytes(preview.Delivery + "\n" + preview.History);
        var owner = new Cases(0, 250, 250) { committedTick = 612, incomingTemperatureDeltas = new float[size],
            incomingMoistureDeltas = new float[size] };
        owner.engine.ObstacleMask[512] = 0;
        var wallDebt = new float[size];
        var heatDebt = new float[size];
        wallDebt[511] = -9.6e-6f;
        wallDebt[513] = 9.6e-6f;
        heatDebt[512] = -.00003257076f; // An intervening edit closed the original cell.
        owner.engine.InstallPendingProjection((wallDebt, heatDebt));
        var state = new NormalRecovery { Committed = 600, Observed = 612, Launch = 603, CompletedAt = 608,
            Generation = 1, LastCanopy = 606 };
        var active = new float[size];
        active[2323] = .375f;
        var wall = new WallLeakPairs { Count = 1, A = new[] { 511 }, B = new[] { 513 },
            AirConductance = new[] { .125f }, HeatConductance = new[] { .25f } };
        var prior = new WallLeakPairs { Count = 1, A = new[] { 511 }, B = new[] { 513 },
            AirConductance = new[] { .5f }, HeatConductance = new[] { .25f } };
        var ids = graph.Grilles.Select(g => g.Id).ToArray();
        Find.TickManager.Paused = false;
        foreach (int end in new[] { 606, 612 })
        {
            bool first = end == 606;
            Find.TickManager.TicksGame = end;
            Check(owner.TryPair(2323, first ? -.125f : .375f, .5f));
            Check(owner.ReserveOffers(state.Inputs, NormalRecovery.Limit, end - 6, state.Generation));
            var sample = new RecoverySample { FanAtCut = first ? 1 : 0, Pressure = 90883.65f, Sun = 42,
                Wind = new Vector2 { x = first ? -3 : .125f, y = -0f }, Temperature = 11, Humidity = .7f,
                Skin = first ? (float?)null : .25f, Wall = first ? prior : wall,
                Layout = new AffineCycleAdmission.PoweredLayout(graph.Fans[0].Id, ids, first ? 11 : 15) };
            if (first) { sample.Canopy = new float[size]; sample.Canopy[2323] = .625f; }
            state.Environment.Enqueue(sample);
        }
        Find.TickManager.TicksGame = tick;
        Find.TickManager.Paused = true;
        Check(owner.TryPair(2323, .03125f, .5f));
        Find.TickManager.TicksGame = 612;
        Check(owner.CapturePartialWindow(612, true, true, true) == null);
        var exact = owner.CapturePartialWindow(612, true, true, true, includeBoundary: true);
        var clone = new Cases(0, 250, 250) { committedTick = 612, incomingTemperatureDeltas = new float[size],
            incomingMoistureDeltas = new float[size] };
        clone.engine.ObstacleMask[512] = 0;
        Check(exact != null && !clone.RestorePartialWindow(exact, 612, true) &&
            clone.RestorePartialWindow(exact, 612, true, includeBoundary: true) &&
            clone.incomingTemperatureDeltas[2323] == .03125f);
        Find.TickManager.TicksGame = tick;
        var tail = owner.CapturePartialWindow(tick, true, true, true);
        var offers = owner.PackPendingOffers(state.Inputs, NormalRecovery.Limit, 600, 612, 1);
        Check(tail != null && offers != null);
        byte[] Pack(NormalRecovery queue, float[] canopy, WallLeakPairs current) =>
            owner.PackEnvironment(queue, tick, 6, canopy, current, graph, Kind.EndpointFan, target, offers, tail, graphBytes);
        var bytes = Pack(state, active, wall);
        Check(bytes != null && graph.GasGiveCarry[species][0] == 1.5);
        var restored = StoppedBranch(true).RestoreBoundedHistory(0, tick, true, preview.History);
        var record = owner.ReadEnvironment(bytes, tick, restored, Kind.EndpointFan, target, offers, tail, graphBytes);
        Check(record != null && record.State.CompletedAt == 608 && record.State.Committed == 600 &&
            record.State.Observed == 612 && record.State.Launch == 603 && record.State.Generation == 1 &&
            record.CanopyTick == 6 && record.Canopy[2323] == .375f && record.State.LastCanopy == 606 &&
            record.State.Environment.First().Canopy[2323] == .625f &&
            record.State.Environment.First().Layout.OpeningFor(target) == 0 &&
            record.State.Environment.Last().Layout.OpeningFor(target) == 1 &&
            record.State.Environment.First().Wall.AirConductance[0] == .5f &&
            record.State.Environment.Last().Wall.AirConductance[0] == .125f &&
            Pack(record.State, record.Canopy, record.Wall).SequenceEqual(bytes));
        string interval = owner.PreviewRecoveryInterval(state, tick, 6, active, wall, graph, Kind.EndpointFan,
            target, tail, preview.Delivery, preview.History);
        Check(interval != null);
        owner.committedTick = 611;
        var stale = owner.CapturePartialWindow(tick, true, true, true);
        Check(stale != null && owner.PreviewRecoveryInterval(state, tick, 6, active, wall, graph,
            Kind.EndpointFan, target, stale, preview.Delivery, preview.History) == null);
        owner.committedTick = 612;
        wall.B[0] = 514;
        Reject(Pack(state, active, wall));
        wall.B[0] = 513;
        string delivery = preview.Delivery, history = preview.History;
#if RW17_SCRIBE
        (interval, delivery, history) = RoundTripPending(interval, delivery, history);
#endif
        var receiver = new Cases(0, 250, 250) { committedTick = 612, incomingTemperatureDeltas = new float[size],
            incomingMoistureDeltas = new float[size] };
        receiver.engine.ObstacleMask[512] = 0;
        var receipt = receiver.PreviewRestoredInterval(interval, tick, restored, Kind.EndpointFan, target, delivery, history);
        Check(receipt != null && receipt.Tail.SequenceEqual(tail) && receiver.engine.CanReceiveProjection() &&
            receipt.Projection.wall.SequenceEqual(wallDebt) && receipt.Projection.heat.SequenceEqual(heatDebt));
        var ledger = DuctDeliveries.Restore(0, 250, 250, delivery);
        foreach (var bad in new[] { "", interval.Substring(0, interval.Length - 1), "R2|x", "R2|||", "R1|" + interval.Substring(3) })
            Check(receiver.PreviewRestoredInterval(bad, tick, restored, Kind.EndpointFan, target, delivery, history) == null);
        Check(receiver.PreviewRestoredInterval(interval, tick, restored, Kind.EndpointFan, target,
            "1:0:250:250:0", history) == null);
        Check(receiver.PreviewRestoredInterval(interval, tick, restored, Kind.EndpointFan, target,
            delivery, history + "x") == null);
        Check(!receiver.partialRestored && receiver.reserved.Count == 0 && restored.GasGiveCarry.Count == 0);
        // A canonical empty ledger has no payment to return. Require the
        // same graph/history join and reject a stale oxygen grid before install.
        var empty = new DuctDeliveries(0, 250, 250);
        var blank = StoppedBranch(true).RestoreBoundedHistory(0, tick, true, history);
        var quiet = owner.PreviewRecoveryInterval(state, tick, 6, active, wall, blank, Kind.EndpointFan,
            target, tail, empty.Capture(), history);
        var idle = new Cases(0, 250, 250) { committedTick = 612, incomingTemperatureDeltas = new float[size],
            incomingMoistureDeltas = new float[size] };
        idle.engine.ObstacleMask[512] = 0;
        var idleRecord = idle.PreviewRestoredInterval(quiet, tick, blank, Kind.EndpointFan, target, empty.Capture(), history);
        idle.engine.Oxygen.Read[2323]++;
        Check(!idle.RestorePendingInputs(idleRecord, tick, blank, empty, empty.Capture(), history) &&
            !idle.partialRestored && idle.engine.CanReceiveProjection() && idle.incomingTemperatureDeltas[2323] == 0);
        idle.engine.Oxygen.Read[2323]--;
        Check(idle.RestorePendingInputs(idleRecord, tick, blank, empty, empty.Capture(), history) &&
            blank.GasGiveCarry.Count == 0 && idle.incomingTemperatureDeltas[2323] == .03125f);
        receiver.committedTick = 600;
        Check(!receiver.RestorePendingInputs(receipt, tick, restored, ledger, delivery, history));
        receiver.committedTick = 612;
        Check(!receiver.RestorePendingInputs(receipt, tick, restored, new DuctDeliveries(0, 250, 250), delivery, history));
        Check(!receiver.partialRestored && receiver.engine.CanReceiveProjection() && restored.GasGiveCarry.Count == 0);
        Check(receiver.RestorePendingInputs(receipt, tick, restored, ledger, delivery, history));
        Check(!receiver.RestorePendingInputs(receipt, tick, restored, ledger, delivery, history) &&
            !ledger.ReturnToSurvivors(0, restored, true, history, tick));
        Check(!receiver.engine.CanReceiveProjection());
        Check(restored.GasGiveCarry[species][0] == 1.5 && ledger.Capture() == "1:0:250:250:0");
        receiver.committedTick = receipt.State.Committed;
        foreach (var input in receipt.State.Inputs) receiver.reserved.Enqueue(input);
        Check(!receiver.StageOldest(0) && receiver.reserved.Count == 2 && receiver.committedTick == 600);
        receiver.generation = receipt.State.Generation;
        Find.TickManager.Paused = false;
        foreach (int end in new[] { 606, 612, 618 })
        {
            if (end == 618)
            {
                Find.TickManager.TicksGame = end;
                Check(receiver.ReserveInputs());
            }
            Check(receiver.StageOldest(0));
            receiver.Deliver();
            Check(!receiver.TryDeliver() && receiver.committedTick == end);
        }
        Check(receiver.engine.heat[2323] == .28125f && receiver.engine.water[2323] == 1.5f &&
            receiver.reserved.Count == 0);
        var changed = (byte[])tail.Clone();
        changed[0] ^= 1;
        Check(owner.ReadEnvironment(bytes, tick, restored, Kind.EndpointFan, target, offers, changed, graphBytes) == null);
        Check(owner.ReadEnvironment(bytes, tick, restored, Kind.EndpointFan, 2341, offers, tail, graphBytes) == null);
        Check(owner.ReadEnvironment(bytes, tick, restored, Kind.EndpointFan, target, offers, tail, offers) == null);
        Check(owner.ReadEnvironment(bytes, tick + 1, restored, Kind.EndpointFan, target, offers, tail, graphBytes) == null);
        Check(owner.ReadEnvironment(bytes, tick, StoppedBranch(true), Kind.EndpointFan, target, offers, tail, graphBytes) == null);
        void Reject(byte[] payload) => Check(owner.ReadEnvironment(payload, tick, restored, Kind.EndpointFan,
            target, offers, tail, graphBytes) == null);
        Reject(SealPayload(bytes.Take(bytes.Length - DigestBytes - 1).ToArray()));
        state.CompletedAt = 602;
        Reject(Pack(state, active, wall));
        state.CompletedAt = 608;
        state.Environment.First().FanAtCut = 0;
        Reject(Pack(state, active, wall));
        state.Environment.First().FanAtCut = 1;
        state.Environment.First().Canopy[2323] = float.NaN;
        Reject(Pack(state, active, wall));
        Check(graph.GasGiveCarry[species][0] == 1.5 && state.Inputs.All(c => !c.Claimed));
        Console.WriteLine($"PASS two sampled device and wall histories, canopy turnover, clocks, graph and tail binding ({bytes.Length} bytes)");
    }
}
