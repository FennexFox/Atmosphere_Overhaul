using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using AtmosphereOverhaul.Simulation;

partial class Cases
{
    NormalRecovery recovery;
    RecoveryVentHistory ventHistory;
    Exception ordinaryCycleFailure;
    readonly object engineLock = new object();
    Task simulationTask;
    bool lockExpectedForRelease;
    (int cell, float volumes, float oxygen, float temperature) mixedRelease;

    void SubmitPointVolume(int cell, float volumes)
    {
        Check(Monitor.IsEntered(engineLock) == lockExpectedForRelease);
        pendingPointVolumes.Add(cell, volumes);
    }

    void MixReleasedGasCore(int cell, float volumes, float oxygen, float temperature)
    {
        Check(Monitor.IsEntered(engineLock) == lockExpectedForRelease);
        mixedRelease = (cell, volumes, oxygen, temperature);
    }

    static void CheckReleaseOwnership()
    {
        var c = new Cases { recovery = new NormalRecovery(), simulationTask = Task.CompletedTask };
        c.SubmitVolumeAtTemperature(0, .5f, 20f, 15f);
        Check(c.pendingPointVolumes[0] == .5f && c.mixedRelease == (0, .5f, 20f, 15f));

        // A completed task still owns its handle until collection.
        c.lockExpectedForRelease = true;
        c.SubmitVolumeAtTemperature(1, 3f, 80f, 12f);
        Check(c.pendingPointVolumes[1] == 3f && c.mixedRelease == (1, 3f, 80f, 12f));

        c.lockExpectedForRelease = false;
        c.simulationTask = null;
        c.pendingPointVolumes.Clear();
        c.SubmitVolumeAtTemperature(1, 3f, 80f, 12f);
        Check(c.pendingPointVolumes[1] == 3f && c.mixedRelease == (1, 3f, 80f, 12f));
        Console.WriteLine("PASS large recovery release buffers volume and mix together under worker lock");
    }

    static void CheckDoorOfferAdmission()
    {
        var c = new Cases { recovery = new NormalRecovery(), ventHistory = new RecoveryVentHistory() };
        c.engine.ObstacleMask[0] = 0;
        c.ventHistory.Record(2, 0, 1, 0, false, 1f, doorBefore: false);
        Check(!c.CanAcceptRecoveryOffer(0) && c.CanAcceptRecoveryOffer(1));
        c.EnqueueTemperatureExternalDelta(1, 1f);
        Find.TickManager.TicksGame = 6;
        Check(c.ReserveInputs());
        c.ApplyOffers(c.reserved.Peek(), 0, 0);
        Check(c.pendingTemperatureDeltas[0] == 0f && c.pendingTemperatureDeltas[1] == 1f);

        c.ventHistory.Changes.Clear();
        c.engine.ObstacleMask[0] = 1;
        Check(c.CanAcceptRecoveryOffer(0));
        c.ventHistory.Record(7, 6, 1, 0, false, 0f, doorBefore: true);
        Check(!c.CanAcceptRecoveryOffer(0) && c.CanAcceptRecoveryOffer(1));
        c.ordinaryCycleFailure = new InvalidOperationException();
        Check(!c.CanAcceptRecoveryOffer(1));
        c.recovery = null;
        Check(c.CanAcceptRecoveryOffer(0));
        Console.WriteLine("PASS recovery offers refuse unserved door targets and accept unaffected cells");
    }

    // Exercise the real producer and drain code. The detached field receiver
    // accumulates temperature without the game engine's final clamp.
    static Cases OfferStart()
    {
        Find.TickManager.Paused = false;
        Find.TickManager.TicksGame = 900;
        var c = new Cases(width: 11, height: 5) { committedTick = 900 };
        c.engine.Mist = new Engine.Field(55);
        c.engine.heat[28] = 18;
        c.incomingMistDeltas = new float[55];
        c.incomingMixWeight = new float[55];
        c.incomingMixHeat = new float[55];
        var owner = new Thing { Map = c.map, thingIDNumber = 417 };
        Check(c.RegisterContinuousSource(owner, "trial", 28, WindowRates(.03125f, .015625f)) == 1);
        return c;
    }

    void Offer(int end)
    {
        Find.TickManager.TicksGame = end;
        bool first = end == 906;
        var oxygen = new float[55];
        var heat = new float[55];
        var water = new float[55];
        oxygen[26] = first ? .375f : .25f;
        heat[28] = first ? -.5859375f : .0625f;
        water[28] = first ? .234375f : -.25f;
        EnqueuePlantFluxBatch(new List<int> { 26, 28 }, oxygen, water, heat);
        incomingMistDeltas[28] = first ? -2 : .75f;
        incomingMixWeight[28] = first ? 1.25f : .125f;
        incomingMixHeat[28] = first ? 50 : 2;
        pendingPointVolumes.Add(30, first ? .02f : .04f);
        pendingPointVolumes.Add(24, -.03f);
    }

    int[] OfferResult() => new[] { engine.heat, engine.water, engine.Mist.Read,
            pendingTemperatureDeltas, pendingMoistureDeltas, preparedPointVolumes }
        .SelectMany(a => a.Select(Bits)).Concat(preparedPointCells)
        .Concat(new[] { (int)engine.Oxygen.Read[26], Bits(engine.PausedOxygenResidual(26)) }).ToArray();

