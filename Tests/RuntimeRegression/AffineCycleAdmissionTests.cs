using System;
using A = AtmosphereOverhaul.Simulation.AffineCycleAdmission;

internal static class AffineCycleAdmissionTests
{
    private static void Check(bool condition, string context)
    {
        if (!condition) throw new Exception("Affine cycle admission: " + context);
    }

    internal static void Selection()
    {
        foreach (A.Eligibility e in Enum.GetValues(typeof(A.Eligibility)))
        foreach (bool opt in new[] { false, true })
        foreach (bool active in new[] { false, true })
        {
            var expected = !opt || !active ? A.Route.ExistingSelection
                : e == A.Eligibility.Supported ? A.Route.AffineCandidate : A.Route.Reject;
            Check(A.Select(opt, active, e) == expected, $"selection {opt}/{active}/{e}");
        }
        Check(A.Select(true, true, (A.Eligibility)99) == A.Route.Reject, "invalid eligibility");
    }

    // The command receiver, not admission, is generalized in this increment.
    private static void DeviceCommandBinding()
    {
        var fans = new[] { 31, 32 };
        var speeds = new[] { .25f, .75f };
        var grilles = new[] { 41, 42, 43, 44, 45, 46 };
        var openings = new[] { 0f, .25f, 1f, .5f, .75f, 0f };
        var command = new A.DeviceCommands(fans, speeds, grilles, openings);
        // Capture owns the identities and values, not the producer arrays.
        fans[0] = 99; speeds[0] = 0; grilles[0] = 99; openings[0] = 1;
        var receivedFans = new[] { 32, 31 };
        var receivedGrilles = new[] { 46, 43, 45, 41, 44, 42 };
        var receivedSpeeds = new[] { -1f, -1f };
        var receivedOpenings = new float[6];
        command.ApplyTo(receivedFans, receivedSpeeds, receivedGrilles, receivedOpenings);
        Check(receivedSpeeds[0] == .75f && receivedSpeeds[1] == .25f &&
            receivedOpenings[0] == 0f && receivedOpenings[1] == 1f && receivedOpenings[2] == .75f &&
            receivedOpenings[3] == 0f && receivedOpenings[4] == .5f && receivedOpenings[5] == .25f,
            "general device command identities and immutable capture");
        command.RequireApplied(receivedFans, receivedSpeeds, receivedGrilles, receivedOpenings);
        byte[] encoded;
        using (var stream = new System.IO.MemoryStream())
        {
            using (var writer = new System.IO.BinaryWriter(stream, System.Text.Encoding.UTF8, true))
                command.Write(writer, receivedFans, receivedGrilles);
            encoded = stream.ToArray();
        }
        using (var reader = new System.IO.BinaryReader(new System.IO.MemoryStream(encoded)))
        {
            var decoded = A.DeviceCommands.Read(reader, receivedFans, receivedGrilles);
            decoded.RequireApplied(receivedFans, receivedSpeeds, receivedGrilles, receivedOpenings);
            Check(reader.BaseStream.Position == encoded.Length, "device codec exact consumption");
        }
        void BadPayload(byte[] payload)
        {
            using (var reader = new System.IO.BinaryReader(new System.IO.MemoryStream(payload)))
            {
                try { A.DeviceCommands.Read(reader, receivedFans, receivedGrilles); }
                catch (Exception ex) when (ex is System.IO.IOException || ex is System.IO.InvalidDataException)
                { return; }
                throw new Exception("Malformed device payload accepted.");
            }
        }
        foreach (var edit in new[] { (0, int.MaxValue), (4, 99), (8, BitConverter.SingleToInt32Bits(float.NaN)),
            (20, -1), (24, 99) })
        {
            var badPayload = (byte[])encoded.Clone();
            BitConverter.GetBytes(edit.Item2).CopyTo(badPayload, edit.Item1);
            BadPayload(badPayload);
        }
        BadPayload(encoded.AsSpan(0, encoded.Length - 1).ToArray());
        Console.WriteLine("PASS arbitrary-count command codec and malformed payload refusals");
        // Allocation observation only, not a performance gate or a game-frame measurement.
        long captureStart = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < 1024; i++)
            GC.KeepAlive(new A.DeviceCommands(receivedFans, receivedSpeeds, receivedGrilles, receivedOpenings));
        long captureBytes = GC.GetAllocatedBytesForCurrentThread() - captureStart;
        using (var stream = new System.IO.MemoryStream(encoded.Length))
        using (var writer = new System.IO.BinaryWriter(stream))
        {
            long writeStart = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 1024; i++) { stream.Position = 0; command.Write(writer, receivedFans, receivedGrilles); }
            Console.WriteLine($"Device commands 1024x2+6: capture {captureBytes} bytes; codec write {GC.GetAllocatedBytesForCurrentThread() - writeStart} bytes; payload {encoded.Length} bytes");
        }
        void Reject(Action action)
        {
            try { action(); }
            catch (InvalidOperationException) { return; }
            throw new Exception("Invalid command receiver accepted.");
        }
        receivedSpeeds[0] = .1f;
        Reject(() => command.RequireApplied(receivedFans, receivedSpeeds, receivedGrilles, receivedOpenings));
        // A late bad grille must not write an otherwise valid fan receiver.
        var bad = (int[])receivedGrilles.Clone(); bad[5] = 99;
        Reject(() => command.ApplyTo(receivedFans, receivedSpeeds, bad, receivedOpenings));
        Check(receivedSpeeds[0] == .1f && receivedOpenings[5] == .25f, "no partial command write");
        bad[5] = bad[0];
        Reject(() => command.ApplyTo(receivedFans, receivedSpeeds, bad, receivedOpenings));
        Reject(() => command.ApplyTo(new[] { 31, 31 }, receivedSpeeds, receivedGrilles, receivedOpenings));
        Reject(() => command.ApplyTo(new[] { 31 }, new float[1], receivedGrilles, receivedOpenings));
        foreach (var value in new[] { -1f, 2f, float.NaN, float.PositiveInfinity })
        {
            bool refused = false;
            try { new A.DeviceCommands(new[] { 1 }, new[] { value }, new int[0], new float[0]); }
            catch (ArgumentException) { refused = true; }
            Check(refused, "invalid command rejected");
        }
        bool duplicate = false;
        try { new A.DeviceCommands(new[] { 1 }, new[] { 0f }, new[] { 1 }, new[] { 1f }); }
        catch (ArgumentException) { duplicate = true; }
        Check(duplicate, "duplicate cross-kind identity rejected");
        var projected = command.RebindAfterEdit(receivedFans,receivedGrilles,new[]{32,33},new[]{43,47,41});
        Check(projected.SpeedFor(32)==.75f && projected.SpeedFor(33)==0f &&
            projected.OpeningFor(43)==1f && projected.OpeningFor(47)==0f && projected.OpeningFor(41)==0f &&
            command.SpeedFor(31)==.25f && command.OpeningFor(42)==.25f,"settled command projection retains only surviving IDs");
        Reject(()=>command.RebindAfterEdit(new[]{31},receivedGrilles,new[]{32},new[]{43}));
        Reject(()=>command.RebindAfterEdit(receivedFans,receivedGrilles,new[]{43},new[]{41}));
        var removed=command.RebindAfterEdit(receivedFans,receivedGrilles,new int[0],new int[0]);
        Check(removed.MatchesDevices(new int[0],new int[0]),"empty historical command projection");
        var passive = new A.DeviceCommands(new int[0], new float[0], new[] { 1, 2 }, new[] { 0f, 0f });
        passive.ApplyTo(new int[0], new float[0], new[] { 2, 1 }, new float[2]);
        var legacy = new A.PoweredLayout(31, new[] { 41, 42, 43, 44 }, 11).ToDeviceCommands(.5f);
        var oldFan = new float[1]; var oldGrilles = new float[4];
        legacy.ApplyTo(new[] { 31 }, oldFan, new[] { 44, 43, 42, 41 }, oldGrilles);
        Check(oldFan[0] == .5f && oldGrilles[0] == 1f && oldGrilles[1] == 0f &&
            oldGrilles[2] == 1f && oldGrilles[3] == 1f, "historical layout adapter");
        Reject(() => default(A.PoweredLayout).ToDeviceCommands(0f));
        Console.WriteLine("PASS arbitrary-count duct command binding (not topology admission)");
    }

    internal static void TopologyPreflight()
    {
        DeviceCommandBinding();
        A.TopologyDecision Assess(bool opt=true,bool known=true,bool compressible=true,int w=250,int h=250,
            int nodes=8,int grilles=2,int nonFloor=0,int fans=0,int skies=0,
            bool movers=false,bool temporal=false,bool schedule=true,bool allowSky=false,bool allowFan=false,bool allowJet=false,bool allClosed=false)
            => A.AssessTopology(opt,known,compressible,w,h,nodes,grilles,nonFloor,fans,skies,movers,temporal,schedule,allowSky,allowFan,allowJet,allClosed);
        void Verify(A.TopologyDecision d,A.Route route,A.TopologyReason reason)
            => Check(d.SelectedRoute==route && d.Reason==reason,"topology "+reason);
        Verify(Assess(),A.Route.AffineCandidate,A.TopologyReason.PassiveCandidate);
        Verify(Assess(allClosed:true),A.Route.ExistingSelection,A.TopologyReason.NoCoupling);
        Verify(Assess(opt:false,allClosed:true),A.Route.ExistingSelection,A.TopologyReason.NoRequest);
        Verify(Assess(allClosed:true,known:false),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Verify(Assess(allClosed:true,fans:1,allowFan:true),A.Route.AffineCandidate,A.TopologyReason.FanCandidate);
        Verify(Assess(allClosed:true,skies:1,allowSky:true),A.Route.AffineCandidate,A.TopologyReason.SkyCandidate);
        Verify(Assess(allClosed:true,movers:true,allowJet:true),A.Route.AffineCandidate,A.TopologyReason.JetCandidate);
        Verify(Assess(allClosed:true,skies:1),A.Route.Reject,A.TopologyReason.SkyBranch);
        Verify(Assess(allClosed:true,movers:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(allClosed:true,allowJet:true),A.Route.Reject,A.TopologyReason.JetSourceUnavailable);
        Verify(Assess(allClosed:true,schedule:false),A.Route.Reject,A.TopologyReason.UnsupportedSchedule);
        Verify(Assess(allClosed:true,temporal:true),A.Route.Reject,A.TopologyReason.TemporalActive);
        Verify(Assess(allClosed:true,grilles:17),A.Route.Reject,A.TopologyReason.GrilleLimit);
        Verify(Assess(opt:false,known:false,fans:5),A.Route.ExistingSelection,A.TopologyReason.NoRequest);
        Verify(Assess(compressible:false),A.Route.ExistingSelection,A.TopologyReason.NoCoupling);
        Verify(Assess(grilles:0),A.Route.ExistingSelection,A.TopologyReason.NoCoupling);
        Verify(Assess(known:false,grilles:0),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Verify(Assess(nodes:0),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Verify(Assess(nonFloor:3),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Verify(Assess(w:512,h:512,grilles:16),A.Route.AffineCandidate,A.TopologyReason.PassiveCandidate);
        Verify(Assess(w:512,h:513),A.Route.Reject,A.TopologyReason.GridLimit);
        Verify(Assess(w:int.MaxValue,h:int.MaxValue),A.Route.Reject,A.TopologyReason.GridLimit);
        Verify(Assess(grilles:17),A.Route.Reject,A.TopologyReason.GrilleLimit);
        Verify(Assess(nonFloor:1),A.Route.Reject,A.TopologyReason.NonFloorGrille);
        Verify(Assess(fans:1),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(fans:1,allowFan:true),A.Route.AffineCandidate,A.TopologyReason.FanCandidate);
        Verify(Assess(fans:2,allowFan:true),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(fans:1,skies:1,allowFan:true,allowSky:true),A.Route.Reject,A.TopologyReason.FanInstalled);
        var fan=Assess(fans:1,allowFan:true,grilles:4);
        var schedule=AtmosphereOverhaul.Debugging.RegressionFanSchedule.Parse("0:0,8:10,16:50,24:100,32:0",40);
        for(int cycle=1;cycle<=40;cycle++)
        {
            float speed=schedule.PercentAt(cycle-1)/100f;
            Verify(A.RestrictPowered(fan,4,4,speed,true,cycle),A.Route.AffineCandidate,A.TopologyReason.FanCandidate);
            Reject(A.RestrictPowered(fan,4,3,speed,true,cycle));
            Reject(A.RestrictPowered(fan,4,4,speed==0f ? 1f : 0f,true,cycle));
        }
        foreach(int cycle in new[]{0,41}) Reject(A.RestrictPowered(fan,4,4,0f,true,cycle));
        foreach(int n in new[]{3,4})
            Verify(A.RestrictPowered(fan,4,n,1f,true),A.Route.AffineCandidate,A.TopologyReason.FanCandidate);
        void Reject(A.TopologyDecision decision) =>
            Verify(decision,A.Route.Reject,A.TopologyReason.UnsupportedPoweredLayout);
        foreach(float speed in new[]{0f,.1f,.5f,.999f,float.NaN,float.PositiveInfinity})
            Reject(A.RestrictPowered(fan,4,4,speed,true));
        foreach(int n in new[]{0,1,2,5}) Reject(A.RestrictPowered(fan,4,n,1f,true));
        Reject(A.RestrictPowered(fan,3,3,1f,true));
        Reject(A.RestrictPowered(fan,4,4,1f,false));
        var ids=new[]{11,12,13,14};
        A.TopologyDecision Bound(int id,int mask) =>
            A.RestrictPowered(fan,4,3,1f,true,layout:new A.PoweredLayout(id,ids,mask));
        var prior=Bound(15,7).Powered;
        Check(A.MapDomain(1,2,0,0,true)==A.MapKind.PassivePair &&
            A.MapDomain(1,4,1,0,true)==A.MapKind.FullFan,"settled map domains");
        foreach(var invalid in new[]{A.MapDomain(2,4,1,0,true),A.MapDomain(1,4,0,0,true),
            A.MapDomain(1,4,2,0,true), A.MapDomain(1,2,0,1,true),A.MapDomain(1,4,1,1,true),
            A.MapDomain(1,2,0,0,false),A.MapDomain(1,4,1,0,false)})
            Check(invalid==A.MapKind.Off,"unsettled or excluded map");
        Check(A.MapSupports(A.MapKind.FullFan,1,4,2,true,prior) &&
            A.MapSupports(A.MapKind.FullFan,1,4,3,true,prior) &&
            A.MapSupports(A.MapKind.PassivePair,1,2,1,true,default),"map support");
        Check(!A.MapSupports(A.MapKind.FullFan,2,4,3,true,prior) &&
            !A.MapSupports(A.MapKind.FullFan,1,4,1,true,prior) &&
            !A.MapSupports(A.MapKind.FullFan,1,4,3,false,prior) &&
            !A.MapSupports(A.MapKind.FullFan,1,4,3,true,default) &&
            !A.MapSupports(A.MapKind.PassivePair,1,2,1,true,prior) &&
            !A.MapSupports(A.MapKind.PassivePair,1,2,0,true,default) &&
            !A.MapSupports(A.MapKind.PassivePair,1,3,1,true,default) &&
            !A.MapSupports(A.MapKind.Off,1,2,1,true,default),"map support exclusions");
        Check(!A.MapSupportShape(A.MapKind.GeneralDuct,4,3) &&
            !A.MapSupports(A.MapKind.GeneralDuct,1,4,3,true,prior), "general owner cannot use historical execution");
        Check(A.GeneralSupportShape(6,0) && A.GeneralSupportShape(6,5) && A.GeneralSupportShape(16,16) &&
            A.GeneralSupportShape(0,0) && !A.GeneralSupportShape(0,1) && !A.GeneralSupportShape(-1,0) &&
            !A.GeneralSupportShape(17,1) && !A.GeneralSupportShape(6,17),
            "general support uses existing resource limits");
        var general = new A.DeviceCommands(new[]{30,31},new[]{.25f,.75f},new[]{40,41,42},new[]{0f,.5f,1f});
        var reordered = new A.DeviceCommands(new[]{31,30},new[]{.75f,.25f},new[]{42,40,41},new[]{1f,0f,.5f});
        var changed = new A.DeviceCommands(new[]{31,30},new[]{.75f,.125f},new[]{42,40,41},new[]{1f,0f,.5f});
        Check(general.HasActiveGrille && general.SameValues(reordered) && !general.SameValues(changed) &&
            !new A.DeviceCommands(new int[0],new float[0],new[]{40},new[]{.001f}).HasActiveGrille,
            "general sealed commands, threshold and order");
        var stoppedMap=A.MapKind.StoppedFan;
        Check(A.MapSupports(stoppedMap,1,4,3,true,default) &&
            !A.MapSupports(stoppedMap,1,4,2,true,default) &&
            !A.MapSupports(stoppedMap,1,3,3,true,default) &&
            !A.MapSupports(stoppedMap,2,4,3,true,default) &&
            !A.MapSupports(stoppedMap,1,4,3,false,default) &&
            !A.MapSupports(stoppedMap,1,4,3,true,prior),"settled stopped fan support");
        Check(prior.Matches(Bound(15,7).Powered) && !prior.Matches(Bound(16,7).Powered) &&
              !prior.Matches(Bound(15,11).Powered), "ordered powered identities");
        Check(prior.MatchesPrepared(new[]{true,true,true,false}) &&
              !prior.MatchesPrepared(new[]{true,true,false,true}), "same count changed closed command");
        ids[0]=17;
        Check(!prior.Matches(Bound(15,7).Powered), "replaced device");
        Reject(Bound(15,15));
        Reject(Bound(12,7));
        ids[0]=ids[1];
        Reject(Bound(15,7));
        Reject(A.RestrictPowered(Assess(grilles:0),0,0,1f,true));
        Reject(A.RestrictPowered(Assess(),4,4,1f,true));
        Reject(A.RestrictPowered(Assess(grilles:4,allClosed:true),4,0,1f,true));
        Verify(A.RestrictPowered(Assess(known:false),4,4,1f,true),A.Route.Reject,A.TopologyReason.UnknownTopology);
        Check(AtmosphereOverhaul.Simulation.AffineCycleFence.CanRefreshInputs(654,654,0,false,false,0,659,660) &&
            AtmosphereOverhaul.Simulation.AffineCycleFence.CanRefreshInputs(294,300,1,true,true,300,304,304),
            "idle and already computed edit boundaries");
        foreach (var state in new[] { (294,300,1,false,false,300,304), (294,306,2,true,true,300,306),
            (294,300,1,true,false,300,304), (294,300,1,true,true,300,299), (294,300,1,true,true,294,301),
            (294,300,0,false,false,0,301), (300,300,0,false,false,0,309) })
            Check(!AtmosphereOverhaul.Simulation.AffineCycleFence.CanRefreshInputs(state.Item1,state.Item2,
                state.Item3,state.Item4,state.Item5,state.Item6,state.Item7,306), "unsafe edit chronology");
        Check(AtmosphereOverhaul.Simulation.AffineCycleFence.CanRefreshInputs(294,306,2,true,true,300,304,306,6) &&
            AtmosphereOverhaul.Simulation.AffineCycleFence.CanRefreshInputs(294,306,2,false,false,300,304,306,6) &&
            !AtmosphereOverhaul.Simulation.AffineCycleFence.CanRefreshInputs(294,306,2,true,false,300,304,306,6) &&
            !AtmosphereOverhaul.Simulation.AffineCycleFence.CanRefreshInputs(294,306,2,false,false,300,293,306,6) &&
            !AtmosphereOverhaul.Simulation.AffineCycleFence.CanRefreshInputs(294,306,1,true,true,300,304,306,6),
            "verified survivors may cross a refresh with contiguous ownership");
        var endpointIds=new[]{11,12,13,14};
        A.TopologyDecision Endpoint(float target,int count,int mask,int closeId=13,int fanId=15)
            => A.RestrictEndpointFan(fan,4,count,target,true,new A.PoweredLayout(fanId,endpointIds,mask),closeId);
        var sealedLayout=new A.PoweredLayout(15,endpointIds,11);
        Check(sealedLayout.OpeningFor(14)==1 && sealedLayout.OpeningFor(13)==0 &&
            sealedLayout.OpeningFor(11)==1 && sealedLayout.OpeningFor(12)==1 &&
            sealedLayout.SpeedFor(15,1)==1, "sealed commands follow device IDs");
        foreach(Action unknown in new Action[] { () => sealedLayout.OpeningFor(15),
            () => sealedLayout.SpeedFor(13,1), () => default(A.PoweredLayout).OpeningFor(0) })
        {
            try { unknown(); throw new Exception("Unbound device accepted."); }
            catch(InvalidOperationException) { }
        }
        var endpointMap=A.MapKind.EndpointFan;
        foreach(var stage in new (float target,int count,int mask)[]{(0f,4,15),(1f,4,15),(1f,3,11),(1f,4,15),(0f,4,15)})
        {
            var selected=Endpoint(stage.target,stage.count,stage.mask);
            Verify(selected,A.Route.AffineCandidate,A.TopologyReason.FanCandidate);
            Check(A.MapSupports(endpointMap,1,4,2,true,selected.Powered) &&
                A.MapSupports(endpointMap,1,4,3,true,selected.Powered), "endpoint map supported stage");
            Check(A.MapSupports(A.MapKind.OpenFan,1,4,3,true,selected.Powered)==(stage.count==4) &&
                !A.MapSupports(A.MapKind.StagedFan,1,4,3,true,selected.Powered) &&
                !A.MapSupports(stoppedMap,1,4,3,true,selected.Powered) &&
                !A.MapSupports(A.MapKind.FullFan,1,4,3,true,selected.Powered) &&
                !A.MapSupports(A.MapKind.OpenFan,1,4,3,true,prior),"separate open fan map policy");
            Check(selected.Powered.Active && selected.Powered.Policy==A.PoweredPolicy.EndpointFan
                && selected.Powered.CloseGrilleId==13 && selected.Powered.Target==stage.target
                && !selected.Powered.RampCycle.HasValue,"ordinal-free endpoint command");
        }
        var endpointClosed=Endpoint(1f,3,11).Powered;
        Check(endpointClosed.MatchesPrepared(new[]{true,true,false,true})
            && !endpointClosed.MatchesPrepared(new[]{true,true,true,false}),"endpoint prepared close owner");
        Check(!A.MapSupports(endpointMap,2,4,3,true,endpointClosed) &&
            !A.MapSupports(endpointMap,1,3,3,true,endpointClosed) &&
            !A.MapSupports(endpointMap,1,4,1,true,endpointClosed) &&
            !A.MapSupports(endpointMap,1,4,4,true,endpointClosed) &&
            !A.MapSupports(endpointMap,1,4,3,false,endpointClosed) &&
            !A.MapSupports(endpointMap,1,4,3,true,prior) &&
            !A.MapSupports(endpointMap,1,4,3,true,default), "endpoint map support exclusions");
        foreach(var invalid in new A.PoweredCommand[] {
            new A.PoweredCommand(3,0f,new A.PoweredLayout(15,endpointIds,11),13),
            new A.PoweredCommand(3,1f,new A.PoweredLayout(15,endpointIds,7),13),
            new A.PoweredCommand(2,1f,new A.PoweredLayout(15,endpointIds,3),13),
            new A.PoweredCommand(4,0.5f,new A.PoweredLayout(15,endpointIds,15),13),
            new A.PoweredCommand(4,1f,new A.PoweredLayout(15,endpointIds,15),99),
            new A.PoweredCommand(4,1f,new A.PoweredLayout(0,endpointIds,15),13),
            new A.PoweredCommand(4,1f,default(A.PoweredLayout),13) })
            Check(!A.MapFanCommand(endpointMap,invalid), "endpoint map rejects invalid layout or target");
        foreach(float target in new[]{-.1f,.1f,.5f,.999f,2f,float.NaN,float.PositiveInfinity})
            Reject(Endpoint(target,4,15));
        Reject(Endpoint(0f,3,11)); // A zero target requires all four grilles open.
        Reject(Endpoint(1f,3,7)); // The other grille has the same open count.
        Reject(Endpoint(1f,2,3));
        Reject(Endpoint(1f,4,15,closeId:99));
        Reject(Endpoint(1f,4,15,fanId:0));
        Reject(A.RestrictEndpointFan(fan,4,4,0f,true,default,13));
        Reject(A.RestrictEndpointFan(fan,4,4,0f,false,new A.PoweredLayout(15,endpointIds,15),13));
        Reject(A.RestrictEndpointFan(Assess(),4,4,0f,true,new A.PoweredLayout(15,endpointIds,15),13));
        foreach(int cell in new[]{2346,2355,4846,7346}) Check(A.PoweredPortInBounds(cell,250,250),"interior");
        foreach(int cell in new[]{-1,1,250,499,62251,62500}) Check(!A.PoweredPortInBounds(cell,250,250),"border");
        // Powered admission excludes a cowl or an air mover even with closed grilles.
        Verify(Assess(fans:1,allowFan:true,skies:1),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(fans:1,allowFan:true,skies:1,allClosed:true),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(fans:1,allowFan:true,movers:true,allClosed:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(fans:1,allowFan:true,movers:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(skies:1),A.Route.Reject,A.TopologyReason.SkyBranch);
        Verify(Assess(skies:1,allowSky:true),A.Route.AffineCandidate,A.TopologyReason.SkyCandidate);
        Verify(Assess(skies:3,allowSky:true),A.Route.Reject,A.TopologyReason.SkyBranch);
        Verify(Assess(skies:1,allowSky:true,fans:1),A.Route.Reject,A.TopologyReason.FanInstalled);
        Verify(Assess(skies:1,allowSky:true,movers:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(movers:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(movers:true,allowJet:true),A.Route.AffineCandidate,A.TopologyReason.JetCandidate);
        Verify(Assess(allowJet:true),A.Route.Reject,A.TopologyReason.JetSourceUnavailable);
        Verify(Assess(movers:true,allowJet:true,skies:1,allowSky:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(movers:true,allowJet:true,fans:1,allowFan:true),A.Route.Reject,A.TopologyReason.AirMoverPresent);
        Verify(Assess(temporal:true),A.Route.Reject,A.TopologyReason.TemporalActive);
        Verify(Assess(schedule:false),A.Route.Reject,A.TopologyReason.UnsupportedSchedule);
    }

    internal static void FailureBoundary()
    {
        foreach (A.Stage stage in Enum.GetValues(typeof(A.Stage)))
        foreach (bool restored in new[] { false, true })
        {
            Check(A.OnFailure(stage, false, restored) == A.Failure.DeferWhileUnsettled, "unsettled " + stage);
            var expected = stage == A.Stage.BeforeMutation ? A.Failure.RejectBeforeMutation
                : stage == A.Stage.Unknown ? A.Failure.ContainUnknown
                : stage == A.Stage.Solve && restored ? A.Failure.ContainSolveLocalRestore
                : A.Failure.ContainPartialCycle;
            Check(A.OnFailure(stage, true, restored) == expected, $"failure {stage}/{restored}");
        }
        Check(A.OnFailure((A.Stage)99, true, true) == A.Failure.ContainUnknown, "invalid stage");
    }

}
