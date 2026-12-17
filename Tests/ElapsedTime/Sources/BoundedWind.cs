using System;

partial class Cases
{
    BoundedWindInputs boundedWindInputs;

    static AtmosphereSourceRates TargetWind(float x, float z, float blend) => new AtmosphereSourceRates
    {
        MaintainTargetWind = true,
        TargetWind = new Vector2 { x = x, y = z },
        TargetWindBlendPerTick = blend
    };

    BoundedWindInputs LaunchWind(int tick)
    {
        Find.TickManager.TicksGame = tick;
        Check(boundedWindInputs == null && DrainBoundedIncoming(6) == tick);
        return TakeWindInputs();
    }

    BoundedWindInputs TakeWindInputs()
    {
        var inputs = boundedWindInputs;
        Check(inputs != null);
        boundedWindInputs = null;
        return inputs;
    }

    static void RejectWind(Action apply)
    {
        try { apply(); }
        catch (InvalidOperationException) { return; }
        throw new Exception("Bounded wind accepted an invalid application");
    }

    void CheckWindHandoff()
    {
        Find.TickManager.TicksGame = 0;
        var owner = new Thing { Map = map };
        int id = RegisterContinuousSource(owner, "command", 0, TargetWind(4, -2, .5f));
        Check(id > 0);
        Find.TickManager.TicksGame = 2;
        Check(DrainBoundedIncoming(6) == 2);
        RefuseIncoming("unclaimed wind handoff");
        var old = TakeWindInputs();
        Check(continuousSources[id].LastAppliedTick == 2);

        // The command and destination change after the cut. The elapsed interval belongs to the old snapshot.
        Check(UpdateContinuousSource(owner, id, 1, TargetWind(0, 12, 1)));
        Check(incomingVelocityXDeltas == null && incomingVelocityZDeltas == null);
        var sameTick = LaunchWind(2);
        var vx = new[] { 0f, 3f };
        var vz = new[] { 2f, 5f };
        sameTick.Apply(vx, vz);
        Check(vx[0] == 0 && vz[0] == 2 && vx[1] == 3 && vz[1] == 5);
        RejectWind(() => old.Apply(vx, vx));
        RejectWind(() => old.Apply(vx, new float[1]));
        Check(vx[0] == 0 && vz[0] == 2 && vx[1] == 3 && vz[1] == 5);
        old.Apply(vx, vz);
        Check(vx[0] == 3 && vz[0] == -1 && vx[1] == 3 && vz[1] == 5);
        RejectWind(() => old.Apply(vx, vz));
        Check(vx[0] == 3 && vz[0] == -1 && vx[1] == 3 && vz[1] == 5);

        var current = LaunchWind(3);
        Check(continuousSources[id].LastAppliedTick == 3);
        Check(UnregisterContinuousSource(owner, id));
        Check(incomingVelocityXDeltas == null && incomingVelocityZDeltas == null);
        current.Apply(vx, vz);
        Check(vx[0] == 3 && vz[0] == -1 && vx[1] == 0 && vz[1] == 10);

        var empty = LaunchWind(4);
        empty.Apply(vx, vz);
        RejectWind(() => empty.Apply(vx, vz));
        Check(vx[0] == 3 && vz[0] == -1 && vx[1] == 0 && vz[1] == 10);
    }

    void CheckQueuedWind()
    {
        Find.TickManager.TicksGame = 0;
        var owner = new Thing { Map = map };
        int id = RegisterContinuousSource(owner, "flushed command", 0, TargetWind(4, -2, .5f));
        Check(id > 0);
        var vx = engine.VelocityX.Read;
        var vz = engine.VelocityZ.Read;
        vz[0] = 2;
        Find.TickManager.TicksGame = 2;
        Check(UpdateContinuousSource(owner, id, null, TargetWind(8, 4, .5f)));
        Check(continuousSources[id].LastAppliedTick == 2 && continuousSources[id].LastApplicationDeltaTicks == 2);
        Check(incomingVelocityXDeltas[0] == 3 && incomingVelocityZDeltas[0] == -3);

        var sameTick = LaunchWind(2);
        Check(vx[0] == 3 && vz[0] == -1 && incomingVelocityXDeltas[0] == 0 && incomingVelocityZDeltas[0] == 0);
        sameTick.Apply(vx, vz);
        Check(vx[0] == 3 && vz[0] == -1);

        var current = LaunchWind(3);
        current.Apply(vx, vz);
        Check(vx[0] == 5.5f && vz[0] == 1.5f);
    }

