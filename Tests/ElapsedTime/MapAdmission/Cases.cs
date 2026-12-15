using AtmosphereOverhaul.Simulation;
using Admission = AtmosphereOverhaul.Simulation.AffineCycleAdmission;
using Dispatch = Cases.LocalAtmosphereEngine.AffineDispatch;
using MapKind = AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind;

// Stand-ins for spawned hardware, the engine and callbacks. The owner,
// component lifecycle hooks, registration and launch checks are linked.
partial class Cases
{
    internal sealed class DuctNetwork
    {
        internal int ComponentCount = 1, Width = 250, NodeCount, ChainCount;
        internal bool Prepared, HasFanMomentum;
        internal int StoppedComponents;
        internal int StoppedComponentCount => ComponentCount == 1 ? 1 : StoppedComponents;
        internal void RetainDetachedPipes() { if (StoppedComponentCount == 0) throw new InvalidOperationException(); }
        internal (int Id, int Cell, int DirX, int DirZ, bool Hidden)[] Fans = [];
        internal record struct SkySpec(int Duct);
        internal SkySpec[] Skies = [];
        internal int[] FanChain = [], FanSign = [], GrilleKey = [], GrilleComponent = [];
        internal int[] SkyGrille = [], SkyKey = [], KeyComponent = [0];
        internal int KeyCount => KeyComponent.Length;
        internal (int Id, int Port, int Duct, bool Floor, bool Hidden)[] Grilles = [];
    }
    internal sealed class Map(Cases component)
    {
        internal int phase;
        internal bool IsHashIntervalTick(int interval) => (Find.TickManager.TicksGame - phase) % interval == 0;
        internal int uniqueID = 1;
        internal object gasGrid = new();
        internal IntVec3 Size = new(250,250);
        internal T GetComponent<T>() where T:class => component as T;
    }
    internal readonly record struct IntVec3(int x, int z)
    {
        public static IntVec3 operator -(IntVec3 a, IntVec3 b) => new(a.x-b.x, a.z-b.z);
        internal bool InBounds(Map map) => x>=0 && z>=0 && x<map.Size.x && z<map.Size.z;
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
    static class AtmosphereInterface { internal static bool RecoveryListeners; internal static void UnregisterAirMovers(Map map,Thing t) {} }
    enum TimeSpeed { Normal, Fast, Superfast }
    object regressionOwner, regressionRun;
    int recoveryDirtyTick = -1;
    static class Find { internal static Clock TickManager = new(); internal class Clock { internal int TicksGame=6; internal TimeSpeed CurTimeSpeed; } }
    static class Log { internal static void Message(string message) {} internal static void Warning(string message) {} internal static void Error(string message) {} }
    const int PartialInterval = 6;
    int lastSimulationLaunchTick = -1, lastSynchronizedSimulationTick = -1, completedSteps;
    int pendingSimulationElapsedGameTicks, lastCompletedSimulationElapsedGameTicks;
    bool pauseHasMoverTransfers;
    object boundedWindInputs;
    bool explosionSimulationRequested;
    readonly List<int> beamSources=[], shaftSources=[], vortexSources=[], completedAirMoverTransfers=[];
    static bool IsFinite(float x) => float.IsFinite(x);
    partial class LocalAtmosphereEngine { internal class WallLeakPairs {} }
    sealed class GrilleProps { internal bool floor=true; }
    record CompVentGrille(Thing parent)
    {
        internal readonly GrilleProps Props=new();
        internal IntVec3 DuctCell=parent.Position;
        internal float EffectiveOpening=1f;
        internal bool UsesHiddenGrid;
    }
    record Fan(Thing parent) { internal float EffectiveSpeed; internal bool UsesHiddenGrid; }
    record Node(Thing parent);
    record Cowl(Thing parent,bool Open);
    internal record struct AtmosphereAirMoverHandle(int MapId,int Id);
    internal record struct AtmosphereAirMoverSettings(float Rate,bool ConditionExhaust=false);
    record struct AirMoverStep(AtmosphereAirMoverSettings Settings);
    sealed class RegisteredAirMover
    {
        internal Thing Owner;
        internal int Id,LastTick;
        internal string Key;
        internal double ValidUntilTick;
        internal IntVec3 InletOffset,OutletOffset;
        internal AtmosphereAirMoverSettings Settings;
    }
    int nextAirMoverId=1;
    Action beforeScaling, beforeAdmission;
    readonly object engineLock=new();
    readonly object incomingDeltasLock = new(), continuousSourcesLock = new();
    bool oxygenActivated;

    void ActivateRecoveryOxygen()
    {
        if (!System.Threading.Monitor.IsEntered(incomingDeltasLock) || recovery != null || oxygenActivated)
            throw new Exception("First oxygen cut changed owner out of order.");
        oxygenActivated = true;
    }
    static class AtmosphereTuningManager
    {
        public static void ApplyScaledSettings(Settings settings,int interval,int tick)
        {
            settings.ScaledInterval=interval;
            settings.ScaledTick=tick;
        }
    }
    void UpdateAirMover(Thing owner,int id,IntVec3 a,IntVec3 b,AtmosphereAirMoverSettings c) =>
        throw new Exception("Unexpected mover update");
    readonly List<RegisteredAirMover> airMovers = [];
    readonly List<AirMoverStep> pendingAirMovers = [];
    readonly List<Cowl> ductCowls = [];
    AirMoverStep[] preparedAirMovers = [];
    internal enum ExperimentalDuctSolverMode { RhsOnly=1 }
    static class AtmosphereOverhaulSettings { internal static int SimulationIntervalTicks=6; }
    internal sealed class Settings
    {
        internal float CompressiblePressure=1f, EnableTemporalPatches=1f;
        internal float TimeStep=.2f;
        internal int PatchActivationIntervalTicks=20, ScaledInterval, ScaledTick;
    }
    sealed class TemporalPatchManager { internal bool Active, UseGlobalSubcycling; }
    internal partial class LocalAtmosphereEngine
    {
        private const int Width=250, Height=250, Size=Width*Height;
        internal readonly float[] ObstacleMask=Enumerable.Repeat(1f,Size).ToArray();

        internal enum AffineBackend { Existing, BoundedInterior }
        internal record AffineDispatch(MapKind MapOwner,DuctNetwork Graph,AffineBackend Backend,
            Admission.TopologyReason Reason,Admission.PoweredCommand Powered,bool ObserveRegression,
            GuardedPortBlock.SeedPolicy SeedPolicy,int IsolatedSeedPa,double ScratchLimitQ,double RecordLimitQ)
        {
            internal bool IndependentPassive => true;
            internal bool FanCandidate => Reason==Admission.TopologyReason.FanCandidate;
            internal bool SkyCandidate => Reason==Admission.TopologyReason.SkyCandidate;
            internal bool JetCandidate => Reason==Admission.TopologyReason.JetCandidate;
        }
        internal object ActiveCoupledDiagnosticsIdentity;
        internal Dispatch Captured;
        internal int ScheduleChecks, Captures, Bindings;
        internal Dispatch CaptureAffineDispatch() => null;
        internal bool ProductionAffineScheduleEligible(Settings settings) { ScheduleChecks++;return true; }
        internal Dispatch CaptureIndependentPassiveDispatch(Admission.TopologyDecision decision,int mode,double pressure,
            double scratch,double record,bool observe,GuardedPortBlock.SeedPolicy seed,AffineBackend backend,MapKind owner,int seedPa)
        {
            Captures++;
            return Captured=new Dispatch(owner,null,backend,decision.Reason,decision.Powered,observe,seed,seedPa,scratch,record);
        }
        internal Dispatch BindIndependentPassiveGraph(Dispatch dispatch,Admission.TopologyDecision decision,DuctNetwork graph)
        {
            Bindings++;
            return dispatch with { Graph=graph };
        }
        internal void ValidateAffineDispatch(Dispatch dispatch) {}
        internal Action<DuctNetwork,MapKind> SupportBudget = (_,_) => throw new Exception("Unexpected support budget check");
        internal void RequireBoundedSupportBudget(DuctNetwork net, MapKind kind, Settings settings)
        {
            RequireBoundedReceiverCells(net);
            SupportBudget(net,kind);
        }
    }
    record BoundedDuctCycle(DuctNetwork Graph);
    sealed class GasManager
    {
        internal DuctNetwork Ducts;
        internal bool HasPendingDuctGas;
        internal Task B07bPendingTask;
        internal void NotifyMapDataDirty() {}
    }
    BoundedDuctCycle boundedDuctCycle;
    readonly Map map;
    readonly DuctNetwork ductNetwork = new();
    readonly CompVentGrille[] ductGrilleComps;
    readonly Fan[] ductFanComps;
    readonly CompVentGrille[] ductGrilles;
    readonly Fan[] ductFans;
    readonly Node[] ductNodes;
    readonly Settings settings=new();
    readonly TemporalPatchManager temporalPatchManager=new();
    readonly LocalAtmosphereEngine engine=new();
    readonly GasManager gasManager=new();
    bool OrdinaryScheduler=true, ductTopologyDirty=false, masksDirty, recoveryLoadPending;
    Exception ordinaryCycleFailure;
    Task simulationTask, patchSimulationTask;
    Action callback;
    int drains;
    int firstRecoveryInputChecks;
    Action<int,int> beforeFirstRecoveryInputs;

    bool SettledPartialInputs() => ordinaryCycleFailure == null &&
        !boundedLaunchActive && !masksDirty && !ductTopologyDirty && !explosionSimulationRequested &&
        !temporalPatchManager.Active && !temporalPatchManager.UseGlobalSubcycling &&
        simulationTask == null && patchSimulationTask == null && gasManager.B07bPendingTask == null &&
        !gasManager.HasPendingDuctGas && !pauseHasMoverTransfers && completedAirMoverTransfers.Count == 0 &&
        CurrentBoundedDomain() == MapKind.FullFan;

    void RequireFirstRecoveryInputs(int origin, int tick)
    {
        firstRecoveryInputChecks++;
        if (!System.Threading.Monitor.IsEntered(continuousSourcesLock) ||
            !System.Threading.Monitor.IsEntered(incomingDeltasLock) || recovery != null || boundedDuctCycle != null || drains != 0 ||
            origin < 0 || tick - origin != PartialInterval)
            throw new InvalidOperationException("First recovery inputs were requested after ownership changed.");
        beforeFirstRecoveryInputs?.Invoke(origin, tick);
    }

    void RequireFreshRecoverySave(int tick)
    {
        if (tick != Find.TickManager.TicksGame || !SettledPartialInputs() ||
            ductNetwork.Fans.Any(f => f.Hidden) || ductNetwork.Grilles.Any(g => g.Hidden))
            throw new InvalidOperationException("Fresh recovery cannot be represented by the pinned map checkpoint.");
    }
    void RaiseStepPreparing(int tick) => callback?.Invoke();
    void RebuildDuctNetwork() => throw new Exception("Unexpected graph rebuild");
    Cases(bool fan,bool stopped=false,bool installOwner=true,int passiveGrilles=2)
    {
        map=new Map(this);
        gasManager.Ducts=ductNetwork;
        ductFanComps=fan ? [new Fan(new Thing(map,7)) { EffectiveSpeed=stopped?0f:1f }] : [];
        ductNetwork.Fans=fan ? [(7,257,1,0,false)] : [];
        ductGrilleComps=Enumerable.Range(1,fan?4:passiveGrilles)
            .Select(i=>new CompVentGrille(new Thing(map,i) { Position=new(3*i,5) })).ToArray();
        int Cell(IntVec3 position) => position.z*ductNetwork.Width+position.x;
        ductNetwork.Grilles=ductGrilleComps.Select(g=>(g.parent.thingIDNumber,Cell(g.parent.Position),
            Cell(g.DuctCell),g.Props.floor,g.UsesHiddenGrid)).ToArray();
        ductNetwork.GrilleKey=new int[ductGrilleComps.Length];
        ductNetwork.GrilleComponent=new int[ductGrilleComps.Length];
        ductNetwork.FanChain=fan?[0]:[];
        ductNetwork.FanSign=fan?[1]:[];
        ductNetwork.ChainCount=fan?1:0;
        ductGrilles=(CompVentGrille[])ductGrilleComps.Clone();
        ductFans=(Fan[])ductFanComps.Clone();
        ductNodes=ductGrilles.Select(g=>new Node(g.parent)).Concat(ductFans.Select(f=>new Node(f.parent))).ToArray();
        ductNetwork.NodeCount=ductNodes.Length;
        if(installOwner)OptInBoundedMap(stopped?MapKind.StoppedFan:fan?MapKind.FullFan:MapKind.PassivePair);
    }

    void Check(bool inactive)
    {
        if(inactive)foreach(var item in ductGrilles)item.EffectiveOpening=0f;
        var dispatch=Select(out var inactiveGraph,inactive);
        void Rejected(Action act)
        {
            try { act(); }
            catch (InvalidOperationException) { return; }
            throw new Exception($"Missing rejection at interval {AtmosphereOverhaulSettings.SimulationIntervalTicks}, tick {Find.TickManager.TicksGame}, drains {drains}, reserved {boundedDuctCycle!=null}");
        }
        void Late(Action change,Action reset)
        {
            int called=0;
            callback=()=>{ called++; Rejected(RequireOrdinarySaveEntry); change(); };
            Rejected(()=>Prepare(dispatch,inactive,inactiveGraph));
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
            Late(()=>ductCowls.Add(new Cowl(jet.parent,open!=0)), ductCowls.Clear);
            Late(()=>ductNetwork.Skies=[new(open)], ()=>ductNetwork.Skies=[]);
            Late(()=>RegisterAirMover(jet.parent,"nozzle",new(1,2),new(1,3),new(open)),airMovers.Clear);
        }
        Late(()=>pendingAirMovers.Add(new(new(0))),pendingAirMovers.Clear);
        Late(()=>preparedAirMovers=[new(new(0))],()=>preparedAirMovers=[]);
        var kind=boundedMapKind;
        Late(()=>boundedMapKind=MapKind.Off,()=>boundedMapKind=kind);
        Late(()=>OrdinaryScheduler=false,()=>OrdinaryScheduler=true);
        callback=()=>throw new Exception("Stale launch reached callback");
        // A transient change at scaling can be gone by the first launch check.
        beforeScaling=()=>AtmosphereOverhaulSettings.SimulationIntervalTicks=12;
        beforeAdmission=()=>AtmosphereOverhaulSettings.SimulationIntervalTicks=6;
        Rejected(()=>Prepare(dispatch,inactive,inactiveGraph));
        beforeScaling=()=>Find.TickManager.TicksGame=7;
        beforeAdmission=()=>Find.TickManager.TicksGame=6;
        Rejected(()=>Prepare(dispatch,inactive,inactiveGraph));
        beforeScaling=null;
        beforeAdmission=()=>AtmosphereOverhaulSettings.SimulationIntervalTicks=12;
        Rejected(()=>Prepare(dispatch,inactive,inactiveGraph));
        AtmosphereOverhaulSettings.SimulationIntervalTicks=6;
        beforeAdmission=()=>Find.TickManager.TicksGame=7;
        Rejected(()=>Prepare(dispatch,inactive,inactiveGraph));
        Find.TickManager.TicksGame=6;
        beforeAdmission=null;
        foreach (int changed in new[]{3,12})
            Late(()=>AtmosphereOverhaulSettings.SimulationIntervalTicks=changed,()=>AtmosphereOverhaulSettings.SimulationIntervalTicks=6);
        Late(()=>Find.TickManager.TicksGame=7,()=>Find.TickManager.TicksGame=6);
        Late(()=>settings.PatchActivationIntervalTicks=6,()=>settings.PatchActivationIntervalTicks=20);
        Late(()=>temporalPatchManager.Active=true,()=>temporalPatchManager.Active=false);
        Late(()=>temporalPatchManager.UseGlobalSubcycling=true,()=>temporalPatchManager.UseGlobalSubcycling=false);
        Late(()=>simulationTask=Task.CompletedTask,()=>simulationTask=null);
        Late(()=>patchSimulationTask=Task.CompletedTask,()=>patchSimulationTask=null);
        Late(()=>ordinaryCycleFailure=new Exception(),()=>ordinaryCycleFailure=null);
        Late(()=>gasManager.HasPendingDuctGas=true,()=>gasManager.HasPendingDuctGas=false);
        var grid=map.gasGrid;
        Late(()=>map.gasGrid=new object(),()=>map.gasGrid=grid);
        Late(()=>map.uniqueID++,()=>map.uniqueID--);
        Late(()=>boundedMapGraph=null,()=>boundedMapGraph=ductNetwork);
        if (!inactive) Late(MarkCachedMapDataDirty,()=>masksDirty=false);
        var otherMap=new Map(this);
        var grille=ductGrilleComps[0];
        var receiver=grille.parent;
        var receiverPosition=receiver.Position;
        Late(()=>receiver.thingIDNumber++,()=>receiver.thingIDNumber--);
        Late(()=>receiver.Position=new(receiverPosition.x,receiverPosition.z+1),()=>receiver.Position=receiverPosition);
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
            Late(()=>fan.EffectiveSpeed=0f,()=>fan.EffectiveSpeed=1f);
            Late(()=>grille.EffectiveOpening=0f,()=>grille.EffectiveOpening=1f);
        }
        else if(inactive) Late(()=>grille.EffectiveOpening=1f,()=>grille.EffectiveOpening=0f);
        jet.PostSpawnSetup(true);
        callback=()=>throw new Exception("Unsupported map reached callback");
        Rejected(()=>Prepare(dispatch,inactive,inactiveGraph));
        jet.PostDeSpawn(map);
        CheckSupportBudget(dispatch,inactive,inactiveGraph);
    }

