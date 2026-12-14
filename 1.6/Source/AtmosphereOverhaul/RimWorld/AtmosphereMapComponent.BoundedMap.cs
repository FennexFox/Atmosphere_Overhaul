#if AO_B10_BOUNDED
using System;
using System.Collections.Generic;
using AtmosphereOverhaul.Buildings;
using MapKind = AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind;
using AtmosphereOverhaul.Simulation;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Isolated, nonserialized, map-local opt-in. Selection depends on
        // the registered devices and settled graph, never on a solve ordinal.
        private DuctNetwork boundedMapGraph;
        private int boundedMapId;
        private object boundedGasGrid;
        private MapKind boundedMapKind;
        private bool boundedLaunchActive;
        private int? boundedCloseGrilleId;

        // A stopped jet may never have submitted a command. Track the
        // component through load, rotation and removal independently of rates.
        private readonly HashSet<CompPairedJet> installedJets = new HashSet<CompPairedJet>();

        internal void SetPairedJetInstalled(CompPairedJet jet, bool installed)
        {
            if (installed) installedJets.Add(jet);
            else installedJets.Remove(jet);
        }

        // An initially inactive patch can acquire sources in CommitDetection.
        // Match its early-out predicate before the first incoming drain.
        private bool FixedBoundedInterval() =>
            settings!=null && !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling &&
            (settings.EnableTemporalPatches<=0f ||
             AtmosphereOverhaulSettings.SimulationIntervalTicks<settings.PatchActivationIntervalTicks);

        private AffineCycleAdmission.MapKind CurrentBoundedDomain()
        {
            var net=ductNetwork;
            if (net==null || !FixedBoundedInterval() || !(settings.CompressiblePressure>0f) ||
                float.IsInfinity(settings.CompressiblePressure) || installedJets.Count!=0 || ductCowls.Count!=0 ||
                airMovers.Count!=0 || pendingAirMovers.Count!=0 || preparedAirMovers.Length!=0)
                return MapKind.Off;
            bool settled = !ductTopologyDirty && !net.Prepared && net==gasManager.Ducts &&
                !gasManager.HasPendingDuctGas && map.gasGrid!=null;
            if (settled && net.ComponentCount > 1 && net.StoppedComponentCount > 0 && BoundedHardwareMatches(net) && StoppedFanCommandsIntact()) return MapKind.FullFan;
            return AffineCycleAdmission.MapDomain(net.ComponentCount,net.Grilles.Length,net.Fans.Length,
                net.Skies.Length,settled);
        }

        private bool BoundedReceiversIntact() =>
            !ductTopologyDirty && ductNetwork==boundedMapGraph && map.uniqueID==boundedMapId &&
            boundedGasGrid!=null && ReferenceEquals(map.gasGrid,boundedGasGrid) &&
            BoundedHardwareMatches(boundedMapGraph);

        // Match the actual registry bindings used to build the settled graph.
        // Commands may change while a worker is running, hardware may not.
        private bool BoundedHardwareMatches(DuctNetwork net, CompVentGrille[] ordered = null)
        {
            var receivers = ordered ?? ductGrilleComps;
            if(net==null || net.Width!=map.Size.x || ductFanComps.Length!=net.Fans.Length ||
                receivers.Length!=net.Grilles.Length) return false;
            for(int i=0;i<ductFanComps.Length;i++)
            {
                var fan=ductFanComps[i];
                var parent=fan?.parent;
                var spec=net.Fans[i];
                if(parent==null || !parent.Spawned || parent.Map!=map || parent.thingIDNumber!=spec.Id ||
                    parent.Position.z*net.Width+parent.Position.x!=spec.Cell || fan.UsesHiddenGrid!=spec.Hidden)
                    return false;
                var direction=parent.Rotation.FacingCell;
                if(direction.x!=spec.DirX || direction.z!=spec.DirZ) return false;
            }
            for(int i=0;i<receivers.Length;i++)
            {
                var grille=receivers[i];
                var parent=grille?.parent;
                var port=net.Grilles[i];
                if(parent==null || !parent.Spawned || parent.Map!=map || parent.thingIDNumber!=port.Id ||
                    parent.Position.z*net.Width+parent.Position.x!=port.Port || grille.Props.floor!=port.Floor ||
                    grille.UsesHiddenGrid!=port.Hidden) return false;
                var duct=grille.DuctCell;
                if(duct.z*net.Width+duct.x!=port.Duct) return false;
            }
            return true;
        }

        private bool BoundedMapReady() =>
            CurrentBoundedDomain()==RequiredDomain(boundedMapKind) && BoundedReceiversIntact() &&
            (boundedMapKind!=MapKind.StoppedFan || StoppedFanCommandsIntact());

        // The settled FullFan graph shape has already been checked. Inspect
        // the live commands because the graph's inputs still reflect the last launch.
        private bool StoppedFanCommandsIntact()
        {
            var net=ductNetwork;
            if(ductFanComps[0].EffectiveSpeed!=0f || net.HasFanMomentum) return false;
            for(int g=0;g<ductGrilleComps.Length;g++)
                if(!net.Grilles[g].Floor || ductGrilleComps[g]?.EffectiveOpening!=1f) return false;
            return true;
        }

        private void RequireBoundedLaunchOwner(MapKind owner, int interval, int tick)
        {
            // Two individually eligible intervals can scale pressure and incoming sources differently.
            if (AtmosphereOverhaulSettings.SimulationIntervalTicks!=interval || CurrentGameTick!=tick)
                throw new InvalidOperationException("Bounded launch interval or tick changed before source consumption.");
            if (!OrdinaryScheduler || !FixedBoundedInterval() || ordinaryCycleFailure!=null || boundedDuctCycle!=null ||
                !AffineCycleFence.LocalHandlesConsumed(simulationTask,patchSimulationTask) ||
                owner!=boundedMapKind || ductNetwork!=gasManager.Ducts || gasManager.HasPendingDuctGas ||
                map.gasGrid==null || (owner==MapKind.Off ? boundedMapGraph!=null : !BoundedMapReady()))
                throw new InvalidOperationException("Bounded launch owner or receiver changed before source consumption.");
        }

        private static MapKind RequiredDomain(MapKind kind) =>
            kind==MapKind.OpenFan || kind==MapKind.StagedFan || kind==MapKind.EndpointFan || kind==MapKind.StoppedFan
                ? MapKind.FullFan : kind;

        // Explicit isolated opt-in at a settled main-thread boundary.
        // The caller supplies no solver, seed exception or fixture identity.
        // Staged targets and a designated closable endpoint require distinct
        // contracts and cannot be inferred from a single command snapshot.
        internal void OptInSettledMap()
        {
            if (!OrdinaryScheduler || boundedLaunchActive || boundedMapGraph!=null || boundedDuctCycle!=null ||
                ordinaryCycleFailure!=null || engine==null || masksDirty ||
                !AffineCycleFence.LocalHandlesConsumed(simulationTask,patchSimulationTask) ||
                gasManager.B07bPendingTask!=null)
                throw new InvalidOperationException("Bounded opt-in requires an idle map.");

            var kind=CurrentBoundedDomain();
            if(kind==MapKind.Off || !BoundedHardwareMatches(ductNetwork))
                throw new InvalidOperationException("Unsupported bounded hardware.");
            bool fan=kind==MapKind.FullFan;
            if(fan && StoppedFanCommandsIntact()) kind=MapKind.StoppedFan;
            var dispatch=engine.CaptureAffineDispatch();
            var request=AffineRequest.Bounded(fan,kind==MapKind.FullFan);
            if(!TrySelectAffineLaunch(request,ref dispatch,out bool inactive,out var graph,
                out var decision,out string stage,mapOwner:kind))
                throw new InvalidOperationException("Unsupported bounded opt-in at "+stage+": "+decision.Reason);
            if(inactive)
            {
                if(fan || graph!=ductNetwork || dispatch!=null)
                    throw new InvalidOperationException("Invalid inactive bounded opt-in.");
            }
            else
            {
                if(dispatch==null || dispatch.MapOwner!=kind || !MatchesIndependentGraph(dispatch))
                    throw new InvalidOperationException("Bounded opt-in command changed.");
                engine.RequireBoundedSupportBudget(ductNetwork,kind,settings);
            }
            OptInBoundedMap(kind);
        }

        private void OptInBoundedMap(MapKind kind,int? closeGrilleId=null)
        {
            if(kind==MapKind.Off || RequiredDomain(kind)!=CurrentBoundedDomain() ||
                ductNetwork.ComponentCount!=1 && kind!=MapKind.StoppedFan ||
                (kind==MapKind.EndpointFan)!=closeGrilleId.HasValue || boundedMapGraph!=null ||
                !AffineCycleFence.LocalHandlesConsumed(simulationTask,patchSimulationTask) ||
                boundedDuctCycle!=null || ordinaryCycleFailure!=null || engine==null || !BoundedHardwareMatches(ductNetwork) ||
                gasManager.B07bPendingTask!=null || kind==MapKind.StoppedFan && !StoppedFanCommandsIntact())
                throw new InvalidOperationException("Bounded map requires one settled, supported graph.");
            if(closeGrilleId.HasValue)
            {
                int matches=0;
                foreach(var grille in ductNetwork.Grilles)
                    if(grille.Id==closeGrilleId.Value && grille.Floor) matches++;
                if(closeGrilleId.Value<=0 || matches!=1)
                    throw new InvalidOperationException("Endpoint requires one installed floor grille.");
            }
            if (kind == MapKind.StoppedFan) ductNetwork.RetainDetachedPipes();
            boundedGasGrid=map.gasGrid;
            boundedMapId=map.uniqueID;
            boundedMapGraph=ductNetwork;
            boundedMapKind=kind;
            boundedCloseGrilleId=closeGrilleId;
        }

        private bool SelectBoundedMap(ref LocalAtmosphereEngine.AffineDispatch dispatch,
            out bool inactive,out DuctNetwork inactiveGraph,out AffineCycleAdmission.TopologyDecision decision,
            out string stage,Action<string,AffineCycleAdmission.TopologyDecision> observe=null)
        {
            bool openFan=boundedMapKind==AffineCycleAdmission.MapKind.OpenFan;
            var domain=RequiredDomain(boundedMapKind);
            if(!OrdinaryScheduler || domain==MapKind.Off || !BoundedMapReady())
                throw new InvalidOperationException("Bounded map ownership changed.");
            bool fan=domain==AffineCycleAdmission.MapKind.FullFan;
            // OpenFan requires all four open. EndpointFan permits only the
            // original pinned device to close, regardless of the current mask.
            int? endpoint=openFan ? (int?)boundedMapGraph.Grilles[0].Id : boundedCloseGrilleId;
            var request=AffineRequest.Bounded(fan,fan && boundedMapKind!=MapKind.StoppedFan,endpoint);
            return TrySelectAffineLaunch(request,ref dispatch,out inactive,out inactiveGraph,
                out decision,out stage,observe,boundedMapKind);
        }
    }
}
#endif
