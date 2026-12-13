#if AO_B10_BOUNDED
using System;
using AtmosphereOverhaul.Simulation;

namespace AtmosphereOverhaul.RimWorld
{
    public sealed partial class AtmosphereMapComponent
    {
        // Isolated, nonserialized, map-local opt-in. Selection depends on
        // the registered devices and settled graph, never on a solve ordinal.
        private DuctNetwork boundedMapGraph;
        private AffineCycleAdmission.MapKind boundedMapKind;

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

        private void OptInBoundedMap(bool requireOpenFan=false,bool stagedFan=false)
        {
            var kind=CurrentBoundedDomain();
            if((requireOpenFan && stagedFan) ||
                ((requireOpenFan || stagedFan) && kind!=AffineCycleAdmission.MapKind.FullFan) ||
                kind==AffineCycleAdmission.MapKind.Off || boundedMapGraph!=null ||
                !AffineCycleFence.LocalHandlesConsumed(simulationTask,patchSimulationTask) ||
                boundedDuctCycle!=null || ordinaryCycleFailure!=null || engine==null ||
                gasManager.B07bPendingTask!=null)
                throw new InvalidOperationException("Bounded map requires one settled, supported graph.");
            boundedMapGraph=ductNetwork;
            boundedMapKind=stagedFan ? AffineCycleAdmission.MapKind.StagedFan :
                requireOpenFan ? AffineCycleAdmission.MapKind.OpenFan : kind;
        }

        private bool SelectBoundedMap(ref LocalAtmosphereEngine.AffineDispatch dispatch,
            out bool inactive,out DuctNetwork inactiveGraph,out AffineCycleAdmission.TopologyDecision decision,
            out string stage,Action<string,AffineCycleAdmission.TopologyDecision> observe=null)
        {
            bool openFan=boundedMapKind==AffineCycleAdmission.MapKind.OpenFan;
            var domain=openFan || boundedMapKind==AffineCycleAdmission.MapKind.StagedFan ? AffineCycleAdmission.MapKind.FullFan : boundedMapKind;
            if(!OrdinaryScheduler || boundedMapGraph!=ductNetwork ||
                domain==AffineCycleAdmission.MapKind.Off || CurrentBoundedDomain()!=domain)
                throw new InvalidOperationException("Bounded map ownership changed.");
            bool fan=domain==AffineCycleAdmission.MapKind.FullFan;
            // Reuse the endpoint policy for zero or full effective speed.
            // Pin a real device for the layout join, but permit no closure.
            int? endpoint=openFan ? (int?)boundedMapGraph.Grilles[0].Id : null;
            var request=AffineRequest.Bounded(fan,fan,endpoint);
            return TrySelectAffineLaunch(request,ref dispatch,out inactive,out inactiveGraph,
                out decision,out stage,observe,boundedMapKind);
        }
    }
}
#endif