    void CheckInFlightEdit()
    {
        // Hardware is pinned, while the next command and door mask can
        // change before the old worker is collected.
        ductFanComps[0].EffectiveSpeed=1;
        CheckSupportBudget(Select(out _),false);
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
        var dispatch=Select(out _);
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
        ductNetwork.ComponentCount=2;
        if (BoundedMapReady()) throw new Exception("Unverified split admitted");
        ductNetwork.StoppedComponents=2;
        if (!BoundedMapReady()) throw new Exception("Verified split rejected");
        ductNetwork.ComponentCount=3;
        if (!BoundedMapReady()) throw new Exception("Split with detached pipe rejected");
        ductNetwork.StoppedComponents=1;
        if (!BoundedMapReady()) throw new Exception("Connected owner with detached pipes rejected");
        fan.EffectiveSpeed=1f;
        if (BoundedMapReady()) throw new Exception("Powered detached graph admitted");
        fan.EffectiveSpeed=0f;
        ductNetwork.StoppedComponents=0;
        ductNetwork.ComponentCount=1;
        Late(()=>fan.EffectiveSpeed=1f,()=>fan.EffectiveSpeed=0f);
        Late(()=>ductNetwork.HasFanMomentum=true,()=>ductNetwork.HasFanMomentum=false);
        Late(()=>grille.EffectiveOpening=0f,()=>grille.EffectiveOpening=1f);
        Late(()=>fan.parent.thingIDNumber++,()=>fan.parent.thingIDNumber--);
        Late(()=>fan.parent.Rotation=new(new(0,1)),()=>fan.parent.Rotation=new(new(1,0)));
        Late(()=>masksDirty=true,()=>masksDirty=false);
        CheckSupportBudget(dispatch,false);
    }

