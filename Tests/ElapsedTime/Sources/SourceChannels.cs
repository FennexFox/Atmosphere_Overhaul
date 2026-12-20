using System;
using System.Linq;

// Recovery cuts carry source oxygen, queued velocity impulses and
// source target wind. Compare each cut with the bounded launch for the same
// producer history, then round-trip the pending and open-tail codecs.
partial class Cases
{
    static readonly AtmosphereSourceRates CoolerRates = new AtmosphereSourceRates
    {
        TemperaturePerTick = -.25f, MaintainTargetWind = true,
        TargetWind = new Vector2 { x = 4, y = -2 }, TargetWindBlendPerTick = .1f
    };

    static Cases ChannelStart(bool recovering)
    {
        Find.TickManager.Paused = false;
        Find.TickManager.TicksGame = 900;
        var c = new Cases(width: 11, height: 5) { committedTick = 900,
            incomingTemperatureDeltas = new float[55], incomingMoistureDeltas = new float[55] };
        if (recovering) c.recovery = new NormalRecovery();
        c.engine.VelocityX.Read[28] = 1f;
        c.engine.VelocityZ.Read[28] = -.5f;
        Thing At(int id, int cell) => new Thing { Map = c.map, thingIDNumber = id, Position = (cell % 11, cell / 11) };
        Check(c.RegisterContinuousSource(At(31, 28), "cold", 28, CoolerRates) == 1);
        Check(c.RegisterContinuousSource(At(32, 29), "burn", 29,
            new AtmosphereSourceRates { TemperaturePerTick = .15f, OxygenPercentPerTick = -.0875f }) == 2);
        // Idle cooler or radiator: blend without a command is inactive everywhere.
        Check(c.RegisterContinuousSource(At(33, 30), "idle", 30,
            new AtmosphereSourceRates { TemperaturePerTick = .09f, TargetWindBlendPerTick = .1f }) == 3);
        // A second oxygen producer on the same cell keeps registry order.
        Check(c.RegisterContinuousSource(At(34, 29), "burn2", 29,
            new AtmosphereSourceRates { OxygenPercentPerTick = .03125f }) == 4);
        return c;
    }

    // A rate edit flushes the elapsed command into queued velocity.
    void ChannelInputs(int end)
    {
        Find.TickManager.TicksGame = end - 3;
        var rates = CoolerRates;
        rates.TargetWind = end == 906 ? new Vector2 { x = 3, y = -1 } : new Vector2 { x = 4, y = -2 };
        Check(UpdateContinuousSource(continuousSources[1].Owner, 1, null, rates));
        Find.TickManager.TicksGame = end;
    }

    int[] ChannelResult() => new[] { pendingTemperatureDeltas, pendingMoistureDeltas, engine.VelocityX.Read,
            engine.VelocityZ.Read }.SelectMany(a => a.Select(Bits))
        .Concat(Enumerable.Range(0, 55).SelectMany(i => new[] { (int)engine.Oxygen.Read[i],
            Bits(engine.PausedOxygenResidual(i)) })).ToArray();

