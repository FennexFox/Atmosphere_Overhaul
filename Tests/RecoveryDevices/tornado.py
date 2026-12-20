"""Check that a Recovery cut keeps its own tornado and beam samples, and the cut length of the production forcing."""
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
 public static int RoundToInt(float v)=>(int)MathF.Round(v); public static int FloorToInt(float v)=>(int)MathF.Floor(v); public static int CeilToInt(float v)=>(int)MathF.Ceiling(v);
}
static class GuardedPortBlock { public const double MaxPa=2000d, MaxQ=200d, BlastMaxQ=2000d; }
class LocalAtmosphereSettings { public const float DefaultMaxWindSpeedMetersPerSecond=100f; public float MaxWindSpeed=100f, AmbientTemperatureCelsius=15f; }
class Grid<T> { public T[] Read; }
class LocalAtmosphereEngine {
 public readonly AtmosphereOverhaul.Simulation.RecoveryJetRelief RecoveryJetRelief=new();
 public const int W=81; public int Width=W, Height=W; public float AmbientSurfacePressurePa=101325f;
 public float[] ObstacleMask=F(1), RoofMask=F(0), StoredPressurePa=F(0), GroundTemperature=F(15);
 public Grid<float> VelocityX=new(){Read=F(0)}, VelocityZ=new(){Read=F(0)}, Temperature=new(){Read=F(25)};
 public Grid<byte> Oxygen=new(){Read=new byte[W*W]};
 public float StoredPressureAt(int i)=>StoredPressurePa[i];
 static float[] F(float v)=>Enumerable.Repeat(v,W*W).ToArray();
}
class Map { public CellIndices cellIndices=new(); public Dictionary<int,Room> Rooms=new(); }
struct IntVec3 { public int x, z; public IntVec3(int x,int y,int z) { this.x=x; this.z=z; } public Room GetRoom(Map map)=>map.Rooms.TryGetValue(x,out var r)?r:null;
 public bool InHorDistOf(IntVec3 o,float r)=>(x-o.x)*(x-o.x)+(z-o.z)*(z-o.z)<=r*r; }
