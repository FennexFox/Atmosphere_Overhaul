"""Check that a Recovery cut keeps its own tornado sample, and the cut length of the production forcing."""
from pathlib import Path
import subprocess
import tempfile

from ventilation_shaft import AO, block

CASES = r"""
static class Mathf {
 public static float Sqrt(float v)=>MathF.Sqrt(v); public static float Max(float a,float b)=>MathF.Max(a,b); public static float Min(float a,float b)=>MathF.Min(a,b);
 public static int Max(int a,int b)=>Math.Max(a,b); public static int Min(int a,int b)=>Math.Min(a,b);
 public static float Pow(float a,float b)=>MathF.Pow(a,b); public static float Exp(float v)=>MathF.Exp(v); public static float Clamp01(float v)=>Math.Clamp(v,0f,1f);
 public static float Lerp(float a,float b,float t)=>a+(b-a)*Clamp01(t);
 public static int FloorToInt(float v)=>(int)MathF.Floor(v); public static int CeilToInt(float v)=>(int)MathF.Ceiling(v);
}
class LocalAtmosphereSettings { public const float DefaultMaxWindSpeedMetersPerSecond=100f; public float MaxWindSpeed=100f, AmbientTemperatureCelsius=15f; }
class Grid<T> { public T[] Read; }
class LocalAtmosphereEngine {
 public const int W=81; public int Width=W, Height=W; public float AmbientSurfacePressurePa=101325f;
 public float[] ObstacleMask=F(1), RoofMask=F(0), StoredPressurePa=F(0), GroundTemperature=F(15);
 public Grid<float> VelocityX=new(){Read=F(0)}, VelocityZ=new(){Read=F(0)}, Temperature=new(){Read=F(25)};
 public Grid<byte> Oxygen=new(){Read=new byte[W*W]};
 public float StoredPressureAt(int i)=>StoredPressurePa[i];
 static float[] F(float v)=>Enumerable.Repeat(v,W*W).ToArray();
}
class Map {}
class Thing { public bool Spawned=true, Destroyed; public Map Map; }
partial class Owner {
 public Map map=new(); public Dictionary<Thing,VortexForcing> vortexSources=new();
 public class Sample { public ShaftForcing[] Shafts=new ShaftForcing[0]; public VortexForcing[] Vortices; }
 public Sample LaunchSample; public object recovery=new();
 public ShaftForcing[] preparedShafts; public VortexForcing[] preparedVortices; public int preparedShaftCount, preparedVortexCount, preparedBeamCount=3;
 public VortexForcing[] Capture()=>CaptureVortices();
}
class Program {
 const int W=LocalAtmosphereEngine.W;
 static void Check(bool ok,string what) { if(!ok) throw new Exception(what); }
 static int At(int x,int z)=>z*W+x;
 static readonly LocalAtmosphereSettings S=new();
 static VortexForcing Storm(float x,float strength=1f)=>new VortexForcing{X=x,Z=40,CoreRadius=4,RingRadius=10,SinkRadius=30,MaxWind=95,InflowPeak=48,InflowPeakRadius=6,OuterDropPa=4000,Strength=strength,Spin=1};
 static void Cut(LocalAtmosphereEngine e,Owner o,VortexForcing[] sample,int ticks=6) {
  o.LaunchSample=new Owner.Sample{Vortices=sample}; o.Prepare();
  LocalForcing.AfterSolve(e,S,o.preparedVortices,o.preparedVortexCount,null,o.preparedBeamCount,ticks);
 }
 static void Main() {
  var o=new Owner(); var a=new Thing{Map=o.map}; var b=new Thing{Map=o.map};
  o.vortexSources[a]=Storm(20); o.vortexSources[b]=Storm(60,.5f);
  var first=o.Capture();
  o.vortexSources[a]=Storm(21); b.Destroyed=true; var second=o.Capture();
  o.vortexSources[a]=Storm(21,0f); var faded=o.Capture(); o.vortexSources[a]=Storm(22);
  a.Spawned=false; var gone=o.Capture(); a.Spawned=true; a.Map=new Map(); var moved=o.Capture();
  Check(first.Length==2 && first[0].X==20 && first[1].X==60 && second.Length==1 && second[0].X==21,"each cut keeps its own sample");
  Check(faded.Length==0 && gone.Length==0 && moved.Length==0,"faded or absent tornado");

  // Late cuts follow the recorded path, and stop when the tornado did.
  var e=new LocalAtmosphereEngine(); e.RoofMask[At(20,44)]=1; e.ObstacleMask[At(20,36)]=0;
  Cut(e,o,first); Check(o.preparedVortexCount==2 && o.preparedBeamCount==0,"prepared sample");
  Check(e.StoredPressurePa[At(20,40)]<-14000 && e.VelocityZ.Read[At(24,40)]>60 && e.VelocityZ.Read[At(16,40)]<-60,"core drop and spin");
  Check(e.StoredPressurePa[At(20,44)]==0 && e.StoredPressurePa[At(20,36)]==0 && e.Temperature.Read[At(20,44)]==25,"roof and wall shelter");
  Check(e.StoredPressurePa[At(40,75)]==0 && e.VelocityX.Read[At(40,75)]==0,"outside the reach");
  // The thinner air in the core lowers the drop on the next step, as in Legacy.
  Cut(e,o,second); Check(e.StoredPressurePa[At(21,40)]<-13000 && e.StoredPressurePa[At(21,40)]>-14000,"moved core");
  var held=(float[])e.StoredPressurePa.Clone(); Cut(e,o,gone);
  Check(o.preparedVortexCount==0 && held.SequenceEqual(e.StoredPressurePa),"no forcing after the last sample");

  // Five 6-tick cuts act as much as one 30-tick Legacy step, up to the air density that each step reads.
  var five=new LocalAtmosphereEngine(); var one=new LocalAtmosphereEngine(); var still=new[]{Storm(40)};
  for(int i=0;i<5;i++) Cut(five,o,still);
  Cut(one,o,still,30);
  foreach(int x in new[]{55,62,67}) {
   int i=At(x,40);
   Check(Math.Abs(five.StoredPressurePa[i]-one.StoredPressurePa[i])<.02f*Math.Abs(one.StoredPressurePa[i]) &&
    Math.Abs(five.VelocityZ.Read[i]-one.VelocityZ.Read[i])<1e-3f && Math.Abs(five.Temperature.Read[i]-one.Temperature.Read[i])<1e-3f,"cut length "+x);
  }
  Console.WriteLine("PASS tornado capture, path, shelter, end and cut length");
 }
}
"""

