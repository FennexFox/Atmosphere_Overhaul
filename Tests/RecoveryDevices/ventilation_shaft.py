"""Run the production shaft forcing and its per-cut capture on a detached field."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
AO = ROOT / "1.6/Source/AtmosphereOverhaul"


def block(text, signature):
    if text.count(signature) != 1:
        raise ValueError("Source site changed: " + signature)
    start = text.index(signature)
    depth = 0
    for i in range(text.index("{", start), len(text)):
        depth += (text[i] == "{") - (text[i] == "}")
        if not depth:
            return text[start:i + 1]
    raise ValueError(signature)


CASES = r"""
static class Mathf {
 public static float Min(float a,float b)=>Math.Min(a,b); public static int Min(int a,int b)=>Math.Min(a,b);
 public static float Max(float a,float b)=>Math.Max(a,b); public static int Max(int a,int b)=>Math.Max(a,b);
 public static float Pow(float a,float b)=>MathF.Pow(a,b); public static float Sqrt(float a)=>MathF.Sqrt(a);
 public static float Clamp(float v,float a,float b)=>Math.Clamp(v,a,b); public static float Clamp01(float v)=>Math.Clamp(v,0f,1f);
}
class LocalAtmosphereSettings {
 public float TimeStep=.2f, PressureAccelerationScale=1f, MaxWindSpeed=40f, AmbientTemperatureCelsius=-5f,
  AmbientRelativeHumidity=.5f, OxygenPercent=21f;
}
static class AtmosphereThermodynamicKernel { public static float VaporCapacity(float t,LocalAtmosphereSettings s)=>10f; }
class Grid<T> { public T[] Read; }
partial class LocalAtmosphereEngine {
 public const int W=16;
 public int Width=W, Height=W, Size=W*W;
 public float[] ObstacleMask=Enumerable.Repeat(1f,W*W).ToArray(), StoredPressurePa=Enumerable.Repeat(100f,W*W).ToArray(),
  FaceOpenX=Enumerable.Repeat(1f,W*W).ToArray(), FaceOpenZ=Enumerable.Repeat(1f,W*W).ToArray(), externalDivergence=new float[W*W];
 public Grid<float> VelocityX=F(0), VelocityZ=F(0), Temperature=F(25), Moisture=F(8), Mist=F(1), RelativeHumidity=F(0);
 public Grid<byte> Oxygen=new Grid<byte>{Read=Enumerable.Repeat((byte)15,W*W).ToArray()};
 float[] oxygenResidual, oxygenResidualWrite;
 static Grid<float> F(float v)=>new Grid<float>{Read=Enumerable.Repeat(v,W*W).ToArray()};
 public float RelativeHumidityToAbsoluteVapor(float t,float rh,LocalAtmosphereSettings s)=>rh*10f;
 static byte QuantizeOxygen(float v)=>(byte)Math.Clamp((int)MathF.Round(v),0,100);
 public LocalAtmosphereEngine() { for(int z=6;z<10;z++) for(int x=6;x<10;x++) ObstacleMask[z*W+x]=0f; }
}
class Map {}
class Thing { public bool Spawned=true; public Map Map; }
static class Buildings { public class CompVentShaft { public Thing parent; public bool Closed; public ShaftForcing Forcing; } }
partial class Owner {
 class BeamRelief { public void ArmStorm(string source) {} }
 class LocalEngine { public BeamRelief RecoveryJetRelief=new(); }
 LocalEngine engine=new();
 public Map map=new(); public List<Buildings.CompVentShaft> shaftSources=new();
 public class Sample { public ShaftForcing[] Shafts; public VortexForcing[] Vortices=new VortexForcing[0]; public BeamForcing[] Beams=new BeamForcing[0]; }
 public Sample LaunchSample; public object recovery;
 public ShaftForcing[] preparedShafts; public VortexForcing[] preparedVortices; public BeamForcing[] preparedBeams; public int preparedShaftCount, preparedVortexCount=3, preparedBeamCount=3; BeamForcing[] BeamsForLaunch(BeamForcing[] observed)=>observed;
 public ShaftForcing[] Capture()=>CaptureShafts();
}
class Program {
 const int W=LocalAtmosphereEngine.W;
 static void Check(bool ok,string what) { if(!ok) throw new Exception(what); }
 static int At(int x,int z)=>z*W+x;
 static readonly LocalAtmosphereSettings S=new();
 static void Sources(LocalAtmosphereEngine e,params ShaftForcing[] f)=>LocalForcing.ShaftVolumeSources(e,S,f,f.Length,6,1f);
 static double Net(LocalAtmosphereEngine e)=>Enumerable.Range(0,e.Size).Sum(i=>(double)e.externalDivergence[i]*e.ObstacleMask[i]);
 static void Main() {
  var fan=new ShaftForcing{X0=6,Z0=6,Speed=5f}; var still=new ShaftForcing{X0=6,Z0=6};

  // Receiver balance: what leaves the mouths enters the corners.
  var e=new LocalAtmosphereEngine(); Sources(e,fan);
  double supplied=e.externalDivergence.Where(v=>v>0).Sum(v=>(double)v);
  Check(supplied>0 && Math.Abs(Net(e))<1e-5*supplied,"balanced loop");
  Check(e.externalDivergence.Count(v=>v>0)==8 && e.externalDivergence.Count(v=>v<0)==16,"eight mouths, sixteen corners");

  // Obstruction: a partly blocked ring stays balanced and skips solid cells.
  e=new LocalAtmosphereEngine(); e.ObstacleMask[At(5,7)]=0f; e.ObstacleMask[At(4,4)]=.5f; e.ObstacleMask[At(5,5)]=0f;
  Sources(e,fan);
  supplied=Enumerable.Range(0,e.Size).Sum(i=>Math.Max(0d,e.externalDivergence[i]*e.ObstacleMask[i]));
  Check(supplied>0 && Math.Abs(Net(e))<1e-5*supplied && e.externalDivergence[At(5,7)]==0f && e.externalDivergence[At(5,5)]==0f,"blocked ring");
  foreach(bool mouths in new[]{true,false}) {
   e=new LocalAtmosphereEngine();
   for(int z=4;z<12;z++) for(int x=4;x<12;x++) {
    bool corner=(x<6||x>9)&&(z<6||z>9);
    if(corner!=mouths) e.ObstacleMask[At(x,z)]=0f;
   }
   Sources(e,fan); Check(e.externalDivergence.All(v=>v==0f),"no supply without both ends");
  }
  e=new LocalAtmosphereEngine(); Sources(e,still); Check(e.externalDivergence.All(v=>v==0f),"passive shaft has no fan source");

  // Exchange: only open ring cells move toward outside air, and no cell overshoots.
  foreach(var f in new[]{fan,still}) {
   e=new LocalAtmosphereEngine(); int blocked=At(5,7), ring=At(5,5), far=At(2,2), mouth=At(5,8);
   e.ObstacleMask[blocked]=0f;
   LocalForcing.ApplyShafts(e,S,new[]{f},1,6);
   Check(e.Temperature.Read[blocked]==25f && e.StoredPressurePa[blocked]==100f,"blocked cell untouched");
   Check(e.Temperature.Read[far]==25f && e.StoredPressurePa[far]==100f && e.Temperature.Read[At(7,7)]==25f,"outside the ring untouched");
   Check(e.Temperature.Read[ring]<25f && e.Temperature.Read[ring]>=-5f && e.StoredPressurePa[ring]<100f && e.StoredPressurePa[ring]>0f,"ring exchange");
   Check(f.Speed>0f ? e.VelocityX.Read[mouth]==-5f && e.Temperature.Read[mouth]==-5f : e.VelocityX.Read[mouth]==0f,"jet only when powered");
  }
  // Five 6-tick cuts relax pressure as much as one 30-tick Legacy step.
  var five=new LocalAtmosphereEngine(); var one=new LocalAtmosphereEngine();
  for(int i=0;i<5;i++) LocalForcing.ApplyShafts(five,S,new[]{fan},1,6);
  LocalForcing.ApplyShafts(one,S,new[]{fan},1,30);
  Check(Math.Abs(five.StoredPressurePa[At(5,5)]-one.StoredPressurePa[At(5,5)])<1e-3 &&
   Math.Abs(five.Temperature.Read[At(5,5)]-one.Temperature.Read[At(5,5)])<1e-3,"cut length");

  // Closure and removal reach the solver with their own cut, not earlier.
  var o=new Owner(); var shaft=new Buildings.CompVentShaft{parent=new Thing{Map=o.map},Forcing=fan};
  o.shaftSources.Add(shaft);
  var open=o.Capture(); shaft.Closed=true; var closed=o.Capture(); shaft.Closed=false; shaft.Forcing=still; var off=o.Capture();
  shaft.parent.Spawned=false; var despawned=o.Capture(); shaft.parent.Spawned=true; shaft.parent.Map=new Map(); var moved=o.Capture();
  o.shaftSources.Clear(); var removed=o.Capture();
  Check(open.Length==1 && open[0].Speed==5f && off.Length==1 && off[0].Speed==0f,"captured state");
  Check(closed.Length==0 && despawned.Length==0 && moved.Length==0 && removed.Length==0,"closed or absent shaft");
  o.recovery=new object(); o.LaunchSample=new Owner.Sample{Shafts=open}; o.Prepare();
  Check(o.preparedShaftCount==1 && o.preparedShafts[0].Speed==5f && o.preparedVortexCount==0 && o.preparedBeamCount==0,"queued cut keeps its shaft");
  o.LaunchSample=new Owner.Sample{Shafts=removed}; o.Prepare(); Check(o.preparedShaftCount==0,"later cut has none");
  o.recovery=null; o.LaunchSample=null; shaft.parent.Map=o.map; o.shaftSources.Add(shaft); o.Prepare();
  Check(o.preparedShaftCount==1 && o.preparedShafts[0].Speed==0f,"Legacy reads the live shaft");
  Console.WriteLine("PASS shaft balance, obstruction, exchange, closure, removal and per-cut capture");
 }
}
"""

if __name__ == "__main__":
    forcing = (AO / "Simulation/LocalForcing.cs").read_text(encoding="utf-8-sig")
    owner = (AO / "RimWorld/LocalForcings.cs").read_text(encoding="utf-8-sig")
    movers = (AO / "Simulation/LocalAtmosphereEngine.AirMovers.cs").read_text(encoding="utf-8-sig")
    shafts = (AO / "Simulation/LocalAtmosphereEngine.Shafts.cs").read_text(encoding="utf-8-sig")
    first, last = "internal const int ShaftFieldDepth", "private static float Density("
    prepare = block(owner, "private void PrepareLocalForcings(")
    prepare = prepare[prepare.index("#if RW17"):prepare.index("if (preparedBeams.Length")]
    source = "\n".join((
        "using System; using System.Collections.Generic; using System.Linq;",
        block(forcing, "public struct ShaftForcing"), block(forcing, "public struct VortexForcing"), block(forcing, "public struct BeamForcing"),
        "static class LocalForcing {", forcing[forcing.index(first):forcing.index(last)], "}",
        "partial class LocalAtmosphereEngine {", block(shafts, "internal void BlendCellTowardAmbient("),
        block(movers, "internal bool IsAirMoverPortOpen("), block(movers, "internal void AddAirMoverVolumeRate("), "}",
        "partial class Owner {", block(owner, "private ShaftForcing[] CaptureShafts()"),
        "public void Prepare() {", prepare, "} }"))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "Shaft.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
  <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><DefineConstants>RW17</DefineConstants>
</PropertyGroup></Project>""", encoding="utf8")
        (p / "Production.cs").write_text("#define RW17\n" + source, encoding="utf8")
        (p / "Program.cs").write_text("using System; using System.Collections.Generic; using System.Linq;\n" + CASES, encoding="utf8")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", tmp], check=True)