    static void CheckSourceChannels()
    {
        var bounded = ChannelStart(false);
        var cut = ChannelStart(true);
        foreach (int end in new[] { 906, 912 })
        {
            bounded.ChannelInputs(end);
            cut.ChannelInputs(end);
            Array.Clear(bounded.pendingTemperatureDeltas);
            Array.Clear(cut.pendingTemperatureDeltas);
            bounded.LaunchWind(end).Apply(bounded.engine.VelocityX.Read, bounded.engine.VelocityZ.Read);

            Check(cut.ReserveInputs());
            var offer = cut.reserved.Dequeue();
            Check(offer.RateOxygen.Count == 2 && offer.RateOxygen[0] == (29, -.0875f * 6) &&
                offer.RateOxygen[1].cell == 29 && offer.Velocity.Single().cell == 28 &&
                offer.Wind.Single().cell == 28 && cut.continuousSources[1].LastApplicationDeltaTicks == 0 &&
                cut.incomingVelocityXDeltas[28] == 0 && cut.incomingVelocityZDeltas[28] == 0);
            cut.ApplyOffers(offer, cut.committedTick, 0);
            new BoundedWindInputs(55, offer.Wind).Apply(cut.engine.VelocityX.Read, cut.engine.VelocityZ.Read);
            cut.committedTick = end;
            Check(cut.ChannelResult().SequenceEqual(bounded.ChannelResult()));
        }
        Check(cut.engine.Oxygen.Read[29] < 21 && cut.engine.VelocityX.Read[28] != 1f);
        Console.WriteLine("PASS source oxygen, flushed velocity and target wind cuts equal the bounded launch over two intervals");

        // The idle blend alone is inactive: no command, no oxygen, first cut admitted.
        // Everything a cut carries, including a queued wind impulse, stays with Recovery.
        var idle = ChannelStart(false);
        idle.ChannelInputs(906);
        Check(idle.UnsupportedInputCause() == null && idle.incomingVelocityXDeltas[28] != 0);
        idle = ChannelStart(false);
        idle.continuousSources.Remove(1);
        idle.continuousSources.Remove(2);
        idle.continuousSources.Remove(4);
        Find.TickManager.TicksGame = 906;
        idle.RequireFirstRecoveryInputs(900, 906);
        Check(idle.ReserveInputs());
        var quiet = idle.reserved.Peek();
        Check(quiet.Wind == null && quiet.RateOxygen == null && quiet.Velocity == null && !quiet.HasSourceChannels);

        // Channels still outside the cut keep refusing without moving anything.
        foreach (var (rates, name) in new[] {
            (new AtmosphereSourceRates { MistPerTick = .5f }, "mist=0.5"),
            (new AtmosphereSourceRates { PressurePerTick = .5f }, "pressure=0.5"),
            (new AtmosphereSourceRates { GroundTemperaturePerTick = .5f }, "ground=0.5"),
            (new AtmosphereSourceRates { WindPerTick = new Vector2 { y = .5f } }, "wind=(0,0.5)") })
        {
            var refused = ChannelStart(false);
            refused.continuousSources[3].RatesPerTick = rates;
            Find.TickManager.TicksGame = 906;
            Check(refused.UnsupportedInputCause() == "an atmosphere source from another mod" &&
                UnsupportedSourceChannels(rates, true) != null);
            var cursors = refused.RateCursors();
            try { refused.RequireFirstRecoveryInputs(900, 906); throw new Exception("Unsupported source admitted: " + name); }
            catch (InvalidOperationException e) when (e.Message.Contains("source identity or channels 3") &&
                e.Message.Contains(name) && e.Message.Contains("1 unsupported source(s): Thing=1")) { }
            Check(!refused.ReserveInputs() && refused.reserved.Count == 0 && cursors.SequenceEqual(refused.RateCursors()));
        }
        var pressure = ChannelStart(false);
        pressure.incomingPressureDeltas = new float[55];
        Check(pressure.UnsupportedInputCause() == null);
        pressure.incomingPressureDeltas[28] = 1;
        Check(pressure.UnsupportedInputCause() == "a pressure change from another mod");
        Find.TickManager.TicksGame = 906;
        try { pressure.RequireFirstRecoveryInputs(900, 906); throw new Exception("Pressure impulse admitted"); }
        catch (InvalidOperationException e) when (e.Message.StartsWith("Unsupported first recovery inputs: pressure count=1 first=28")) { }
        // While a pressure change waits for Legacy it does not pin its cell.
        var held = ChannelStart(true);
        held.incomingPressureDeltas = new float[55];
        held.incomingPressureDeltas[40] = 1;
        Check(held.ReceivesOffer(40, additiveOk: true));
        held.recoveryFallback = "a pressure change from another mod";
        Check(!held.ReceivesOffer(40, additiveOk: true));
        // Neither does a live source. A rate in a queued cut still does.
        held.recoveryFallback = null;
        var direct = new Thing { Map = held.map, thingIDNumber = 35, Position = (30 % 11, 30 / 11) };
        int wind = held.RegisterContinuousSource(direct, "direct", 41,
            new AtmosphereSourceRates { WindPerTick = new Vector2 { x = .5f } });
        Check(wind > 0 && held.ReceivesOffer(41, additiveOk: true) && held.ReceivesOffer(29, additiveOk: true));
        held.recoveryFallback = held.UnsupportedInputCause();
        Check(held.recoveryFallback != null && !held.ReceivesOffer(41, additiveOk: true) && !held.ReceivesOffer(29, additiveOk: true));
        held.recoveryFallback = null;
        held.incomingPressureDeltas = null;
        Check(held.UnregisterContinuousSource(direct, wind));
        Find.TickManager.TicksGame = 906;
        Check(held.ReserveOffers(held.recovery.Inputs, 2, 900, 0));
        held.recoveryFallback = "held";
        Check(held.ReceivesOffer(29, additiveOk: true) && !held.ReceivesOffer(40, additiveOk: true));
        var closed = ChannelStart(true);
        closed.ChannelInputs(906);
        closed.engine.ObstacleMask[28] = 0;
        Check(!closed.ReserveInputs() && closed.incomingVelocityXDeltas[28] != 0);
        Console.WriteLine("PASS idle blend is inert; mist, pressure, ground and direct wind sources, pressure impulses " +
            "and closed velocity targets still refuse");

        CheckSourceChannelCodecs();
    }