class Room { public bool TouchesMapEdge; public List<IntVec3> Cells=new(); }
class CellIndices { public IntVec3 IndexToCell(int i)=>new IntVec3{x=i%81,z=i/81}; }
class Net { public class G { public int Port; } public G[] Grilles; }
class Thing { public bool Spawned=true, Destroyed; public Map Map; }
partial class Owner {
 public Map map=new(); public LocalAtmosphereEngine engine=new(); public Dictionary<Thing,VortexForcing> vortexSources=new();
 public class Sample { public ShaftForcing[] Shafts=new ShaftForcing[0]; public VortexForcing[] Vortices=new VortexForcing[0]; public BeamForcing[] Beams=new BeamForcing[0]; }
 public Sample LaunchSample; public object recovery=new();
 public ShaftForcing[] preparedShafts; public VortexForcing[] preparedVortices; public BeamForcing[] preparedBeams; public Dictionary<Thing,BeamSource> beamSources=new(); public int preparedShaftCount, preparedVortexCount, preparedBeamCount=3;
 public VortexForcing[] Capture()=>CaptureVortices();
 public void Strike(Thing t,int x,int start,int duration)=>beamSources[t]=new BeamSource{StartTick=start,Duration=duration,Center=new IntVec3{x=x,z=40}};
 public Net ductNetwork; public bool Reaches()=>BeamReachesDuctRoom();
 public BeamForcing[] Burning(int tick)=>CaptureBeams(tick);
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
  Beams();
  Console.WriteLine("PASS tornado and beam capture, path, shelter, end and cut length");
 }
 static float[] Burn(LocalAtmosphereEngine e,Owner o,BeamForcing[] sample,int ticks=6) {
  o.LaunchSample=new Owner.Sample{Beams=sample}; o.Prepare(); var heat=new float[W*W];
  LocalForcing.BeforeStep(e,o.preparedBeams,o.preparedBeamCount,heat,ticks);
  for(int i=0;i<heat.Length;i++) e.Temperature.Read[i]+=heat[i];
  LocalForcing.AfterSolve(e,S,o.preparedVortices,o.preparedVortexCount,o.preparedBeams,o.preparedBeamCount,ticks); return heat;
 }
 static LocalAtmosphereEngine Air() { var e=new LocalAtmosphereEngine(); Array.Fill(e.Oxygen.Read,(byte)21); return e; }
 static void Beams() {
  // Two overlapping strikes with a staggered start, inside a cut and ending inside one.
  var o=new Owner(); var a=new Thing{Map=o.map}; var b=new Thing{Map=o.map}; o.Strike(a,30,1003,600); o.Strike(b,42,1200,60);
  Check(o.Burning(1206).Length==2 && o.Burning(1206)[0].AgeTicks==203 && o.Burning(1206)[1].AgeTicks==6 && o.Burning(1259).Length==2 &&
   o.Burning(1260).Length==1 && o.Burning(1602).Length==1 && o.Burning(1603).Length==0,"beam ages and ends");
  a.Destroyed=true; Check(o.Burning(1206).Length==1,"removed beam"); a.Destroyed=false;

  // Only a closed room with a grille, within the burn radius and two cells, waits for Legacy.
  var room=new Room(); room.Cells.Add(new IntVec3{x=60,z=40}); o.map.Rooms[60]=room;
  Check(!o.Reaches(),"no ducts"); o.ductNetwork=new Net{Grilles=new[]{new Net.G{Port=At(60,40)},new Net.G{Port=At(5,5)}}};
  Check(!o.Reaches(),"beam 18 cells away"); room.Cells.Add(new IntVec3{x=59,z=40}); Check(o.Reaches(),"beam 17 cells away");
  // A cut that was observed before the room closed leaves out only the beam that reaches it.
  var observed=o.Burning(1206); o.LaunchSample=new Owner.Sample{Beams=observed}; o.Prepare();
  Check(o.preparedBeamCount==1 && o.preparedBeams[0].X==30 && observed.Length==2 && o.LaunchSample.Beams.Length==2,"queued beam after an edit");
  var relief=o.engine.RecoveryJetRelief;
  Check(relief.Active,"the surviving beam arms relief");
  Check(relief.Relax(false,0,0,4,out _),"active beam suspends the limits");
  o.LaunchSample.Beams=observed.Where(x=>x.X==42).ToArray();
  o.Prepare();
  Check(o.preparedBeamCount==0 && relief.Relax(false,0,0,4,out _) &&
   relief.SaveEvent(out _,out int calm,out _) && calm==1,"a filtered beam does not reset calm progress");
  o.LaunchSample.Beams=observed;
  room.TouchesMapEdge=true; o.Prepare(); Check(o.preparedBeamCount==2,"queued beam in the open"); room.TouchesMapEdge=false;
  room.TouchesMapEdge=true; Check(!o.Reaches(),"outdoor grille"); room.TouchesMapEdge=false; o.ductNetwork=null;

  // Late cuts use their own ages: no updraft before 60 ticks, and one oxygen point for each two ticks.
  var cuts=Enumerable.Range(0,11).Select(i=>o.Burning(1008+6*i).Where(x=>x.X==30).ToArray()).ToArray(); int edge=At(38,40), core=At(30,40), roofed=At(30,48), wall=At(30,32);
  var e=Air(); e.RoofMask[roofed]=1; e.ObstacleMask[wall]=0; int spent=0;
  for(int i=0;i<cuts.Length;i++) {
   Burn(e,o,cuts[i]); int age=5+6*i; spent=age/2;
   Check(e.Oxygen.Read[edge]==Math.Max(0,21-spent) && e.Oxygen.Read[core]==0,"oxygen at age "+age);
   Check((e.StoredPressurePa[core]!=0)==(age>=60) && (e.VelocityX.Read[edge]!=0)==(age>=60),"updraft at age "+age);
  }
  Check(e.Temperature.Read[core]==3000 && e.GroundTemperature[core]==1500 && e.Temperature.Read[edge]>60 && e.Temperature.Read[At(46,40)]==25,"heat by radius");
  Check(e.StoredPressurePa[core]<-4800 && e.VelocityX.Read[edge]<-40,"updraft");
  Check(e.StoredPressurePa[roofed]==0 && e.Temperature.Read[roofed]>60 && e.Temperature.Read[wall]==25 && e.Oxygen.Read[wall]==21,"a roof stops the updraft only, a wall both");
  var held=(float[])e.Temperature.Read.Clone(); Burn(e,o,o.Burning(1603));
  Check(o.preparedBeamCount==0 && held.SequenceEqual(e.Temperature.Read),"no heat after the last sample");

  // Five 6-tick cuts heat, burn and pull as much as one 30-tick Legacy step.
  var five=Air(); var one=Air();
  for(int i=1;i<=5;i++) Burn(five,o,o.Burning(1063+6*i).Where(x=>x.X==30).ToArray());
  Burn(one,o,o.Burning(1093).Where(x=>x.X==30).ToArray(),30);
  Check(five.Oxygen.Read[edge]==one.Oxygen.Read[edge] && Math.Abs(five.Temperature.Read[edge]-one.Temperature.Read[edge])<.01f &&
   Math.Abs(five.StoredPressurePa[edge]-one.StoredPressurePa[edge])<1f && five.VelocityX.Read[edge]==one.VelocityX.Read[edge],"beam cut length");
 }
}
"""

if __name__ == "__main__":
    forcing = (AO / "Simulation/LocalForcing.cs").read_text(encoding="utf-8-sig")
    owner = (AO / "RimWorld/LocalForcings.cs").read_text(encoding="utf-8-sig")
    recovery = (AO / "RimWorld/AtmosphereMapComponent.NormalRecovery.cs").read_text(encoding="utf-8-sig")
    assert 'ArmStorm("orbital beam")' not in block(recovery, "private void ApplyRecovery()")
    prepare = block(owner, "private void PrepareLocalForcings(")
    prepare = prepare[prepare.index("#if RW17"):prepare.index("if (preparedBeams.Length")]
    prepare = prepare[:prepare.index("#endif") + len("#endif")]
    start = owner.index("private static BeamForcing BeamAt(")
    beam_at = owner[start:owner.index("};", start) + 2]
    constants = [line.strip() for line in owner.splitlines() if "const " in line and "Beam" in line]
    laws = "\n".join(block(forcing, name) for name in (
        "public static void VortexAt(", "private static float SmoothStep(", "public static float VortexOwnership(",
        "public static void BeforeStep(", "public static void AfterSolve(", "private static float Density(", "private static float Distance(",
        "private static void Bounds("))
    source = "\n".join((
        "using System; using System.Collections.Generic; using System.Linq;",
        *(block(forcing, f"public struct {name}Forcing") for name in ("Vortex", "Beam", "Shaft")),
        "static class LocalForcing { const float GasConstant = 287f; const int OxygenBurnTicks = 2;", laws, "}",
        "partial class Owner {", block(owner, "private VortexForcing[] CaptureVortices()"),
        block(owner, "private struct BeamSource").replace("private struct", "public struct"),
        block(owner, "private BeamForcing[] CaptureBeams("), block(owner, "private bool BeamReachesDuctRoom("), block(owner, "private bool ReachesDuctRoom("),
        next(" ".join(owner[i:owner.index(";", i) + 1].split()) for i in [owner.index("private BeamForcing[] BeamsForLaunch(")]), beam_at, *constants,
        "public void Prepare() {", prepare, "} }"))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "Tornado.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
  <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><DefineConstants>RW17</DefineConstants>
</PropertyGroup></Project>""", encoding="utf8")
        (p / "Production.cs").write_text("#define RW17\n" + source, encoding="utf8")
        (p / "RecoveryJetRelief.cs").write_bytes((AO / "Simulation/RecoveryJetRelief.cs").read_bytes())
        (p / "Program.cs").write_text("using System; using System.Collections.Generic; using System.Linq;\n" + CASES, encoding="utf8")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", tmp], check=True)
