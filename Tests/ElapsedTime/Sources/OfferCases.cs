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

    void SubmitPointVolume(int cell, float volumes)
    {
        Check(Monitor.IsEntered(engineLock) == lockExpectedForRelease);
        pendingPointVolumes.Add(cell, volumes);
    }

    static void CheckReleaseOwnership()
    {
        var c = new Cases { recovery = new NormalRecovery(), simulationTask = Task.CompletedTask };
        c.engine.OnConnectivityRead = () => Check(Monitor.IsEntered(c.engineLock) == c.lockExpectedForRelease);
        c.SubmitVolumeAtTemperature(0, .5f, 20f, 15f);
        Check(c.pendingPointVolumes[0] == .5f && c.incomingOxygenOperations.Count == 1 &&
            c.incomingOxygenOperations[0].Value == 20f && c.incomingMixHeat[0] == 7.5f);

        // A completed task still owns its handle until collection.
        c.lockExpectedForRelease = true;
        c.SubmitVolumeAtTemperature(1, 3f, 80f, 12f);
        Check(c.pendingPointVolumes[1] == 3f && c.incomingOxygenOperations.Count == 2 &&
            c.incomingOxygenOperations[1].Value == 80f && c.incomingMixHeat[1] == 12f);

        c.lockExpectedForRelease = false;
        c.simulationTask = null;
        c.pendingPointVolumes.Clear();
        c.SubmitVolumeAtTemperature(1, 3f, 80f, 12f);
        Check(c.pendingPointVolumes[1] == 3f && c.incomingOxygenOperations.Count == 3);
        Console.WriteLine("PASS large recovery release queues oxygen operations with point volumes");
    }

    static void CheckMistEditBoundary()
    {
        const int cell = 28;
        Cases Make()
        {
            var c = new Cases(width: 11, height: 5) { recovery = new NormalRecovery() };
            c.engine.Mist = new Engine.Field(55);
            return c;
        }
        foreach (var (withdrawal, first) in new[] { (0f, false), (-.5f, false), (-.5f, true), (-1f, false), (-1f, true) })
        foreach (bool closeBeforeReservation in new[] { false, true })
        foreach (bool reopen in new[] { false, true })
        {
            var c = Make();
            Find.TickManager.TicksGame = 0;
            Find.TickManager.Paused = false;
            Check(c.CanAcceptRecoveryOffer(cell));
            if (first) c.EnqueueExternalDeltas(cell, new AtmosphereDeltas { Mist = withdrawal }, 1);
            c.EnqueueExternalDeltas(cell, new AtmosphereDeltas { Mist = 1, Temperature = 2 }, 1);
            if (!first && withdrawal != 0)
                c.EnqueueExternalDeltas(cell, new AtmosphereDeltas { Mist = withdrawal }, 1);
            float expected = reopen ? 1 + withdrawal : 0;
            c.EnqueueExternalDeltas(cell+1, new AtmosphereDeltas { Mist = 3 }, 1);
            Check(!c.ReceivesOffer(cell, additiveOk: true) && c.ReceivesOffer(cell));
            if (closeBeforeReservation) c.engine.ObstacleMask[cell] = 0;
            Find.TickManager.TicksGame = 6;
            Check(c.ReserveOffers(c.recovery.Inputs, Capacity, 0, 0));
            Check(!c.ReceivesOffer(cell, additiveOk: true) && c.ReceivesOffer(cell));
            c.engine.ObstacleMask[cell] = 0;
            var bytes = c.PackPendingOffers(c.recovery.Inputs, Capacity, 0, 6, 0);
            Check(bytes != null);
            var cold = Make();
            Check(cold.ReadPendingOffers(bytes, Capacity, 0, 6, 0) == null);
            cold.engine.ObstacleMask[cell] = 0;
            var restored = cold.ReadPendingOffers(bytes, Capacity, 0, 6, 0);
            Check(restored?.Count == 1);
            if (reopen) cold.engine.ObstacleMask[cell] = 1;
            var cut = restored.Peek();
            cold.ApplyOffers(cut, 0, 0);
            Check(cut.Claimed && cold.engine.Mist.Read[cell] == expected &&
                cold.engine.Mist.Read[cell+1] == 3 && cold.pendingTemperatureDeltas[cell] == 2);
            cold.engine.ObstacleMask[cell] = 1;
            try { cold.ApplyOffers(cut, 0, 0); throw new Exception("Replayed spray"); }
            catch (InvalidOperationException) { }
            Check(cold.engine.Mist.Read[cell] == expected);
            Check(!cold.ValidRelease(cell, float.NaN, 0, 0));
            cold.engine.ObstacleMask[cell] = 0;
            Check(!cold.ValidRelease(cell, -1, 0, 0) && cold.ValidRelease(cell, 1, 1, 20) && !cold.ValidRelease(cell, 1, 0, 20));
        }
        Console.WriteLine("PASS queued mist uses application mask through reload, without redistribution or replay");
    }

    static void CheckGasEditBoundary()
    {
        const int cell = 28;
        Cases Make()
        {
            var c = new Cases(width: 11, height: 5) { recovery = new NormalRecovery() };
            c.engine.Oxygen.Read[cell] = c.engine.Oxygen.Snapshot[cell] = 20;
            c.engine.heat[cell] = 16;
            return c;
        }
        foreach (float volume in new[] { -.0333333f * 10 / 5, .5f, 1.5f })
        foreach (bool closeEarly in new[] { false, true })
        foreach (bool reopen in new[] { false, true })
        {
            var c = Make();
            Find.TickManager.TicksGame = 6;
            Find.TickManager.Paused = false;
            c.engine.FaceOpenX[cell] = 1;
            c.EnqueueOxygenExternalDelta(cell, 2);
            if (volume < 0) c.SubmitPointVolume(cell, volume);
            else c.SubmitVolumeAtTemperature(cell, volume, 80, 10);
            c.EnqueueOxygenExternalDelta(cell, -1);
            c.EnqueueTemperatureExternalDelta(cell, 3);
            Check(c.ReceivesOffer(cell) && !c.ReceivesOffer(cell, additiveOk: true));
            if (closeEarly) c.engine.ObstacleMask[cell] = 0;
            Check(c.ReserveOffers(c.recovery.Inputs, Capacity, 0, 0));
            Check(c.ReceivesOffer(cell) && !c.ReceivesOffer(cell, additiveOk: true));
            c.engine.ObstacleMask[cell] = 0;
            var bytes = c.PackPendingOffers(c.recovery.Inputs, Capacity, 0, 6, 0);
            Check(bytes != null);
            var cold = Make();
            cold.engine.ObstacleMask[cell] = 0;
            var pending = cold.ReadPendingOffers(bytes, Capacity, 0, 6, 0);
            Check(pending?.Count == 1);
            if (reopen) cold.engine.ObstacleMask[cell] = 1;
            var cut = pending.Peek();
            cold.ApplyOffers(cut, 0, 0);
            float fraction = reopen ? Math.Clamp(volume, 0, 1) : 0;
            Check(cut.Claimed && cold.preparedPointVolumes.Single() == volume &&
                cold.pendingTemperatureDeltas[cell] == 3 && cold.engine.heat[cell] == 16 - 6 * fraction &&
                cold.engine.Oxygen.Read[cell] + cold.engine.PausedOxygenResidual(cell) == 21 + 58 * fraction);
            if (volume > 1) Check(cold.engine.Oxygen.Read[cell+1] + cold.engine.PausedOxygenResidual(cell+1) == 50.5f);
        }
        Console.WriteLine("PASS gas mask changes, checkpoint, reopening, ordered additions and surviving burst neighbor");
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

    // A handoff that cannot drain the queue gives every waiting term back.
    // The control never queued a cut, so both must hold the same live inputs.
    static void CheckReturnedOffers()
    {
        Cases Make()
        {
            var c = OfferStart();
            c.recovery = new NormalRecovery { Committed = 900, Observed = 900 };
            c.incomingOxygenOperations = new List<OxygenOperation>();
            foreach (var buffer in new Action<Cases>[] { o => o.incomingVelocityXDeltas = new float[55], o => o.incomingVelocityZDeltas = new float[55],
                o => o.incomingGroundTemperatureDeltas = new float[55], o => o.incomingExplosionVelocityX = new float[55],
                o => o.incomingExplosionVelocityZ = new float[55], o => o.incomingExplosionPressureResidue = new float[55],
                o => o.incomingTemperatureDeltas = new float[55], o => o.incomingMoistureDeltas = new float[55] }) buffer(c);
            return c;
        }
        void Produce(Cases c, int end)
        {
            Find.TickManager.TicksGame = end;
            float n = (end - 900) / 6;
            c.incomingTemperatureDeltas[28] += .5f * n; c.incomingMoistureDeltas[28] -= .25f * n; c.incomingMistDeltas[28] -= .125f * n;
            c.incomingMixWeight[28] += .25f; c.incomingMixHeat[28] += 5f * n;
            c.incomingVelocityXDeltas[26] += n; c.incomingVelocityZDeltas[26] -= n; c.incomingGroundTemperatureDeltas[27] += 2f * n;
            c.incomingExplosionVelocityX[25] += n; c.incomingExplosionVelocityZ[25] -= n; c.incomingExplosionPressureResidue[25] += .5f * n;
            c.incomingOxygenOperations = c.incomingOxygenOperations ?? new List<OxygenOperation>();
            c.incomingOxygenOperations.Add(new OxygenOperation(26, n, 0f));
            c.incomingOxygenOperations.Add(new OxygenOperation(26, 10f * n, .5f));
            c.pendingPointVolumes.TryGetValue(30, out float old); c.pendingPointVolumes[30] = old + .25f * n;
        }
        IEnumerable<float[]> Buffers(Cases c) => new[] { c.incomingMistDeltas, c.incomingMixWeight, c.incomingMixHeat, c.incomingVelocityXDeltas,
            c.incomingVelocityZDeltas, c.incomingGroundTemperatureDeltas, c.incomingExplosionVelocityX, c.incomingExplosionVelocityZ, c.incomingExplosionPressureResidue };
        Cases control = Make(), queued = Make();
        foreach (int end in new[] { 906, 912, 918 })
        {
            Produce(control, end);
            Produce(queued, end);
            // The last batch has no cut yet.
            if (end != 918) Check(queued.ReserveOffers(queued.recovery.Inputs, NormalRecovery.Limit, end - 6, 0));
        }
        Check(queued.recovery.Inputs.Count == 2 && queued.incomingTemperatureDeltas[28] == 1.5f && !queued.recoveryBlast);
        queued.recovery.Inputs.Last().Claimed = true;
        bool refused = false;
        try { queued.ReturnRecoveryInputs(); } catch (InvalidOperationException) { refused = true; }
        Check(refused && queued.incomingTemperatureDeltas[28] == 1.5f && queued.recovery.Inputs.Count == 2);
        queued.recovery.Inputs.Last().Claimed = false;
        // Captured mover steps return ahead of a later capture, oldest cut first.
        AirMoverStep Step(int inlet) => new AirMoverStep { Inlet = inlet, Outlet = inlet + 1, ElapsedTicks = 6f };
        queued.recovery.Environment.Enqueue(new RecoverySample { Movers = new[] { Step(1), Step(2) } });
        queued.recovery.Environment.Enqueue(new RecoverySample { Movers = new[] { Step(3) } });
        queued.pendingAirMovers.Add(Step(4));
        queued.ReturnRecoveryInputs();
        Check(queued.recovery.Inputs.Count == 0 && queued.recovery.Environment.Count == 0 && queued.recoveryBlast &&
            queued.pendingAirMovers.Select(s => s.Inlet).SequenceEqual(new[] { 1, 2, 3, 4 }));
        foreach (var (a, b) in Buffers(queued).Zip(Buffers(control), (a, b) => (a, b))) Check(a.SequenceEqual(b));
        Check(queued.pendingPointVolumes.Count == 1 && queued.pendingPointVolumes[30] == control.pendingPointVolumes[30]);
        Check(queued.incomingOxygenOperations.Select(o => (o.Cell, o.Value, o.Fraction)).SequenceEqual(
            control.incomingOxygenOperations.Select(o => (o.Cell, o.Value, o.Fraction))));
        // The source was charged for both cuts. Its share returns as queued heat and water.
        Check(queued.incomingTemperatureDeltas[28] == control.incomingTemperatureDeltas[28] + 12 * .03125f &&
            queued.incomingMoistureDeltas[28] == control.incomingMoistureDeltas[28] + 12 * .015625f &&
            queued.continuousSources.Values.Single().LastAppliedTick == 912 && control.continuousSources.Values.Single().LastAppliedTick == 900);
        Check(queued.queuedCondensate.Count == 1 && queued.queuedCondensate[28] == (.75f, .375f));
        queued.ReturnRecoveryInputs();
        Check(Buffers(queued).Zip(Buffers(control), (a, b) => a.SequenceEqual(b)).All(same => same));
        Console.WriteLine("PASS a handoff returns every waiting input once, in order, and refuses a claimed cut");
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
        CheckMistEditBoundary();
        CheckGasEditBoundary();
        CheckReleaseOwnership();
        CheckReturnedOffers();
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

    // additive oxygen on a blocked cell is accepted and added there
    // as Legacy does; blocked gas mixing expires and non-finite values stay refused.
    static void CheckBlockedOxygenOperations()
    {
        const int cell = 28;
        var c = new Cases(width: 11, height: 5) { recovery = new NormalRecovery() };
        c.engine.Oxygen.Read[cell] = c.engine.Oxygen.Snapshot[cell] = 20;
        c.engine.ObstacleMask[cell] = 0;
        Check(c.ValidOxygenOperation(new OxygenOperation(cell, -0.0145f, 0f)));
        Check(c.ValidOxygenOperation(new OxygenOperation(cell, 50f, .5f)));
        Check(!c.ValidOxygenOperation(new OxygenOperation(cell, float.NaN, 0f)));
        Check(!c.ValidOxygenOperation(new OxygenOperation(cell, float.PositiveInfinity, 0f)));
        Check(!c.ValidOxygenOperation(new OxygenOperation(55, -1f, 0f)) && !c.ValidOxygenOperation(new OxygenOperation(-1, -1f, 0f)));
        Find.TickManager.TicksGame = 6;
        c.EnqueueOxygenExternalDelta(cell, -2f);
        Check(c.AdditiveRefusal(0, 6, true) == null || !c.AdditiveRefusal(0, 6, true).Contains("oxygen operations"));
        Check(c.ReserveInputs());
        c.ApplyOffers(c.reserved.Dequeue(), 0, 0);
        Check(c.engine.Oxygen.Read[cell] + c.engine.PausedOxygenResidual(cell) == 18f);
        c.engine.ObstacleMask[cell] = 1;

        // Temperature and moisture queued on an open cell whose door then
        // closes are added to that cell; a velocity impulse there is scaled
        // by the live mask (dropped), all as Legacy.
        var d = new Cases(width: 11, height: 5) { recovery = new NormalRecovery() };
        Find.TickManager.TicksGame = 0;
        d.EnqueueTemperatureExternalDelta(cell, 2f);
        d.EnqueueMoistureExternalDelta(cell, .5f);
        d.EnqueueVelocityExternalDelta(cell, 3f, -4f);
        d.engine.ObstacleMask[cell] = 0;
        Find.TickManager.TicksGame = 6;
        Check(d.ReserveInputs());
        float vx0 = d.engine.VelocityX.Read[cell], vz0 = d.engine.VelocityZ.Read[cell];
        d.ApplyOffers(d.reserved.Dequeue(), 0, 0);
        Check(d.pendingTemperatureDeltas[cell] == 2f && d.pendingMoistureDeltas[cell] == .5f);
        Check(d.engine.VelocityX.Read[cell] == vx0 && d.engine.VelocityZ.Read[cell] == vz0);
        // Non-finite stays refused.
        var e = new Cases(width: 11, height: 5) { recovery = new NormalRecovery() };
        Find.TickManager.TicksGame = 0;
        e.EnqueueTemperatureExternalDelta(cell, float.NaN);
        e.engine.ObstacleMask[cell] = 0;
        Find.TickManager.TicksGame = 6;
        Check(!e.ReserveInputs());
        Console.WriteLine("PASS additive oxygen, temperature, moisture and velocity on a blocked cell follow Legacy; non-finite refused");
    }

    static void CheckOxygenMix()
    {
        const int cell = 28;
        Cases Start(bool active, byte initial)
        {
            var c = new Cases(width: 11, height: 5);
            if (active) c.recovery = new NormalRecovery();
            c.engine.Oxygen.Read[cell] = c.engine.Oxygen.Snapshot[cell] = initial;
            Find.TickManager.TicksGame = 6;
            return c;
        }
        void Receive(Cases c)
        {
            if (c.recovery == null)
            {
                c.RequireFirstRecoveryInputs(0, 6);
                c.ActivateRecoveryOxygen();
                c.recovery = new NormalRecovery();
            }
            Check(c.ReserveInputs());
            c.ApplyOffers(c.reserved.Peek(), 0, 0);
        }
        foreach (bool active in new[] { false, true })
        {
            var c = Start(active, 20);
            c.MixReleasedGasCore(cell, .5f, 100, 10);
            c.MixReleasedGasCore(cell, .5f, 100, 10);
            Receive(c);
            Check(c.engine.Oxygen.Read[cell] == 80 && c.engine.PausedOxygenResidual(cell) == 0);

            var ordered = Start(active, 20);
            ordered.MixReleasedGasCore(cell, .5f, 100, 10);
            ordered.EnqueueOxygenExternalDelta(cell, 10);
            ordered.MixReleasedGasCore(cell, .5f, 100, 10);
            Receive(ordered);
            Check(ordered.engine.Oxygen.Read[cell] == 85);

            var clipped = Start(active, 50);
            clipped.EnqueueOxygenExternalDelta(cell, 80);
            clipped.EnqueueOxygenExternalDelta(cell, -80);
            clipped.MixReleasedGasCore(cell, .5f, 100, 10);
            Receive(clipped);
            Check(clipped.engine.Oxygen.Read[cell] == 60);
        }

        var legacy = Start(false, 20);
        legacy.MixReleasedGasCore(cell, .5f, 100, 10);
        legacy.MixReleasedGasCore(cell, .5f, 100, 10);
        legacy.DrainExternalIncomingDeltasUnsafe();
        Check(legacy.engine.Oxygen.Read[cell] == 100 && legacy.firstCutOxygen.Count == 0);

        // Compare independent replacement arithmetic to one cut per event
        // and a single cut containing all events. Keep the snapshot frozen.
        var immediate = Start(true, 20);
        var grouped = Start(true, 20);
        double expected = 20;
        int tick = 0;
        foreach (var (value, fraction) in new[] { (100f, .5f), (20f, .5f), (-80f, 0f),
            (3.125f, 1f), (65.25f, .75f), (90f, 0f), (0f, .5f), (-10f, 0f), (20f, .25f) })
        {
            expected = fraction == 0 ? Math.Clamp(expected + value, 0, 100) :
                expected * (1 - fraction) + value * fraction;
            foreach (var owner in new[] { immediate, grouped })
                if (fraction == 0) owner.EnqueueOxygenExternalDelta(cell, value);
                else owner.MixReleasedGasCore(cell, fraction, value, 10);
            Find.TickManager.TicksGame = tick += 6;
            Check(immediate.ReserveInputs());
            immediate.ApplyOffers(immediate.reserved.Dequeue(), immediate.committedTick, 0);
            immediate.committedTick = tick;
            Check(immediate.engine.Oxygen.Read[cell] + immediate.engine.PausedOxygenResidual(cell) == expected);
        }
        Find.TickManager.TicksGame = 6;
        Receive(grouped);
        Check(grouped.engine.Oxygen.Read[cell] + grouped.engine.PausedOxygenResidual(cell) == expected);
        var refused = Start(false, 20);
        refused.EnqueueOxygenExternalDelta(cell, 10);
        refused.EnqueueOxygenExternalDelta(cell, -10);
        // Invalid mixing fractions must still refuse the first cut.
        lock (refused.incomingDeltasLock) refused.QueueOxygenOperationLocked(cell, 50f, 1.5f);
        refused.engine.ObstacleMask[cell] = 0;
        try { refused.RequireFirstRecoveryInputs(0, 6); throw new Exception("Invalid first cut"); }
        catch (InvalidOperationException) { }
        // Trial diagnostic: every offending continuous source is named with its channels.
        var sourced = Start(false, 21);
        var mister = new Thing { Map = sourced.map, thingIDNumber = 7, Position = (cell % 11, cell / 11) };
        var vent = new Thing { Map = sourced.map, thingIDNumber = 8, Position = (cell % 11, cell / 11) };
        Check(sourced.RegisterContinuousSource(mister, "mist", cell,
            new AtmosphereSourceRates { TemperaturePerTick = .1f, MistPerTick = -.001f }) > 0);
        Check(sourced.RegisterContinuousSource(vent, "vent", cell,
            new AtmosphereSourceRates { PressurePerTick = .1f }) > 0);
        try { sourced.RequireFirstRecoveryInputs(0, 6); throw new Exception("Unsupported source first cut"); }
        catch (InvalidOperationException e) when (
            e.Message.StartsWith("Unsupported first recovery inputs: source identity or channels ") &&
            e.Message.Contains("mist=-0.001") &&
            e.Message.Contains("2 unsupported source(s): Thing=2")) { }
        Check(refused.firstCutOxygen.Count == 3 && refused.incomingOxygenDeltas[cell] == 0 &&
            refused.incomingOxygenOperations == null);
        var spread = Start(true, 20);
        spread.engine.FaceOpenX[cell] = 1f;
        spread.MixReleasedGasCore(cell, 1.5f, 80, 10);
        Receive(spread);
        Check(spread.engine.Oxygen.Read[cell] == 80 && spread.engine.Oxygen.Read[cell + 1] == 50 &&
            spread.engine.PausedOxygenResidual(cell + 1) == .5f && spread.engine.Oxygen.Read[cell - 1] == 21);
        var receipt = Start(true, 20);
        receipt.engine.Mist = new Engine.Field(55);
        receipt.EnqueueExternalDeltas(cell, new AtmosphereDeltas { OxygenPercent = 10 }, .5f);
        var plant = new float[55];
        plant[cell] = -1;
        receipt.EnqueuePlantFluxBatch(new List<int> { cell }, plant, new float[55], new float[55]);
        Check(receipt.ReceivesOffer(cell) && !receipt.ReceivesOffer(cell + 1));
        Check(!receipt.ReserveOffers(receipt.recovery.Inputs, 0, 0, 0) && receipt.incomingOxygenOperations.Count == 2);
        Check(receipt.ReserveOffers(receipt.recovery.Inputs, 2, 0, 0) && receipt.ReceivesOffer(cell));
        var cut = receipt.recovery.Inputs.Dequeue();
        Check(!receipt.ReceivesOffer(cell));
        Check(!cut.Claimed && receipt.engine.Oxygen.Read[cell] == 20);
        lock (receipt.engineLock)
        {
            receipt.ApplyOffers(cut, 0, 0);
            Check(receipt.engine.Oxygen.Read[cell] == 24);
            receipt.MixReleasedGasCore(cell, .5f, 100f, 10f);
            receipt.EnqueueOxygenExternalDelta(cell, 10);
            receipt.MixReleasedGasCore(cell, .5f, 100f, 10f);
            Find.TickManager.TicksGame = 12;
            Check(receipt.ReserveOffers(receipt.reserved, 2, 6, 0));
            cut = receipt.reserved.Dequeue();
            receipt.ApplyOffers(cut, 6, 0);
            Check(receipt.engine.Oxygen.Read[cell] == 86);
        }
        Console.WriteLine("PASS first and active cuts 80/85, Legacy 100, clipping, mixed sources, residuals and neighboring cells");
    }

    static class LocalAtmosphereSettings
    {
        public static class Default { public const float MinimumTemperatureCelsius = -273.15f; }
    }
}

partial class Engine
{
    // This receiver applies the same temperature to all three detached planes.
    public Engine Temperature => this;
    public float[] Read => heat;
    public float[] Write => heat;
    public float[] Snapshot => heat;
}
