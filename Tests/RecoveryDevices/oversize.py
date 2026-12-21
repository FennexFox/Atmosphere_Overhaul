"""Check that a duct map above the Recovery limits goes to Legacy with its waiting cuts and edit."""
from pathlib import Path
import subprocess
import tempfile

from ventilation_shaft import AO, block

CASES = r"""
static class Log { public static string Last; public static void Message(string s)=>Last=s; }
static class Messages { public static int Sent; public static void Message(object s,object type,bool historical)=>Sent++; }
static class MessageTypeDefOf { public static object NeutralEvent; }
static class Text { public static string Translate(this string s,params object[] a)=>s; public static string Resolve(this string s)=>s; public static object Named(this string s,string n)=>s; }
static class AtmosphereOverhaulSettings { public static bool DuctRecovery=true; public const int SimulationIntervalTicks=6; }
enum LoadSaveMode { Saving, LoadingVars, PostLoadInit }
static class Scribe { public static LoadSaveMode mode; }
static class Scribe_Values {
 public static Dictionary<string,int> Fields=new();
 public static void Look(ref int value,string key,int defaultValue) {
  if(Scribe.mode==LoadSaveMode.Saving) {
   if(value!=defaultValue) Fields[key]=value;
  } else if(Scribe.mode==LoadSaveMode.LoadingVars) value=Fields.GetValueOrDefault(key,defaultValue);
 }
}
static class AtmosphereInterface { public static bool RecoveryListeners=false; }
static class GuardedPortBlock { public const int MaxPorts=16; }
static class AffineCycleAdmission { public enum MapKind { Off, GeneralDuct } }
static class MapObstacleMaskBuilder { public static float[] Live={1f,0f}; public static float[] PreviewRecoveryMask(Map m)=>Live; }
class Map { public int uniqueID=3; }
class Ledger { public bool CanPreviewGeneral=true; public string OwedSummary()=>"none"; }
class Gas { public object PendingGasTask, Ducts; public bool HasPendingDuctGas; public float[] Mask; public void DepositHandoffDeliveries(Ledger l,float[] mask)=>Mask=mask; }
class Engine { public float[] ObstacleMask={1f,1f}; }
class Recovery { public bool Active; public Queue<int> Inputs=new(), Environment=new(); public int Committed=600; }
partial class Owner {
 const int PartialInterval=6; public int CurrentGameTick=606; public Map map=new(); public Engine engine=new(); public Gas gasManager=new(); readonly object engineLock=new();
 public Recovery recovery=new(); public Ledger boundedDeliveryLedger=new(); public object admittingSample, simulationTask, patchSimulationTask, boundedWindInputs, boundedDuctCycle, ventHistory=new(), boundedMapGraph=new(), boundedGasGrid, boundedCloseGrilleId;
 public AffineCycleAdmission.MapKind boundedMapKind=AffineCycleAdmission.MapKind.GeneralDuct;
 public bool boundedLaunchActive, ductTopologyDirty, masksDirty, recoveryDeviceDirty, recoveryBlast, explosionSimulationRequested;
 bool recoveryConnectionDirty=>recoveryDeviceDirty || recoveryPipeCells.Count!=0; public HashSet<int> recoveryPipeCells=new();
 public int lastSynchronizedSimulationTick=600, lastSimulationLaunchTick=600, lastCompletedSimulationElapsedGameTicks=6, recoveryDirtyTick=606;
 public List<int> ductGrilles=new(), ductNodes=new(), ductFans=new(), vortexSources=new(), beamSources=new();
 public string recoveryFallback, recoveryReentry; int recoveryFallbackTick=-1, recoveryFallbackCommitted=-1, recoveryFallbackProgressTick=-1, recoveryQuietSince, recoveryBehindHandoffs;
 bool recoveryLoadPending=false, ExternalAirMovers=false, RecoverySpeedAbove1x=false; string UnsupportedInputCause()=>null;
 const string RecoveryDisabledCause="off", RecoverySpeedCause="speed", RecoveryBehindCause="behind"; const int RecoveryHandoffTicks=600;
 bool RecoveryFallbackEligible=>recovery!=null && boundedMapKind==AffineCycleAdmission.MapKind.GeneralDuct;
 public int Returned, ShipAir; void ReturnRecoveryInputs() { Returned+=recovery.Inputs.Count; recovery.Inputs.Clear(); recovery.Environment.Clear(); }
 public string recoverySupportCause; public List<string> SummaryHandoffs=new(); void NoteSummaryHandoff(string cause)=>SummaryHandoffs.Add(cause); void NoteRecoveryHandoff(string cause)=>Messages.Message(cause,null,false);
 void ApplyPendingShipAir() { if(recovery!=null) throw new Exception("ship air before the release"); ShipAir++; }
 public int Rebuilt; void RefreshCachedMapDataUnsafe() { if(recovery!=null || ShipAir!=0) throw new Exception("mask out of order"); masksDirty=false; Rebuilt++; }
 public bool Over=>RecoveryOversize; public string Cause()=>RecoveryForcingCause(); public void Note()=>NoteArrivedForcing(); public bool Release(int tick)=>TryReleaseRecovery(tick);
 public void ExposeAnchor(LoadSaveMode mode) { Scribe.mode=mode; ExposeOversizeLegacyAnchor(); }
 public int LaunchLegacy(int tick) {
  lastSimulationLaunchTick=tick;
  int elapsed=LegacyElapsed();
  lastSynchronizedSimulationTick=tick;
  return elapsed;
 }
}
class Program {
 static void Check(bool ok,string what) { if(!ok) throw new Exception(what); }
 static Owner New(int grilles,int queued=2) { var o=new Owner{masksDirty=true,recoveryDeviceDirty=true}; for(int i=0;i<grilles;i++) o.ductGrilles.Add(i); for(int i=0;i<queued;i++) { o.recovery.Inputs.Enqueue(i); o.recovery.Environment.Enqueue(i); } return o; }
 static void Main() {
  // 16 is allowed. Its edit stays with Recovery, and an ordinary handoff still waits for the queue and the edit.
  var o=New(16); o.Note(); Check(!o.Over && o.recoveryFallback==null && !o.Release(606),"16 grilles");
  o.recoveryFallback="speed"; Check(!o.Release(606) && o.Returned==0,"ordinary handoff waits"); o.recovery.Inputs.Clear(); o.recovery.Environment.Clear(); Check(!o.Release(606),"ordinary edit waits");
  o.masksDirty=o.recoveryDeviceDirty=false; Check(o.Release(606) && !o.masksDirty && o.gasManager.Mask==o.engine.ObstacleMask,"ordinary handoff");

  // 17 waits only for a running cut and its gas.
  o=New(17); o.Note(); Check(o.Over && o.recoveryFallback=="more than 16 grilles and cowls","cause");
  foreach(var (set,clear) in new (Action,Action)[] { (()=>o.recovery.Active=true,()=>o.recovery.Active=false), (()=>o.simulationTask=o,()=>o.simulationTask=null),
    (()=>o.gasManager.PendingGasTask=o,()=>o.gasManager.PendingGasTask=null), (()=>o.gasManager.HasPendingDuctGas=true,()=>o.gasManager.HasPendingDuctGas=false), (()=>o.boundedDuctCycle=o,()=>o.boundedDuctCycle=null) }) {
   set(); Check(!o.Release(606) && o.Returned==0 && o.recovery.Inputs.Count==2,"running work"); clear();
  }
  o.recoveryBlast=true; Check(o.Release(606) && o.recovery==null && o.Returned==2 && o.ShipAir==1,"released with the queue");
  Check(!o.masksDirty && o.Rebuilt==1 && o.ductTopologyDirty && !o.recoveryDeviceDirty && o.ventHistory==null && o.explosionSimulationRequested && o.lastSynchronizedSimulationTick==600,"Legacy takes the edit and the span");
  Check(o.gasManager.Mask==MapObstacleMaskBuilder.Live && Log.Last.Contains("cuts returned 2"),"gas goes by the new walls");
  Check(o.Cause()=="more than 16 grilles and cowls","no return to Recovery"); o.ductGrilles.RemoveAt(0); Check(o.Cause()==null,"may return");

  // Serialize the handoff clock before Legacy launches, using the production Scribe field.
  o.ExposeAnchor(LoadSaveMode.Saving);
  var saved=Scribe_Values.Fields;
  Check(saved.Count==1 && saved["aoOversizeLegacyAnchor"]==600,"saved committed anchor");
  Owner Restore(int tick) {
   var loaded=new Owner{recovery=null, recoveryReentry=o.recoveryReentry, CurrentGameTick=tick,
    lastSynchronizedSimulationTick=-1, lastSimulationLaunchTick=-1};
   loaded.ExposeAnchor(LoadSaveMode.LoadingVars);
   loaded.ExposeAnchor(LoadSaveMode.PostLoadInit);
   return loaded;
  }
  var resumed=Restore(606);
  Scribe_Values.Fields=new();
  resumed.ExposeAnchor(LoadSaveMode.Saving);
  Check(Scribe_Values.Fields["aoOversizeLegacyAnchor"]==600,"resave before first Legacy launch");
  Check(o.LaunchLegacy(618)==18 && resumed.LaunchLegacy(618)==18,"same first Legacy span after reload");
  Scribe_Values.Fields=new();
  resumed.ExposeAnchor(LoadSaveMode.Saving);
  Check(Scribe_Values.Fields.Count==0 && resumed.LaunchLegacy(630)==12,"first-launch anchor consumed");
  Check(Restore(606).LaunchLegacy(618)==6,"older save uses configured interval");
  Scribe_Values.Fields=saved;
  Check(Restore(599).LaunchLegacy(618)==6,"future anchor ignored");

  // A save in the tick of the last cut. An ordinary handoff waits one tick.
  o=New(17); o.Note(); Check(o.Release(600),"same tick"); o=New(3,0); o.masksDirty=o.recoveryDeviceDirty=false; o.recoveryFallback="speed"; Check(!o.Release(600) && o.Release(601),"ordinary boundary");
  foreach(var list in new Func<Owner,List<int>>[] { x=>x.ductNodes, x=>x.ductFans }) { o=New(2); list(o).AddRange(Enumerable.Range(0,1024)); Check(!o.Over,"1024"); list(o).Add(0); Check(o.Over,"1025"); }
  // An edit above the solver budget goes the same way, and its cause ends with the handoff.
  o=New(3); o.recoverySupportCause="duct rooms above the solver budget"; o.Note();
  Check(o.Over && o.recoveryFallback=="duct rooms above the solver budget","budget cause");
  Check(o.Release(606) && o.recovery==null && o.Returned==2 && o.recoverySupportCause==null && o.SummaryHandoffs.Contains("duct rooms above the solver budget"),"budget released with the queue");
  Console.WriteLine("PASS a duct map above the limits goes to Legacy with its queue and edit");
 }
}
"""