    void CheckSupportBudget(Dispatch dispatch,bool inactive,DuctNetwork inactiveGraph=null)
    {
        bool expectsBudget=dispatch!=null && dispatch.MapOwner!=MapKind.Off;
        var rejection=new InvalidOperationException("Test support budget rejection");
        bool reject=true;
        int checksAtEntry=engine.ScheduleChecks, budgetCalls=0, callbackCalls=0;
        callback=()=>callbackCalls++;
        engine.SupportBudget=(graph,owner)=>
        {
            budgetCalls++;
            if (!expectsBudget || callbackCalls!=budgetCalls || engine.ScheduleChecks-checksAtEntry!=budgetCalls ||
                graph!=ductNetwork || owner!=dispatch.MapOwner || !boundedLaunchActive || boundedDuctCycle!=null || drains!=0)
                throw new Exception("Support budget checked outside the selected pre-drain boundary");
            if (reject) throw rejection;
        };
        if (expectsBudget)
        {
            try
            {
                Prepare(dispatch,inactive,inactiveGraph);
                throw new Exception("Support budget rejection reached source drain");
            }
            catch (InvalidOperationException failure) when (ReferenceEquals(failure,rejection))
            {
                if (budgetCalls!=1 || drains!=0 || boundedLaunchActive || boundedDuctCycle!=null)
                    throw new Exception("Support budget rejection changed sources or cycle owner");
            }
        }

        reject=false;
        Prepare(dispatch,inactive,inactiveGraph);
        if (settings.ScaledInterval!=AtmosphereOverhaulSettings.SimulationIntervalTicks || settings.ScaledTick!=Find.TickManager.TicksGame)
            throw new Exception("Accepted launch differs from settings call");
        if (budgetCalls!=(expectsBudget?2:0) || drains!=1 ||
            (inactive ? boundedDuctCycle!=null : boundedDuctCycle?.Graph!=ductNetwork))
            throw new Exception("Clean launch did not preserve its source and support ownership");
    }

