"""Run cooler production methods with a one-cell receiver and a DBH contract double."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3] / "1.6"
AO = ROOT / "Source/AtmosphereOverhaul"
PIPES = ROOT / "Compat/DubsBadHygiene/Source/DbhPipes.cs"


def section(path, first, after):
    text = path.read_text(encoding="utf8")
    start = text.index(first)
    return text[start:text.index(after, start)]


water = AO / "Buildings/HumidityDevices.cs"
owner = AO / "RimWorld"
inputs = owner / "AtmosphereMapComponent.SourceInputs.cs"
program = r"""
#define RW17
using System;
using System.Collections.Generic;
using Mathf = System.Math;
RECEIVER
class Map {
    public AtmosphereMapComponent air = new();
    public HygienePipeMapComp pipes = new();
    public T GetComponent<T>() where T:class => (air as T) ?? (pipes as T);
}
struct IntVec3 {
    public int x; public int z=>0;
    public bool InBounds(Map m) => x==0 && z==0;
}
class Thing {
    public bool Spawned=true;
    public Map Map=new();
    public IntVec3 Position=new();
    public int stackCount;
    public void Destroy() {}
}
class ThingDef {}
static class AO_WaterDefOf { public static ThingDef AO_Water=new(); }
static class ThingMaker { public static Thing MakeThing(ThingDef d)=>new(); }
enum ThingPlaceMode { Near }
static class GenPlace {
    public static int placed;
    public static bool blocked;
    public static int merge;
    public static bool TryPlaceThing(Thing t,IntVec3 pos,Map m,ThingPlaceMode mode){
        if(pos.x!=1) throw new Exception("wrong outlet");
        if(blocked) { placed+=merge; t.stackCount-=merge; return false; }
        placed+=t.stackCount;
        return true;
    }
}
static class HydrationHooks {
    public static Func<Thing,float,float> CoolerWaterOut;
    public static Action<Thing> CondensateMade;
}
class LocalAtmosphereSettings {}
static class AtmosphereThermodynamicKernel {
    public static float VaporCapacity(float t,LocalAtmosphereSettings s)=>10;
}
static class AtmosphereInterface {
    public static bool TryGetTemperature(Map m,IntVec3 c,out float t){t=20;return true;}
    public static bool TryGetAbsoluteVapor(Map m,IntVec3 c,out float v){v=m.air.vapor;return true;}
    public static bool TryGetMist(Map m,IntVec3 c,out float v){v=m.air.mist;return true;}
}
struct AtmosphereDeltas { public float Moisture,Mist; }
class IntervalOffers {
    public List<(int cell,float heat,float water,float oxygen,float mist,float weight,float mix)> Cells=new();
    CUT
}
class AtmosphereMapComponent {
    public class Field { public float[] Read=new float[1]; }
    public class Engine { public int Width=1,Size=1; public Field Mist=new(); }
    public class Queue { public Queue<IntervalOffers> Inputs=new(); }
    public Map map;
    public Queue recovery;
    public bool open=true, allowed=true;
    // The published snapshot that coolers read.
    public float vapor=9, mist=2;
    public float[] incomingMoistureDeltas=new float[1], incomingMistDeltas=new float[1];
    public float[] pendingMoistureDeltas=new float[1];
    public Receiver air=new();
    public Engine engine=new();
    object incomingDeltasLock=new(), simulationTask, simulationException;
    bool IntervalCellOpen(int i)=>open;
    bool CanAcceptRecoveryOffer(int i)=>allowed;
    bool IsFinite(float f)=>float.IsFinite(f);
    void EnqueueExternalDeltas(int i,AtmosphereDeltas d,float scale){
        incomingMoistureDeltas[i]+=d.Moisture;
        incomingMistDeltas[i]+=d.Mist;
    }
    public void Launch(){ lock(incomingDeltasLock) { Array.Clear(pendingMoistureDeltas);
    DRAIN
    } }
    public void Publish(){
        air.ApplyMoistureDeltas(pendingMoistureDeltas,1f);
        vapor=air.GetMoisture(0);
        mist=engine.Mist.Read[0];
    }
    public void Collect(){
    COLLECT
    }
    // ReserveOffers moves the live input into a cut the same way.
    public void Cut(){
        var cut=new IntervalOffers();
        cut.Cells.Add((0,0,incomingMoistureDeltas[0],0,incomingMistDeltas[0],0,0));
        incomingMoistureDeltas[0]=incomingMistDeltas[0]=0;
        recovery.Inputs.Enqueue(cut);
    }
    QUEUE
}
enum PipeType { Air,Sewage }
enum ContaminationLevel { Treated,Untreated,Contaminated }
class CompWaterStorage {
    public bool WorkingNow=true;
    public float WaterStorage,capacity;
    public float space=>capacity-WaterStorage;
    public ContaminationLevel WaterQuality=ContaminationLevel.Untreated;
}
class PlumbingNet {
    public int NetID=42,NetType=1;
    public List<CompWaterStorage> WaterTowers=new();
    public int calls;
    public float limit=100;
    public float PushWater(float kg){
        calls++;
        if(Math.Abs(kg*1000-Math.Round(kg*1000))>.0001) throw new Exception("rounding");
        // Mirror the installed DBH recipient filter for a single eligible tank.
        var t=WaterTowers.Find(x=>x.WorkingNow && x.space>.001f);
        if(t==null) return kg;
        if(kg>t.space) return kg;
        float add=Math.Min(limit,kg);
        t.WaterStorage+=add;
        return kg-add;
    }
}
class HygienePipeMapComp {
    public int[,] PipeGrid=new int[2,1];
    public bool[] DirtyPipe=new bool[2];
    public PlumbingNet[] PipeNets;
    public int id=42;
    public int IDAt(IntVec3 c,PipeType p)=>p==PipeType.Sewage && c.x==0?id:-1;
}
static class Settings { public static bool LiteMode; }
class ThingComp { public virtual void PostExposeData(){} }
static class Scribe_Values {
    public static bool load;
    static Dictionary<string,float> fields=new();
    public static void Look(ref float v,string key){
        if(load) v=fields.GetValueOrDefault(key); else fields[key]=v;
    }
}
class SavedPool : ThingComp {
    public float poolKg;
    SAVE
}
class Test {
    const float KgPerUnit=.25f;
    static float HpaCellPerKg(float t)=>10;
    PIPE
    WATER
    static void Check(float actual,float expected){
        if(!(Math.Abs(actual-expected)<.000002f)) throw new Exception($"{actual} != {expected}");
    }
    static float Condense(Map m,ref float kg,int calls=4){
        float heat=0;
        for(int i=0;i<calls;i++) heat+=CondenseCell(m,new(),new(),.9f,2,ref kg);
        return heat;
    }
    static Map Room(){
        var m=new Map();
        m.air.map=m;
        m.air.air.SetMoisture(0,9);
        m.air.engine.Mist.Read[0]=2;
        return m;
    }
    // Water credited to two coolers always equals the water the air lost.
    static void DelayedStep(){
        var m=Room(); var a=m.air;
        float first=0, second=0;
        float heat=Condense(m,ref first,1);
        a.Launch();
        heat+=Condense(m,ref second);
        Check(first+second,1.1f);
        Check(Condense(m,ref first),0);
        // The worker can publish before the main thread collects it.
        a.Publish();
        float taken=first+second;
        Check(Condense(m,ref first),0);
        a.Collect();
        Check(Condense(m,ref first),0);
        a.Launch(); a.Publish(); a.Collect();
        Check(a.vapor,0); Check(a.mist,0);
        Check(heat,18); Check(first+second,taken);
        // Applied withdrawals stop counting against new vapor.
        a.vapor=4; a.air.SetMoisture(0,4);
        Check(Condense(m,ref first,5),8);
        a.Launch(); a.Publish(); a.Collect();
        Check(a.vapor,0); Check(first+second,1.5f);
    }
    static void QueuedCuts(){
        var m=Room(); var a=m.air;
        a.recovery=new();
        // Neighbouring cells in a cut must not be mistaken for this one.
        a.recovery.Inputs.Enqueue(new IntervalOffers{Cells={(1,0,-9,0,-2,0,0),(3,0,-9,0,-2,0,0)}});
        float kg=0;
        Condense(m,ref kg,1); a.Cut();
        Condense(m,ref kg,1); a.Cut();
        Condense(m,ref kg);
        Check(kg,1.1f);
        a.Cut();
        Check(Condense(m,ref kg),0);
        a.recovery.Inputs.Clear(); a.vapor=4; a.mist=0;
        Check(Condense(m,ref kg,5),8);
        Check(kg,1.5f);
    }
    static void Main(){
        DelayedStep();
        QueuedCuts();
        var unit=new Thing();
        var m=unit.Map;
        var a=m.air;
        a.map=m;
        var outlet=new IntVec3{x=1};
        float kg=0, heat=0;
        a.open=false;
        Check(CondenseCell(m,new(),new(),.9f,2,ref kg),0);
        a.open=true; a.allowed=false;
        Check(CondenseCell(m,new(),new(),.9f,2,ref kg),0);
        Check(kg,0);
        a.allowed=true;
        for(int i=0;i<4;i++) heat+=CondenseCell(m,new(),new(),.9f,2,ref kg);
        Check(heat,18);
        Check(kg,1.1f);
        Check(-a.incomingMoistureDeltas[0],9);
        Check(-a.incomingMistDeltas[0],2);
        var receiver=new Receiver();
        receiver.ApplyMoistureDeltas(a.incomingMoistureDeltas,1f);
        float removed=9-receiver.GetMoisture(0);
        float mistRemoved=2-Math.Max(0,2+a.incomingMistDeltas[0]);
        Check(heat,removed*2);
        Check(kg,(removed+mistRemoved)/10);
        var tank=new CompWaterStorage{capacity=.333f};
        var offline=new CompWaterStorage{capacity=5,WorkingNow=false};
        var net=new PlumbingNet{WaterTowers={offline,tank}};
        var air=new PlumbingNet{NetType=0};
        m.pipes.PipeNets=new[]{air,net};
        HydrationHooks.CoolerWaterOut=CoolerWaterOut;
        int treated=0;
        HydrationHooks.CondensateMade=t=>treated+=t.stackCount;
        EmitCoolerWater(unit,outlet,ref kg,true);
        Check(tank.WaterStorage,.333f); Check(GenPlace.placed,3); Check(treated,3);
        Check(kg,.017f); Check(air.calls,0);
        Check(offline.WaterStorage,0); Check((int)offline.WaterQuality,1);
        Check((int)tank.WaterQuality,0);
        var saved=new SavedPool{poolKg=kg};
        saved.PostExposeData(); Scribe_Values.load=true;
        var loaded=new SavedPool(); loaded.PostExposeData();
        Check(loaded.poolKg,.017f);
        Check(CoolerWaterOut(unit,.25f),.25f);
        tank.capacity=5; tank.WaterQuality=ContaminationLevel.Contaminated;
        net.limit=.1f;
        Check(CoolerWaterOut(unit,.2349f),.1349f);
        Check((int)tank.WaterQuality,2);
        Check(CoolerWaterOut(unit,.0009f),.0009f);
        Settings.LiteMode=true; Check(CoolerWaterOut(unit,.25f),.25f);
        Settings.LiteMode=false; m.pipes.id=-1; Check(CoolerWaterOut(unit,.25f),.25f);
        m.pipes.id=42; m.pipes.DirtyPipe[1]=true; Check(CoolerWaterOut(unit,.25f),.25f);
        m.pipes.DirtyPipe[1]=false;
        kg=.6f;
        GenPlace.blocked=true; EmitCoolerWater(unit,outlet,ref kg,false); Check(kg,.6f);
        GenPlace.merge=1; EmitCoolerWater(unit,outlet,ref kg,false); Check(kg,.35f);
        HydrationHooks.CoolerWaterOut=null; GenPlace.blocked=false;
        EmitCoolerWater(unit,outlet,ref kg,true); Check(kg,.1f); Check(GenPlace.placed,5);
        Check(net.calls,2);
        Console.WriteLine("PASS cooler intake, competing and delayed offers, plumbing, quality, residual save and drop retry");
    }
}
"""
receiver = section(Path(__file__).with_name("run.py"), "class Receiver {", "class Program {")
engine = AO / "Simulation/LocalAtmosphereEngine"
methods = []
for part, signature in [(".Inputs", "public void ApplyMoistureDeltas(float[] deltas, float scale)"),
                        ("", "private static float ClampNonNegative(float value)"),
                        (".Fields", "public float GetMoisture("), (".Fields", "public void SetMoisture("),
                        (".Fields", "public void AddMoistureDelta(")]:
    methods.append(section(Path(str(engine) + part + ".cs"), signature, "\n        }") + "\n}")
program = program.replace("RECEIVER", receiver.replace("ENGINE_METHODS", "\n".join(methods)))
program = program.replace("COLLECT", section(owner / "AtmosphereMapComponent.Simulation.cs",
                          "            simulationTask = null;\n            simulationException = null;",
                          "            SetOverlayDrawersDirty();"))
program = program.replace("DRAIN", section(inputs, "#if RW17\n                HoldDrainedWithdrawals", "float[] mixW") +
                          section(inputs, "float[] moist = incomingMoistureDeltas;", "float[] gt = "))
program = program.replace("CUT", section(owner / "AtmosphereMapComponent.IntervalOffers.cs",
                          "internal bool TryGetWater(", "internal void AddWind("))
program = program.replace("QUEUE", section(owner / "AtmosphereMapComponent.Condensation.cs",
                          "        // Vapor and mist taken by", "\n    }\n}\n#endif"))
program = program.replace("SAVE", section(PIPES, "public override void PostExposeData()", "\n    }"))
program = program.replace("PIPE", section(PIPES, "public static float CoolerWaterOut", "#endif"))
program = program.replace("WATER", section(water, "public static float CondenseCell", "public static bool EmitWater"))
program = program.replace("Mathf.FloorToInt(", "(int)Math.Floor(")
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["dotnet", "new", "console", "--no-restore", "-o", tmp], check=True,
                   stdout=subprocess.DEVNULL)
    Path(tmp, "Program.cs").write_text(program, encoding="utf8")
    subprocess.run(["dotnet", "run", "--project", tmp, "-p:Nullable=disable"], check=True)
