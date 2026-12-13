#if AO_B10_BOUNDED
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using AtmosphereOverhaul.Gases;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        private BoundedDelivery b10Delivery;

        private void B10InitDelivery(string directory)
        {
            bool split = b10DeliveryMode == "R08Bridge";
            bool coast = b10DeliveryMode == "CoastBridge" || CoastDeliveryCapture;
            B07bNeed(coast || split || b10DeliveryMode == "R07Bridge" || b10DeliveryMode == "R07Release" || b10DeliveryMode == "R07Replace", "delivery mode");
            B07bNeed(b10Delivery == null && b10InteriorMic && !b10FanRamp && !b10MicTimingOnly
                && !b07bPaced && !b07bAuditEnabled && !b07bAuditCycle, "delivery isolation");
            if (coast)
                B07bNeed(HeldCoastReplay && b10PoweredFan && !b10BoundedSplit && autoFixture.GeometryVersion == 5,
                    "delivery coast scope");
            else B07bNeed(autoFixture?.Name == "B"
                && autoFixture.GeometryVersion == 4 && (split
                    ? b10BoundedSplit && !b10PoweredFan && IsBoundedSplitReplay()
                    : b10PoweredFan && !b10BoundedSplit && B07bRequest("FAN_SCHEDULE") == "0:100"
                && B07bRequest("VENT_SCHEDULE") == "0:0" && B07bRequest("DOOR_SCHEDULE") == "0:0"
                && B07bRequest("GRILLE_PORT") == "outside" && B07bRequest("GRILLE_SCHEDULE") == "0:1,10:0,30:1"
                && B07bRequest("DUCT_SCHEDULE") == "0:1"), "delivery request scope");
            var ports = autoFixture.Ports().Select(port => FixtureIndex(port.Value)).ToArray();
            B07bNeed(ports.SequenceEqual(coast ? new[] { 2323, 2341, 4829, 7323 } : new[] { 2346, 2355, 4846, 7346 }), "delivery pinned port cells");
            var rooms = new[] { B07bAuditIndices(autoFixture.DuctRoom), new[] { ports[1] },
                B07bAuditIndices(autoFixture.A), B07bAuditIndices(autoFixture.B) };
            b10Delivery = new BoundedDelivery(directory, map.uniqueID, ports, FixtureIndex(autoFixture.Fan), rooms,
                B07bAuditIndices(autoFixture.Bathroom), split, coast);
        }

        private void B10DeliveryEnqueue(DuctGasStep step)
        {
            if (b10Delivery == null) return;
            B07bNeed(regressionOwner == this && ReferenceEquals(ductNetwork, gasManager.Ducts)
                && b07bLaunchTick == lastSimulationLaunchTick, "delivery queue owner");
            b10Delivery.Enqueue(ductNetwork, step, b07bSynced + 1, b07bLaunchTick);
        }

        private void B10DeliverySync()
        {
            if (b10Delivery == null) return;
            B07bNeed(regressionOwner == this && ReferenceEquals(ductNetwork, gasManager.Ducts)
                && !gasManager.HasPendingDuctGas, "delivery sync owner");
            if (boundedMapGraph!=null) b10Delivery.CheckSettledReceiver(ductNetwork,map);
            b10Delivery.Synchronize(ductNetwork, b07bSynced + 1, b07bLaunchTick, Find.TickManager.TicksGame);
        }

        // A one-shot trial after the last synchronized sample. Never collect a
        // new graph's carry into this ledger or run another solve on the edited grid.
        private DuctDeliveries boundedDeliveryLedger;
        private void B10ReleaseDelivery(string directory)
        {
            lock (engineLock)
            {
                const int cell = 2355;
                B07bNeed(b10Delivery != null && (b10DeliveryMode == "R07Release" || b10DeliveryMode == "R07Replace") && regressionOwner == this
                    && b07bSynced == 40 && boundedDeliveryLedger == null && map.Size.x == 250 && map.Size.z == 250
                    && ductNetwork == fixtureFanNetwork && gasManager.Ducts == ductNetwork && !ductTopologyDirty
                    && simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null
                    && !gasManager.HasPendingDuctGas && !ductNetwork.Prepared && engine.ObstacleMask[cell] > 0
                    && ductNetwork.Grilles[1].Port == cell, "release ownership or eligibility");
                boundedDeliveryLedger = new DuctDeliveries(map.uniqueID, map.Size.x, map.Size.z);
                string result;
#if AO_B10_INTERVAL
                if (boundedMapGraph!=null)
                    result=ReleaseRemovedReceiver(directory,cell);
                else
#endif
                    result=gasManager.ReleaseBoundedBridge(boundedDeliveryLedger, cell, BoundedDelivery.Species);
                File.WriteAllText(Path.Combine(directory, "b10-delivery-release.csv"),
                    "cycle,syncTick,mapId,cell,species,before,freed,after,repeated,debt,paid,remaining,second,graphGives,pending\n"
                    + string.Format(Inv, "40,{0},{1},{2},{3},{4}\n", Find.TickManager.TicksGame, map.uniqueID,
                        cell, BoundedDelivery.Species, result));
            }
        }

