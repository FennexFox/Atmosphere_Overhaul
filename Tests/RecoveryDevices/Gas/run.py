"""Device-side receipt controls. A true API receipt does not prove applied gas."""
from pathlib import Path
import subprocess
import tempfile

ao = Path(__file__).resolve().parents[3] / "1.6/Source/AtmosphereOverhaul"
src = (ao / "Buildings/GasTanks.cs").read_text(encoding="utf8")
engine = (ao / "Simulation/LocalAtmosphereEngine.AirMovers.cs").read_text(encoding="utf8")
start = engine.index("internal void AddPointVolume(")
point = engine[start:engine.index("internal void AddAirMoverMomentum(", start)]
start = src.index("#if RW17", src.index("if (!running) return;"))
end = src.index("            Output(map);", start) + len("            Output(map);")
compress = src[start:end]
start = src.index("#if RW17", src.index("if (!Spawned || !releasing"))
end = src.index("\n        }", start)
release = src[start:end]
start = src.index("private bool TakeUnit()", end)
take = src[start:src.index("private int StoredUnits()", start)]
start = src.index("private bool Running(")
running = src[start:src.index("public override string CompInspectStringExtra()",start)]
program = r"""
using System;
using System.Collections.Generic;
class Mathf {
 public static float Clamp(float a,float low,float high)=>Math.Clamp(a,low,high);
 public static float Max(float a,float b)=>Math.Max(a,b);
 public static float Min(float a,float b)=>Math.Min(a,b);
 public static float Clamp01(float a)=>Math.Clamp(a,0,1);
}
class CompPowerTrader { public bool PowerOn=true; }
static class Translation { public static string Translate(this string s, params string[] args)=>s; }
class GasTankMath {
 public static string Hpa(float p)=>p.ToString();
 public static float StoredKPa(Map m,int c)=>c<AtmosphereInterface.slots?101.325f:5f;
 public static bool CanUseCell(AtmosphereMapComponent a,Map m,int c)=>a.CanAcceptRecoveryOffer(c); public static float StoredKPa(Map m,Cell c)=>101.325f; public const int TicksPerHour=2500; public const float StandardKPa=101.325f, CellColumnMetres=5, UnitCubicMetres=2.5f; }
class WaterMath { public static float HpaCellPerKg(float t)=>461.5f*(t+273.15f)/500f; public static void EmitWater(Parent p,ref float x){} }
class AtmosphereInterface {
 public static bool TryGetOxygenPercent(Map m,int c,out byte value){ value=(byte)(c<slots ? 21 : 99); return true; }
 public static bool active;
 public static int slots=1; public static bool accept;
 public static float extracted;
 public static bool AddVolumeSource(Map m,int c,float v,float o,float t){
    extracted=accept ? v : 0;
    return accept;
 }
 public static bool AddMoistureDelta(Map m,int c,float v)=>accept;
 public static bool TryGetAbsoluteVapor(Map m,int c,out float v){v=2;return true;}
 public static bool TryGetTemperature(Map m,int c,out float v){v=20;return true;}
 public static bool AddVolumeSourceAtTemperature(Map m,int c,float v,float o,float t){if(accept) delivered+=v;return accept;}
 public static float delivered;
}
class AtmosphereMapComponent {
 public bool RecoveryActive=>AtmosphereInterface.active;
 public bool CanAcceptRecoveryOffer(int cell)=>cell<AtmosphereInterface.slots;
}
class Map {
 public AtmosphereMapComponent GetComponent<T>()=>new AtmosphereMapComponent();
 public Map cellIndices=>this;
 public int CellToIndex(int cell)=>cell;
}
class Parent { public float AmbientTemperature=>20; public Map Map=new(); }
class Props { public bool separateOxygen; public float intakeCubicMetresPerTick=.0333333f; }
enum ThingCategory { Item }
enum DestroyMode { Vanish }
class CompGasTank {
 public const float ReleaseCoolingCelsius=20;
 public float oxygenPercent=21;
 public float TankCelsius(Map map,Cell position)=>20;
}
class Thing {
 public int stackCount=1;
 public Thing def=>this;
 public ThingCategory category=>ThingCategory.Item;
 public T TryGetComp<T>() where T:new()=>new T();
 public Thing SplitOff(int n)=>throw new Exception("Unexpected split");
 public bool destroyed;
 public void Destroy(DestroyMode mode){destroyed=true;}
}
class Cell {
 public Thing tank=new();
 public List<Thing> GetThingList(Map map)=>new(){tank};
 public static implicit operator int(Cell cell)=>0;
}
class Compressor {
 Parent parent=new(); Props Props=new(); float lastKPa=101.325f,lastOxygen=21,waterPoolKg,oxygenPool,gasPool;
 float goalKPa=1;
 RUNNING
 Map map=new(); List<int> intake=new(){0,1};
 void Output(Map m){}
 public void Run(bool separate){ Props.separateOxygen=separate;
 if(!Running(null,out _))return;
 COMPRESS
 }
 public float Gas=>gasPool;
 public float Water=>waterPoolKg;
 public float Oxygen=>oxygenPool;
}
class Release {
 float bufferCubicMetres=0, bufferOxygen=21, bufferCelsius=20;
 public Map Map=new(); public float unitsPerHour=60,goalKPa=150; const float MaxRate=100;
 public Cell Position=new();
 TAKE
 public float Buffer=>bufferCubicMetres;
 public void Run(){
 RELEASE
 }
}
class AtmosphereColorUtility { public const float StandardPressurePascals=101325; }
// One compressible cell at standard pressure. Connectivity stays fixed.
class Receiver {
 const int Size=1;
 const float AmbientSurfacePressurePa=101325, MaxSealedPatternVolumes=1;
 bool compressibleActive=true;
 public float[] ObstacleMask={1}, externalDivergence={0};
 int[] airMoverComponents={1}, airMoverComponentCount={0,1};
 List<bool> airMoverOpenComponents=new(){false,true}, airMoverSkyComponents=new(){false,false};
 void EnsureAirMoverConnectivity(){}
 float StoredPressureAt(int cell)=>0;
 public float balance;
 void NoteSourceVolume(int comp,float amount)=>balance+=amount;
 void RequestSkyPin(int comp)=>throw new NotSupportedException();
 float SealedComponentMean(int comp)=>throw new NotSupportedException();
 void AddSealedComponentPressure(int comp,float value)=>throw new NotSupportedException();
 void AddSealedEndFlowPattern(int cell,float v,float denom)=>throw new NotSupportedException();
 POINT
}
class Program {
 static void Main(){
 foreach(bool active in new[]{true,false})
 foreach(int slots in new[]{0,1,2}) {
 AtmosphereInterface.active=active;
 AtmosphereInterface.slots=slots;
 foreach(bool separate in new[]{false,true}) foreach(bool accept in new[]{true,false}){
 AtmosphereInterface.accept=accept; AtmosphereInterface.delivered=AtmosphereInterface.extracted=0;
 var c=new Compressor();c.Run(separate);
 var r=new Release();r.Run();
 float expected=.0333333f*10*(active ? slots/2f : (slots*101.325f+(2-slots)*5f)/202.65f);
 float share=active ? .21f : (slots*21+(2-slots)*99)/200f;
 bool consume=!active || slots>0;
 float water=2*.0333333f*10/5*(active ? slots/2f : 1f)/WaterMath.HpaCellPerKg(20);
 if(Math.Abs(c.Gas-expected*(separate ? 1-share : 1f))>1e-6f || Math.Abs(c.Oxygen-expected*share)>1e-6f ||
    Math.Abs(c.Water-water)>1e-7f || Math.Abs(r.Buffer-(consume ? 2.5f-60*2.5f*10/2500 : 0))>1e-6f || r.Position.tank.destroyed != consume ||
    Math.Abs(AtmosphereInterface.delivered-(accept && consume ? .12f : 0f))>1e-6f)
    throw new Exception("unexpected inventory");
 if(accept && consume) foreach(float amount in new[]{AtmosphereInterface.extracted,AtmosphereInterface.delivered}){
    var open=new Receiver();
    var closed=new Receiver();
    closed.ObstacleMask[0]=0;
    open.AddPointVolume(0,amount,1);
    closed.AddPointVolume(0,amount,1);
    if(amount==0 || Math.Abs(open.balance-amount)>1e-6f || closed.balance!=0 || closed.externalDivergence[0]!=0)
        throw new Exception("unexpected point volume");
    Console.WriteLine($"point submitted={amount} open={open.balance} blocked={closed.balance}");
 }
 Console.WriteLine($"Recovery={active} slots={slots} separate={separate} accept={accept} gas credited={c.Gas} oxygen={c.Oxygen} waterKg={c.Water} release buffer={r.Buffer} submittedCellVolumes={AtmosphereInterface.delivered}");
 }
 }
 }
}
"""
program=program.replace("RUNNING",running).replace("COMPRESS",compress).replace("RELEASE",release).replace("TAKE",take).replace("POINT",point)
with tempfile.TemporaryDirectory() as d:
 p=Path(d)
 (p/"test.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>')
 (p/"Program.cs").write_text("#define RW17\n"+program)
 subprocess.run(["dotnet","run","--project",d],check=True)