    // Floor mats and fires heat the ground. The heat lands once, before the
    // step, also on a cell that closed meanwhile, and survives a save.
    static void CheckGroundHeat()
    {
        Find.TickManager.Paused = false;
        Find.TickManager.TicksGame = 900;
        Cases Start(int tick) => new Cases(width: 11, height: 5) { committedTick = tick,
            incomingTemperatureDeltas = new float[55], incomingMoistureDeltas = new float[55] };
        void Heat(Cases c, int cell, float heat)
        {
            c.incomingGroundTemperatureDeltas = c.incomingGroundTemperatureDeltas ?? new float[55];
            c.incomingGroundTemperatureDeltas[cell] += heat;
        }
        var live = Start(900);
        live.recovery = new NormalRecovery();
        Heat(live, 28, 11.25f);
        Heat(live, 30, .5f);
        Find.TickManager.TicksGame = 906;
        live.RequireFirstRecoveryInputs(900, 906);
        Check(live.incomingGroundTemperatureDeltas[28] == 11.25f);
        Check(live.ReserveInputs() && live.reserved.Peek().Ground.SequenceEqual(new[] { (28, 11.25f), (30, .5f) }) &&
            live.incomingGroundTemperatureDeltas.All(v => v == 0) && !live.reserved.Peek().HasSourceChannels);
        Find.TickManager.TicksGame = 912;
        Check(live.ReserveInputs() && live.reserved.Last().Ground == null);
        Heat(live, 4, 2f);
        Find.TickManager.TicksGame = 914;

        // Queue: the new magic, canonical and bounded.
        var bytes = live.PackPendingOffers(live.reserved, Capacity, 900, 912, 0);
        Check(bytes != null && BitConverter.ToInt32(bytes, 0) == PendingGroundMagic);
        var copy = Start(912);
        var pending = copy.ReadPendingOffers(bytes, Capacity, 900, 912, 0);
        Check(pending != null && pending.Peek().Ground.SequenceEqual(live.reserved.Peek().Ground) &&
            pending.Last().Ground == null && copy.PackPendingOffers(pending, Capacity, 900, 912, 0).SequenceEqual(bytes));
        var data = bytes.Take(bytes.Length - DigestBytes).ToArray();
        Check(copy.ReadPendingOffers(SealPayload(data.Take(data.Length - 4).ToArray()), Capacity, 900, 912, 0) == null);
        pending.Peek().Ground.Clear();
        Check(BitConverter.ToInt32(copy.PackPendingOffers(pending, Capacity, 900, 912, 0), 0) == PendingMagic);
        var forged = live.PackPendingOffers(live.reserved, Capacity, 900, 912, 0).Take(data.Length).ToArray();
        BitConverter.GetBytes(PendingSourceChannelsMagic).CopyTo(forged, 0);
        Check(copy.ReadPendingOffers(SealPayload(forged), Capacity, 900, 912, 0) == null);
        foreach (var bad in new[] { (28, 0f), (28, float.NaN), (55, 1f), (30, 1f) })
        {
            pending.Peek().Ground.Clear();
            pending.Peek().Ground.AddRange(new[] { bad, (30, .5f) });
            Check(copy.PackPendingOffers(pending, Capacity, 900, 912, 0) == null);
        }

        // Open tail, alone and together with a velocity impulse.
        Find.TickManager.Paused = true;
        foreach (bool wind in new[] { false, true })
        {
            var tail = Start(912);
            Heat(tail, 4, 2f);
            if (wind) { tail.incomingVelocityXDeltas = new float[55]; tail.incomingVelocityZDeltas = new float[55]; tail.incomingVelocityXDeltas[7] = 1; }
            var open = tail.CapturePartialWindow(914, true, true);
            Check(open != null && BitConverter.ToInt32(open, 0) == GroundPartialMagic && tail.CapturePartialWindow(914, true) == null);
            var restored = Start(912);
            Check(!restored.RestorePartialWindow(open, 914) && restored.RestorePartialWindow(open, 914, true) &&
                restored.incomingGroundTemperatureDeltas.SequenceEqual(tail.incomingGroundTemperatureDeltas) &&
                restored.CapturePartialWindow(914, true, true).SequenceEqual(open));
            var busy = Start(912);
            Heat(busy, 1, 1f);
            Check(!busy.RestorePartialWindow(open, 914, true) && busy.incomingGroundTemperatureDeltas[4] == 0);
        }
        Find.TickManager.Paused = false;

        // A missing field refuses before anything is claimed.
        var cut = live.reserved.Dequeue();
        try { live.ApplyOffers(cut, 900, 0); throw new Exception("Missing ground field admitted"); }
        catch (InvalidOperationException e) when (e.Message == "Missing ground target.") { }
        Check(!cut.Claimed);
        live.engine.GroundTemperature = Enumerable.Repeat(10f, 55).ToArray();
        live.engine.ObstacleMask[30] = 0;
        live.ApplyOffers(cut, 900, 0);
        Check(live.engine.GroundTemperature[28] == 21.25f && live.engine.GroundTemperature[30] == 10.5f &&
            live.engine.GroundTemperature.Sum() == 550f + 11.75f && live.incomingGroundTemperatureDeltas[4] == 2f);

        // The mat's reading counts each heat once: in the live input, in a queued
        // cut, or in the published field while the paid cut still waits for removal.
        var mat = Start(912);
        Check(!mat.TryGetGroundWithQueuedHeat(28, out _));
        mat.recovery = new NormalRecovery();
        mat.engine.GroundTemperature = Enumerable.Repeat(10f, 55).ToArray();
        mat.engine.PublishSnapshot();
        bool Reads(float expected) => mat.TryGetGroundWithQueuedHeat(28, out float value) && value == expected;
        Heat(mat, 28, 4f);
        Check(Reads(14f));
        Find.TickManager.TicksGame = 918;
        Check(mat.ReserveOffers(mat.recovery.Inputs, 2, 912, 0) && Reads(14f));
        Heat(mat, 28, 2f);
        Find.TickManager.TicksGame = 924;
        Check(mat.ReserveOffers(mat.recovery.Inputs, 2, 918, 0) && Reads(16f));
        var paid = mat.recovery.Inputs.Peek();
        mat.ApplyOffers(paid, 912, 0);
        Check(paid.Claimed && Reads(16f));
        mat.PublishCycle(paid);
        Check(Reads(16f) && mat.engine.GroundTemperatureSnapshot[28] == 14f);
        mat.recovery.Inputs.Dequeue();
        Check(Reads(16f));

        var nan = Start(912);
        Heat(nan, 3, float.NaN);
        Find.TickManager.TicksGame = 918;
        Check(!nan.ReserveInputs() && nan.reserved.Count == 0);
        Console.WriteLine("PASS ground heat is cut, applied once and round-trips in the queue and the open tail");
    }

