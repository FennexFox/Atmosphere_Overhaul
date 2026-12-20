"""Run the production jet rates and the per-cut jet capture on detached fields."""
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
partial class LocalAtmosphereEngine {
 // One wall column at x=20 and a closed ring around a box make up to three rooms.
 public const int W=48, Size=W*W;
 public float[] FaceOpenX=new float[Size], FaceOpenZ=new float[Size], Alpha=new float[Size], Beta=new float[Size];
 public bool[] Open=new bool[Size];
 float nozzleAmbientPa=101325f, nozzlePaPerUnit=12f;
 int[] enclosureOf=new int[Size], enclosureCells; List<int> enclosureStart=new(){0}, enclosureCount=new(){0},
  enclosureBoundaryStart=new(){0,0,0,0,0}, enclosureBoundaryCount=new(){0,0,0,0,0};
 int[] boundaryFace=new int[0]; bool[] boundaryAxisX=new bool[0];
 void EnsureEnclosures() {}
 static void RequireJet(bool ok,string why) { if(!ok) throw new Exception(why); }
 static bool IsFiniteNumber(double v)=>double.IsFinite(v);

 public LocalAtmosphereEngine(Func<int,int,int> room,bool sky) {
  var cells=new List<int>(); int rooms=0;
  for(int i=0;i<Size;i++) { int x=i%W,z=i/W; int r=x==0||z==0||x==W-1||z==W-1?-1:room(x,z); Open[i]=r>=0; enclosureOf[i]=Math.Max(0,r); rooms=Math.Max(rooms,r); }
  for(int r=1;r<=rooms;r++) { enclosureStart.Add(cells.Count); for(int i=0;i<Size;i++) if(enclosureOf[i]==r) cells.Add(i); enclosureCount.Add(cells.Count-enclosureStart[r]); }
  enclosureCells=cells.ToArray();
  for(int i=0;i<Size;i++) if(Open[i]) { Alpha[i]=3e-4f; if(enclosureOf[i]==0 && sky) Beta[i]=1e-3f;
   if(Open[i+1]) FaceOpenX[i]=1f; if(Open[i+W]) FaceOpenZ[i]=1f; }
 }
 // Conjugate gradients on the same five-point operator the window solves.
 public float[] Solve(float[] rhs) {
  double[] x=new double[Size], r=rhs.Select(v=>(double)v).ToArray(), d=(double[])r.Clone(), ad=new double[Size];
  double rr=r.Sum(v=>v*v), stop=rr*1e-24;
  for(int n=0;n<6000 && rr>stop && rr>0;n++) {
   for(int i=0;i<Size;i++) if(Open[i]) ad[i]=(FaceOpenX[i]+FaceOpenX[i-1]+FaceOpenZ[i]+FaceOpenZ[i-W]+Alpha[i]+Beta[i])*d[i]
     -FaceOpenX[i]*d[i+1]-FaceOpenX[i-1]*d[i-1]-FaceOpenZ[i]*d[i+W]-FaceOpenZ[i-W]*d[i-W];
   double s=0; for(int i=0;i<Size;i++) s+=d[i]*ad[i];
   double a=rr/s, next=0; for(int i=0;i<Size;i++) { x[i]+=a*d[i]; r[i]-=a*ad[i]; next+=r[i]*r[i]; }
   for(int i=0;i<Size;i++) d[i]=r[i]+next/rr*d[i]; rr=next;
  }
  return x.Select(v=>(float)v).ToArray();
 }
 public NozzlePump[] Jet(int x,int z,int dir,float volumes,int length=13) {
  var cells=new List<int>(); var weights=new List<float>();
  for(int dz=-3;dz<=3;dz++) for(int dx=-3;dx<=3;dx++) { int d=Math.Abs(dx)+Math.Abs(dz), i=(z+dz)*W+x+dx;
   if(d<=3 && Open[i] && enclosureOf[i]==enclosureOf[z*W+x]) { cells.Add(i); weights.Add(4-d); } }
  float sum=weights.Sum(); var w=weights.Select(v=>v/sum).ToArray();
  var pumps=new List<NozzlePump>(); int count=3*length;
  for(int k=0;k<length;k++) for(int s=-1;s<=1;s++) { float q=volumes/.4f/count;
   pumps.Add(new NozzlePump{Inlet=z*W+x,Outlet=(z+s)*W+x+dir*(4+k),Requested=q,Head=152000f/12f,SweptPerPa=q/101325f,InletCells=cells.ToArray(),InletWeights=w}); }
  return pumps.ToArray();
 }
 // Seven windows, as in the bounded solve. Returns the worst distance of a
 // rate from the jet law at the pressure that rate produced.
 public double Run(string name,NozzlePump[] pumps) {
  var zero=new float[Size]; float[] p=zero, rates=null, rhs=null; var groups=BuildJetGroups(pumps,Alpha,Beta);
  for(int n=0;n<7;n++) { rates=ProposeGeneralJetRates(pumps,groups,rates,p); rhs=JetSourceRhs(zero,pumps,rates); p=Solve(rhs); }
  double supplied=rates.Sum(v=>(double)v), net=rhs.Sum(v=>(double)v), worst=0;
  if(!(supplied>0) || Math.Abs(net)>1e-4*supplied) throw new Exception(name+": unbalanced jet "+net);
  for(int j=0;j<pumps.Length;j++) { var q=pumps[j]; double a=0; for(int i=0;i<q.InletCells.Length;i++) a+=(double)q.InletWeights[i]*p[q.InletCells[i]];
   if(rates[j]<0 || rates[j]>q.Requested) throw new Exception(name+": rate range");
   worst=Math.Max(worst,Math.Abs(JetRateLaw(q,a,p[q.Outlet])-rates[j])/q.Requested); }
  Console.WriteLine($"{name}: accepted {supplied/pumps.Sum(v=>(double)v.Requested):P1}, peak {p.Max(v=>Math.Abs(v))*12:0} Pa, law defect {worst:E1}");
  return worst;
 }
}
record struct IntVec3(int x,int z) {
 public static IntVec3 operator+(IntVec3 a,IntVec3 b)=>new(a.x+b.x,a.z+b.z); public static IntVec3 operator-(IntVec3 a,IntVec3 b)=>new(a.x-b.x,a.z-b.z);
 public bool InBounds(Map m)=>x>=0&&z>=0&&x<50&&z<50;
}
class Map { public IntVec3 Size=new(50,50); public int uniqueID=1; }
class Thing { public IntVec3 Position; public bool Spawned=true, Destroyed; public Map Map; }
class CompPairedJet { public Thing parent; }
record struct AtmosphereAirMoverSettings(float CubicMetresPerTick,bool ConditionExhaust,float Heat);
record struct AtmosphereAirMoverHandle(int Map,int Id);
class RegisteredAirMover { public int Id,LastTick; public Thing Owner; public string Key; public IntVec3 InletOffset,OutletOffset; public AtmosphereAirMoverSettings Settings; public double ValidUntilTick; }
class AirMoverStep { public int Inlet,Outlet; public float ElapsedTicks; public AtmosphereAirMoverSettings Settings; public bool Jet; }
partial class Owner {
 public Map map=new(); public int CurrentGameTick, nextAirMoverId=1;
 public List<RegisteredAirMover> airMovers=new(); public List<AirMoverStep> pendingAirMovers=new(); public HashSet<CompPairedJet> installedJets=new();
 public AirMoverStep[] Capture(int tick)=>CaptureJets(tick);
 public bool External=>ExternalAirMovers;
}
class Program {
 static void Check(bool ok,string what) { if(!ok) throw new Exception(what); }
 static void Main() {
  // 100 cell-volumes in 6 ticks is the full power of the built jet, rounded up.
  Func<int,int,int> outdoors=(x,z)=>0, hall=(x,z)=>1, split=(x,z)=>x==20?-1:x<20?1:2,
   closet=(x,z)=>x==20||x<20&&(x<13||z<21||z>27)?-1:x<20?1:0;
  var e=new LocalAtmosphereEngine(outdoors,true); Check(e.Run("open air",e.Jet(17,24,1,100))<1e-5,"open air rates");
  var both=e.Jet(10,12,1,100).Concat(e.Jet(38,36,-1,100)).ToArray(); Check(e.Run("two jets, open air",both)<1e-5,"two jet rates");
  e=new LocalAtmosphereEngine(hall,false); Check(e.Run("one roofed hall",e.Jet(17,24,1,100))<1e-5,"hall rates");
  e=new LocalAtmosphereEngine(split,false); Check(e.Run("room to room",e.Jet(17,24,1,100))<1e-4,"room to room rates");
  var three=e.Jet(17,10,1,100).Concat(e.Jet(17,24,1,100)).Concat(e.Jet(17,38,1,100)).ToArray();
  Check(e.Run("three jets, room to room",three)<1e-4,"crowded room rates");
  e=new LocalAtmosphereEngine(closet,false); Check(e.Run("49-cell closet to open air",e.Jet(17,24,1,100))<1e-4,"closet rates");

  // Capture: every game tick of a jet reaches exactly one cut.
  var o=new Owner(); var jet=new CompPairedJet{parent=new Thing{Position=new(10,10),Map=o.map}}; var second=new CompPairedJet{parent=new Thing{Position=new(30,10),Map=o.map}};
  o.installedJets.Add(jet); o.installedJets.Add(second);
  var cold=new AtmosphereAirMoverSettings(2.5f,true,500f); var warm=cold with{Heat=501f};
  void Tick(int t,AtmosphereAirMoverSettings s,params CompPairedJet[] running) { o.CurrentGameTick=t;
   foreach(var j in running) for(int k=0;k<2;k++) o.RegisterAirMover(j.parent,"jet:"+k,j.parent.Position+new IntVec3(0,-2),j.parent.Position+new IntVec3(0,2+k),s,1f); }
  float Ticks(AirMoverStep[] steps,int inlet)=>steps.Where(s=>s.Inlet==inlet).Sum(s=>s.ElapsedTicks);
  int a=8*50+10,b=8*50+30;
  for(int t=0;t<6;t++) Tick(t,cold,jet);
  var cut=o.Capture(6); Check(cut.Length==2 && Ticks(cut,a)==12f && o.pendingAirMovers.Count==0 && !o.External,"one full cut");
  for(int t=6;t<12;t++) Tick(t,t<9?cold:warm,jet,second);
  cut=o.Capture(12); Check(Ticks(cut,a)==12f && Ticks(cut,b)==12f && cut.Where(s=>s.Inlet==a&&s.Settings==warm).Sum(s=>s.ElapsedTicks)==6f,"changed exhaust and a second jet");
  Tick(12,warm,jet,second); Tick(13,warm,second);
  cut=o.Capture(18); Check(Ticks(cut,a)==2f && Ticks(cut,b)==4f,"a jet that stops inside a cut");
  Check(o.Capture(24).Length==0 && o.airMovers.Count==0,"stopped jets leave nothing behind");
  // Another mod's mover is never taken into a cut.
  var other=new Thing{Position=new(20,20),Map=o.map}; o.CurrentGameTick=24; o.RegisterAirMover(other,"x",new(20,18),new(20,22),cold,-1f); Tick(24,cold,jet);
  Check(o.External,"external mover"); cut=o.Capture(30); Check(Ticks(cut,a)==2f && cut.All(s=>s.Inlet==a) && o.airMovers.Count(m=>m.Owner==other)==1,"external mover stays");
  o.airMovers.Clear(); o.pendingAirMovers.Add(new AirMoverStep{Settings=cold,Jet=true}); Check(!o.External,"captured jet step"); o.pendingAirMovers.Add(new AirMoverStep()); Check(o.External,"captured external step");
  // A step keeps its origin after its mover is gone, whatever its exhaust settings.
  foreach(var (owner,foreign) in new[]{(jet.parent,false),(other,true)}) {
   o.airMovers.Clear(); o.pendingAirMovers.Clear(); o.CurrentGameTick=40;
   var handle=o.RegisterAirMover(owner,"y",owner.Position+new IntVec3(0,-2),owner.Position+new IntVec3(0,2),cold,-1f); o.CurrentGameTick=42;
   Check(o.UnregisterAirMover(owner,handle.Id) && o.airMovers.Count==0 && o.pendingAirMovers.Count==1 && o.External==foreign,"origin of an unregistered mover");
  }
  Console.WriteLine("PASS jet rates in open air, shared and small rooms, balance, per-cut capture, stop and external movers");
 }
}
"""

if __name__ == "__main__":
    rates = (AO / "Simulation/LocalAtmosphereEngine.NozzleJetRates.cs").read_text(encoding="utf-8-sig")
    nozzles = (AO / "Simulation/LocalAtmosphereEngine.Nozzles.cs").read_text(encoding="utf-8-sig")
    movers = (AO / "RimWorld/AtmosphereMapComponent.AirMovers.cs").read_text(encoding="utf-8-sig")
    fallback = (AO / "RimWorld/AtmosphereMapComponent.RecoveryFallback.cs").read_text(encoding="utf-8-sig")
    transport = next(p.read_text(encoding="utf-8-sig") for p in sorted(AO.rglob("*.cs"))
                     if "static float ActiveTicks(" in p.read_text(encoding="utf-8-sig"))
    external = fallback[fallback.index("private bool ExternalAirMovers"):fallback.index("// A worker adds the gas")]
    source = "\n".join((
        "using System; using System.Collections.Generic; using System.Linq;",
        "partial class LocalAtmosphereEngine {", block(nozzles, "internal sealed class NozzlePump").replace("internal", "public", 1),
        block(rates, "private double JetRateLaw("), block(rates, "private float[] JetSourceRhs("),
        rates[rates.index("private sealed class JetGroup"):rates.rindex("}", 0, rates.rindex("}"))], "}",
        "static class AirMoverTransport {", block(transport, "static float ActiveTicks("), "}",
        "partial class Owner {", block(movers, "internal AtmosphereAirMoverHandle RegisterAirMover(").replace("internal", "public", 1),
        block(movers, "internal bool UpdateAirMover("), block(movers, "internal bool UnregisterAirMover(").replace("internal", "public", 1), block(movers, "private void CaptureAirMover("),
        block(movers, "private AirMoverStep[] CaptureJets("), external, block(fallback, "private bool OwnedByJet("), "}"))
    source = source.replace("static float ActiveTicks(", "public static float ActiveTicks(").replace("public public", "public")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "Jet.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
  <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><DefineConstants>RW17</DefineConstants>
</PropertyGroup></Project>""", encoding="utf8")
        (p / "Production.cs").write_text(source, encoding="utf8")
        (p / "Program.cs").write_text("using System; using System.Collections.Generic; using System.Linq;\n" + CASES, encoding="utf8")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", tmp], check=True)