    void CheckDetached()
    {
        Dispatch dispatch=null;
        if(!TrySelectAffineLaunch(AffineRequest.Bounded(false,false),ref dispatch,out bool inactive,out _,out _,out _) ||
            inactive || dispatch.MapOwner!=MapKind.Off || dispatch.SeedPolicy!=GuardedPortBlock.SeedPolicy.WorkingOnly)
            throw new Exception("Detached candidate changed");
        CheckSupportBudget(dispatch,false);
    }

    void CheckReceiverPreflight(bool closeReceiver=false)
    {
        int g=ductNetwork.Grilles.Length-1, port=ductNetwork.Grilles[g].Port;
        if(closeReceiver) ductGrilleComps[g].EffectiveOpening=0f;
        var dispatch=Select(out _);
        engine.SupportBudget=(_,_)=>{};
        int callbacks=0;
        callback=()=>{ callbacks++; engine.ObstacleMask[port]=float.NaN; };
        try
        {
            Prepare(dispatch,false);
            throw new Exception("Blocked receiver reached the source drain");
        }
        catch(InvalidOperationException failure) when(failure.Message=="Missing or blocked bounded gas receiver cell.")
        {
            if(callbacks!=1 || drains!=0 || boundedLaunchActive || boundedDuctCycle!=null)
                throw new Exception("Receiver refusal changed source or cycle ownership");
        }
        callback=null;
        engine.ObstacleMask[port]=1f;
        Prepare(dispatch,false);
        if(drains!=1 || boundedDuctCycle?.Graph!=ductNetwork)
            throw new Exception("Valid receiver did not reach the source drain once");
    }