#if AO_B10_INTERVAL
        // Terminal intervention only. Removal leaves a frozen graph.
        // The replacement arm publishes one successor without a further solve.
        private string ReleaseRemovedReceiver(string directory,int cell)
        {
            var net=boundedMapGraph;
            var receiver=ductGrilleComps[1];
            int tick=Find.TickManager.TicksGame;
            int id=net.Grilles[1].Id;
            int registered=ductGrilles.Count;
            B07bNeed(registered==4 && ductGrilles.Contains(receiver) && net==ductNetwork &&
                BoundedReceiversIntact() && boundedDuctCycle==null && !boundedLaunchActive &&
                net.BoundedOwnsTransport && ordinaryCycleFailure==null && !masksDirty &&
                regressionRun.IssuedMapOwner=="FullFan" && B07bRequest("B10_SAVE")=="" &&
                B07bRequest("B10_MAP_OWNER")=="FullFan" && Find.CurrentMap==map &&
                Find.Maps.Count==1 && receiver.parent.thingIDNumber==id &&
                net.GasGiveCarry[BoundedDelivery.Species][1]>=1 && (map.gasGrid.GetDirect(cell)&255u)==255u,
                "removed receiver preflight");
            B07bNeed(net.GasGiveCarry.All(pair => pair.Value.Length == registered &&
                (pair.Key == BoundedDelivery.Species
                    ? pair.Value.Where((_, i) => i != 1).All(v => v >= 0 && v < 1)
                    : pair.Value.All(v => v == 0))), "additional payable receiver");
            EnterTerminalCheckpoint();
            Find.TickManager.Pause();
            double take=net.GasTakeCarry[BoundedDelivery.Species][1];
            B07bNeed(Find.TickManager.Paused && boundedDeliveryLedger.Collect(map.uniqueID,net,true),
                "original-cell handoff");
            var position = receiver.parent.Position;
            var rotation = receiver.parent.Rotation;
            var replacement = b10DeliveryMode == "R07Replace"
                ? ThingMaker.MakeThing(DefDatabase<ThingDef>.GetNamed("AO_FloorVentGrille")) : null;
            uint originalWord = map.gasGrid.GetDirect(cell);
            if (replacement != null)
                B07bNeed(position.GetThingList(map).All(t => t == receiver.parent ||
                    !GenSpawn.SpawningWipes(replacement.def,t.def)), "replacement would wipe another occupant");
            receiver.parent.DeSpawn();
            B07bNeed(!receiver.parent.Spawned && ductTopologyDirty && ductGrilles.Count==registered-1 &&
                !ductGrilles.Contains(receiver) && ductGrilleComps.All(g=>g==receiver || ductGrilles.Contains(g)) &&
                simulationTask==null && patchSimulationTask==null && gasManager.B07bPendingTask==null &&
                !gasManager.HasPendingDuctGas && gasManager.Ducts==net && ductNetwork==net,
                "removed receiver registration");
            if (replacement != null)
            {
                B07bNeed(position.GetThingList(map).All(t => !GenSpawn.SpawningWipes(replacement.def,t.def)),
                    "replacement site changed after removal");
                GenSpawn.Spawn(replacement,position,map,rotation,WipeMode.Vanish);
                B07bNeed(!receiver.parent.Spawned && map.gasGrid.GetDirect(cell) == originalWord,
                    "old receiver or packed word changed across replacement");
                return ReleaseReplacedReceiver(directory,net,cell,tick,id,take,replacement);
            }
            net.RetireBoundedReceiver(id,cell,true);
            gasManager.Ducts=null;
            if (masksDirty) RefreshCachedMapDataUnsafe();
            B07bNeed(!masksDirty && engine.ObstacleMask[cell]>0 && net.BoundedTransportRetired &&
                map.uniqueID==boundedMapId && ReferenceEquals(map.gasGrid,boundedGasGrid),
                "old receiver eligibility");
            string result=gasManager.ReleaseBoundedBridge(boundedDeliveryLedger,cell,BoundedDelivery.Species,
                true,engine.ObstacleMask);
            var parts=result.Split(',');
            B07bNeed(parts.Length==10 && Find.TickManager.Paused && tick==Find.TickManager.TicksGame &&
                net.GasTakeCarry[BoundedDelivery.Species][1]==take && !net.BoundedOwnsTransport &&
                net.GasGiveCarry.Count==0 && gasManager.Ducts==null && !receiver.parent.Spawned,
                "retired receiver payment");
            File.WriteAllText(Path.Combine(directory,"b10-retired-grille.csv"),
                "cycle,syncTick,mapId,grilleId,cell,registeredBefore,registeredAfter,spawnedAfter,retired,graphAttached,oldGives,oldTake,paid,remaining,repeat\n"+
                string.Format(Inv,"40,{0},{1},{2},{3},{4},{5},0,1,0,0,{6:R},{7},{8},{9}\n",
                    tick,map.uniqueID,id,cell,registered,ductGrilles.Count,take,parts[5],parts[6],parts[7]),Encoding.UTF8);
            return result;
        }

        private string ReleaseReplacedReceiver(string directory,DuctNetwork old,int cell,int tick,int id,
            double unused,Thing spawned)
        {
            var fresh = spawned.TryGetComp<AtmosphereOverhaul.Buildings.CompVentGrille>();
            B07bNeed(fresh != null && spawned.Spawned && spawned.Map == map && fresh.Props.floor &&
                !fresh.UsesHiddenGrid && fresh.EffectiveOpening == 1f && ductGrilles.Count == 4 &&
                ductGrilles.Contains(fresh) && ductGrilles.Distinct().Count() == 4 &&
                ductGrilleComps.Where((_,i) => i != 1).All(g => ductGrilles.Contains(g)) &&
                ductFanComps.SequenceEqual(ductFans) && ductCowls.Count == 0 &&
                ductNodes.Count == old.NodeCount && ductTopologyDirty, "replacement registration");
            var seen = new System.Collections.Generic.HashSet<int>();
            foreach (var node in ductNodes)
            {
                var p = node.parent.Position;
                int index = old.NodeOf(p.z*old.Width+p.x,false);
                B07bNeed(node.parent.Spawned && node.parent.Map == map && index >= 0 &&
                    old.NodeLayer[index] == node.Layer && seen.Add(index), "changed replacement duct");
            }
            if (masksDirty) RefreshCachedMapDataUnsafe();
            var specs = (DuctNetwork.GrilleSpec[])old.Grilles.Clone();
            specs[1].Id = spawned.thingIDNumber;
            var next = new DuctNetwork(old.Width, old.Height, old.NodeCell, specs, old.Fans, old.NodeLayer);
            for (int i=0;i<specs.Length;i++)
                next.GrilleOpening[i] = (i==1 ? fresh : ductGrilleComps[i]).EffectiveOpening;
            var receipt = old.StageBoundedSingleGrilleReplacement(next,cell,fresh.EffectiveOpening,true);
            // Preserve the graph's port order despite the appended registration.
            ductGrilleComps[1] = fresh;
            for (int i=0;i<specs.Length;i++) ductGrilles[i] = ductGrilleComps[i];
            B07bNeed(Find.TickManager.Paused && Find.TickManager.TicksGame == tick &&
                ductNetwork == old && boundedMapGraph == old && gasManager.Ducts == old &&
                simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null &&
                !masksDirty && engine.ObstacleMask[cell] > 0 && map.uniqueID == boundedMapId &&
                ReferenceEquals(map.gasGrid,boundedGasGrid) && BoundedHardwareMatches(next) &&
                next.GrilleQ[1] == 0 && next.GasTakeCarry[BoundedDelivery.Species][1] == 0 &&
                receipt.SurvivingNodes == old.NodeCount && receipt.SurvivingChains == old.ChainCount &&
                ordinaryCycleFailure == null && ductTopologyDirty, "replacement publication");
            boundedDeliveryLedger.AcceptReceiverReplacement(map.uniqueID,old,next,true);
            preparedDucts = null;
            gasManager.Ducts = ductNetwork = boundedMapGraph = next;
            ductTopologyDirty = false;

            string result = gasManager.ReleaseBoundedBridge(boundedDeliveryLedger,cell,BoundedDelivery.Species,
                true,engine.ObstacleMask);
            var parts = result.Split(',');
            B07bNeed(parts.Length == 10 && old.BoundedTransportRetired && old.GasGiveCarry.Count == 0 &&
                old.GasTakeCarry.Count == 0 && BoundedReceiversIntact() && gasManager.Ducts == next &&
                boundedDeliveryLedger.CanServiceAlongside(next) && next.GasGiveCarry.Count == 0 &&
                Find.TickManager.Paused && Find.TickManager.TicksGame == tick, "replacement settlement");
            File.WriteAllText(Path.Combine(directory,"b10-replaced-grille.csv"),
                "cycle,syncTick,mapId,grilleId,cell,registeredBefore,registeredAfter,spawnedAfter,retired,graphAttached,oldGives,oldTake,paid,remaining,repeat,newId,newSpawned,newQ,newTake,survivingNodes,survivingChains\n"+
                string.Format(Inv,"40,{0},{1},{2},{3},4,4,0,1,1,0,{4:R},{5},{6},{7},{8},1,{9:R},{10:R},{11},{12}\n",
                    tick,map.uniqueID,id,cell,unused,parts[5],parts[6],parts[7],spawned.thingIDNumber,
                    next.GrilleQ[1],next.GasTakeCarry[BoundedDelivery.Species][1],
                    receipt.SurvivingNodes,receipt.SurvivingChains),Encoding.UTF8);
            return result;
        }
