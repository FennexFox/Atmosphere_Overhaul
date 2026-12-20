"""Round-trip the Recovery listener clock through the production Scribe fields."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

from ventilation_shaft import AO, block


world = AO / "RimWorld"


def read(name):
    return (world / f"AtmosphereMapComponent.{name}.cs").read_text(encoding="utf-8-sig")


api = read("PublicApi")
normal = read("NormalRecovery")
observe = block(normal, "private void ObserveRecovery(int tick)")
if observe.index("PrepareRecoveryCut(tick)") > observe.index("NoteRecoveryFallback(RecoveryBehindCause)"):
    raise ValueError("The full-queue attempt must follow the listener callback")
if "ExposeStepPreparingTick();" not in read("Lifecycle"):
    raise ValueError("Map saves must expose the Recovery listener clock")
if "RestoreStepPreparingTick(recovery.Observed, tick);" not in read("RecoveryLoad"):
    raise ValueError("Recovery installation must restore the listener clock")

production = "\n".join(
    block(api, signature)
    for signature in ("private void RaiseStepPreparing(", "private void ExposeStepPreparingTick(",
                      "private void RestoreStepPreparingTick(")
)
prepare = block(normal, "private bool PrepareRecoveryCut(int tick)")
observe_prefix = observe[:observe.index("if (tick != CurrentGameTick")] + "}"

cases = r"""
using System;
using System.Collections.Generic;

enum LoadSaveMode { Inactive, Saving, LoadingVars }
static class Scribe { public static LoadSaveMode mode; }
static class Scribe_Values {
    public static readonly Dictionary<string,int> Fields=new();
    public static void Look(ref int value, string key, int defaultValue) {
        if(Scribe.mode==LoadSaveMode.Saving) {
            if(value!=defaultValue) Fields[key]=value;
        } else if(Scribe.mode==LoadSaveMode.LoadingVars)
            value=Fields.GetValueOrDefault(key,defaultValue);
    }
}
static class AtmosphereInterface {
    public static int Tick, Elapsed;
    public static void RaiseStepPreparing(object map,int gameTick,int elapsed) {
        Tick=gameTick; Elapsed=elapsed;
    }
}
partial class Owner {
    const int PartialInterval=6;
    const string RecoveryBehindCause="behind";
    readonly object map=new();
    object admittingSample;
    int lastStepPreparingTick=-1;
    int CurrentGameTick;
    string recoveryFallback;
    bool RecoveryFallbackEligible=>true;
    sealed class NormalRecovery {
        public const int Limit=2;
        public int Observed=120;
        public readonly Queue<int> Inputs=new();
    }
    NormalRecovery recovery=new();
    void NoteArrivedForcing() {}
    void NoteRecoveryFallback(string cause)=>recoveryFallback=cause;
    void CheckRecoveryDomain(bool observing) {}
    static void Check(bool ok,string what) {
        if(!ok) throw new Exception(what);
    }
    int LegacyElapsed() {
        RaiseStepPreparing(144);
        return AtmosphereInterface.Elapsed;
    }
    static Owner Restore() {
        var owner=new Owner();
        Scribe.mode=LoadSaveMode.LoadingVars;
        owner.ExposeStepPreparingTick();
        Scribe.mode=LoadSaveMode.Inactive;
        owner.RestoreStepPreparingTick(owner.recovery.Observed,132);
        return owner;
    }
    static void Main() {
        var live=new Owner();
        live.RaiseStepPreparing(120);
        live.recovery.Inputs.Enqueue(1);
        live.recovery.Inputs.Enqueue(2);
        live.CurrentGameTick=126;
        live.ObserveRecovery(126);
        Check(live.recoveryFallback==RecoveryBehindCause && live.recovery.Observed==120 &&
              AtmosphereInterface.Tick==126 && AtmosphereInterface.Elapsed==6,"full-queue callback");

        Scribe.mode=LoadSaveMode.Saving;
        live.ExposeStepPreparingTick();
        Scribe.mode=LoadSaveMode.Inactive;
        var saved=new Dictionary<string,int>(Scribe_Values.Fields);
        Check(live.LegacyElapsed()==18 && Restore().LegacyElapsed()==18,"callback clock diverged on load");

        Scribe_Values.Fields.Clear();
        Check(Restore().LegacyElapsed()==24,"older checkpoint did not use Observed");
        foreach(var field in saved) Scribe_Values.Fields[field.Key]=150;
        Check(Restore().LegacyElapsed()==24,"future callback clock accepted");
        var legacy=new Owner { recovery=null, lastStepPreparingTick=126 };
        Scribe_Values.Fields.Clear();
        Scribe.mode=LoadSaveMode.Saving;
        legacy.ExposeStepPreparingTick();
        Scribe.mode=LoadSaveMode.Inactive;
        Check(Scribe_Values.Fields.Count==0,"ordinary Legacy save acquired a Recovery listener clock");
        Console.WriteLine("PASS pending Recovery handoff preserves the rejected cut's listener clock");
    }
"""
if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "Listener.cs").write_text(
            cases + production + "\n" + prepare + "\n" + observe_prefix + "\n}", encoding="utf-8"
        )
        (folder / "Listener.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><NoWarn>CS0414</NoWarn>
</PropertyGroup></Project>""", encoding="utf-8")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", str(folder)], check=True)