    void CheckWindOrder()
    {
        Find.TickManager.TicksGame = 0;
        var owner = new Thing { Map = map };
        Check(RegisterContinuousSource(owner, "first", 0, TargetWind(4, -4, .5f)) > 0);
        Check(RegisterContinuousSource(owner, "no blend", 0, TargetWind(9, 0, 0)) > 0);
        Check(RegisterContinuousSource(owner, "second", 0, TargetWind(-4, 8, .5f)) > 0);
        Check(RegisterContinuousSource(owner, "zero target", 1, TargetWind(0, 0, 1)) > 0);
        var inputs = LaunchWind(1);
        var vx = new[] { 0f, -3f };
        var vz = new[] { 0f, 5f };
        inputs.Apply(vx, vz);
        Check(vx[0] == -1 && vz[0] == 3 && vx[1] == 0 && vz[1] == 0);
        RejectWind(() => inputs.Apply(vx, vz));
        Check(vx[0] == -1 && vz[0] == 3 && vx[1] == 0 && vz[1] == 0);
    }

    void CheckExpiredWind()
    {
        Find.TickManager.TicksGame = 10;
        var retired = new Thing { Map = map };
        int oldId = RegisterContinuousSource(retired, "expired", 0, TargetWind(-9, 0, 1));
        Check(oldId > 0);
        retired.Destroyed = true;
        var expired = LaunchWind(10);
        var vx = new[] { 3f, 5f };
        var vz = new[] { 7f, 9f };
        expired.Apply(vx, vz);
        Check(!continuousSources.ContainsKey(oldId) && vx[0] == 3 && vz[0] == 7);

        var owner = new Thing { Map = map };
        Check(RegisterContinuousSource(owner, "fresh", 0, TargetWind(7, 3, .5f)) > 0);
        var inputs = LaunchWind(11);
        inputs.Apply(vx, vz);
        Check(vx[0] == 5 && vz[0] == 5 && vx[1] == 5 && vz[1] == 9);
    }

    // The detached engine samples the last published velocity. Hold the
    // previous result separately until the chosen publication boundary.
    float WindAfterStop(bool publishBeforeStop, bool secondTarget = false)
    {
        Find.TickManager.TicksGame = 0;
        var owner = new Thing { Map = map };
        int id = RegisterContinuousSource(owner, "late stop", 0, TargetWind(4, 0, .5f));
        Check(id > 0);
        var workerX = new float[2];
        LaunchWind(6).Apply(workerX, new float[2]);
        Check(workerX[0] == 3.9375f);
        var published = engine.VelocityX.Read;
        if (publishBeforeStop) published[0] = workerX[0];

        int other = secondTarget ? RegisterContinuousSource(owner, "second stop", 0, TargetWind(-2, 0, .5f)) : 0;
        Find.TickManager.TicksGame = 8;
        Check(UpdateContinuousSource(owner, id, null, default));
        Check(continuousSources[id].LastAppliedTick == 8);
        Check(incomingVelocityXDeltas[0] == (publishBeforeStop ? .046875f : 3f));
        // Both changes sample the same published field. Applying the first
        // delta before computing the second would change the second input.
        if (secondTarget) Check(other > 0 && UnregisterContinuousSource(owner, other));
        if (!publishBeforeStop) published[0] = workerX[0];

        LaunchWind(12).Apply(published, engine.VelocityZ.Read);
        float result = published[0];
        LaunchWind(18).Apply(published, engine.VelocityZ.Read);
        Check(published[0] == result && incomingVelocityXDeltas[0] == 0);
        return result;
    }

    void CheckFanSlots()
    {
        Find.TickManager.TicksGame = 0;
        var fan = new Thing { Map = map };
        var other = new Thing { Map = map };
        int a = RegisterContinuousSource(fan, "slot 0", 0, TargetWind(4, 0, .5f));
        int b = RegisterContinuousSource(fan, "slot 1", 1, TargetWind(0, 4, .5f));
        int c = RegisterContinuousSource(other, "overlap", 0, TargetWind(-4, 0, .5f));
        Check(a > 0 && b > 0 && c > 0 && a != b && b != c);
        var vx = new float[2];
        var vz = new float[2];
        LaunchWind(1).Apply(vx, vz);
        Check(vx[0] == -1 && vz[0] == 0 && vx[1] == 0 && vz[1] == 2);
        Check(UpdateContinuousSource(fan, b, 0, TargetWind(0, -4, .5f)));
        Check(UnregisterContinuousSource(other, c));
        Check(UnregisterContinuousSource(fan, a));
        LaunchWind(2).Apply(vx, vz);
        Check(!continuousSources.ContainsKey(a) && !continuousSources.ContainsKey(c));
        Check(vx[0] == -.5f && vz[0] == -2 && vx[1] == 0 && vz[1] == 2);
    }

