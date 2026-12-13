using MapKind = AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind;

// Stand-ins for spawned hardware, the engine and callbacks. The owner,
// component lifecycle hooks, registration and launch checks are linked.
partial class Cases
{
    sealed class DuctNetwork
    {
        internal int ComponentCount = 1, Width = 250;
        internal bool Prepared, HasFanMomentum;
        internal (int Id, int Cell, int DirX, int DirZ, bool Hidden)[] Fans = [];
        internal int[] Skies = [];
        internal (int Id, int Port, int Duct, bool Floor, bool Hidden)[] Grilles = [];
    }
    internal sealed class Map(Cases component)
    {
        internal int uniqueID = 1;
        internal object gasGrid = new();
        internal IntVec3 Size = new(250,250);
        internal T GetComponent<T>() where T:class => component as T;
    }
    internal readonly record struct IntVec3(int x, int z)
    {
        public static IntVec3 operator -(IntVec3 a, IntVec3 b) => new(a.x-b.x, a.z-b.z);
    }
    internal sealed class Thing(Map world,int id)
    {
        internal bool Spawned = true;
        internal Map Map = world;
        internal int thingIDNumber = id;
        internal IntVec3 Position = new(id,1);
        internal Rotation Rotation = new(new(1,0));
        internal T GetComp<T>() => default;
    }
    internal readonly record struct Rotation(IntVec3 FacingCell);
    internal enum DestroyMode { Vanish }
    internal class CompRefuelable {}
    internal class BaseJet
    {
        internal Thing parent;
        protected CompRefuelable fuel;
        protected int lastTick;
        public virtual void PostSpawnSetup(bool load) {}
        public virtual void PostDeSpawn(Map map, DestroyMode mode) {}
    }
    static class AtmosphereInterface { internal static void UnregisterAirMovers(Map map,Thing t) {} }
    static class Find { internal static Clock TickManager = new(); internal class Clock { internal int TicksGame=6; } }
    sealed class GrilleProps { internal bool floor=true; }
    record Grille(Thing parent)
    {
        internal readonly GrilleProps Props=new();
        internal IntVec3 DuctCell=parent.Position;
        internal float EffectiveOpening=1f;
        internal bool UsesHiddenGrid;
    }
    record Fan(Thing parent) { internal float EffectiveSpeed; internal bool UsesHiddenGrid; }
    internal record struct AtmosphereAirMoverHandle(int MapId,int Id);
    internal record struct AtmosphereAirMoverSettings(float Rate);
    sealed class RegisteredAirMover
    {
        internal Thing Owner;
        internal int Id,LastTick;
        internal string Key;
        internal double ValidUntilTick;
        internal IntVec3 InletOffset,OutletOffset;
        internal AtmosphereAirMoverSettings Settings;
    }
    int nextAirMoverId=1, CurrentGameTick=6;
    void UpdateAirMover(Thing owner,int id,IntVec3 a,IntVec3 b,AtmosphereAirMoverSettings c) =>
        throw new Exception("Unexpected mover update");
    readonly List<RegisteredAirMover> airMovers = [];
    readonly List<int> pendingAirMovers = [], ductCowls = [];
    int[] preparedAirMovers = [];
    record Dispatch(MapKind MapOwner,DuctNetwork Graph)
    {
        internal bool IndependentPassive => true;
        internal LocalAtmosphereEngine.AffineBackend Backend => LocalAtmosphereEngine.AffineBackend.BoundedInterior;
    }
    class LocalAtmosphereEngine
    {
        internal enum AffineBackend { BoundedInterior }
        internal void ValidateAffineDispatch(Dispatch dispatch) {}
        internal Action<DuctNetwork,MapKind> SupportBudget = (_,_) => throw new Exception("Unexpected support budget check");
        internal void RequireBoundedSupportBudget(DuctNetwork net, MapKind kind) => SupportBudget(net,kind);
    }
    record BoundedDuctCycle(DuctNetwork Graph);
    BoundedDuctCycle boundedDuctCycle;
    readonly Map map;
    readonly DuctNetwork ductNetwork = new();
    readonly Grille[] ductGrilleComps;
    readonly Fan[] ductFanComps;
    readonly LocalAtmosphereEngine engine=new();
    (DuctNetwork Ducts, bool HasPendingDuctGas, Task B07bPendingTask) gasManager;
    bool OrdinaryScheduler=true, ductTopologyDirty=false, masksDirty;
    Exception ordinaryCycleFailure;
    Task simulationTask, patchSimulationTask;
    Action callback;
    int drains, graphChecks;
    void RaiseStepPreparing(int tick) => callback?.Invoke();
    bool MatchesIndependentGraph(Dispatch dispatch)
    {
        graphChecks++;
        return dispatch.Graph==ductNetwork;
    }
    Cases(bool fan,bool stopped=false)
    {
        map=new Map(this);
        gasManager.Ducts=ductNetwork;
        ductFanComps=fan ? [new Fan(new Thing(map,7)) { EffectiveSpeed=stopped?0f:1f }] : [];
        ductNetwork.Fans=fan ? [(7,257,1,0,false)] : [];
        ductGrilleComps=Enumerable.Range(1,fan?4:2).Select(i=>new Grille(new Thing(map,i))).ToArray();
        int Cell(IntVec3 position) => position.z*ductNetwork.Width+position.x;
        ductNetwork.Grilles=ductGrilleComps.Select(g=>(g.parent.thingIDNumber,Cell(g.parent.Position),
            Cell(g.DuctCell),g.Props.floor,g.UsesHiddenGrid)).ToArray();
        OptInBoundedMap(stopped?MapKind.StoppedFan:fan?MapKind.FullFan:MapKind.PassivePair);
    }