    static void CheckInactiveReceiver()
    {
        var idle=new Cases(false);
        foreach(var grille in idle.ductGrilles) grille.EffectiveOpening=0f;
        idle.engine.ObstacleMask[idle.ductNetwork.Grilles[1].Port]=0f;
        var dispatch=idle.Select(out var graph,expectedInactive:true);
        idle.Prepare(dispatch,true,graph);
        if(idle.drains!=1 || idle.boundedDuctCycle!=null)
            throw new Exception("Inactive no-coupling selection changed");
    }

    Dispatch Select(out DuctNetwork inactiveGraph,bool expectedInactive=false)
    {
        var trace=new List<(string Stage,Admission.TopologyDecision Decision)>();
        var reason=expectedInactive?Admission.TopologyReason.NoCoupling:
            boundedMapKind==MapKind.PassivePair?Admission.TopologyReason.PassiveCandidate:Admission.TopologyReason.FanCandidate;
        var route=expectedInactive?Admission.Route.ExistingSelection:Admission.Route.AffineCandidate;
        Dispatch dispatch=null;
        if(!SelectBoundedMap(ref dispatch,out bool inactive,out inactiveGraph,out var final,out string stage,
            (at,decision)=>trace.Add((at,decision))) || inactive!=expectedInactive || stage!="graph" || final.Reason!=reason ||
            !trace.Select(item=>item.Stage).SequenceEqual(new[]{"registry","graph"}) ||
            trace.Any(item=>item.Decision.SelectedRoute!=route || item.Decision.Reason!=reason))
            throw new Exception("Registry and graph did not agree on the selected route");
        if(expectedInactive)
        {
            if(dispatch!=null || inactiveGraph!=ductNetwork)throw new Exception("Inactive selection acquired affine authority");
        }
        else
        {
            if(dispatch?.Graph!=ductNetwork || inactiveGraph!=null || dispatch.MapOwner!=boundedMapKind || dispatch.ObserveRegression ||
                dispatch.Backend!=LocalAtmosphereEngine.AffineBackend.BoundedInterior ||
                dispatch.SeedPolicy!=GuardedPortBlock.SeedPolicy.WorkingOnly || dispatch.IsolatedSeedPa!=0 ||
                !dispatch.Powered.Matches(trace[0].Decision.Powered) || !dispatch.Powered.Matches(trace[1].Decision.Powered))
                throw new Exception("Affine dispatch lost the independent map binding");
        }
        return dispatch;
    }