#endif
        private void B10ClearDelivery() { b10Delivery = null; }

        internal static BoundedDelivery B10DeliveryOwner(AtmosphereGasManager manager)
        {
            var owner = regressionOwner;
            return owner != null && ReferenceEquals(owner.gasManager, manager) ? owner.b10Delivery : null;
        }

        internal sealed class BoundedDelivery
        {
            internal const string Species = "AO_BlindSmoke";
            private const int PortCount = 4, Width = 250, SeedInside = 100, SeedOutside = 255;
            private static readonly string[] Names = { "cycles", "ports", "nodes", "chains" };

            private sealed class PortSample
            {
                internal double RoomBefore, RoomAfter, TakeBefore, TakeRequested, Take, TakeAfter, TakeCarryBefore,
                    TakeCarryAfter, Source, GiveBefore, Offered, Give, GiveAfter, GiveCarryBefore, GiveCarryAfter;
            }

            private readonly string directory;
            private readonly int mapId, fanCell;
            private readonly bool split, coast;
            private readonly int nodeCount;
            private readonly int[] cells, bathroom;
            private readonly int[][] rooms;
            private readonly int[] ids = new int[PortCount];
            private readonly PortSample[] ports = new PortSample[PortCount];
            private readonly double[] amountBefore, concentrationBefore, amountAfter, concentrationAfter;
            private DuctNetwork graph;
            private DuctGasStep step;
            private int cycle, launch, seedInside, seedOutside;
            private bool started, visited, finished, drained, advected, hadAmountRef;
            private double mapBeforeSeed, mapBefore, mapAfter, bathroomBefore, bathroomAfter;

            internal BoundedDelivery(string directory, int mapId, int[] cells, int fanCell, int[][] rooms, int[] bathroom, bool split, bool coast)
            {
                this.directory = directory; this.mapId = mapId; this.cells = cells; this.fanCell = fanCell;
                this.rooms = rooms; this.bathroom = bathroom; this.split = split; this.coast = coast;
                nodeCount = coast ? 65 : 42;
                amountBefore = new double[nodeCount];
                amountAfter = new double[nodeCount];
                concentrationBefore = new double[nodeCount];
                concentrationAfter = new double[nodeCount];
                File.WriteAllText(PathFor(0), "cycle,launchTick,syncTick,mapId,species,dt,substeps,advected,hadAmountRef,seedInside,seedOutside,mapBeforeSeed,mapBefore,mapAfter,bathroomBefore,bathroomAfter,nodeMassBefore,nodeMassAfter\n");
                File.WriteAllText(PathFor(1), "cycle,port,id,cell,key,component,open,q,portAbs,roomBefore,roomAfter,takeBefore,takeRequested,take,takeAfter,takeCarryBefore,takeCarryAfter,source,giveBefore,offered,give,giveAfter,giveCarryBefore,giveCarryAfter\n");
                File.WriteAllText(PathFor(2), "cycle,node,cell,layer,key,keyOwner,chain,amountBefore,concentrationBefore,amountAfter,concentrationAfter\n");
                File.WriteAllText(PathFor(3), "cycle,chain,startKey,endKey,q\n");
            }

            private string PathFor(int table) => Path.Combine(directory, "b10-delivery-" + Names[table] + ".csv");

            internal void Enqueue(DuctNetwork net, DuctGasStep payload, int currentCycle, int launchTick)
            {
                bool divided = split && currentCycle >= 11 && currentCycle <= 30;
                bool transition = split && (currentCycle == 11 || currentCycle == 31);
                B07bNeed(step == null && currentCycle == cycle + 1 && currentCycle <= (coast ? 150 : 40) && launchTick > launch
                    && net != null && !net.Prepared && net.Recorded && net.Grilles.Length == PortCount
                    && net.Width == Width && net.Height == Width && net.BoundedOwnsTransport && net.NodeCount == (divided ? 41 : nodeCount)
                    && net.Skies.Length == 0 && net.Fans.Length == 1 && net.Fans[0].Cell == fanCell
                    && net.ComponentCount == (divided ? 2 : 1) && payload.GrilleQ.SequenceEqual(net.GrilleQ)
                    && payload.ChainQ.SequenceEqual(net.ChainQ) && payload.Amount.SequenceEqual(net.NodeAmount)
                    && payload.PortAbs.Length == PortCount && payload.SkyQ == null
                    && double.IsFinite(payload.Dt) && payload.Dt > 0 && payload.Substeps > 0,
                    "delivery queue scope or payload");
                if (graph == null)
                {
                    graph = net;
                    for (int g = 0; g < PortCount; g++) ids[g] = net.Grilles[g].Id;
                    B07bNeed(ids.All(id => id > 0) && ids.Distinct().Count() == PortCount, "delivery grille identities");
                }
                if (transition)
                {
                    B07bNeed(!ReferenceEquals(graph, net) && !graph.BoundedOwnsTransport
                        && graph.GasGiveCarry.Count == 0 && graph.GasTakeCarry.Count == 0
                        && net.GasGiveCarry.TryGetValue(Species, out var owed) && owed.Any(v => v > 0),
                        "split requires exclusive transfer of nonzero debt");
                    graph = net;
                }
                B07bNeed(ReferenceEquals(graph, net), "delivery graph replaced");
                for (int g = 0; g < PortCount; g++)
                {
                    bool open = coast ? g != 2 || currentCycle < 17 || currentCycle > 32
                        : split || g != 1 || currentCycle < 11 || currentCycle > 30;
                    B07bNeed(net.Grilles[g].Floor && net.Grilles[g].Id == ids[g] && net.Grilles[g].Port == cells[g]
                        && net.GrilleComponent[g] == (divided && g >= 2 ? 1 : 0) && net.GrilleKey[g] >= 0 && net.GrilleIsOpen(g) == open
                        && payload.PortAbs[g] >= 1000 && double.IsFinite(payload.PortAbs[g])
                        && double.IsFinite(payload.GrilleQ[g]) && (open || payload.GrilleQ[g] == 0),
                        "delivery grille mapping or closed flow");
                    ports[g] = new PortSample();
                }
                B07bNeed(payload.ChainQ.All(double.IsFinite), "delivery chain flow");
                step = payload; cycle = currentCycle; launch = launchTick;
                started = visited = finished = drained = advected = false;
                seedInside = seedOutside = 0;
            }

            private bool Owns(DuctNetwork net, DuctGasStep payload) =>
                ReferenceEquals(net, graph) && ReferenceEquals(payload, step) && step != null;

            internal void BeginDrain(DuctNetwork net, DuctGasStep payload, int count)
            {
                B07bNeed(Owns(net, payload) && !started && count == 1 && !net.Prepared, "delivery drain identity");
                hadAmountRef = net.GasAmountRef != null;
                CopyNodes(net, net.GasAmountRef ?? step.Amount, amountBefore, concentrationBefore);
                started = true;
            }

            internal void BeginTracer(DuctNetwork net, DuctGasStep payload, bool bridge, float cap, double[] takeCarry,
                double[] giveCarry, Func<int, float> read, Action<int, float> write)
            {
                B07bNeed(Owns(net, payload) && started && !visited && bridge && cap == SeedOutside
                    && takeCarry.Length == PortCount && giveCarry.Length == PortCount, "delivery tracer storage or visit");
                mapBeforeSeed = SumMap(read);
                if (cycle == 1)
                {
                    B07bNeed(mapBeforeSeed == 0 && step.GrilleQ[0] > 0 && step.GrilleQ[1] < 0
                        && concentrationBefore.All(v => v == 0) && takeCarry.All(v => v == 0)
                        && giveCarry.All(v => v == 0), "delivery requires clean donor and receiver");
                    write(cells[0], SeedInside);
                    write(cells[1], SeedOutside);
                    B07bNeed(read(cells[0]) == SeedInside && read(cells[1]) == SeedOutside, "delivery seed readback");
                    seedInside = SeedInside; seedOutside = SeedOutside;
                }
                mapBefore = cycle == 1 ? SumMap(read) : mapBeforeSeed;
                B07bNeed(mapBefore - mapBeforeSeed == seedInside + seedOutside, "delivery seed scope");
                bathroomBefore = SumRoom(bathroom, read);
                for (int g = 0; g < PortCount; g++)
                {
                    ports[g].RoomBefore = SumRoom(rooms[g], read);
                    ports[g].TakeBefore = read(cells[g]);
                    ports[g].TakeCarryBefore = takeCarry[g];
                    ports[g].GiveCarryBefore = giveCarry[g];
                }
                visited = true;
            }

            internal void RecordTake(int port, double requested, double take)
            {
                ports[port].TakeRequested = requested;
                ports[port].Take = take;
            }

            internal void BeginGives(double[] source, double[] takeCarry, Func<int, float> read)
            {
                for (int g = 0; g < PortCount; g++)
                {
                    ports[g].Source = source[g];
                    ports[g].TakeAfter = ports[g].GiveBefore = read(cells[g]);
                    ports[g].TakeCarryAfter = takeCarry[g];
                }
            }

            internal void RecordGive(int port, double give) { ports[port].Give = give; }

            internal void FinishTracer(DuctNetwork net, double[] offered, double[] giveCarry, bool moved, Func<int, float> read)
            {
                B07bNeed(visited && !finished && ReferenceEquals(net.GasAmountRef, step.Amount), "delivery tracer completion");
                advected = moved;
                CopyNodes(net, net.GasAmountRef, amountAfter, concentrationAfter);
                bathroomAfter = SumRoom(bathroom, read);
                mapAfter = SumMap(read);
                for (int g = 0; g < PortCount; g++)
                {
                    ports[g].Offered = offered[g];
                    ports[g].GiveAfter = read(cells[g]);
                    ports[g].GiveCarryAfter = giveCarry[g];
                    ports[g].RoomAfter = SumRoom(rooms[g], read);
                }
                finished = true;
            }

            internal void EndDrain(DuctNetwork net, DuctGasStep payload)
            {
                B07bNeed(Owns(net, payload) && started && finished && !drained, "delivery missing tracer drain");
                drained = true;
            }

            // The legacy drain trace ends before idle repayment. Refuse
            // to certify it if a subsequent payment changed this species.
            internal void CheckSettledReceiver(DuctNetwork net, Verse.Map owner)
            {
                B07bNeed(drained && graph==net && owner.uniqueID==mapId, "settled delivery owner");
                var outstanding=net.GasGiveCarry[Species];
                for (int g=0;g<PortCount;g++)
                    B07bNeed((owner.gasGrid.GetDirect(cells[g]) & 255u)==ports[g].GiveAfter &&
                        outstanding[g]==ports[g].GiveCarryAfter, "separate idle payment receipt required");
            }

            internal void Synchronize(DuctNetwork net, int currentCycle, int launchTick, int syncTick)
            {
                B07bNeed(drained && step != null && ReferenceEquals(net, graph) && currentCycle == cycle
                    && launchTick == launch && syncTick >= launch, "delivery synchronization receipt");
                var rows = new StringBuilder();
                Row(rows, cycle, launch, syncTick, mapId, Species, step.Dt, step.Substeps, advected ? 1 : 0,
                    hadAmountRef ? 1 : 0, seedInside, seedOutside, mapBeforeSeed, mapBefore, mapAfter, bathroomBefore,
                    bathroomAfter, NodeMass(amountBefore, concentrationBefore), NodeMass(amountAfter, concentrationAfter));
                Append(0, rows);
                for (int g = 0; g < PortCount; g++)
                {
                    PortSample s = ports[g];
                    Row(rows, cycle, g, ids[g], cells[g], net.GrilleKey[g], net.GrilleComponent[g],
                        net.GrilleIsOpen(g) ? 1 : 0, step.GrilleQ[g], step.PortAbs[g], s.RoomBefore, s.RoomAfter,
                        s.TakeBefore, s.TakeRequested, s.Take, s.TakeAfter, s.TakeCarryBefore, s.TakeCarryAfter,
                        s.Source, s.GiveBefore, s.Offered, s.Give, s.GiveAfter, s.GiveCarryBefore, s.GiveCarryAfter);
                }
                Append(1, rows);
                for (int n = 0; n < net.NodeCount; n++)
                {
                    int key = net.NodeKey[n];
                    Row(rows, cycle, n, net.NodeCell[n], net.NodeLayer[n], key,
                        key >= 0 && net.KeyNode[key] == n ? 1 : 0, net.NodeChain[n], amountBefore[n], concentrationBefore[n],
                        amountAfter[n], concentrationAfter[n]);
                }
                Append(2, rows);
                for (int c = 0; c < net.ChainCount; c++)
                    Row(rows, cycle, c, net.ChainStart[c], net.ChainEnd[c], step.ChainQ[c]);
                Append(3, rows);
                step = null;
            }

            private static void CopyNodes(DuctNetwork net, double[] amount, double[] amountCopy, double[] concentrationCopy)
            {
                net.GasConc.TryGetValue(Species, out var concentration);
                B07bNeed(amount.Length == net.NodeCount && amount.All(v => double.IsFinite(v) && v > 0)
                    && (concentration == null || concentration.Length == net.NodeCount
                        && concentration.All(v => double.IsFinite(v) && v >= 0)), "delivery node inventory");
                // Clear the unused tail when the 42-node graph loses its bridge.
                Array.Clear(amountCopy, 0, amountCopy.Length);
                Array.Clear(concentrationCopy, 0, concentrationCopy.Length);
                Array.Copy(amount, amountCopy, net.NodeCount);
                if (concentration != null) Array.Copy(concentration, concentrationCopy, net.NodeCount);
            }

            private static double NodeMass(double[] amount, double[] concentration)
            {
                double total = 0;
                for (int n = 0; n < amount.Length; n++) total += amount[n] * concentration[n];
                return total;
            }

            private static double SumMap(Func<int, float> read)
            {
                double total = 0;
                for (int i = 0; i < Width * Width; i++) total += read(i);
                return total;
            }

            private static double SumRoom(int[] room, Func<int, float> read)
            {
                double total = 0;
                foreach (int cell in room) total += read(cell);
                return total;
            }

            private void Append(int table, StringBuilder rows)
            {
                File.AppendAllText(PathFor(table), rows.ToString());
                rows.Clear();
            }

            private static void Row(StringBuilder rows, params object[] values)
            {
                for (int i = 0; i < values.Length; i++)
                {
                    if (i != 0) rows.Append(',');
                    if (values[i] is double number)
                    {
                        B07bNeed(double.IsFinite(number), "delivery nonfinite receipt");
                        rows.Append(number.ToString("R", CultureInfo.InvariantCulture));
                    }
                    else rows.Append(Convert.ToString(values[i], CultureInfo.InvariantCulture));
                }
                rows.Append('\n');
            }
        }
    }
}
#endif
