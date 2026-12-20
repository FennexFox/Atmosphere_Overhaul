"""Save and reload explosion inputs that no cut has taken, or that wait for Legacy."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3] / "1.6"
WORLD = ROOT / "Source/AtmosphereOverhaul/RimWorld"


def read(name):
    return (WORLD / f"AtmosphereMapComponent.{name}.cs").read_text(encoding="utf-8-sig")


def section(text, first, after):
    if text.count(first) != 1:
        raise ValueError("Source site changed: " + first)
    start = text.index(first)
    return text[start:text.index(after, start)]


fallback = read("RecoveryFallback")
inputs = read("SourceInputs")
life = read("Lifecycle")

# The map must write the record before the checkpoint and restore it before
# the deferred checkpoint installation.
order = ("ExposeRecoveryFallback();", "ExposeHeldExplosion();", "stockSave?.Write(this);",
         "RefreshCachedMapDataUnsafe();", "RestoreHeldExplosion(recoveryLoadPending);",
         "ScheduleRecoveryLoad();")
at = 0
for call in order:
    at = life.index(call, at) + len(call)

drain = section(inputs, "                // Held explosion inputs wait for the Legacy launch.",
                "\n            }\n        }\n\n        internal int RegisterContinuousSource(")
program = r"""
#define RW17
using System;
using System.Collections.Generic;
using System.Linq;
enum LoadSaveMode { Inactive, Saving, LoadingVars, PostLoadInit }
enum LookMode { Value }
static class Scribe { public static LoadSaveMode mode; }
static class Log { public static int warnings; public static void Warning(string s)=>warnings++; }
static class Scribe_Collections {
    public static Dictionary<string,object> saved=new();
    public static void Look<T>(ref List<T> list,string key,LookMode look){
        if(Scribe.mode==LoadSaveMode.Saving) saved[key]=new List<T>(list);
        else if(Scribe.mode==LoadSaveMode.LoadingVars)
            list=saved.TryGetValue(key,out var v) ? new List<T>((List<T>)v) : null;
    }
}
class Settings { public float ExplosionMaxOverpressureKPa=100, ExplosionMaxRarefactionKPa=50; }
class Patches { public void RouteExplosionResidueHandoff(float[] r,float p,float n){} }
class Engine {
    public int Size=6;
    public float[] residue=new float[6];
    public void AddExplosionPressureResidue(float[] r,float p,float n){ for(int i=0;i<Size;i++) residue[i]+=r[i]; }
}
class Owner {
    public Engine engine=new();
    Settings settings=new();
    Patches temporalPatchManager=new();
    object incomingDeltasLock=new();
    public string recoveryFallback;
    public bool recoveryBlast, explosionSimulationRequested, recoveryLoadPending;
    public object recovery=new();
    bool RecoveryForcingsHeld=>(recovery!=null || recoveryLoadPending) && recoveryFallback!=null;
    bool heldExplosion=>RecoveryForcingsHeld;
    bool RecoveryFallbackEligible=>true;
    public float[] incomingExplosionVelocityX, incomingExplosionVelocityZ, incomingExplosionPressureResidue;
    public float[] pendingExplosionVelocityX=new float[6], pendingExplosionVelocityZ=new float[6];
    List<int> savedBlastCells;
    List<float> savedBlastX, savedBlastZ, savedBlastPressure;
    static bool IsFinite(float f)=>float.IsFinite(f);
    static void EnsureBufferLocked(ref float[] buffer,int size){ if(buffer?.Length!=size) buffer=new float[size]; }
    HOLD
    SAVE
    DRAINER
    public void Drain(){
    DRAIN
    }
    public void Release(){
        recoveryFallback=null; recovery=null; bool oversize=false;
        RELEASE
    }
    void RefreshCachedMapDataUnsafe(){}
    public void Explode(){
        incomingExplosionVelocityX=new float[6]; incomingExplosionVelocityZ=new float[6];
        incomingExplosionPressureResidue=new float[6];
        incomingExplosionVelocityX[1]=.1f; incomingExplosionVelocityZ[1]=-1f/3;
        incomingExplosionPressureResidue[4]=-2.7182817f;
        explosionSimulationRequested=true;
        TakeRecoveryExplosion();
    }
    public void Save(){
        Scribe_Collections.saved.Clear();
        Scribe.mode=LoadSaveMode.Saving; ExposeHeldExplosion(); Scribe.mode=LoadSaveMode.Inactive;
    }
    public static Owner Load(string cause="tornado",bool pending=true){
        var next=new Owner{recoveryFallback=cause,recovery=null,recoveryLoadPending=pending};
        Scribe.mode=LoadSaveMode.LoadingVars; next.ExposeHeldExplosion();
        Scribe.mode=LoadSaveMode.PostLoadInit; next.ExposeHeldExplosion();
        Scribe.mode=LoadSaveMode.Inactive; next.RestoreHeldExplosion(pending);
        next.recovery=new(); next.recoveryLoadPending=false;
        return next;
    }
    public float[] Applied()=>pendingExplosionVelocityX.Concat(pendingExplosionVelocityZ).Concat(engine.residue).ToArray();
}
class Test {
    static void Check(bool ok,string what){ if(!ok) throw new Exception(what); }
    static void Finish(Owner o){ o.Drain(); Check(o.Applied().All(v=>v==0),"Recovery consumed a held blast"); o.Release(); }
    static void Main(){
        var plain=new Owner{recoveryFallback="tornado"}; plain.Explode(); Finish(plain);
        Check(plain.explosionSimulationRequested,"no Legacy request");
        plain.Drain();
        var expected=plain.Applied();
        Check(expected.Count(v=>v!=0)==3,"control lost the blast");

        // Two reloads during the hold, then the same single delivery.
        var first=new Owner{recoveryFallback="tornado"}; first.Explode(); first.Save();
        Check(first.recoveryBlast && first.incomingExplosionVelocityX[1]==.1f,"saving changed live input");
        var second=Owner.Load(); Check(second.recoveryBlast && !second.explosionSimulationRequested,"hold not restored");
        second.Save();
        var loaded=Owner.Load(); Finish(loaded);
        Check(loaded.explosionSimulationRequested,"no Legacy request after reload");
        loaded.Drain();
        Check(loaded.Applied().SequenceEqual(expected),"reload changed the blast");
        loaded.Drain();
        Check(loaded.Applied().SequenceEqual(expected),"blast delivered twice");
        loaded.Save(); Check(Scribe_Collections.saved.Count==0,"delivered blast saved again");

        // A heat-only blast still needs its Legacy request.
        var heat=new Owner{recoveryFallback="tornado"}; heat.explosionSimulationRequested=true; heat.TakeRecoveryExplosion();
        heat.Save(); heat=Owner.Load(); heat.Release();
        Check(heat.explosionSimulationRequested && heat.Applied().All(v=>v==0),"heat-only request lost");

        // Older saves and unrelated handoffs carry no record.
        Scribe_Collections.saved.Clear();
        var old=Owner.Load(); Check(!old.recoveryBlast && Log.warnings==0,"older save refused");

        void Refuse(Action damage,string cause="tornado",bool pending=true){
            first.Save(); damage();
            int before=Log.warnings;
            var bad=Owner.Load(cause,pending);
            Check(!bad.recoveryBlast && bad.incomingExplosionVelocityX==null && Log.warnings==before+1,"damaged record used");
        }
        var s=Scribe_Collections.saved;
        Refuse(()=>s["aoHeldBlastZ"]=new List<float>());
        Refuse(()=>s.Remove("aoHeldBlastPressure"));
        Refuse(()=>((List<float>)s["aoHeldBlastX"])[0]=float.NaN);
        Refuse(()=>((List<int>)s["aoHeldBlastCells"])[1]=6);
        Refuse(()=>((List<int>)s["aoHeldBlastCells"])[1]=1);
        Refuse(()=>{},pending:false);

        // Without a handoff the open blast waits for the next cut instead.
        var open=new Owner(); open.Explode(); open.Save(); open=Owner.Load(cause:null);
        Check(open.recoveryBlast && !open.explosionSimulationRequested && open.incomingExplosionVelocityX[1]==.1f &&
            open.incomingExplosionPressureResidue[4]==-2.7182817f,"open blast lost");
        // Pressure that the wave left without a new request is saved as well.
        open.recoveryBlast=false; open.Save();
        Check(Owner.Load(cause:null).recoveryBlast,"later pressure lost");
        // A map that runs Legacy applies a blast at its next launch and saves none.
        open.recovery=null; open.Save(); Check(Scribe_Collections.saved.Count==0,"Legacy map saved a blast");
        Console.WriteLine("PASS held explosion save: exact, once, repeated reload, heat only, older save, damage");
    }
}
"""
for name, text in {
    "HOLD": section(fallback, "private void TakeRecoveryExplosion()", "        // Settled exit boundary").replace("private", "public", 1),
    "SAVE": fallback[fallback.index("        private void ExposeHeldExplosion()"):fallback.rindex("\n    }\n}")],
    "DRAINER": section(read("Temporal"), "private static void DrainIntoPending(", "internal bool TryQueueExplosionAtmosphere(Explosion"),
    "DRAIN": drain,
    "RELEASE": section(fallback, "if (recoveryBlast) explosionSimulationRequested = true;", "            }\n"),
}.items():
    program = program.replace(f"    {name}\n", text + "\n", 1)

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    (folder / "Held.cs").write_text(program, encoding="utf-8")
    (folder / "Held.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><NoWarn>CS0649</NoWarn>
</PropertyGroup></Project>""")
    subprocess.run(["dotnet", "run", "-c", "Release", "--project", str(folder)], check=True)