    void CheckSettledOptIn(MapKind expected,bool inactive=false)
    {
        if(inactive)foreach(var grille in ductGrilles)grille.EffectiveOpening=0f;
        int budgetCalls=0;
        engine.SupportBudget=(graph,owner)=>
        {
            budgetCalls++;
            if(inactive || graph!=ductNetwork || owner!=expected || boundedMapGraph!=null || boundedDuctCycle!=null ||
                drains!=0 || engine.Captures!=1 || engine.Bindings!=1 || engine.ScheduleChecks!=3 ||
                engine.Captured.ObserveRegression || engine.Captured.IsolatedSeedPa!=0 ||
                engine.Captured.SeedPolicy!=GuardedPortBlock.SeedPolicy.WorkingOnly)
                throw new Exception("Opt-in budget did not use the settled independent selection");
        };
        OptInSettledMap();
        if(boundedMapKind!=expected || boundedMapGraph!=ductNetwork || budgetCalls!=(inactive?0:1) ||
            engine.Captures!=(inactive?0:1) || engine.Bindings!=(inactive?0:1))
            throw new Exception("Incorrect settled opt-in ownership");
        var dispatch=Select(out var inactiveGraph,inactive);
        if(!inactive && (dispatch.Powered.Active!=(expected==MapKind.FullFan) ||
            dispatch.Powered.Target!=(expected==MapKind.FullFan?1f:0f)))
            throw new Exception("Opt-in inferred a different fan command");
        CheckSupportBudget(dispatch,inactive,inactiveGraph);
    }

    void RejectOptIn(string reason,int captures=0)
    {
        try
        {
            OptInSettledMap();
            throw new Exception("Invalid map opted in");
        }
        catch(InvalidOperationException failure) when(failure.Message.Contains(reason))
        {
            if(boundedMapKind!=MapKind.Off || boundedMapGraph!=null || boundedDuctCycle!=null || drains!=0 ||
                engine.Captures!=captures || engine.Bindings!=0)
                throw new Exception("Rejected opt-in installed an owner or reached sources");
        }
    }

    static void CheckIssuer()
    {
        new Cases(false,installOwner:false).CheckSettledOptIn(MapKind.PassivePair);
        new Cases(false,installOwner:false).CheckSettledOptIn(MapKind.PassivePair,inactive:true);
        new Cases(true,installOwner:false).CheckSettledOptIn(MapKind.FullFan);
        new Cases(true,stopped:true,installOwner:false).CheckSettledOptIn(MapKind.StoppedFan);
        foreach(int ports in new[]{3,4})
            new Cases(false,installOwner:false,passiveGrilles:ports).RejectOptIn("Unsupported bounded hardware");

        foreach(float mode in new[]{0f,-1f,float.NaN,float.PositiveInfinity})
        {
            var disabled=new Cases(false,installOwner:false);
            disabled.settings.CompressiblePressure=mode;
            disabled.RejectOptIn("Unsupported bounded hardware");
        }
        var latent=new Cases(true,installOwner:false);
        latent.settings.PatchActivationIntervalTicks=6;
        latent.RejectOptIn("Unsupported bounded hardware");
        latent.settings.EnableTemporalPatches=0;
        latent.CheckSettledOptIn(MapKind.FullFan);

        var busy=new Cases(false,installOwner:false);
        busy.gasManager.B07bPendingTask=Task.CompletedTask;
        busy.RejectOptIn("idle map");
        busy.gasManager.B07bPendingTask=null;
        busy.CheckSettledOptIn(MapKind.PassivePair);

        var dirtyDoor=new Cases(true,installOwner:false);
        dirtyDoor.MarkCachedMapDataDirty();
        dirtyDoor.RejectOptIn("idle map");
        dirtyDoor.masksDirty=false;
        dirtyDoor.CheckSettledOptIn(MapKind.FullFan);

        var mismatched=new Cases(true,installOwner:false);
        Array.Reverse(mismatched.ductGrilles);
        mismatched.RejectOptIn("graph",captures:1);

        var moving=new Cases(true,stopped:true,installOwner:false);
        moving.ductNetwork.HasFanMomentum=true;
        moving.RejectOptIn("registry");
    }