    void Check(bool inactive)
    {
        var dispatch=inactive?null:new Dispatch(boundedMapKind,ductNetwork);
        void Rejected(Action act)
        {
            try { act(); }
            catch (InvalidOperationException) { return; }
            throw new Exception("Missing rejection");
        }
        void Late(Action change,Action reset)
        {
            int called=0;
            callback=()=>{ called++; Rejected(RequireOrdinarySaveEntry); change(); };
            Rejected(()=>Prepare(dispatch,inactive));
            if (called!=1 || drains!=0 || boundedLaunchActive || boundedDuctCycle!=null)
                throw new Exception("Source drain or owner mutation");
            reset();
            RequireOrdinarySaveEntry();
        }
        var jet = new CompPairedJet { parent=new Thing(map,9) };
        var other = new CompPairedJet { parent=new Thing(map,10) };
        Late(()=>{ jet.PostSpawnSetup(false); other.PostSpawnSetup(true); jet.PostDeSpawn(map); },
             ()=>other.PostDeSpawn(map));
        foreach (int open in new[]{0,1})
        {
            Late(()=>ductCowls.Add(open), ductCowls.Clear);
            Late(()=>ductNetwork.Skies=[open], ()=>ductNetwork.Skies=[]);
            Late(()=>RegisterAirMover(jet.parent,"nozzle",new(1,2),new(1,3),new(open)),airMovers.Clear);
        }
        Late(()=>pendingAirMovers.Add(0),pendingAirMovers.Clear);
        Late(()=>preparedAirMovers=[0],()=>preparedAirMovers=[]);
        var kind=boundedMapKind;
        Late(()=>boundedMapKind=MapKind.Off,()=>boundedMapKind=kind);
        Late(()=>OrdinaryScheduler=false,()=>OrdinaryScheduler=true);
        Late(()=>simulationTask=Task.CompletedTask,()=>simulationTask=null);
        Late(()=>patchSimulationTask=Task.CompletedTask,()=>patchSimulationTask=null);
        Late(()=>ordinaryCycleFailure=new Exception(),()=>ordinaryCycleFailure=null);
        Late(()=>gasManager.HasPendingDuctGas=true,()=>gasManager.HasPendingDuctGas=false);
        var grid=map.gasGrid;
        Late(()=>map.gasGrid=new object(),()=>map.gasGrid=grid);
        Late(()=>map.uniqueID++,()=>map.uniqueID--);
        Late(()=>boundedMapGraph=null,()=>boundedMapGraph=ductNetwork);
        if (!inactive) Late(()=>masksDirty=true,()=>masksDirty=false);
        var otherMap=new Map(this);
        var grille=ductGrilleComps[0];
        var receiver=grille.parent;
        Late(()=>receiver.thingIDNumber++,()=>receiver.thingIDNumber--);
        Late(()=>receiver.Position=new(1,2),()=>receiver.Position=new(1,1));
        Late(()=>receiver.Spawned=false,()=>receiver.Spawned=true);
        Late(()=>receiver.Map=otherMap,()=>receiver.Map=map);
        Late(()=>ductGrilleComps[0]=null,()=>ductGrilleComps[0]=grille);
        Late(()=>grille.Props.floor=false,()=>grille.Props.floor=true);
        Late(()=>grille.UsesHiddenGrid=true,()=>grille.UsesHiddenGrid=false);
        var lastGrille=ductGrilleComps[ductGrilleComps.Length-1];
        Late(()=>lastGrille.DuctCell=new(lastGrille.parent.Position.x,2),()=>lastGrille.DuctCell=lastGrille.parent.Position);
        if(ductFanComps.Length!=0)
        {
            var fan=ductFanComps[0];
            var device=fan.parent;
            Late(()=>ductFanComps[0]=null,()=>ductFanComps[0]=fan);
            Late(()=>device.thingIDNumber++,()=>device.thingIDNumber--);
            Late(()=>device.Position=new(7,2),()=>device.Position=new(7,1));
            Late(()=>device.Rotation=new(new(0,1)),()=>device.Rotation=new(new(1,0)));
            Late(()=>fan.UsesHiddenGrid=true,()=>fan.UsesHiddenGrid=false);
            Late(()=>device.Spawned=false,()=>device.Spawned=true);
            Late(()=>device.Map=otherMap,()=>device.Map=map);
        }
        jet.PostSpawnSetup(true);
        callback=()=>throw new Exception("Unsupported map reached callback");
        Rejected(()=>Prepare(dispatch,inactive));
        jet.PostDeSpawn(map);
        CheckSupportBudget(dispatch,inactive);
    }

