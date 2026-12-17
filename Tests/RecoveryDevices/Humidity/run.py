from pathlib import Path
import tempfile, subprocess

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "1.6/Source/AtmosphereOverhaul/Buildings/HumidityDevices.cs"

def engine_method(file, signature):
    path = SOURCE.parents[1] / "Simulation" / ("LocalAtmosphereEngine" + file + ".cs")
    source = path.read_text(encoding="utf8")
    start = source.index(signature)
    end = source.index("\n        }", start)
    return source[start:end+10]


def tick(name):
    source = SOURCE.read_text(encoding="utf8")
    pos = source.index("public sealed class " + name + " :")
    start = source.index("public override void CompTick()", pos)
    brace = source.index("{", start)
    depth = 0
    for i in range(brace, len(source)):
        depth += (source[i] == "{") - (source[i] == "}")
        if depth == 0:
            return source[start:i+1].replace("public override void", "public void").replace("base.CompTick();", "")
    raise ValueError(name)

STUB = """
#define RW17
using System;
using System.Collections.Generic;
using System.Linq;
struct IntVec3 { public int id; }
class Map { public T GetComponent<T>() where T:new() => new T(); }
class ThingDef {}
class AO_WaterDefOf { public static ThingDef AO_Water=new(); }
class Thing {
 public bool Destroyed;
 public void Destroy(){ Destroyed=true; }
}
class ThingMaker {
 public static Thing last;
 public static Thing MakeThing(ThingDef def)=>last=new Thing();
}
enum ThingPlaceMode { Near }
class GenPlace {
 public static bool full=true;
 public static int placed;
 public static bool TryPlaceThing(Thing t,IntVec3 cells,Map map,ThingPlaceMode mode){
    if(full)return false;
    placed++;
    return true;
 }
}
class HydrationHooks {
 public static Func<Parent,float,float> PipeWaterOut;
 public static Action<Thing,Map,IntVec3,Parent> WaterMade;
 public static Action<Thing> CondensateMade;
}
class Parent {
 public bool Spawned=true; public Map Map=new Map(); public IntVec3 Position;
 public float AmbientTemperature=20; public CompRefuelable water=new CompRefuelable();
 public bool IsHashIntervalTick(int n)=>true;
 public T GetComp<T>() where T:new()=>typeof(T)==typeof(CompRefuelable)?(T)(object)water:new T();
}
class CompPowerTrader { public bool PowerOn=true; public float PowerOutput; }
class CompRefuelable { public float Fuel=100; public void ConsumeFuel(float n){ Fuel-=n; } }
class CompHeatPusher { public bool enabled; }
class Find { public static Manager TickManager=new Manager(); }
class Manager { public int TicksGame; }
class PropsH { public float maxKgPerHour=1,runningWatts=60,idleWatts=5; }
class PropsD { public float sweptCellVolumesPerInterval=1,runningWatts=300,idleWatts=10; }
class GasTankMath { public const float TicksPerHour=2500; }
class WaterMath {
 public const float KgPerUnit=.25f;
 public static float HpaCellPerKg(float t)=>461.5f*(t+273.15f)/500f;
 public static void RefreshCells(Parent p,List<IntVec3> cells){ for(int i=0;i<AtmosphereInterface.footprint;i++) cells.Add(new IntVec3{id=i}); }
 public static float MeanRelativeHumidity(Map m,List<IntVec3> c)=>.7f;
 EMIT_WATER
}
class AtmosphereThermodynamicKernel { public static float VaporCapacity(float t,object s)=>10; }
class LocalAtmosphereSettings { public float LatentHeatPerUnit=2.5f; }
class AtmosphereMapComponent { public bool RecoveryActive=>AtmosphereInterface.recovery; public LocalAtmosphereSettings Settings=new LocalAtmosphereSettings(); }
static class Extensions { public static string Translate(this string s,params string[] args)=>s; }
class Mathf {
 public static float Min(float a,float b)=>Math.Min(a,b);
 public static float Max(float a,float b)=>Math.Max(a,b);
 public static float Clamp01(float a)=>Math.Clamp(a,0,1);
}
struct AtmosphereDeltas { public float Moisture,Temperature; }
class AtmosphereInterface {
 public static bool AddDeltas(Map m,IntVec3 c,AtmosphereDeltas d){
 if(c.id>=slots)return false;moisture+=d.Moisture;heat+=d.Temperature;return true;}
 public static bool recovery; public static int slots, footprint=5;
 public static float mist, moisture, heat;
 public static bool TryGetTemperature(Map m,IntVec3 c,out float t){t=20;return true;}
 public static bool TryGetAbsoluteVapor(Map m,IntVec3 c,out float v){v=footprint==2 && c.id==0 ? 4 : 9;return true;}
 public static bool AddMistDelta(Map m,IntVec3 c,float x){if(c.id>=slots)return false;mist+=x;return true;}
 public static bool AddMoistureDelta(Map m,IntVec3 c,float x){if(c.id>=slots)return false;moisture+=x;return true;}
 public static bool AddTemperatureDelta(Map m,IntVec3 c,float x){if(c.id>=slots)return false;heat+=x;return true;}
}
class Humid {
 Parent parent=new Parent(); PropsH Props=new PropsH(); CompRefuelable water=new CompRefuelable();
 float goalPercent=90,lastRh; string status; bool IsRunning; int cellsTick=-100000;
 List<IntVec3> cells=new List<IntVec3>();
 public float Fuel=>parent.water.Fuel;
 T Get<T>() where T:new()=>new T();
 METHOD_H
}
class Dehumid {
 Parent parent=new Parent(); PropsD Props=new PropsD(); float goalPercent=40,waterPoolKg,lastRh,lastKgPerHour;
 string status; int cellsTick=-100000; List<IntVec3> cells=new List<IntVec3>();
 public float Pool=>waterPoolKg;
 METHOD_D
}
// One isolated shared receiver. No transport, volume feedback or other sources.
class Receiver {
 public class Field { public float[] Read={9}, Write={9}, Snapshot={9}; }
 public Field Moisture=new Field();
 int Size=1;
 bool compressibleActive=false;
 float[] RoofMask={1};
 public float[] ObstacleMask={1};
 void NoteVaporVolume(int i,float v)=>throw new NotSupportedException();
 ENGINE_METHODS
}
class Program {
 static void Main(){
 var parent=new Parent();
 float residual=.625f;
 HydrationHooks.PipeWaterOut=(owner,kg)=>kg-.125f;
 if(WaterMath.EmitWater(parent,ref residual) || residual!=.5f || !ThingMaker.last.Destroyed || GenPlace.placed!=0)
    throw new Exception("Lost residual on full output");
 HydrationHooks.PipeWaterOut=null;
 GenPlace.full=false;
 if(!WaterMath.EmitWater(parent,ref residual) || residual!=0 || GenPlace.placed!=2 ||
    !WaterMath.EmitWater(parent,ref residual) || GenPlace.placed!=2)
    throw new Exception("Output retry lost or duplicated water");
 Console.WriteLine("PASS partial pipe receipt, full drop area and exactly-once retry");
 foreach(bool active in new[]{false,true}) foreach(int n in new[]{0,4,5}) {
 AtmosphereInterface.recovery=active;
 AtmosphereInterface.slots=n;
 AtmosphereInterface.mist=AtmosphereInterface.moisture=AtmosphereInterface.heat=0;
 var h=new Humid(); h.CompTick();
 float consumed=(100-h.Fuel)*.25f, delivered=AtmosphereInterface.mist/WaterMath.HpaCellPerKg(20);
 var d=new Dehumid(); d.CompTick();
 float removed=-AtmosphereInterface.moisture, heat=AtmosphereInterface.heat;
 int charged=active?n:5;
 if(Math.Abs(consumed-.024f*charged/5)>1e-6f || Math.Abs(delivered-.024f*n/5)>1e-6f ||
    Math.Abs(removed-n)>1e-6f || Math.Abs(d.Pool-charged/WaterMath.HpaCellPerKg(20))>1e-6f ||
    Math.Abs(heat-removed*2.5f)>1e-6f) throw new Exception($"recovery={active}, slots={n}, consumed={consumed}, delivered={delivered}, pool={d.Pool}");
 }
 Console.WriteLine("PASS humidity device ticks: zero, partial and full receipts with Recovery on and off");

 // Each arm of a walled cross sees its own cell at the target and a shared center.
 // All devices sample the same published center before the interval is applied.
 AtmosphereInterface.footprint=AtmosphereInterface.slots=2;
 foreach(bool active in new[]{false,true})
 foreach(var scenario in new[]{(units:1,open:true),(units:4,open:true),(units:1,open:false)}) {
    AtmosphereInterface.recovery=active;
    AtmosphereInterface.moisture=AtmosphereInterface.heat=0;
    float pool=0;
    for(int i=0;i<scenario.units;i++) {
        var device=new Dehumid(); device.CompTick(); pool+=device.Pool;
    }
    var receiver=new Receiver();
    if(!scenario.open) receiver.ObstacleMask[0]=0;
    receiver.ApplyMoistureDeltas(new[]{AtmosphereInterface.moisture},1f);
    float actual=9-receiver.GetMoisture(0);
    float credited=pool*WaterMath.HpaCellPerKg(20);
    if(Math.Abs(credited+AtmosphereInterface.moisture)>1e-5f || actual<0 || actual>9 ||
       (scenario.open && scenario.units==1 && Math.Abs(credited-actual)>1e-5f))
        throw new Exception("Invalid water balance control");
    string status=Math.Abs(credited-actual)>1e-5f ? "HOLD" : "PASS";
    Console.WriteLine($"{status} recovery={active} devices={scenario.units} open={scenario.open} credited={credited:F2} removed={actual:F2} latentRequested={AtmosphereInterface.heat:F2}");
 }

 }
}
"""

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        subprocess.run(["dotnet","new","console","--no-restore","-o",tmp],check=True,stdout=subprocess.DEVNULL)
        methods = [engine_method(".Inputs", "public void ApplyMoistureDeltas(float[] deltas, float scale)"),
                   engine_method("", "private static float ClampNonNegative(float value)")]
        for signature in ("public float GetMoisture(", "public void SetMoisture(", "public void AddMoistureDelta("):
            methods.append(engine_method(".Fields", signature))
        source = SOURCE.read_text(encoding="utf8")
        start = source.index("public static bool EmitWater(")
        emit = source[start:source.index("\n        }",start)+10].replace("Thing parent", "Parent parent")
        linked = STUB.replace("EMIT_WATER",emit).replace("ENGINE_METHODS", "\n".join(methods))
        (p/"Program.cs").write_text(linked.replace("METHOD_H",tick("CompHumidifier")).replace("METHOD_D",tick("CompDehumidifier")),encoding="utf8")
        subprocess.run(["dotnet","run","--project",tmp],check=True)