if __name__ == "__main__":
    forcing = (AO / "Simulation/LocalForcing.cs").read_text(encoding="utf-8-sig")
    owner = (AO / "RimWorld/LocalForcings.cs").read_text(encoding="utf-8-sig")
    prepare = block(owner, "private void PrepareLocalForcings(")
    prepare = prepare[prepare.index("#if RW17"):prepare.index("if (preparedBeams.Length")]
    prepare = prepare[:prepare.index("#endif") + len("#endif")]
    laws = "\n".join(block(forcing, name) for name in (
        "public static void VortexAt(", "private static float SmoothStep(", "public static float VortexOwnership(",
        "public static void AfterSolve(", "private static float Density(", "private static float Distance(",
        "private static void Bounds("))
    source = "\n".join((
        "using System; using System.Collections.Generic; using System.Linq;",
        *(block(forcing, f"public struct {name}Forcing") for name in ("Vortex", "Beam", "Shaft")),
        "static class LocalForcing { const float GasConstant = 287f; const int OxygenBurnTicks = 2;", laws, "}",
        "partial class Owner {", block(owner, "private VortexForcing[] CaptureVortices()"),
        "public void Prepare() {", prepare, "} }"))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "Tornado.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
  <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><DefineConstants>RW17</DefineConstants>
</PropertyGroup></Project>""", encoding="utf8")
        (p / "Production.cs").write_text("#define RW17\n" + source, encoding="utf8")
        (p / "Program.cs").write_text("using System; using System.Collections.Generic; using System.Linq;\n" + CASES, encoding="utf8")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", tmp], check=True)