    // Fan commands check the live receiver after the solve. The queued
    // command survives removal and save, including an initially blocked slot.
    static void CheckFanCut()
    {
        Find.TickManager.Paused = false;
        Find.TickManager.TicksGame = 900;
        var live = new Cases(width: 11, height: 5) { committedTick = 900, recovery = new NormalRecovery() };
        var owner = new Thing { Map = live.map, thingIDNumber = 17, Position = (4, 2), def = new FanDef { fan = true } };
        var rates = TargetWind(0, 4, .5f);
        int a = live.RegisterContinuousSource(owner, "singleFieldFan:0", 26, rates);
        int b = live.RegisterContinuousSource(owner, "singleFieldFan:1", 37, rates);
        Check(a > 0 && b > 0 && a != b);
        var guarded = new Cases(width: 11, height: 5) { committedTick = 900, recovery = new NormalRecovery() };
        var impostor = new Thing { Map = guarded.map, thingIDNumber = 18, Position = (4, 2) };
        int other = guarded.RegisterContinuousSource(impostor, "singleFieldFan:0", 37, rates);
        var mixed = new Thing { Map = guarded.map, thingIDNumber = 19, Position = (4, 2), def = new FanDef { fan = true } };
        var mixedRates = rates;
        mixedRates.TemperaturePerTick = 1;
        int mixedId = guarded.RegisterContinuousSource(mixed, "singleFieldFan:1", 37, mixedRates);
        Check(other > 0 && mixedId > 0);
        Find.TickManager.TicksGame = 906;
        guarded.engine.ObstacleMask[37] = 0;
        Check(!guarded.ReserveInputs() && guarded.reserved.Count == 0);
        guarded.engine.ObstacleMask[37] = 1;
        Check(guarded.UnregisterContinuousSource(impostor, other));
        guarded.engine.ObstacleMask[37] = 0;
        Check(!guarded.ReserveInputs() && guarded.reserved.Count == 0);
        live.engine.ObstacleMask[37] = 0;
        Check(live.ReserveInputs() && live.reserved.Peek().Wind.Count == 2);
        Check(live.reserved.Peek().Rates.Count == 0);
        Check(live.UnregisterContinuousSource(owner, a) && live.UnregisterContinuousSource(owner, b));
        var bytes = live.PackPendingOffers(live.reserved, Capacity, 900, 906, 0);
        Check(bytes != null);
        var cold = new Cases(width: 11, height: 5) { committedTick = 900, recovery = new NormalRecovery() };
        cold.engine.ObstacleMask[37] = 0;
        var pending = cold.ReadPendingOffers(bytes, Capacity, 900, 906, 0);
        Check(pending != null && pending.Count == 1);
        var cut = pending.Dequeue();
        cold.ApplyOffers(cut, 900, 0);
        var wind = new BoundedWindInputs(cold.engine.Size, cut.Wind);
        var vx = cold.engine.VelocityX.Read;
        var vz = cold.engine.VelocityZ.Read;
        cold.engine.ObstacleMask[26] = 0;
        cold.engine.ObstacleMask[37] = 1;
        wind.Apply(vx, vz, cold.engine.ObstacleMask);
        Check(vz[26] == 0 && vz[37] == 3.9375f && vz[27] == 0);
        RejectWind(() => wind.Apply(vx, vz));
        Console.WriteLine("PASS fan slots: live mask after queued removal and reload");
    }

    static void CheckBoundedWind()
    {
        CheckFanMaskReceivers();
        new Cases().CheckWindHandoff();
        new Cases().CheckQueuedWind();
        new Cases().CheckWindOrder();
        new Cases().CheckFanSlots();
        CheckFanCut();
        new Cases().CheckExpiredWind();
        Check(new Cases().WindAfterStop(true) == 3.984375f);
        Check(new Cases().WindAfterStop(false) == 6.9375f);
        Check(new Cases().WindAfterStop(true, true) == -.46875f);
        Check(new Cases().WindAfterStop(false, true) == 5.4375f);
        Console.WriteLine("Witness: stop at tick 8, early/late publication gives 3.984375 / 6.9375, " +
            "with second target -.46875 / 5.4375");
        Console.WriteLine("PASS bounded wind elapsed ownership, post-cut edits, same-tick without replay, expiry, clamping and registry order");
    }

    static void CheckFanMaskReceivers()
    {
        foreach (int kind in new[] { 0, 1, 2 })
        {
            Find.TickManager.Paused = false;
            Find.TickManager.TicksGame = 0;
            var c = new Cases(width: 11, height: 5) { recovery = new NormalRecovery() };
            var owner = new Thing { Map = c.map, thingIDNumber = 22,
                def = new FanDef { fan = kind != 1 } };
            var rates = TargetWind(4, 0, .5f);
            if (kind == 2) rates.TemperaturePerTick = 1;
            int id = c.RegisterContinuousSource(owner, "singleFieldFan:0", 1, rates);
            Check(id > 0 && c.ReceivesOffer(1, additiveOk: true) == (kind != 0));
            Find.TickManager.TicksGame = 6;
            Check(c.ReserveOffers(c.recovery.Inputs, 2, 0, 0));
            Check(c.UnregisterContinuousSource(owner, id));
            // Queued fan wind checks the live mask at application. Other
            // sources retain the rate row that pins the receiver.
            Check(c.ReceivesOffer(1, additiveOk: true) == (kind != 0));
            Check(!c.ReceivesOffer(0, additiveOk: true));
        }
        Console.WriteLine("PASS fan mask edits: live and queued fan only; foreign and mixed sources remain pinned");
    }
}
