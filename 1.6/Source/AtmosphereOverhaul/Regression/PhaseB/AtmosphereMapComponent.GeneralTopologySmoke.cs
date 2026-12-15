#if AO_B10_RECOVERY && RW17 && AO_GENERAL_NATIVE_SMOKE
using System;
using System.IO;
using System.Linq;
using AtmosphereOverhaul.Buildings;
using AtmosphereOverhaul.Simulation;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    // G-0021: a single authenticated disposable BIndependent v5 map.
    // Exercise stock spawn/despawn registrations and the ordinary recovery owner.
    // No graph injection, hold, alternate solver, power-grid or construction-job claim.
    public sealed partial class AtmosphereMapComponent
    {
        private int topologyStageCuts, topologyTotalCuts, topologyEditTick;
        private int topologyNewFanId, topologyPassiveId, topologyReplacementId;
        private int topologyLastServed = -1;
        private const int TopologyFanCell = 2330;       // (80,9)
        private const int TopologyGapCell = 6089;       // (89,24), remains absent
        private const int TopologyPassiveCell = 6339;   // (89,25), new terminal
        private const int TopologySplitCell = 3586;     // (86,14)
        private const int TopologyReplaceCell = 4829;   // (79,19)
        private const int TopologyOldGrilleId = 42717;
        private const int TopologyOldFanId = 42719;
        private string TopologyPath => Path.Combine(GeneralSmokeBootstrap.Root,
            "topology-" + GeneralSmokeBootstrap.Leg + ".tsv");
        private string TopologyIdentityPath => Path.Combine(GeneralSmokeBootstrap.Root,"topology-identities.txt");

        private IntVec3 TopologyCell(int cell) => new IntVec3(cell % 250, 0, cell / 250);
        private Thing TopologyThing(int cell, string defName)
        {
            var matches = TopologyCell(cell).GetThingList(map).Where(t=>t.Spawned &&
                t.def.defName==defName).ToArray();
            SmokeNeed(matches.Length==1,"Expected one "+defName+" at "+TopologyCell(cell));
            return matches[0];
        }
        private void TopologyRemove(int cell, string defName)
        {
            TopologyThing(cell,defName).Destroy(DestroyMode.Vanish);
            SmokeNeed(!TopologyCell(cell).GetThingList(map).Any(t=>t.Spawned && t.def.defName==defName),
                "Topology removal failed at "+TopologyCell(cell));
        }
        private Thing TopologySpawn(int cell, string defName, Rot4 rotation)
        {
            var c = TopologyCell(cell);
            // These exact edited cells contain only the replaced AO thing or
            // nothing in the authenticated seed. Do not wipe a new edifice.
            SmokeNeed(!c.GetThingList(map).Any(t=>t.Spawned && t.def.category==ThingCategory.Building),
                "Unexpected building at construction cell "+c);
            var def = DefDatabase<ThingDef>.GetNamed(defName);
            var thing = ThingMaker.MakeThing(def);
            GenSpawn.Spawn(thing,c,map,rotation);
            SmokeNeed(thing.Spawned && thing.Map==map && thing.Position==c,
                "Topology construction failed at "+c);
            return thing;
        }

        private bool TopologyPower()
        {
            if (!GeneralSmokeBootstrap.Loaded || GeneralSmokeBootstrap.Root==null ||
                Find.CurrentMap!=map || smokeStage==0) return false;
            if (smokeFailed || smokeStage==99) return true;
            try
            {
                SmokeNeed(ductFans.Count==2 && ductFans.All(f=>f.parent.Spawned && f.parent.Map==map),
                    "Topology fan registry changed.");
                foreach(var fan in ductFans) fan.SetRegressionSpeed(smokeStage==1 ? 0f : 1f);
                return false;
            }
            catch(Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); return true; }
        }

        private void TopologyInitialize()
        {
            RefreshRuntimeSettings();
            SmokeNeed(map.uniqueID==0 && map.Size.x==250 && map.Size.z==250 &&
                Find.TickManager.CurTimeSpeed==TimeSpeed.Paused &&
                AtmosphereOverhaulSettings.SimulationIntervalTicks==PartialInterval &&
                !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling &&
                settings.TimeStep==.2f && settings.PressureIterations==24 &&
                settings.CompressiblePressure>0f && settings.CompressibleSolver>=.5f &&
                settings.CompressibleAdaptive<.5f, "Unsupported topology fixture or clock.");
            SmokeNeed(!File.Exists(TopologyPath),"Duplicate topology trace.");
            File.WriteAllText(TopologyPath,
                "cut\tstage\tstageCuts\tserved\tlaunch\tsync\telapsed\tqueue\tschedule\tcomponents\tgraphReady\tnodes\tfans\tgrilles\tmaxAbsQ\tminTemp\tmaxWind\tmaxAbsPa\n");
            if(GeneralSmokeBootstrap.Leg==1)
            {
                SmokeNeed(CurrentGameTick==1 && completedSteps==0 && recovery==null &&
                    boundedMapGraph==null && simulationTask==null && patchSimulationTask==null &&
                    ductFans.Count==1 && ductGrilles.Count==4 && ductNodes.Count==65 &&
                    TopologyThing(2250+90,"AO_DuctFan").thingIDNumber==TopologyOldFanId &&
                    TopologyThing(TopologyReplaceCell,"AO_FloorVentGrille").thingIDNumber==TopologyOldGrilleId,
                    "Unexpected topology seed hardware.");
                LocalAtmosphereEngine.ExperimentalDuctMode=ExperimentalDuctSolverMode.Legacy;
                // Replace one straight pipe by an east-facing fan. Detach the
                // existing upper branch, making its cut end a second grille.
                TopologyRemove(TopologyFanCell,"AO_VentDuct");
                topologyNewFanId=TopologySpawn(TopologyFanCell,"AO_DuctFan",Rot4.East).thingIDNumber;
                TopologyRemove(TopologyGapCell,"AO_VentDuct");
                TopologyRemove(TopologyPassiveCell,"AO_VentDuct");
                topologyPassiveId=TopologySpawn(TopologyPassiveCell,"AO_FloorVentGrille",Rot4.North).thingIDNumber;
                foreach(var fan in ductFans) fan.SetRegressionSpeed(0f);
                SmokeNeed(ductNodes.Count==64 && ductGrilles.Count==5 && ductFans.Count==2,
                    "Initial topology construction changed unexpected things.");
                smokeStage=1;
            }
            else
            {
                SmokeNeed(recovery!=null && boundedMapKind==AffineCycleAdmission.MapKind.GeneralDuct &&
                    ductNetwork==boundedMapGraph && ductFans.Count==2 &&
                    ductFans.All(f=>f.CanResumeRegressionSpeed(1f)),
                    "Cold load lacks saved GeneralDuct owner or fan commands.");
                var ids=File.ReadAllLines(TopologyIdentityPath);
                SmokeNeed(ids.Length==3,"Missing fresh identity receipt.");
                topologyNewFanId=int.Parse(ids[0]); topologyPassiveId=int.Parse(ids[1]);
                topologyReplacementId=int.Parse(ids[2]);
                SmokeNeed(TopologyThing(TopologyFanCell,"AO_DuctFan").thingIDNumber==topologyNewFanId &&
                    TopologyThing(TopologyPassiveCell,"AO_FloorVentGrille").thingIDNumber==topologyPassiveId &&
                    TopologyThing(TopologyReplaceCell,"AO_FloorVentGrille").thingIDNumber==topologyReplacementId,
                    "Cold device identities changed.");
                SmokeNeed(TopologyGraphReady(8),"Cold graph does not match edited save.");
                foreach(var fan in ductFans) fan.SetRegressionSpeed(1f);
                topologyLastServed=recovery.Committed;
                smokeStage=8;
            }
            topologyEditTick=CurrentGameTick;
            SmokeMark("loaded");
            Find.TickManager.CurTimeSpeed=TimeSpeed.Normal;
        }

        private bool TopologyGraphReady(int stage)
        {
            var net=ductNetwork;
            if(net==null || recoveryConnectionDirty || recoveryDeviceDirty || ductTopologyDirty ||
                net!=boundedMapGraph || net!=gasManager.Ducts) return false;
            bool split=stage==4, retired=stage==6, replaced=stage>=7;
            int count=retired ? 4 : 5;
            if(net.NodeCount!=64-(split?1:0)-(retired?1:0) || net.Fans.Length!=2 ||
                net.Grilles.Length!=count || net.ComponentCount!=(split?3:2) ||
                net.NodeCell.Contains(TopologyGapCell) || net.NodeCell.Contains(TopologySplitCell)==split ||
                net.NodeCell.Contains(TopologyReplaceCell)==retired ||
                net.FanChain.Any(c=>c<0) || net.GrilleComponent.Any(c=>c<0) ||
                !BoundedHardwareMatches(net)) return false;
            int fa=Array.FindIndex(net.Fans,f=>f.Id==TopologyOldFanId && f.Cell==2340 && f.DirX==1 && f.DirZ==0);
            int fb=Array.FindIndex(net.Fans,f=>f.Id==topologyNewFanId && f.Cell==TopologyFanCell && f.DirX==1 && f.DirZ==0);
            int ga=Array.FindIndex(net.Grilles,g=>g.Id==42715 && g.Port==2323);
            int gb=Array.FindIndex(net.Grilles,g=>g.Id==42716 && g.Port==2341);
            int gc=Array.FindIndex(net.Grilles,g=>g.Id==42718 && g.Port==7323);
            int gd=Array.FindIndex(net.Grilles,g=>g.Id==topologyPassiveId && g.Port==TopologyPassiveCell);
            int ge=Array.FindIndex(net.Grilles,g=>g.Port==TopologyReplaceCell &&
                g.Id==(replaced?topologyReplacementId:TopologyOldGrilleId));
            if(fa<0 || fb<0 || ga<0 || gb<0 || gc<0 || gd<0 || (retired?ge>=0:ge<0)) return false;
            int powered=net.KeyComponent[net.ChainStart[net.FanChain[fa]]];
            int passive=net.GrilleComponent[gc];
            return powered==net.KeyComponent[net.ChainStart[net.FanChain[fb]]] &&
                powered==net.GrilleComponent[ga] && powered==net.GrilleComponent[gb] &&
                passive!=powered && passive==net.GrilleComponent[gd] &&
                (retired || (split ? net.GrilleComponent[ge]!=powered && net.GrilleComponent[ge]!=passive :
                    net.GrilleComponent[ge]==powered));
        }

        // Existing post-collection hook: the old graph may legally finish
        // accepted inputs while an edit is pending. Record those cuts too.
        private void TopologyRecord()
        {
            if(!GeneralSmokeBootstrap.Loaded || Find.CurrentMap!=map || smokeFailed ||
                smokeStage<2 || smokeStage==99) return;
            try
            {
                var net=ductNetwork;
                SmokeNeed(recovery!=null && boundedMapKind==AffineCycleAdmission.MapKind.GeneralDuct &&
                    net!=null && net==boundedMapGraph && net==gasManager.Ducts &&
                    regressionLastCycleSucceeded && !gasManager.HasPendingDuctGas &&
                    engine.LastIndependentSchedule==DynamicGuardedSolve.NumericalSchedule.BoundedInterior &&
                    lastCompletedSimulationElapsedGameTicks==PartialInterval &&
                    (topologyLastServed<0 || recovery.Committed-topologyLastServed==PartialInterval),
                    "Topology completion owner, schedule or clock differs.");
                topologyLastServed=recovery.Committed;
                bool ready=TopologyGraphReady(smokeStage==2?3:smokeStage);
                double maxQ=0, minT=double.PositiveInfinity, maxW=0, maxP=0;
                foreach(double q in net.GrilleQ.Concat(net.ChainQ))
                {
                    SmokeNeed(double.IsFinite(q),"Nonfinite topology flow.");
                    maxQ=Math.Max(maxQ,Math.Abs(q));
                }
                for(int z=6;z<=32;z++) for(int x=67;x<=99;x++)
                {
                    int i=z*250+x;
                    if(engine.ObstacleMask[i]<=0f) continue;
                    double t=engine.GetTemperature(i), p=engine.StoredPressureAt(i);
                    double u=engine.VelocityX.Read[i], v=engine.VelocityZ.Read[i];
                    SmokeNeed(new[]{t,p,u,v}.All(double.IsFinite),"Nonfinite topology fixture field.");
                    minT=Math.Min(minT,t);maxP=Math.Max(maxP,Math.Abs(p));
                    maxW=Math.Max(maxW,Math.Sqrt(u*u+v*v));
                }
                SmokeNeed(double.IsFinite(minT) && net.NodeT.All(double.IsFinite) &&
                    net.NodePressureAbs.All(double.IsFinite) && maxQ<=1000 && maxP<=20000 && maxW<=50,
                    "Topology fixture provisional flow/pressure/wind abort guard.");
                var fanRows=string.Join(";",net.Fans.Select((f,i)=>FormattableString.Invariant(
                    $"{f.Id}:{f.Cell}:{net.FanChain[i]}:{net.FanSpeed[i]:R}:{net.RegressionFanSpin(i):R}")));
                var grilleRows=string.Join(";",net.Grilles.Select((g,i)=>FormattableString.Invariant(
                    $"{g.Id}:{g.Port}:{net.GrilleComponent[i]}:{net.GrilleOpening[i]:R}:{net.GrilleQ[i]:R}")));
                SmokeNeed(net.Fans.Select((f,i)=>net.RegressionFanSpin(i)).All(double.IsFinite),
                    "Nonfinite rotor state.");
                if(ready && net.FanSpeed.All(v=>v==1f) && net.GrilleOpening.All(v=>v==1f) &&
                    net.Fans.Select((f,i)=>net.RegressionFanSpin(i)).All(v=>v>0))
                    topologyStageCuts++;
                int queue=recovery.Inputs.Count;
                SmokeNeed(queue<24,"Topology queue saturated.");
                File.AppendAllText(TopologyPath,FormattableString.Invariant(
                    $"{++topologyTotalCuts}\t{smokeStage}\t{topologyStageCuts}\t{recovery.Committed}\t{lastSimulationLaunchTick}\t{CurrentGameTick}\t{lastCompletedSimulationElapsedGameTicks}\t{queue}\t{engine.LastIndependentSchedule}\t{net.ComponentCount}\t{(ready?1:0)}\t{net.NodeCount}\t{fanRows}\t{grilleRows}\t{maxQ:R}\t{minT:R}\t{maxW:R}\t{maxP:R}\n"));
                SmokeNeed(topologyTotalCuts<=300,"Topology cut budget exhausted.");
            }
            catch(Exception ex) { smokeFailed=true; GeneralSmokeBootstrap.Fail(ex); }
        }

        private void TopologyAdvance(int stage, string label)
        {
            SmokeMark(label); smokeStage=stage; topologyStageCuts=0; topologyEditTick=CurrentGameTick;
        }

        private void TopologyUpdate()
        {
            if(smokeStage==0) { TopologyInitialize(); return; }
            if(smokeStage==1)
            {
                SmokeNeed(CurrentGameTick-topologyEditTick<=600,"Topology activation boundary timeout.");
                return;
            }
            SmokeNeed(recovery!=null && boundedMapKind==AffineCycleAdmission.MapKind.GeneralDuct,
                "Topology recovery not published.");
            if(smokeStage==2)
            {
                SmokeNeed(boundedMapGraph==ductNetwork,"Topology activation graph differs.");
                File.WriteAllText(Path.Combine(GeneralSmokeBootstrap.Root,"smoke-activated-1.txt"),
                    map.uniqueID+"\n"+smokeStart+"\n"+(smokeStart-PartialInterval)+"\n"+boundedMapKind+"\n");
                TopologyAdvance(3,"activated");
            }
            SmokeNeed(CurrentGameTick-topologyEditTick<=600,"Topology stage failed to converge/drain: "+smokeStage);
            int target=smokeStage==3 || smokeStage>=7 ? 40 : 20;
            if(topologyStageCuts<target || recovery.Inputs.Count!=0 || !TopologyGraphReady(smokeStage)) return;
            // Make each edit independently visible. The stock observer may
            // finish a prior accepted cut before migrating the registered graph.
            if(smokeStage==3)
            {
                TopologyRemove(TopologySplitCell,"AO_VentDuct");
                TopologyAdvance(4,"split");
            }
            else if(smokeStage==4)
            {
                TopologySpawn(TopologySplitCell,"AO_VentDuct",Rot4.North);
                TopologyAdvance(5,"rejoin");
            }
            else if(smokeStage==5)
            {
                TopologyRemove(TopologyReplaceCell,"AO_FloorVentGrille");
                TopologyAdvance(6,"retire");
            }
            else if(smokeStage==6)
            {
                topologyReplacementId=TopologySpawn(TopologyReplaceCell,"AO_FloorVentGrille",Rot4.North).thingIDNumber;
                SmokeNeed(topologyReplacementId!=TopologyOldGrilleId,"Replacement reused retired ID.");
                TopologyAdvance(7,"replace");
            }
            else if(smokeStage==7)
            {
                File.WriteAllLines(TopologyIdentityPath,new[]{topologyNewFanId.ToString(),
                    topologyPassiveId.ToString(),topologyReplacementId.ToString()});
                SmokeSave("G21-edited"); SmokeFinish();
            }
            else if(smokeStage==8)
            {
                SmokeSave("G21-reloaded"); SmokeFinish();
            }
        }
    }
}
#endif