    static void CheckRecoveryOrigin()
    {
        static Cases Stopped()
        {
            var c=new Cases(true,stopped:true,installOwner:false);
            c.engine.SupportBudget=(graph,kind)=>
            {
                if(graph!=c.ductNetwork || kind!=MapKind.StoppedFan || c.engine.Captured.ObserveRegression)
                    throw new Exception("Invalid recovery support preflight");
            };
            c.OptInSettledMap();
            return c;
        }
        static void Reject(Cases c)
        {
            try { c.OptInNormalRecovery(); }
            catch(InvalidOperationException) when(c.recovery==null && c.drains==0) { return; }
            throw new Exception("Unexpected recovery origin or source drain");
        }
        var first=Stopped();
        first.OptInNormalRecovery();
        if(first.recovery.Committed!=0 || first.recovery.Rows!=null) throw new Exception("First recovery boundary");
        Reject(new Cases(true));
        Find.TickManager.TicksGame=103;
        Reject(Stopped());
        var live=Stopped();
        live.completedSteps=2;
        live.lastSynchronizedSimulationTick=live.lastSimulationLaunchTick=97;
        live.lastCompletedSimulationElapsedGameTicks=6;
        Reject(live);
        live.map.phase=1;
        live.settings.TimeStep=.4f;
        Reject(live);
        live.settings.TimeStep=.2f;
        AtmosphereInterface.RecoveryListeners=true;
        Reject(live);
        AtmosphereInterface.RecoveryListeners=false;
        live.gasManager.HasPendingDuctGas=true;
        Reject(live);
        live.gasManager.HasPendingDuctGas=false;
        live.gasManager.B07bPendingTask=Task.CompletedTask;
        Reject(live);
        live.gasManager.B07bPendingTask=null;
        live.lastCompletedSimulationElapsedGameTicks=12;
        Reject(live);
        live.lastCompletedSimulationElapsedGameTicks=6;
        Find.TickManager.CurTimeSpeed=TimeSpeed.Fast;
        Reject(live);
        Find.TickManager.CurTimeSpeed=TimeSpeed.Normal;
        live.OptInNormalRecovery();
        var state=live.recovery;
        if(state.Committed!=97 || state.Observed!=97 || state.Rows!=null) throw new Exception("Phased recovery origin");
        live.settings.TimeStep=.4f;
        try { live.StageRecoveryDevices(103,true); throw new Exception("Unscaled input reservation"); }
        catch(InvalidOperationException) when(live.admittingSample==null && state.Inputs.Count==0) {}
        live.settings.TimeStep=.2f;
        live.StageRecoveryDevices(103,true);
        // Producer data and worker success stand in for the linked offer tests.
        state.Inputs.Enqueue(new IntervalOffers { End=103, PointCells=[] });
        state.Environment.Enqueue(live.admittingSample);
        live.admittingSample=null;
        state.Observed=103;
        live.boundedDuctCycle=new(live.ductNetwork);
        live.BeginRecovery(103);
        state.Inputs.Peek().Claimed=true;
        live.lastSimulationLaunchTick=103;
        if(live.WorkerDuration()!=6) throw new Exception("Initial duration");
        Find.TickManager.CurTimeSpeed=TimeSpeed.Fast;
        live.CheckTick(104,6,false);
        Find.TickManager.CurTimeSpeed=TimeSpeed.Superfast;
        live.CheckTick(109,6,true);
        try { live.CheckTick(109,12,true); throw new Exception("Changed fixed interval accepted"); }
        catch(InvalidOperationException) {}
        state.Inputs.Enqueue(new IntervalOffers { End=109, PointCells=[] });
        state.Environment.Enqueue(live.ReadRecoveryDevices());
        state.Observed=109;
        Find.TickManager.TicksGame=113;
        Find.TickManager.CurTimeSpeed=TimeSpeed.Normal;
        live.CheckTick(113,6,false);
        live.gasManager.HasPendingDuctGas=true;
        try { live.SettleRecovery(); throw new Exception("Skipped gas"); }
        catch(InvalidOperationException) when(state.Active && state.Inputs.Count==2 && state.Committed==97) {}
        live.gasManager.HasPendingDuctGas=false;
        live.SettleRecovery();
        live.lastSynchronizedSimulationTick=103;
        live.BeginRecovery(113);
        live.lastSimulationLaunchTick=113;
        state.Inputs.Peek().Claimed=true;
        if(live.WorkerDuration()!=6 || live.pendingSimulationElapsedGameTicks!=6)
            throw new Exception("Launch spacing replaced represented ticks");
        Find.TickManager.TicksGame=114;
        live.SettleRecovery();
        if(state.CompletedAt!=114 || state.Committed!=109 || state.Launch!=113 || state.Inputs.Count!=0 ||
            state.Environment.Count!=0 || state.Rows!=null || state.Active) throw new Exception("Unobserved retirement");
        Find.TickManager.TicksGame=6;
    }