    // A cut takes the blast wind and pressure that arrived in its six ticks,
    // pays each share once, and carries them through a save.
    static void CheckExplosionCuts()
    {
        const int Limit = 4;
        Find.TickManager.Paused = false;
        Find.TickManager.TicksGame = 900;
        Cases Start(int tick) => new Cases(width: 11, height: 5) { committedTick = tick,
            incomingTemperatureDeltas = new float[55], incomingMoistureDeltas = new float[55] };
        var live = Start(900);
        live.recovery = new NormalRecovery();
        live.incomingExplosionVelocityX = new float[55];
        live.incomingExplosionVelocityZ = new float[55];
        live.incomingExplosionPressureResidue = new float[55];
        // Two overlapping blasts with opposite signs, and pressure with no wind.
        live.incomingExplosionVelocityX[28] += 8f;
        live.incomingExplosionVelocityX[28] -= 3f;
        live.incomingExplosionVelocityZ[28] = -2f;
        live.incomingExplosionPressureResidue[28] = 4f;
        live.incomingExplosionPressureResidue[30] = -1.5f;
        live.recoveryBlast = true;
        Find.TickManager.TicksGame = 906;
        live.RequireFirstRecoveryInputs(900, 906);
        // An edit may block a blast cell. A pressure change from another mod still pins.
        Check(live.ReceivesOffer(28) && !live.ReceivesOffer(28, additiveOk: true));
        Check(live.ReserveOffers(live.recovery.Inputs, 8, 900, 0));
        var first = live.recovery.Inputs.Peek();
        Check(first.Explosion && first.Blast.SequenceEqual(new[] { (28, 5f, -2f, 4f), (30, 0f, 0f, -1.5f) }) &&
            !live.recoveryBlast && live.incomingExplosionVelocityX.Concat(live.incomingExplosionVelocityZ)
                .Concat(live.incomingExplosionPressureResidue).All(v => v == 0));
        Check(live.ReceivesOffer(28) && !live.ReceivesOffer(28, additiveOk: true));
        // Later pressure comes without a new request. Heat alone still marks its cut.
        live.incomingExplosionPressureResidue[28] = .25f;
        Find.TickManager.TicksGame = 912;
        Check(live.ReserveOffers(live.recovery.Inputs, 8, 906, 0));
        live.recoveryBlast = true;
        Find.TickManager.TicksGame = 918;
        Check(live.ReserveOffers(live.recovery.Inputs, 8, 912, 0));
        Find.TickManager.TicksGame = 924;
        Check(live.ReserveOffers(live.recovery.Inputs, 8, 918, 0));
        var cuts = live.recovery.Inputs.ToArray();
        Check(cuts[1].Explosion && cuts[1].Blast.Single() == (28, 0f, 0f, .25f) &&
            cuts[2].Explosion && cuts[2].Blast == null && !cuts[3].Explosion && cuts[3].Blast == null);

        // Queue: the new magic, canonical and bounded.
        var bytes = live.PackPendingOffers(live.recovery.Inputs, Limit, 900, 924, 0);
        Check(bytes != null && BitConverter.ToInt32(bytes, 0) == PendingBlastMagic);
        var copy = Start(924);
        var pending = copy.ReadPendingOffers(bytes, Limit, 900, 924, 0);
        Check(pending != null && pending.Zip(cuts, (a, b) => a.Explosion == b.Explosion &&
                (a.Blast == null ? b.Blast == null : a.Blast.SequenceEqual(b.Blast))).All(ok => ok) &&
            copy.PackPendingOffers(pending, Limit, 900, 924, 0).SequenceEqual(bytes));
        var data = bytes.Take(bytes.Length - DigestBytes).ToArray();
        Check(copy.ReadPendingOffers(SealPayload(data.Take(data.Length - 4).ToArray()), Limit, 900, 924, 0) == null);
        var forged = (byte[])data.Clone();
        BitConverter.GetBytes(PendingGroundMagic).CopyTo(forged, 0);
        Check(copy.ReadPendingOffers(SealPayload(forged), Limit, 900, 924, 0) == null);
        foreach (var bad in new[] { (28, 0f, 0f, 0f), (28, float.NaN, 0f, 0f), (28, 0f, 0f, float.PositiveInfinity), (55, 1f, 0f, 0f), (30, 1f, 0f, 0f) })
        {
            pending.Peek().Blast.Clear();
            pending.Peek().Blast.AddRange(new[] { bad, (30, 0f, 0f, 1f) });
            Check(copy.PackPendingOffers(pending, Limit, 900, 924, 0) == null);
        }
        pending.Peek().Blast.Clear();
        pending.Peek().Blast.Add((28, 1f, 0f, 0f));
        pending.Peek().Explosion = false;
        Check(copy.PackPendingOffers(pending, Limit, 900, 924, 0) == null);
        foreach (var cut in pending) { cut.Blast = null; cut.Explosion = false; }
        Check(BitConverter.ToInt32(copy.PackPendingOffers(pending, Limit, 900, 924, 0), 0) == PendingMagic);

        // A missing receiver refuses before anything is claimed.
        try { live.ApplyOffers(cuts[0], 900, 0); throw new Exception("Missing blast target admitted"); }
        catch (InvalidOperationException e) when (e.Message == "Missing explosion target.") { }
        Check(!cuts[0].Claimed);
        live.pendingExplosionVelocityX = new float[55];
        live.pendingExplosionVelocityZ = new float[55];
        live.engine.stored = new float[55];
        live.engine.ObstacleMask[30] = 0;
        live.ApplyOffers(cuts[0], 900, 0);
        Check(live.pendingExplosionVelocityX[28] == 5f && live.pendingExplosionVelocityZ[28] == -2f &&
            live.engine.stored[28] == 4000f && live.engine.stored[30] == 0f && live.engine.stored.Sum() == 4000f &&
            live.pendingExplosionVelocityX.Sum() == 5f);
        try { live.ApplyOffers(cuts[0], 900, 0); throw new Exception("Blast paid twice"); }
        catch (InvalidOperationException) { }
        Check(live.engine.stored.Sum() == 4000f);

        var nan = Start(924);
        nan.incomingExplosionPressureResidue = new float[55];
        nan.incomingExplosionPressureResidue[3] = float.NaN;
        Find.TickManager.TicksGame = 930;
        Check(!nan.ReserveInputs() && nan.reserved.Count == 0);
        Console.WriteLine("PASS explosion wind and pressure are cut, applied once, dropped on a blocked cell and round-trip in the queue");
    }