    static void CheckOffers()
    {
        CheckDoorOfferAdmission();
        CheckReleaseOwnership();
        foreach (bool heatOnly in new[] { false, true })
        {
            var cold = new Cases();
            if (heatOnly) cold.EnqueueTemperatureExternalDelta(1, .5f);
            Find.TickManager.TicksGame = 6;
            var heatBefore = cold.incomingTemperatureDeltas;
            var waterBefore = cold.incomingMoistureDeltas;
            Check(cold.ReserveOffers(cold.reserved, Capacity, 0, 0, previewOnly: true));
            Check(cold.reserved.Count == 0 && heatBefore == cold.incomingTemperatureDeltas &&
                waterBefore == cold.incomingMoistureDeltas);
            Check(cold.ReserveInputs());
            cold.ApplyOffers(cold.reserved.Peek(), 0, 0);
            Check(cold.pendingTemperatureDeltas[1] == (heatOnly ? .5f : 0f) && cold.pendingMoistureDeltas[1] == 0);
        }
        var timely = OfferStart();
        var states = new List<int[]>();
        foreach (int end in new[] { 906, 912 })
        {
            timely.Offer(end);
            Array.Clear(timely.pendingTemperatureDeltas);
            Array.Clear(timely.pendingMoistureDeltas);
            timely.LaunchWind(end).Apply(timely.engine.VelocityX.Read, timely.engine.VelocityZ.Read);
            timely.PreparePointVolumes();
            timely.sealedTick = end;
            timely.Deliver();
            states.Add(timely.OfferResult());
        }
        Check(timely.engine.Mist.Read[28] == .75f && timely.engine.Oxygen.Read[26] == 22 &&
              timely.engine.PausedOxygenResidual(26) == -.375f);
        var late = OfferStart();
        late.Offer(906);
        var cursors = late.RateCursors().ToArray();
        Check(late.ReserveOffers(late.reserved, Capacity, 900, 0, previewOnly: true));
        Check(late.reserved.Count == 0 && late.RateCursors().SequenceEqual(cursors) &&
            late.pendingPointVolumes.Count == 2 && late.incomingTemperatureDeltas[28] == -.5859375f);
        Check(late.ReserveInputs());
        late.Offer(912);
        Check(late.ReserveInputs() && late.engine.heat[28] == 18 && late.engine.Oxygen.Read[26] == 21 &&
            late.RateCursors().SequenceEqual(timely.RateCursors()));
        // The next producer batch is already live during both drains.
        Find.TickManager.TicksGame = 913;
        Check(late.TryPair(28, 7, 8));
        late.pendingPointVolumes.Add(26, 9);
        foreach (var expected in states)
        {
            var cut = late.reserved.Peek();
            Check(late.StageOldest(0));
            bool rejected = false;
            try { late.ApplyOffers(cut, late.committedTick, late.generation); }
            catch (InvalidOperationException) { rejected = true; }
            Check(rejected);
            late.Deliver();
            Check(late.OfferResult().SequenceEqual(expected) && late.pendingPointVolumes.Single().Value == 9 &&
                late.incomingTemperatureDeltas[28] == 7 && late.incomingMoistureDeltas[28] == 8);
        }
        // Saturation must not advance the rate cursor, consume the next
        // producer batch or replace any outstanding interval.
        var full = OfferStart();
        int anchor = 900;
        for (int i = 0; i < NormalRecovery.Limit; i++)
        {
            full.Offer(anchor + 6);
            Check(full.ReserveOffers(full.reserved, NormalRecovery.Limit, anchor, 0));
            anchor += 6;
        }
        var queued = full.reserved.ToArray();
        var before = full.RateCursors().ToArray();
        full.Offer(anchor + 6);
        Check(!full.ReserveOffers(full.reserved, NormalRecovery.Limit, anchor, 0) &&
            full.reserved.SequenceEqual(queued) && !queued.Any(q => q.Claimed) &&
            full.RateCursors().SequenceEqual(before) && full.pendingPointVolumes.Count == 2 &&
            full.incomingTemperatureDeltas[28] == .0625f && full.incomingOxygenDeltas[26] == .25f);
        Console.WriteLine("PASS full recovery queue preserves prior cuts, rate cursor and pending input");

        var bad = OfferStart();
        bad.Offer(906);
        var cursor = bad.RateCursors();
        bad.incomingMixWeight[28] = 0;
        Check(!bad.ReserveInputs() && bad.reserved.Count == 0 && bad.pendingPointVolumes.Count == 2 &&
            bad.incomingOxygenDeltas[26] == .375f && bad.RateCursors().SequenceEqual(cursor));
        bad.incomingMixWeight[28] = 1.25f;
        Check(bad.ReserveInputs());
        var refused = bad.reserved.Peek();
        bad.engine.Mist = null;
        bool missing = false;
        try { bad.ApplyOffers(refused, 900, bad.generation); }
        catch (InvalidOperationException) { missing = true; }
        Check(missing && !refused.Claimed && bad.engine.heat[28] == 18 && bad.engine.Oxygen.Read[26] == 21);
        Console.WriteLine("PASS delayed plant batch, oxygen residual, ordered rate, mix, mist, point order, " +
            "next offers, duplicate and missing receiver");
    }
}
