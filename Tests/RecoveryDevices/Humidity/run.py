from pathlib import Path
import tempfile, subprocess

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "1.6/Source/AtmosphereOverhaul/Buildings/HumidityDevices.cs"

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
 public static void RefreshCells(Parent p,List<IntVec3> cells){ for(int i=0;i<5;i++) cells.Add(new IntVec3{id=i}); }
 public static float MeanRelativeHumidity(Map m,List<IntVec3> c)=>.7f;
 public static bool EmitWater(Parent p,ref float pool)=>true;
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
 public static bool recovery; public static int slots;
 public static float mist, moisture, heat;
 public static bool TryGetTemperature(Map m,IntVec3 c,out float t){t=20;return true;}
 public static bool TryGetAbsoluteVapor(Map m,IntVec3 c,out float v){v=9;return true;}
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
class Program {
 static void Main(){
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

 }
}
"""

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        subprocess.run(["dotnet","new","console","--no-restore","-o",tmp],check=True,stdout=subprocess.DEVNULL)
        (p/"Program.cs").write_text(STUB.replace("METHOD_H",tick("CompHumidifier")).replace("METHOD_D",tick("CompDehumidifier")),encoding="utf8")
        subprocess.run(["dotnet","run","--project",tmp],check=True)
