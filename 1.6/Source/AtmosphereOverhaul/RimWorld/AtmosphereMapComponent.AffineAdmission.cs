using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using AtmosphereOverhaul.Gases;
using AtmosphereOverhaul.Debugging;
using HarmonyLib;
using RimWorld;
using AtmosphereOverhaul.Simulation;
using AtmosphereOverhaul.Simulation.Global;
using AtmosphereOverhaul.Simulation.Patches;
using UnityEngine;
using Verse;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // A read-only preflight of a Recovery request. Use actual spawned map
        // components, not fixture IDs, pressure seeds, environment or flags.
        // A positive result alone does not start a solve. The issuer owns the
        // request; selection receives only the requested capabilities.
        private readonly struct AffineRequest
        {
            internal readonly bool Sky, Fan, Jet, Powered;
            internal readonly int? Ramp, CloseGrilleId;
            internal readonly int IsolatedSeedPa;
            internal readonly GuardedPortBlock.SeedPolicy Seed;
            internal readonly LocalAtmosphereEngine.AffineBackend Backend;
            internal readonly double Scratch, Record;

            internal AffineRequest(bool sky,bool fan,bool jet,bool powered,int? ramp,
                GuardedPortBlock.SeedPolicy seed,double scratch,double record,
                LocalAtmosphereEngine.AffineBackend backend=LocalAtmosphereEngine.AffineBackend.Existing, int? closeGrilleId=null, int isolatedSeedPa=0)
            {
                Sky=sky; Fan=fan; Jet=jet; Powered=powered; Ramp=ramp;
                Seed=seed; Scratch=scratch; Record=record; Backend=backend; CloseGrilleId=closeGrilleId; IsolatedSeedPa=isolatedSeedPa;
            }

#if RW17
            internal static AffineRequest Bounded(bool fan,bool powered,int? closeGrilleId=null) =>
                new AffineRequest(false,fan,false,powered,null,GuardedPortBlock.SeedPolicy.WorkingOnly,
                    fan?40d:20d,fan?4d:6d,LocalAtmosphereEngine.AffineBackend.BoundedInterior,closeGrilleId);
#endif
        }

        private bool TrySelectAffineLaunch(AffineRequest request,ref LocalAtmosphereEngine.AffineDispatch affineDispatch,
            out bool inactiveSelection,out DuctNetwork inactiveGraph,out AffineCycleAdmission.TopologyDecision decision,
            out string stage,Action<string,AffineCycleAdmission.TopologyDecision> observe=null,
            AffineCycleAdmission.MapKind mapOwner=AffineCycleAdmission.MapKind.Off)
        {
            inactiveGraph=null;
            if (affineDispatch!=null)
                throw new InvalidOperationException("Independent selection conflicts with an affine protocol.");
            stage="registry";
            decision=AssessAffineTopology(true,false,request.Sky,request.Fan,request.Jet,request.Powered,request.Ramp,request.CloseGrilleId,
                mapOwner==AffineCycleAdmission.MapKind.StagedFan);
            // A fan request can never degrade to passive or inactive selection.
            // Until surviving identity transfer is certified, do not rebuild a live fan.
            if (request.Fan && request.Backend==LocalAtmosphereEngine.AffineBackend.BoundedInterior &&
                (decision.Reason!=AffineCycleAdmission.TopologyReason.FanCandidate ||
                    (ductTopologyDirty && ductNetwork!=null && ductNetwork.Fans.Length>0)))
                decision=new AffineCycleAdmission.TopologyDecision(true,true,
                    AffineCycleAdmission.Eligibility.UnsupportedTopology,AffineCycleAdmission.TopologyReason.UnsupportedPoweredLayout);
            if((mapOwner==AffineCycleAdmission.MapKind.OpenFan || mapOwner==AffineCycleAdmission.MapKind.StagedFan ||
                mapOwner==AffineCycleAdmission.MapKind.EndpointFan) &&
                !AffineCycleAdmission.MapFanCommand(mapOwner,decision.Powered))
                throw new InvalidOperationException("Live fan command outside the opted-in map domain.");
            observe?.Invoke(stage,decision);
            inactiveSelection=decision.SelectedRoute==AffineCycleAdmission.Route.ExistingSelection
                && decision.Reason==AffineCycleAdmission.TopologyReason.NoCoupling;
            if (!inactiveSelection && decision.SelectedRoute!=AffineCycleAdmission.Route.AffineCandidate) return false;
            if (!inactiveSelection) affineDispatch=engine.CaptureIndependentPassiveDispatch(decision,
                (int)ExperimentalDuctSolverMode.RhsOnly,GuardedPortBlock.MaxPa,request.Scratch,request.Record,
                request.Seed,request.Backend,mapOwner,request.IsolatedSeedPa);

            // Rebuild/cache transfer precedes source consumption. Reject an unsettled graph.
            if (ductTopologyDirty && !gasManager.HasPendingDuctGas) RebuildDuctNetwork();
            stage="graph";
            decision=AssessAffineTopology(true,true,request.Sky,request.Fan,request.Jet,request.Powered,request.Ramp,request.CloseGrilleId,
                mapOwner==AffineCycleAdmission.MapKind.StagedFan);
            observe?.Invoke(stage,decision);
            if (inactiveSelection)
            {
                if (decision.SelectedRoute!=AffineCycleAdmission.Route.ExistingSelection
                    || decision.Reason!=AffineCycleAdmission.TopologyReason.NoCoupling)
                {
                    decision=new AffineCycleAdmission.TopologyDecision(true,true,
                        AffineCycleAdmission.Eligibility.Unknown,AffineCycleAdmission.TopologyReason.UnknownTopology);
                    return false;
                }
                inactiveGraph=ductNetwork;
                return true;
            }
            if (decision.SelectedRoute!=AffineCycleAdmission.Route.AffineCandidate) return false;
            if (request.Fan && decision.Reason!=AffineCycleAdmission.TopologyReason.FanCandidate ||
                !affineDispatch.Powered.Matches(decision.Powered) ||
                (request.Backend==LocalAtmosphereEngine.AffineBackend.BoundedInterior && request.Fan &&
                 !request.Powered && (ductNetwork==null || ductFanComps.Length!=1 || ductFanComps[0]==null ||
                     ductFanComps[0].EffectiveSpeed!=0f || ductNetwork.HasFanMomentum)))
            {
                decision=new AffineCycleAdmission.TopologyDecision(true,true,
                    AffineCycleAdmission.Eligibility.UnsupportedTopology,AffineCycleAdmission.TopologyReason.UnsupportedPoweredLayout);
                return false;
            }
            affineDispatch=engine.BindIndependentPassiveGraph(affineDispatch,decision,ductNetwork);
            return true;
        }

        private AffineCycleAdmission.TopologyDecision AssessAffineTopology(bool optedIn,bool graphBuilt,
            bool allowSky,bool allowFan,bool allowJet,bool powered,int? rampCycle,int? closeGrilleId=null,bool stagedFan=false)
        {
            if (!optedIn)
                return AffineCycleAdmission.AssessTopology(false,false,false,0,0,0,0,0,0,0,false,false,false);
            int nodes=0, grilles=0, nonFloor=0, fans=0, skies=0;
            bool allClosed=true;
            int openCommands=0, openMask=0, fanId=0;
#if RW17
            var sealedSample = LaunchSample;
#endif
            int[] grilleIds=powered ? new int[4] : null;
            float effectiveSpeed=0f;
            bool poweredLayout=true;
            bool known=settings!=null && engine!=null && !float.IsNaN(settings.CompressiblePressure)
                && !float.IsInfinity(settings.CompressiblePressure);
            if (graphBuilt)
            {
                // The actual graph replaces the registry count. A dirty graph
                // that could not be rebuilt is not a trusted candidate.
                var net=ductNetwork;
                known &= !ductTopologyDirty;
                if (net!=null)
                {
                    nodes=net.NodeCount; grilles=net.Grilles.Length;
                    fans=net.Fans.Length; skies=net.Skies.Length;
                    if(allowFan) for(int f=0;f<fans;f++)
                        if(net.FanChain[f]<0 || net.FanChain[f]>=net.ChainCount
                            || (net.FanSign[f]!=1 && net.FanSign[f]!=-1))known=false;
                    if(powered)
                    {
                        // Use the same command source as PrepareDuctLaunch. The network
                        // speed and openings still describe the previous launch.
                        var fan=ductFanComps.Length==1 ? ductFanComps[0] : null;
                        poweredLayout=fans==1 && net.ComponentCount==1 && fan!=null &&
                            fan.parent.Spawned && fan.parent.Map==map && fan.parent.thingIDNumber==net.Fans[0].Id;
                        if(poweredLayout && (stagedFan || closeGrilleId.HasValue))
                        {
                            var at=fan.parent.Position;
                            var dir=fan.parent.Rotation.FacingCell;
                            var spec=net.Fans[0];
                            poweredLayout=!fan.UsesHiddenGrid && at.z*net.Width+at.x==spec.Cell &&
                                dir.x==spec.DirX && dir.z==spec.DirZ;
                        }
                        if(poweredLayout)
                        {
                            fanId=fan.parent.thingIDNumber;
#if RW17
                            effectiveSpeed=sealedSample?.SpeedFor(fanId) ?? fan.EffectiveSpeed;
#else
                            effectiveSpeed=fan.EffectiveSpeed;
#endif
                        }
                    }
                    // A cowl must map to an actual floor grille in the graph.
                    // Opening and active response are checked after Prepare.
                    if(allowSky) for(int k=0;k<skies;k++)
                    {
                        int g=net.SkyGrille[k];
                        if(g<0 || g>=grilles || net.SkyKey[k]<0 || !net.Grilles[g].Floor
                            || net.Grilles[g].Port!=net.Skies[k].Duct || net.Grilles[g].Duct!=net.Skies[k].Duct
                            || net.SkyKey[k]>=net.KeyCount || net.KeyComponent[net.SkyKey[k]]!=net.GrilleComponent[g])known=false;
                        for(int j=0;j<k;j++)if(net.SkyGrille[j]==g)known=false;
                    }
                    known &= ductGrilleComps.Length==grilles;
                    for (int g=0;g<grilles;g++)
                    {
                        // Same ordered component array used by PrepareDuctLaunch.
                        var comp=g<ductGrilleComps.Length?ductGrilleComps[g]:null;
                        if(comp==null || !comp.parent.Spawned || comp.parent.Map!=map
                            || comp.parent.thingIDNumber!=net.Grilles[g].Id) known=false;
                        else
                        {
#if RW17
                            float opening=sealedSample?.Layout.OpeningFor(comp.parent.thingIDNumber) ?? comp.EffectiveOpening;
#else
                            float opening=comp.EffectiveOpening;
#endif
                            if(float.IsNaN(opening) || float.IsInfinity(opening) || opening<0f)known=false;
                            allClosed &= opening==0f;
                            if(powered && g<4)
                            {
                                if(stagedFan || closeGrilleId.HasValue)
                                {
                                    var port=comp.parent.Position;
                                    var duct=comp.DuctCell;
                                    poweredLayout &= comp.Props.floor && !comp.UsesHiddenGrid &&
                                        port.z*net.Width+port.x==net.Grilles[g].Port &&
                                        duct.z*net.Width+duct.x==net.Grilles[g].Duct;
                                }
                                grilleIds[g]=comp.parent.thingIDNumber;
                                if(opening==1f) { openCommands++; openMask|=1<<g; }
                                else if(opening!=0f) poweredLayout=false;
                            }
                        }
                        if(powered && grilles==4)
                        {
                            int cell=net.Grilles[g].Port;
                            poweredLayout &= net.GrilleKey[g]>=0 && net.GrilleComponent[g]==0 &&
                                AffineCycleAdmission.PoweredPortInBounds(cell,map.Size.x,map.Size.z);
                            for(int j=0;j<g && poweredLayout;j++)
                                poweredLayout=GuardedPortBlock.SeparatedPorts(cell,net.Grilles[j].Port,map.Size.x);
                        }
                        if (!net.Grilles[g].Floor) nonFloor++;
                        if (net.GrilleComponent[g]<0) known=false;
                    }
                }
            }
            else
            {
                foreach (var node in ductNodes)
                    if (node.parent.Spawned && node.parent.Map==map) nodes++;
                foreach (var grille in ductGrilles)
                {
                    if (!grille.parent.Spawned || grille.parent.Map!=map) continue;
                    grilles++;
#if RW17
                    float opening=sealedSample?.Layout.OpeningFor(grille.parent.thingIDNumber) ?? grille.EffectiveOpening;
#else
                    float opening=grille.EffectiveOpening;
#endif
                    if(float.IsNaN(opening) || float.IsInfinity(opening) || opening<0f)known=false;
                    allClosed &= opening==0f;
                    if(powered && grilles<=4)
                    {
                        grilleIds[grilles-1]=grille.parent.thingIDNumber;
                        if(opening==1f) { openCommands++; openMask|=1<<(grilles-1); }
                        else if(opening!=0f) poweredLayout=false;
                    }
                    if (!grille.parent.Position.InBounds(map) || !grille.DuctCell.InBounds(map)) known=false;
                    if (!grille.Props.floor) nonFloor++;
                }
                foreach (var fan in ductFans)
                    if (fan.parent.Spawned && fan.parent.Map==map)
                    {
                        fans++;
                        if(powered)
                        {
                            fanId=fan.parent.thingIDNumber;
#if RW17
                            effectiveSpeed=sealedSample?.SpeedFor(fanId) ?? fan.EffectiveSpeed;
#else
                            effectiveSpeed=fan.EffectiveSpeed;
#endif
                        }
                    }
                foreach (var cowl in ductCowls)
                    if (cowl.parent.Spawned && cowl.parent.Map==map) skies++;
            }
            bool temporal=temporalPatchManager.Active || temporalPatchManager.UseGlobalSubcycling;
            // Conservatively exclude any registered/pending/prepared air mover
            // until its actual nozzle/source classification can be certified.
            bool movers=airMovers.Count!=0 || pendingAirMovers.Count!=0 || preparedAirMovers.Length!=0;
            // Only the explicitly requested single-owner conditioned-exhaust candidate.
            // Actual prepared pump footprint/return path are checked on the worker.
            if(allowJet)
            {
                Thing owner=null;
                foreach(var mover in airMovers)
                {
                    if(mover.Owner==null || !mover.Owner.Spawned || mover.Owner.Map!=map
                        || !mover.Settings.ConditionExhaust || (owner!=null && owner!=mover.Owner))known=false;
                    owner=mover.Owner;
                }
                foreach(var command in pendingAirMovers)if(!command.Settings.ConditionExhaust)known=false;
                foreach(var command in preparedAirMovers)if(!command.Settings.ConditionExhaust)known=false;
                if(owner==null)known=false;
            }
            var decision=AffineCycleAdmission.AssessTopology(true,known,settings!=null && settings.CompressiblePressure>0f,
                map.Size.x,map.Size.z,nodes,grilles,nonFloor,fans,skies,movers,temporal,
                engine!=null && engine.ProductionAffineScheduleEligible(settings),allowSky,allowFan,allowJet,allClosed);
            // Obstacle state and actual affine rows are verified again after preparation.
            var layout=powered && openMask!=0
                ? new AffineCycleAdmission.PoweredLayout(fanId,grilleIds,openMask) : default;
            if(stagedFan)
                return AffineCycleAdmission.RestrictStagedFan(decision,grilles,openCommands,effectiveSpeed,
                    powered && poweredLayout && !rampCycle.HasValue && !closeGrilleId.HasValue,layout);
            if(closeGrilleId.HasValue)
                return AffineCycleAdmission.RestrictEndpointFan(decision,grilles,openCommands,effectiveSpeed,
                    powered && poweredLayout && !rampCycle.HasValue,layout,closeGrilleId.Value);
            return powered ? AffineCycleAdmission.RestrictPowered(decision,grilles,openCommands,
                effectiveSpeed,poweredLayout,rampCycle,layout) : decision;
        }

        private bool MatchesIndependentGraph(LocalAtmosphereEngine.AffineDispatch dispatch)
        {
            if (ductTopologyDirty || ductNetwork==null || !ReferenceEquals(dispatch.Graph,ductNetwork))return false;
#if RW17
            if (dispatch.MapOwner==AffineCycleAdmission.MapKind.GeneralDuct)
                return CurrentBoundedDomain(true)==AffineCycleAdmission.MapKind.GeneralDuct &&
                    engine.ProductionAffineScheduleEligible(settings) && dispatch.GeneralCommands!=null &&
                    engine.GeneralPortsMatch(dispatch) && dispatch.GeneralCommands.SameValues(
                        LaunchSample?.Commands ?? CaptureRecoveryDevices(AffineCycleAdmission.MapKind.GeneralDuct));
#endif
            if (dispatch.Backend==LocalAtmosphereEngine.AffineBackend.BoundedInterior && dispatch.FanCandidate &&
                !dispatch.Powered.Active && (ductFanComps.Length!=1 || ductFanComps[0]==null ||
                    ductFanComps[0].EffectiveSpeed!=0f || ductNetwork.HasFanMomentum))return false;
            var current=AssessAffineTopology(true,true,dispatch.SkyCandidate,dispatch.FanCandidate,
                dispatch.JetCandidate,dispatch.Powered.Active,dispatch.Powered.RampCycle,
                dispatch.Powered.Policy==AffineCycleAdmission.PoweredPolicy.EndpointFan
                    ? (int?)dispatch.Powered.CloseGrilleId : null,
                dispatch.MapOwner==AffineCycleAdmission.MapKind.StagedFan);
            return current.SelectedRoute==AffineCycleAdmission.Route.AffineCandidate &&
                dispatch.Powered.Matches(current.Powered) && current.Reason==(dispatch.JetCandidate
                    ? AffineCycleAdmission.TopologyReason.JetCandidate : dispatch.FanCandidate
                    ? AffineCycleAdmission.TopologyReason.FanCandidate : dispatch.SkyCandidate
                    ? AffineCycleAdmission.TopologyReason.SkyCandidate : AffineCycleAdmission.TopologyReason.PassiveCandidate);
        }

        private void StartSimulationTask(LocalAtmosphereEngine.AffineDispatch affineDispatch,bool inactiveSelection,DuctNetwork inactiveGraph)
        {
            engine.ValidateAffineDispatch(affineDispatch);
            simulationException = null;
            float sunPowerForCycle = pendingGroundSunPower;
            int synchronizationTick = lastSimulationLaunchTick;
            int elapsedAnchor = lastSynchronizedSimulationTick;
#if RW17
            if (recovery == null && elapsedAnchor < 0) elapsedAnchor = oversizeLegacyAnchor;
            oversizeLegacyAnchor = -1;
#endif
            int elapsedTicksForCycle = elapsedAnchor >= 0
                ? Math.Max(1, synchronizationTick - elapsedAnchor)
                : AtmosphereOverhaulSettings.SimulationIntervalTicks;
#if RW17
            var recoverySample = LaunchSample;
            var launchedOffers = recoverySample != null ? recovery.Inputs.Peek() : null;
            if (launchedOffers != null) elapsedTicksForCycle = launchedOffers.End - recovery.Committed;
#endif
            pendingSimulationElapsedGameTicks = elapsedTicksForCycle;

            EnsureLatitudeCached();
            settings.CoriolisParameter = settings.CoriolisStrength * cachedLatitudeSin;
            PrepareLocalForcings(synchronizationTick);
            engine.ValidateAffineDispatch(affineDispatch);
            if (affineDispatch!=null && affineDispatch.IndependentPassive
                && (ductTopologyDirty || !ReferenceEquals(affineDispatch.Graph,ductNetwork)))
                throw new InvalidOperationException("Independent affine topology changed after source preparation.");
            if(inactiveSelection && (ductTopologyDirty || !ReferenceEquals(inactiveGraph,ductNetwork)
                || AssessAffineTopology(true,true,false,false,false,false,null).Reason!=AffineCycleAdmission.TopologyReason.NoCoupling))
                throw new InvalidOperationException("Inactive affine selection changed after source preparation.");
            PrepareDuctLaunch();
            if(inactiveSelection && preparedDucts!=null)
            {
                if(!ReferenceEquals(inactiveGraph,preparedDucts) || preparedDucts.Fans.Length!=0 || preparedDucts.Skies.Length!=0)
                    throw new InvalidOperationException("Inactive affine prepared graph changed.");
                foreach(float opening in preparedDucts.GrilleOpening)
                    if(opening!=0f)throw new InvalidOperationException("Inactive affine opening changed.");
            }
            if (affineDispatch!=null && affineDispatch.IndependentPassive)
            {
                if (!ReferenceEquals(affineDispatch.Graph,preparedDucts) || !MatchesIndependentGraph(affineDispatch))
                    throw new InvalidOperationException("Independent affine domain changed after source preparation.");
            }
#if RW17
            var windInputs=boundedWindInputs;
            if ((windInputs!=null)!=boundedLaunchActive)
                throw new InvalidOperationException("Bounded wind launch mismatch.");
            boundedWindInputs=null;
#endif
            simulationTask = Task.Factory.StartNew(() =>
            {
                try
                {
                    NoteSummaryWorkerStart();
                    lock (engineLock)
                    using (engine.EnterAffineDispatch(affineDispatch))
                    {

                        if (temporalPatchManager.UseGlobalSubcycling)
                        {
                            RunGlobalSubcyclingUnsafe(sunPowerForCycle, synchronizationTick, elapsedTicksForCycle);
                        }
                        else
                        {
                            engine.ApplyGroundEnergy(pendingTemperatureDeltas, pendingMoistureDeltas, settings, sunPowerForCycle);
                            LocalForcing.BeforeStep(engine, preparedBeams, preparedBeamCount, pendingTemperatureDeltas, elapsedTicksForCycle);
                            temporalPatchManager.ExcludeOwnedSources(pendingTemperatureDeltas,
                                pendingMoistureDeltas, pendingDivergenceDeltas,
                                pendingExplosionVelocityX, pendingExplosionVelocityZ);
                            engine.ApplyTemperatureDeltas(pendingTemperatureDeltas);
                            engine.ApplyMoistureDeltas(pendingMoistureDeltas);
                            engine.ApplyDivergenceDeltas(pendingDivergenceDeltas);
                            if (temporalPatchManager.Active)
                            {
                                engine.AdvanceProvisional(settings);
                                temporalPatchManager.MergeBeforeGlobalProjection(engine);
                                ApplyAirMoversUnsafe(settings, 1f);
                                LocalForcing.ShaftVolumeSources(engine, settings, preparedShafts, preparedShaftCount, elapsedTicksForCycle, 1f);
                                ApplyJetTransportUnsafe(settings, 1f);
                                PrepareDuctStepUnsafe(settings);
                                engine.ProjectAndFinalize(settings);
                                engine.ApplyWallLeakage(elapsedTicksForCycle);
                                CompleteJetTransportUnsafe(settings);
                                CompleteDuctStepUnsafe(settings);
                            }
                            else
                            {
                                engine.AdvanceProvisional(settings);
                                ApplyAirMoversUnsafe(settings, 1f);
                                LocalForcing.ShaftVolumeSources(engine, settings, preparedShafts, preparedShaftCount, elapsedTicksForCycle, 1f);
                                ApplyJetTransportUnsafe(settings, 1f);
                                PrepareDuctStepUnsafe(settings);
                                // A pre-source inactive selection is not a fallback from a
                                // failed solve. Confirm the actual prepared response remains inactive.
                                if(inactiveSelection && engine.Ducts!=null)
                                    for(int g=0;g<engine.Ducts.Grilles.Length;g++)
                                        if(engine.Ducts.GrilleIsOpen(g))
                                            throw new InvalidOperationException("Inactive affine selection became active during preparation.");
                                engine.ProjectAndFinalize(settings);
#if RW17
                                if (recoverySample != null) engine.ApplyWallLeakage(elapsedTicksForCycle, recoverySample.Wall);
                                else
#endif
                                engine.ApplyWallLeakage(elapsedTicksForCycle);
                                CompleteJetTransportUnsafe(settings);
                                CompleteDuctStepUnsafe(settings);
                            }
                        }
                        engine.ApplyVelocityDeltasAfterSolver(
                            pendingExplosionVelocityX,
                            pendingExplosionVelocityZ,
                            settings.MaxWindSpeed);
#if RW17
                        if (windInputs!=null) windInputs.Apply(engine.VelocityX.Read,engine.VelocityZ.Read,engine.ObstacleMask);
                        else
#endif
                            ApplyTargetWindSourcesAfterSolverUnsafe();
                        LocalForcing.AfterSolve(engine, settings, preparedVortices, preparedVortexCount, preparedBeams, preparedBeamCount, elapsedTicksForCycle);
                        LocalForcing.ApplyShafts(engine, settings, preparedShafts, preparedShaftCount, elapsedTicksForCycle);
                        temporalPatchManager.RebaseAfterGlobalProjection(engine, synchronizationTick);
#if RW17
                        PublishCycle(launchedOffers);
#else
                        engine.PublishSnapshot();
#endif
                        temporalPatchManager.AfterGlobalSnapshotPublished();
                    }
                    NoteSummaryWorkerEnd();
                }
                catch (Exception ex)
                {
                    simulationException = ex;
                    throw;
                }
            }, TaskCreationOptions.DenyChildAttach);
        }

        // Diagnostic summary hooks, implemented in RecoverySummary (RW17).
        partial void NoteSummaryWorkerStart();
        partial void NoteSummaryWorkerEnd();

    }
}
