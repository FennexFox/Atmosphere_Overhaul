"""Check when and where the production code puts the air of a landed gravship into the field."""
from pathlib import Path
import subprocess
import tempfile

from ventilation_shaft import AO, block

CASES = r"""
static class Mathf { public static float Max(float a,float b)=>MathF.Max(a,b); public static float Clamp(float v,float a,float b)=>Math.Clamp(v,a,b); public static int Clamp(int v,int a,int b)=>Math.Clamp(v,a,b); public static int RoundToInt(float v)=>(int)MathF.Round(v); }
static class AtmosphereColorUtility { public const float StandardPressurePascals=101325f; }
static class VacuumEnvironment { public const float AmbientOxygenPercent=0f; public static bool IsVacuumMap(Map m)=>false; }
static class LocalAtmosphereSettings { public const float DefaultOxygenPercent=21f; }
static class Prefs { public static bool DevMode=true; } static class Log { public static int Lines; public static void Message(string s)=>Lines++; }
class Building { public bool Wall; } static class MapObstacleMaskBuilder { public static bool AirCanMoveThrough(Building b)=>b==null || !b.Wall; }
struct IntVec3 { public int x,z; public IntVec3(int x,int z) { this.x=x; this.z=z; } public bool InBounds(Map m)=>x>=0 && z>=0 && x<Map.W && z<Map.W; public Room GetRoom(Map m)=>m.Rooms[z*Map.W+x]; }
class Room { public bool TouchesMapEdge, UsesOutdoorTemperature, ExposedToSpace, IsDoorway; }
class CellIndices { public int NumGridCells=Map.W*Map.W; public int CellToIndex(IntVec3 c)=>c.z*Map.W+c.x; }
class Edifices { public Building[] InnerArray=new Building[Map.W*Map.W]; }
class Roofs { public bool[] On=new bool[Map.W*Map.W]; public object RoofAt(int i)=>On[i] ? this : null; }
class Terrain { public bool exposesToVacuum; } class Terrains { static Terrain t=new(); public Terrain TerrainAt(int i)=>t; }
class Updater { public int Calls; public void TryRebuildDirtyRegionsAndRooms()=>Calls++; }
class Size3 { public int x=Map.W, z=Map.W; } class Temp { public float OutdoorTemp=-5f; }
class Map { public const int W=20; public Size3 Size=new(); public CellIndices cellIndices=new(); public Edifices edificeGrid=new(); public Roofs roofGrid=new(); public Terrains terrainGrid=new(); public Updater regionAndRoomUpdater=new(); public Temp mapTemperature=new(); public Room[] Rooms=new Room[W*W]; }
class Grid<T> { public T[] Read=new T[400], Write=new T[400], Snapshot=new T[400]; }
class Relief { public List<string> Armed=new(); public void ArmExplosion(string name)=>Armed.Add(name); }
partial class LocalAtmosphereEngine {
 public int Size=400; public float AmbientSurfacePressurePa=100000f; public float[] ObstacleMask=Enumerable.Repeat(1f,400).ToArray(), StoredPressurePa=new float[400], oxygenResidual=new float[400];
 public Grid<float> Temperature=new(), Moisture=new(), VelocityX=new(), VelocityZ=new(); public Grid<byte> Oxygen=new(); public Relief RecoveryJetRelief=new();
 float[] EnsureStoredPressure()=>StoredPressurePa; static float ClampTemperature(float t)=>t;
}
class State { public bool Active; }
partial class Owner {
 public Map map=new(); public LocalAtmosphereEngine engine=new(); readonly object engineLock=new(); public State recovery; public object simulationTask, boundedDuctCycle; public bool masksDirty;
 float ComputeAmbientSurfacePressure()=>90000f;
 readonly List<KeyValuePair<List<IntVec3>,ShipAir>> pendingShipAir=new(); public int Waiting=>pendingShipAir.Count;
 public void Land(List<IntVec3> cells,ShipAir air)=>SeedShipAir(cells,air); public void Boundary()=>SeedRecoveryShipAir(); public void Masks()=>ApplyPendingShipAir();
 // A cabin of 3x3 at (5,5) with walls around it, an open deck at x 9 to 10, and the same hull cells for both.
 public List<IntVec3> Hull() {
  var cells=new List<IntVec3>(); var cabin=new Room(); var outside=new Room{TouchesMapEdge=true}; Array.Fill(map.Rooms,outside);
  for(int z=4;z<=8;z++) for(int x=4;x<=10;x++) {
   int i=z*Map.W+x; cells.Add(new IntVec3(x,z)); if(x>8) continue; map.roofGrid.On[i]=true;
   if(x==4 || x==8 || z==4 || z==8) { map.edificeGrid.InnerArray[i]=new Building{Wall=true}; engine.ObstacleMask[i]=0f; map.Rooms[i]=null; } else map.Rooms[i]=cabin;
  }
  return cells;
 }
}
class Program {
 static void Check(bool ok,string what) { if(!ok) throw new Exception(what); }
 static int At(int x,int z)=>z*Map.W+x;
 static Owner New(out List<IntVec3> hull,bool running=true) { var o=new Owner(); hull=o.Hull(); if(running) o.recovery=new State(); Array.Fill(o.engine.StoredPressurePa,7f); Array.Fill(o.engine.oxygenResidual,.5f); return o; }
 static ShipAir Air()=>new ShipAir{PressurePa=60000f,Celsius=40f,Vapor=.01f,Oxygen=17.6f};
 static void Landed(Owner o,float ambient,string what) {
  var e=o.engine; float want=(60000f-ambient)/2f; int cabin=At(6,6), deck=At(9,6), wall=At(4,6), away=At(15,15);
  Check(Math.Abs(e.StoredPressurePa[cabin]-want)<.1f && e.Temperature.Read[cabin]==40f && e.Moisture.Snapshot[cabin]==.01f && e.Oxygen.Write[cabin]==18 && e.oxygenResidual[cabin]==0f,what+" cabin");
  Check(e.StoredPressurePa[deck]==0f && e.Temperature.Read[deck]==-5f && e.Oxygen.Read[deck]==21,what+" open deck");
  Check(e.StoredPressurePa[wall]==7f && e.Oxygen.Read[wall]==0 && e.StoredPressurePa[away]==7f && e.AmbientSurfacePressurePa==ambient,what+" wall and other cells");
 }
 static void Refused(Owner o,string what) { bool no=false; try { o.Boundary(); } catch(InvalidOperationException) { no=true; } Check(no && o.Waiting==1 && o.engine.StoredPressurePa[At(6,6)]==7f,what); }
 static void Main() {
  // Recovery: nothing moves at the landing, nor when the masks are rebuilt, and only once at the boundary.
  var o=New(out var hull); o.Boundary(); Check(o.engine.RecoveryJetRelief.Armed.Count==0,"no ship");
  o.recovery.Active=true; o.Land(hull,Air()); o.Masks(); Check(o.Waiting==1 && o.engine.StoredPressurePa[At(6,6)]==7f,"hull air waits");
  Refused(o,"running cut"); o.recovery.Active=false; o.simulationTask=o; Refused(o,"running worker"); o.simulationTask=null;
  o.boundedDuctCycle=o; Refused(o,"uncollected cycle"); o.boundedDuctCycle=null; o.masksDirty=true; Refused(o,"old masks"); o.masksDirty=false;
  o.Boundary(); Landed(o,100000f,"Recovery"); Check(o.Waiting==0 && o.engine.RecoveryJetRelief.Armed.SequenceEqual(new[]{"gravship landing"}),"relief");
  o.engine.StoredPressurePa[At(6,6)]=1f; o.Boundary(); o.Masks(); Check(o.engine.StoredPressurePa[At(6,6)]==1f && o.engine.RecoveryJetRelief.Armed.Count==1,"seeded once");

  // A ship without measured air lands with ordinary air, and two ships can wait.
  o=New(out hull); o.Land(hull.Where(c=>c.x<6).ToList(),null); o.Land(hull.Where(c=>c.x>=6).ToList(),Air()); o.Boundary();
  Check(o.Waiting==0 && o.engine.Temperature.Read[At(5,6)]==20f && o.engine.Temperature.Read[At(6,6)]==40f,"two ships");

  // Legacy seeds at once. A new map waits for its field, and a handoff pays what still waits.
  o=New(out hull,false); o.Land(hull,Air()); Landed(o,90000f,"Legacy"); Check(o.Waiting==0 && o.engine.RecoveryJetRelief.Armed.Count==0,"Legacy has no relief");
  o=New(out hull,false); var field=o.engine; o.engine=null; o.Land(hull,Air()); o.Masks(); Check(o.Waiting==1,"no field yet"); o.engine=field; o.Masks(); Landed(o,90000f,"new map");
  o=New(out hull); o.Land(hull,Air()); o.recovery=null; o.Masks(); Landed(o,90000f,"handoff"); Check(o.Waiting==0,"handoff pays once");
  Console.WriteLine("PASS gravship hull air at the boundary, once, by cell, and in Legacy");
 }
}
"""