    static void CheckSourceChannelCodecs()
    {
        var live = ChannelStart(true);
        live.ChannelInputs(906);
        Check(live.ReserveInputs());
        live.ChannelInputs(912);
        Check(live.ReserveInputs() && live.reserved.All(cut => cut.HasSourceChannels));
        // Leave one flushed impulse open in the tail.
        Find.TickManager.TicksGame = 914;
        Check(live.UpdateContinuousSource(live.continuousSources[1].Owner, 1, null, CoolerRates));
        Find.TickManager.Paused = true;

        var bytes = live.PackPendingOffers(live.reserved, Capacity, 900, 912, 0);
        Check(bytes != null && BitConverter.ToInt32(bytes, 0) == PendingSourceChannelsMagic);
        var copy = new Cases(width: 11, height: 5) { committedTick = 912,
            incomingTemperatureDeltas = new float[55], incomingMoistureDeltas = new float[55] };
        var pending = copy.ReadPendingOffers(bytes, Capacity, 900, 912, 0);
        Check(pending != null && copy.PackPendingOffers(pending, Capacity, 900, 912, 0).SequenceEqual(bytes));
        foreach (var (a, b) in live.reserved.Zip(pending, (a, b) => (a, b)))
            Check(a.RateOxygen.SequenceEqual(b.RateOxygen) && a.Velocity.SequenceEqual(b.Velocity) &&
                a.Wind.Select(w => (w.cell, Bits(w.target.x), Bits(w.target.y), Bits(w.blend)))
                    .SequenceEqual(b.Wind.Select(w => (w.cell, Bits(w.target.x), Bits(w.target.y), Bits(w.blend)))));

        // The new version is canonical; a corrupt or truncated section is refused.
        var data = bytes.Take(bytes.Length - DigestBytes).ToArray();
        var empty = live.reserved.Select(cut => new IntervalOffers { End = cut.End, Generation = 0,
            PointCells = new int[0], PointVolumes = new float[0] }).ToArray();
        var old = live.PackPendingOffers(new System.Collections.Generic.Queue<IntervalOffers>(empty), Capacity, 900, 912, 0);
        Check(BitConverter.ToInt32(old, 0) == PendingMagic &&
            copy.ReadPendingOffers(old, Capacity, 900, 912, 0)?.All(cut => !cut.HasSourceChannels) == true);
        var forged = old.Take(old.Length - DigestBytes).ToArray();
        BitConverter.GetBytes(PendingSourceChannelsMagic).CopyTo(forged, 0);
        Check(copy.ReadPendingOffers(SealPayload(forged), Capacity, 900, 912, 0) == null);
        Check(copy.ReadPendingOffers(SealPayload(data.Take(data.Length - 4).ToArray()), Capacity, 900, 912, 0) == null);
        var badWind = (byte[])data.Clone();
        BitConverter.GetBytes(Bits(0f)).CopyTo(badWind, data.Length - 4);
        Check(copy.ReadPendingOffers(SealPayload(badWind), Capacity, 900, 912, 0) == null);

        // Open tail: the queued impulse travels under its own magic and restores once.
        var tail = new Cases(width: 11, height: 5) { committedTick = 912,
            incomingTemperatureDeltas = (float[])live.incomingTemperatureDeltas.Clone(),
            incomingMoistureDeltas = (float[])live.incomingMoistureDeltas.Clone(),
            incomingVelocityXDeltas = (float[])live.incomingVelocityXDeltas.Clone(),
            incomingVelocityZDeltas = (float[])live.incomingVelocityZDeltas.Clone() };
        Check(tail.incomingVelocityXDeltas[28] != 0);
        var open = tail.CapturePartialWindow(914, true, true);
        Check(open != null && BitConverter.ToInt32(open, 0) == VelocityPartialMagic &&
            tail.CapturePartialWindow(914, true) == null);
        var restored = new Cases(width: 11, height: 5) { committedTick = 912,
            incomingTemperatureDeltas = new float[55], incomingMoistureDeltas = new float[55] };
        Check(!restored.RestorePartialWindow(open, 914) && restored.RestorePartialWindow(open, 914, true) &&
            !restored.RestorePartialWindow(open, 914, true));
        Check(restored.incomingVelocityXDeltas.Select(Bits).SequenceEqual(tail.incomingVelocityXDeltas.Select(Bits)) &&
            restored.incomingVelocityZDeltas.Select(Bits).SequenceEqual(tail.incomingVelocityZDeltas.Select(Bits)) &&
            restored.CapturePartialWindow(914, true, true).SequenceEqual(open));
        var busy = new Cases(width: 11, height: 5) { committedTick = 912,
            incomingTemperatureDeltas = new float[55], incomingMoistureDeltas = new float[55],
            incomingVelocityXDeltas = new float[55] };
        busy.incomingVelocityXDeltas[3] = 1;
        Check(!busy.RestorePartialWindow(open, 914, true));
        Find.TickManager.Paused = false;
        Console.WriteLine("PASS versioned pending cuts and open tail round-trip source channels; older layouts keep their magic");
    }
}
