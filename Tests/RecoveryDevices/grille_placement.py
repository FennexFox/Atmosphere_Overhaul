from pathlib import Path
import subprocess
import tempfile
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.UnsupportedDevices.cs"

STUB = r"""
using System;
using System.Collections.Generic;

using Verse;
using RimWorld;
using AtmosphereOverhaul.RimWorld;
using AtmosphereOverhaul.Patches;
using AtmosphereOverhaul.Buildings;

namespace Verse {
 public class BuildableDef { public string defName, label; public string LabelCap => label ?? defName; }
 public enum TickerType { Normal }
 public class ThingDef : BuildableDef {
  public BuildableDef entityDefToBuild; public TickerType tickerType;
  public bool HasComp(Type t) => false;
 }
 public struct IntVec3 {
  public int x,z;
  public IntVec3(int x,int z) { this.x=x; this.z=z; }
 }
 public class Thing {
  public ThingDef def; public IntVec3 Position; public Map Map; public bool Spawned=true;
 }
 public enum ThingRequestGroup { Blueprint, BuildingFrame }
 public class Lister {
  public List<Thing> blueprints=new(), frames=new();
  public List<Thing> ThingsInGroup(ThingRequestGroup g) => g==ThingRequestGroup.Blueprint ? blueprints : frames;
 }
 public class Map {
  public IntVec3 Size=new(100,100); public Lister listerThings=new();
  public AtmosphereMapComponent component;
  public T GetComponent<T>() => (T)(object)component;
 }
 public class AcceptanceReport {
  public bool Accepted; public string Reason;
  public AcceptanceReport(string reason) { Accepted=false; Reason=reason; }
  public static implicit operator AcceptanceReport(bool b) => new AcceptanceReport { Accepted=b };
  public AcceptanceReport() {}
 }
 public static class Extensions {
  public static string Translate(this string s, params object[] args) => s + " " + string.Join(",",args);
  public static string Resolve(this string s) => s;
 }
 public static class ModsConfig {
  public static bool OdysseyActive;
  public static bool IsActive(string s) => false;
 }
}
namespace RimWorld {
 public class GenConstruct { public static void CanPlaceBlueprintAt() {} }
}
namespace HarmonyLib {
 [AttributeUsage(AttributeTargets.Class)]
 public class HarmonyPatch : Attribute { public HarmonyPatch(Type t,string s) {} }
}
namespace AtmosphereOverhaul.Buildings {
 public class CompGasPump {}
 public class CompVentGrille { public Thing parent; }
}
namespace AtmosphereOverhaul.Simulation {
 public class GuardedPortBlock { public const int MaxPorts=128; }
 public class AffineCycleAdmission { public enum MapKind { GeneralDuct } }
}
namespace AtmosphereOverhaul.RimWorld {
 public static class AtmosphereOverhaulSettings { public static bool DuctRecovery=true; }
 public sealed partial class AtmosphereMapComponent {
  public Map map; public object recovery, recoveryReentry;
  public class Request { public AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind Kind; }
  public Request requestedRecovery;
  public bool recoveryLoadPending;
  public AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind boundedMapKind;
  public List<CompVentGrille> ductGrilles=new();
  public bool LegacyPending => PendingUnsupportedConstruction() != null;
 }
}
class Program {
 static void Check(bool b,string msg) { if(!b) throw new Exception(msg); }
 static ThingDef floor=new(){defName="AO_FloorVentGrille"}, wall=new(){defName="AO_WallVentGrille"},
  cowl=new(){defName="AO_RoofVentCowl"};
 static Thing Pending(Map m,ThingDef d,int x=2,int z=2) {
  return new Thing { def=new ThingDef { entityDefToBuild=d }, Position=new(x,z),Map=m };
 }
 static bool Place(Map m,ThingDef d,int x=2,int z=2,Thing ignore=null,Thing thing=null) {
  AcceptanceReport r=true;
  RecoveryUnsupportedPlacementPatch.Postfix(ref r,d,new IntVec3(x,z),m,ignore,thing);
  return r.Accepted;
 }
 static void Main() {
  var m=new Map(); var c=new AtmosphereMapComponent { map=m }; m.component=c;
  Check(Place(m,floor,0,0),"Legacy edge placement");
  c.recovery=new object();
  Check(!Place(m,floor,0,2) && !Place(m,wall,2,99),"edge rejected");
  Check(!Place(m,cowl,0,2) && Place(m,cowl),"cowl follows the grille edge rule");
  Check(Place(m,floor),"empty interior");
  m.listerThings.frames.Add(Pending(m,wall,0,2));
  Check(c.LegacyPending,"activation detects pending edge frame");
  m.listerThings.frames.Clear();
  for(int i=0;i<200;i++) c.ductGrilles.Add(new CompVentGrille {parent=new Thing { def=floor, Map=m, Position=new(2,2) }});
  for(int i=0;i<40;i++) m.listerThings.blueprints.Add(Pending(m,wall));
  Check(Place(m,floor) && Place(m,wall) && Place(m,cowl),"no grille count limit");
  Check(!c.LegacyPending,"pending grilles above the size handoff do not block activation");
  var edge=Pending(m,floor,0,2); m.listerThings.frames.Add(edge);
  Check(!Place(m,floor),"pending edge frame refuses further grilles");
  Check(Place(m,floor,2,2,edge),"revalidate ignored edge frame");
  Check(Place(m,floor,2,2,null,edge),"revalidate current edge frame");
  Check(!Place(m,wall,2,2,Pending(m,wall)),"unrelated ignore cannot exempt");
  Check(c.LegacyPending,"activation detects pending edge frame");
  m.listerThings.frames.Clear();
  c.recovery=null;
  Check(Place(m,wall,0,0),"Legacy unaffected at the edge");
  c.recoveryLoadPending=true;
  Check(!Place(m,wall,0,2),"restore protects the edge");
  c.recoveryLoadPending=false;
  c.requestedRecovery=new();
  Check(!Place(m,floor,0,2),"requested Recovery protects the edge");
  c.requestedRecovery=null;
  c.recoveryReentry="disabled";
  AtmosphereOverhaulSettings.DuctRecovery=false;
  Check(Place(m,wall,0,2) && Place(m,floor,0,2),"disabled Legacy retained placement restrictions");
  m.listerThings.frames.Add(edge);
  Check(c.LegacyPending,"activation still checks edge construction");
  m.listerThings.frames.Clear();
  c.recovery=new object();
  Check(!Place(m,wall,0,2),"disable must wait for active drain");
  c.recovery=null;
  c.recoveryLoadPending=true;
  Check(!Place(m,floor,0,2),"disable must wait for restoration");
  c.recoveryLoadPending=false;
  AtmosphereOverhaulSettings.DuctRecovery=true;
  Check(!Place(m,wall,0,2),"re-enabled Recovery lost its re-entry guard");
  m.listerThings.frames.Clear();
  m.listerThings.blueprints.Clear();
  Check(Place(m,wall) && !Place(m,floor,0,2),"temporary Legacy lost edge guard");
  AtmosphereOverhaulSettings.DuctRecovery=false;
  Check(Place(m,floor,0,2),"disabled Legacy retained edge restriction");
  Console.WriteLine("PASS grille placement and pending construction");
 }
}
"""

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "Placement.csproj").write_text(f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <DefineConstants>RW17</DefineConstants>
  </PropertyGroup>
  <ItemGroup>
    <Compile Include="{escape(str(SOURCE))}" Link="Production.cs" />
  </ItemGroup>
</Project>""", encoding="utf8")
        (p / "Program.cs").write_text(STUB, encoding="utf8")
        subprocess.run(["dotnet", "run", "--project", tmp], check=True)
