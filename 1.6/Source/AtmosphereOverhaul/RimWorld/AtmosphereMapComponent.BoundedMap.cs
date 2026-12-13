#if AO_B10_BOUNDED
using System;
using MapKind = AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind;
using AtmosphereOverhaul.Simulation;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Isolated, nonserialized, map-local opt-in. Selection depends on
        // the registered devices and settled graph, never on a solve ordinal.
        private DuctNetwork boundedMapGraph;
        private MapKind boundedMapKind;
        private int? boundedCloseGrilleId;

        private AffineCycleAdmission.MapKind CurrentBoundedDomain()
        {
            var net=ductNetwork;
            return net==null ? AffineCycleAdmission.MapKind.Off :
                AffineCycleAdmission.MapDomain(net.ComponentCount,net.Grilles.Length,net.Fans.Length,
                    net.Skies.Length,!ductTopologyDirty && !net.Prepared && net==gasManager.Ducts &&
                    !gasManager.HasPendingDuctGas && map.gasGrid!=null);
        }

        private bool BoundedReceiversIntact()
        {
            if(ductTopologyDirty || ductNetwork!=boundedMapGraph ||
                ductGrilleComps.Length!=boundedMapGraph.Grilles.Length) return false;
            for(int i=0;i<ductGrilleComps.Length;i++)
            {
                var parent=ductGrilleComps[i]?.parent;
                var port=boundedMapGraph.Grilles[i];
                if(parent==null || !parent.Spawned || parent.Map!=map || parent.thingIDNumber!=port.Id ||
                    parent.Position.z*map.Size.x+parent.Position.x!=port.Port) return false;
            }
            return true;
        }

        private static MapKind RequiredDomain(MapKind kind) =>
            kind==MapKind.OpenFan || kind==MapKind.StagedFan || kind==MapKind.EndpointFan
                ? MapKind.FullFan : kind;

        private void OptInBoundedMap(MapKind kind,int? closeGrilleId=null)
        {
            if(kind==MapKind.Off || RequiredDomain(kind)!=CurrentBoundedDomain() ||
                (kind==MapKind.EndpointFan)!=closeGrilleId.HasValue || boundedMapGraph!=null ||
                !AffineCycleFence.LocalHandlesConsumed(simulationTask,patchSimulationTask) ||
                boundedDuctCycle!=null || ordinaryCycleFailure!=null || engine==null ||
                gasManager.B07bPendingTask!=null)
                throw new InvalidOperationException("Bounded map requires one settled, supported graph.");
            if(closeGrilleId.HasValue)
            {
                int matches=0;
                foreach(var grille in ductNetwork.Grilles)
                    if(grille.Id==closeGrilleId.Value && grille.Floor) matches++;
                if(closeGrilleId.Value<=0 || matches!=1)
                    throw new InvalidOperationException("Endpoint requires one installed floor grille.");
            }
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
            if(!OrdinaryScheduler || boundedMapGraph!=ductNetwork ||
                domain==AffineCycleAdmission.MapKind.Off || CurrentBoundedDomain()!=domain)
                throw new InvalidOperationException("Bounded map ownership changed.");
            bool fan=domain==AffineCycleAdmission.MapKind.FullFan;
            // OpenFan requires all four open. EndpointFan permits only the
            // original pinned device to close, regardless of the current mask.
            int? endpoint=openFan ? (int?)boundedMapGraph.Grilles[0].Id : boundedCloseGrilleId;
            var request=AffineRequest.Bounded(fan,fan,endpoint);
            return TrySelectAffineLaunch(request,ref dispatch,out inactive,out inactiveGraph,
                out decision,out stage,observe,boundedMapKind);
        }
    }
}
#endif