if __name__ == "__main__":
    owner = (AO / "RimWorld/AtmosphereMapComponent.Vacuum.cs").read_text(encoding="utf-8-sig")
    engine = (AO / "Simulation/LocalAtmosphereEngine.Compressible.cs").read_text(encoding="utf-8-sig")
    start = owner.index("internal const float ShipLandingPressureRelax")
    source = "\n".join((
        "using System; using System.Collections.Generic; using System.Linq;",
        block(owner, "internal sealed class ShipAir"),
        "partial class LocalAtmosphereEngine {", block(engine, "internal void SeedCellAir("), "}",
        "partial class Owner {", owner[start:owner.index(";", start) + 1],
        *(block(owner, name) for name in ("private static bool SealedRoom(", "private byte[] AirComponentState(", "internal void SeedShipAir(",
                                          "private void SeedShipAirNow(", "private void ApplyPendingShipAir(", "private void SeedRecoveryShipAir(")), "}"))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "ShipAir.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
  <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><DefineConstants>RW17</DefineConstants>
</PropertyGroup></Project>""", encoding="utf8")
        (p / "Production.cs").write_text("#define RW17\n" + source, encoding="utf8")
        (p / "Program.cs").write_text("using System; using System.Collections.Generic; using System.Linq;\n" + CASES, encoding="utf8")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", tmp], check=True)