    static void CheckFreshMapRecovery()
    {
        static Cases Fresh(MapKind kind)
        {
            var c = new Cases(true, stopped: kind == MapKind.StoppedFan, installOwner: false);
            if (kind == MapKind.StagedFan) c.ductFanComps[0].EffectiveSpeed = .5f;
            c.engine.SupportBudget = (graph, owner) =>
            {
                if (graph != c.ductNetwork || owner != kind || c.boundedMapGraph != null ||
                    c.recovery != null || c.boundedDuctCycle != null || c.drains != 0 || c.firstRecoveryInputChecks != 0)
                    throw new Exception("Fresh-map support preflight ran after owner installation.");
            };
            return c;
        }

        static void Rejected(Cases c, MapKind kind, int? closeId = null, int expectedInputs = 0)
        {
            try { c.StartMapRecovery(kind, closeId); }
            catch (InvalidOperationException)
            {
                if (c.boundedMapGraph != null || c.recovery != null || c.boundedDuctCycle != null || c.drains != 0 ||
                    c.boundedMapKind != MapKind.Off || c.firstRecoveryInputChecks != expectedInputs || c.oxygenActivated)
                    throw new Exception("Rejected fresh map changed owner or consumed sources.");
                return;
            }
            throw new Exception("Unsupported fresh map entered recovery.");
        }

        foreach (var kind in new[] { MapKind.StoppedFan, MapKind.StagedFan, MapKind.EndpointFan })
        {
            Find.TickManager.TicksGame = 6;
            var c = Fresh(kind);
            int? closeId = kind == MapKind.EndpointFan ? c.ductNetwork.Grilles[0].Id : null;
            c.beforeFirstRecoveryInputs = (origin, tick) =>
            {
                if (origin != 0 || tick != 6 || c.boundedMapGraph != null || c.recovery != null || c.drains != 0)
                    throw new Exception("First input validation followed fresh owner installation.");
            };
            c.StartMapRecovery(kind, closeId);
            if (c.recovery == null || c.recovery.Committed != 0 || c.recovery.Observed != 0 ||
                c.boundedMapKind != kind || c.boundedMapGraph != c.ductNetwork || c.boundedDuctCycle != null ||
                c.drains != 0 || c.firstRecoveryInputChecks != 1 || !c.oxygenActivated || c.boundedCloseGrilleId != closeId)
                throw new Exception("Fresh map did not establish the requested recovery origin and pinned owner.");
        }

        Find.TickManager.TicksGame = 6;
        Rejected(Fresh(MapKind.FullFan), MapKind.FullFan);
        Rejected(Fresh(MapKind.StagedFan), MapKind.StagedFan, closeId: 1);
        Rejected(Fresh(MapKind.EndpointFan), MapKind.EndpointFan);

        var clock = Fresh(MapKind.StoppedFan);
        Find.TickManager.TicksGame = 7;
        Rejected(clock, MapKind.StoppedFan);
        Find.TickManager.TicksGame = 6;

        foreach (var invalidate in new Action<Cases>[] {
            c => c.ordinaryCycleFailure = new Exception("failed cycle"),
            c => c.simulationTask = Task.CompletedTask,
            c => c.gasManager.HasPendingDuctGas = true,
            c => c.masksDirty = true,
            c => c.ductTopologyDirty = true,
            c => c.pauseHasMoverTransfers = true
        })
        {
            var c = Fresh(MapKind.StoppedFan);
            invalidate(c);
            Rejected(c, MapKind.StoppedFan);
        }

        var support = Fresh(MapKind.StoppedFan);
        support.engine.SupportBudget = (_, _) => throw new InvalidOperationException("No support budget.");
        Rejected(support, MapKind.StoppedFan);

        var firstInputs = Fresh(MapKind.StoppedFan);
        firstInputs.beforeFirstRecoveryInputs = (_, _) => throw new InvalidOperationException("Input reservation refused.");
        Rejected(firstInputs, MapKind.StoppedFan, expectedInputs: 1);

        var hidden = Fresh(MapKind.StoppedFan);
        hidden.ductNetwork.Fans = [(7, 257, 1, 0, true)];
        hidden.ductFanComps[0].UsesHiddenGrid = true;
        Rejected(hidden, MapKind.StoppedFan);

        foreach (bool active in new[]{true, false})
        {
            var busy = Fresh(MapKind.StoppedFan);
            busy.RequestMapRecovery(MapKind.StoppedFan);
            if (active) busy.regressionOwner = busy;
            else busy.regressionRun = new object();
            busy.ConsumeMapRecoveryRequest();
            if (busy.requestedRecovery.HasValue || busy.boundedMapGraph != null || busy.recovery != null ||
                busy.firstRecoveryInputChecks != 0) throw new Exception("Conflicting test owner ignored.");
        }
        var refusedRequest = Fresh(MapKind.StoppedFan);
        refusedRequest.RequestMapRecovery(MapKind.FullFan);
        refusedRequest.ConsumeMapRecoveryRequest();
        if (refusedRequest.requestedRecovery.HasValue || refusedRequest.boundedMapGraph != null ||
            refusedRequest.recovery != null || refusedRequest.boundedDuctCycle != null || refusedRequest.drains != 0)
            throw new Exception("Refused issued request remained armed or changed map state.");

        var issued = Fresh(MapKind.StoppedFan);
        Find.TickManager.TicksGame = 103;
        issued.map.phase = 1;
        issued.completedSteps = 1;
        issued.lastSimulationLaunchTick = issued.lastSynchronizedSimulationTick = 97;
        issued.lastCompletedSimulationElapsedGameTicks = PartialInterval;
        issued.RequestMapRecovery(MapKind.StoppedFan);
        issued.ConsumeMapRecoveryRequest();
        if (issued.requestedRecovery.HasValue || issued.recovery == null || issued.recovery.Committed != 97 ||
            issued.recovery.Observed != 97 || issued.boundedMapGraph != issued.ductNetwork ||
            issued.boundedMapKind != MapKind.StoppedFan || issued.drains != 0)
            throw new Exception("Accepted issued request did not preserve its paid 97-to-103 recovery origin.");
        Find.TickManager.TicksGame = 6;
    }

    static void Main()
    {
        foreach (int interval in new[]{3,12})
        {
            AtmosphereOverhaulSettings.SimulationIntervalTicks=interval;
            Find.TickManager.TicksGame=24;
            foreach (bool inactive in new[]{false,true})
            {
                var c=new Cases(false);
                if (inactive) foreach (var grille in c.ductGrilles) grille.EffectiveOpening=0f;
                c.CheckSupportBudget(c.Select(out var graph,inactive),inactive,graph);
            }
            new Cases(true).CheckInFlightEdit();
        }
        AtmosphereOverhaulSettings.SimulationIntervalTicks=6;
        Find.TickManager.TicksGame=6;
        new Cases(false).Check(false);
        new Cases(false).Check(true);
        new Cases(true).Check(false);
        new Cases(true).CheckInFlightEdit();
        new Cases(true,stopped:true).CheckStoppedFan();
        new Cases(false,installOwner:false).CheckDetached();
        new Cases(false).CheckReceiverPreflight();
        new Cases(true).CheckReceiverPreflight(closeReceiver:true);
        new Cases(true,stopped:true).CheckReceiverPreflight();
        CheckInactiveReceiver();
        CheckIssuer();
        CheckRecoveryOrigin();
        CheckFreshMapRecovery();
        Console.WriteLine("PASS bounded registry, graph, opt-in, callback and support budget checks");
    }
}