    void CheckInFlightEdit()
    {
        // Hardware is pinned, while the next command and door mask can
        // change before the old worker is collected.
        ductFanComps[0].EffectiveSpeed=1;
        CheckSupportBudget(new Dispatch(boundedMapKind,ductNetwork),false);
        ductFanComps[0].EffectiveSpeed=0;
        ductGrilleComps[0].EffectiveOpening=0;
        masksDirty=true;
        if(!BoundedReceiversIntact())throw new Exception("Pending command redirected a finished step");
        var grid=map.gasGrid;
        map.gasGrid=new object();
        if(BoundedReceiversIntact())throw new Exception("Replaced grid accepted a finished step");
        map.gasGrid=grid;
        map.uniqueID++;
        if(BoundedReceiversIntact())throw new Exception("Changed map accepted a finished step");
        map.uniqueID--;
        ductGrilleComps[0].parent.Position=new(2,1);
        if(BoundedReceiversIntact())throw new Exception("Moved grille accepted a finished step");
    }

    void CheckStoppedFan()
    {
        var dispatch=new Dispatch(MapKind.StoppedFan,ductNetwork);
        var fan=ductFanComps[0];
        var grille=ductGrilleComps[0];
        void Late(Action change,Action reset)
        {
            int calls=0;
            callback=()=>{ calls++; change(); };
            try
            {
                Prepare(dispatch,false);
                throw new Exception("Invalid stopped fan reached source drain");
            }
            catch (InvalidOperationException)
            {
                if (calls!=1 || drains!=0 || boundedLaunchActive || boundedDuctCycle!=null)
                    throw new Exception("Stopped fan owner or sources changed");
            }
            finally { reset(); }
        }
        Late(()=>fan.EffectiveSpeed=1f,()=>fan.EffectiveSpeed=0f);
        Late(()=>ductNetwork.HasFanMomentum=true,()=>ductNetwork.HasFanMomentum=false);
        Late(()=>grille.EffectiveOpening=0f,()=>grille.EffectiveOpening=1f);
        Late(()=>fan.parent.thingIDNumber++,()=>fan.parent.thingIDNumber--);
        Late(()=>fan.parent.Rotation=new(new(0,1)),()=>fan.parent.Rotation=new(new(1,0)));
        Late(()=>masksDirty=true,()=>masksDirty=false);
        CheckSupportBudget(dispatch,false);
    }

    void CheckSupportBudget(Dispatch dispatch,bool inactive)
    {
        bool expectsBudget=dispatch!=null && dispatch.MapOwner!=MapKind.Off;
        var rejection=new InvalidOperationException("Test support budget rejection");
        bool reject=true;
        int checksAtEntry=graphChecks, budgetCalls=0, callbackCalls=0;
        callback=()=>callbackCalls++;
        engine.SupportBudget=(graph,owner)=>
        {
            budgetCalls++;
            if (!expectsBudget || callbackCalls!=budgetCalls || graphChecks-checksAtEntry!=budgetCalls ||
                graph!=ductNetwork || owner!=dispatch.MapOwner || !boundedLaunchActive || boundedDuctCycle!=null || drains!=0)
                throw new Exception("Support budget checked outside the selected pre-drain boundary");
            if (reject) throw rejection;
        };
        if (expectsBudget)
        {
            try
            {
                Prepare(dispatch,inactive);
                throw new Exception("Support budget rejection reached source drain");
            }
            catch (InvalidOperationException failure) when (ReferenceEquals(failure,rejection))
            {
                if (budgetCalls!=1 || drains!=0 || boundedLaunchActive || boundedDuctCycle!=null)
                    throw new Exception("Support budget rejection changed sources or cycle owner");
            }
        }

        reject=false;
        Prepare(dispatch,inactive);
        if (budgetCalls!=(expectsBudget?2:0) || drains!=1 ||
            (inactive ? boundedDuctCycle!=null : boundedDuctCycle?.Graph!=ductNetwork))
            throw new Exception("Clean launch did not preserve its source and support ownership");
    }

    void CheckDetached()
    {
        boundedMapKind=MapKind.Off;
        boundedMapGraph=null;
        CheckSupportBudget(new Dispatch(MapKind.Off,ductNetwork),false);
    }

    static void Main()
    {
        new Cases(false).Check(false);
        new Cases(false).Check(true);
        new Cases(true).Check(false);
        new Cases(true).CheckInFlightEdit();
        new Cases(true,stopped:true).CheckStoppedFan();
        new Cases(false).CheckDetached();
        Console.WriteLine("PASS bounded owner, callback and support budget checks");
    }
}