def order(text, *marks):
    at = 0
    for mark in marks:
        at = text.index(mark, at) + len(mark)


if __name__ == "__main__":
    world = AO / "RimWorld"
    def read(name):
        return (world / f"AtmosphereMapComponent.{name}.cs").read_text(encoding="utf-8-sig")
    fallback = read("RecoveryFallback")
    # Nothing stages or runs this edit in Recovery: not the tick, the collection or a save.
    order(read("Lifecycle"), "TryReleaseRecovery(currentTick);", "if (RecoveryOversize) return;", "ReconcileRecoveryEdits();", "SeedRecoveryShipAir();")
    order(block(read("RecoverySave"), "private void SettleRecoveryForSave()"), "SettleBoundedSaveWorkers(", "if (RecoveryOversize)",
          "TryReleaseRecovery(CurrentGameTick)", "return;", "ReconcileRecoveryEdits();")
    order(read("RecoveryVent"), "!(collecting && RecoveryOversize)", "PreflightCollectingConnectionEdit(preview)")
    start = fallback.index("private string DuctSizeCause()")
    admission = read("AffineAdmission")
    elapsed = admission[admission.index("int synchronizationTick = lastSimulationLaunchTick;"):admission.index("            var recoverySample = LaunchSample;")]
    source = "\n".join((
        "using System; using System.Collections.Generic; using System.Linq;", "partial class Owner {",
        fallback[start:fallback.index("// A worker adds the gas", start)],
        next(line for line in fallback.splitlines() if "private int oversizeLegacyAnchor" in line),
        "private int LegacyElapsed() {", elapsed.replace("#if RW17", "").replace("#endif", ""), "return elapsedTicksForCycle; }",
        *(block(fallback, name) for name in ("private string RecoveryForcingCause()", "private void NoteRecoveryFallback(",
                                             "private void NoteArrivedForcing()", "private bool TryReleaseRecovery(",
                                             "private void ExposeOversizeLegacyAnchor()")), "}"))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "Oversize.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
  <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><NoWarn>CS0649;CS0414</NoWarn>
</PropertyGroup></Project>""", encoding="utf8")
        (p / "Production.cs").write_text(source, encoding="utf8")
        (p / "Program.cs").write_text("using System; using System.Collections.Generic; using System.Linq;\n" + CASES, encoding="utf8")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", tmp], check=True)
