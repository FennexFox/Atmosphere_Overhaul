"""Exercise map selection and pre-source checks with detached map and callback inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

HERE = Path(__file__).resolve().parent
AO = HERE.parents[2] / "1.6/Source/AtmosphereOverhaul"


def section(text, first, end):
    if text.count(first) != 1:
        raise ValueError(first)
    start = text.index(first)
    return text[start:text.index(end, start)]


def main():
    world = AO / "RimWorld"
    owner = (world / "AtmosphereMapComponent.BoundedMap.cs").read_text(encoding="utf-8-sig")
    tick = (world / "AtmosphereMapComponent.cs").read_text(encoding="utf-8-sig")
    jets = (AO / "Buildings/CompPairedJet.cs").read_text(encoding="utf-8-sig")
    movers = (world / "AtmosphereMapComponent.AirMovers.cs").read_text(encoding="utf-8-sig")
    enclosures = (AO / "Simulation/LocalAtmosphereEngine.Enclosures.cs").read_text(encoding="utf-8-sig")
    recovery = (world / "AtmosphereMapComponent.NormalRecovery.cs").read_text(encoding="utf-8-sig")
    offers = (world / "AtmosphereMapComponent.IntervalOffers.cs").read_text(encoding="utf-8-sig")
    environment = (world / "AtmosphereMapComponent.PendingEnvironment.cs").read_text(encoding="utf-8-sig")
    ducts = (world / "AtmosphereMapComponent.Ducts.cs").read_text(encoding="utf-8-sig")
    edits = (world / "AtmosphereMapComponent.RecoveryVent.cs").read_text(encoding="utf-8-sig")
    preparation = (AO / "Simulation/LocalAtmosphereEngine.DuctPreparation.cs").read_text(encoding="utf-8-sig")
    unsupported = (world / "AtmosphereMapComponent.UnsupportedDevices.cs").read_text(encoding="utf-8-sig")
    fallback = (world / "AtmosphereMapComponent.RecoveryFallback.cs").read_text(encoding="utf-8-sig")
    refresh = section(edits, "private void RefreshRecoveryMap(", "private void RecordReset(")
    if not (refresh.index("PreflightCollectingConnectionEdit(preview)") <
            refresh.index("StageRecoveryConnectionEdit(preview, true)") <
            refresh.index("RefreshCachedMapDataUnsafe();") <
            refresh.index("r.Generation++;") <
            refresh.index("publishConnection?.Invoke();")):
        raise ValueError("combined recovery edit publication order changed")
    body = section(tick, '                    if (boundedDuctCycle!=null)\n',
                   '                    PrepareTemperatureSources();')
    if not (tick.index("if (boundedLaunchActive) return;") < tick.index(body)
            < tick.index("PrepareTemperatureSources();", tick.index(body))
            < tick.index("finally { boundedLaunchActive=false; }")):
        raise ValueError("bounded preparation order changed")
    generated = "\n".join((
        "using System.Diagnostics; using System.Numerics;",
        "using MapKind = AtmosphereOverhaul.Simulation.AffineCycleAdmission.MapKind;",
        "using AtmosphereMapComponent = Cases; using AtmosphereOverhaul.Simulation; partial class Cases {",
        section(tick, "private static int CurrentGameTick", "private void ApplyPatchTargetWindAfterSolverUnsafe("),
        section(offers, "private sealed class IntervalOffers", "// The ambient base"),
        section(recovery, "private sealed class RecoverySample", "// Main thread, before the next producer"),
        "void CheckTick(int currentTick, int simulationIntervalTicks, bool simulationTick) {",
        section(tick, "// Speed controls how often", "                    if (!recovery.Active && (masksDirty"),
        "}",
        section(recovery, "private void BeginRecovery(", "private void ApplyRecoveryEnvironment("),
        recovery[recovery.index("private void SettleRecovery("):recovery.rindex("\n    }")],
        section(environment, "private static bool ValidRecoveryCommand(", "private static int[] PendingDeviceIdentity("),
        "int WorkerDuration() {",
        section(tick, "int synchronizationTick = lastSimulationLaunchTick;", "EnsureLatitudeCached();")
        .replace("#if AO_B10_RECOVERY", "").replace("#endif", ""),
        "return elapsedTicksForCycle; }",
        section(owner, "private DuctNetwork boundedMapGraph;", "\n    }\n}\n#endif")
            .replace("#if AO_B10_RECOVERY", "#if AO_B10_BOUNDED"),
        section(ducts, "internal void RegisterDuctNode(", "internal void RegisterDuctCowl(")
            .replace("CompDuctNode", "Node").replace("CompDuctFan", "Fan").replace("#if AO_B10_RECOVERY", "#if AO_B10_BOUNDED"),
        section(ducts, "internal void NotifyDuctLayoutChanged()", "private void PrepareDuctLaunch()"),
        section(edits, "private readonly System.Collections.Generic.HashSet<int> recoveryPipeCells", "private const string ResetHeader"),
        section(edits, "private bool ReceivesOffer(", "private (float mask"),
        section(unsupported, "internal bool RecoveryOwnsDucts =>", "\n    }"),
        section(fallback, "internal const int RecoveryHandoffTicks", "// Settled exit boundary"),
        section(movers, "internal AtmosphereAirMoverHandle RegisterAirMover(", "internal bool UpdateAirMover("),
        section(tick, "private void RequireOrdinarySaveEntry()", "private void RequireOrdinarySaveBoundary()"),
        section(tick, "public void MarkCachedMapDataDirty()", "public void ClearFlow()"),
        section(tick, "private readonly struct AffineRequest", "// Evidence only for the authenticated independent candidate witness."),
        section(tick, "private bool MatchesIndependentGraph(", "private void StartSimulationTask(")
            .replace("#if AO_B10_RECOVERY", "#if AO_B10_BOUNDED"),
        "void Prepare(LocalAtmosphereEngine.AffineDispatch affineDispatch, bool inactiveSelection, DuctNetwork inactiveGraph=null) { try {",
        section(tick, "int simulationIntervalTicks = AtmosphereOverhaulSettings.SimulationIntervalTicks;",
                "bool simulationTick = map.IsHashIntervalTick("),
        "beforeScaling?.Invoke();",
        section(tick, "RefreshRuntimeSettings(out int scaledInterval, out int scaledTick);", "#if AO_B10_BOUNDED"),
        "beforeAdmission?.Invoke();",
        "#if AO_B10_BOUNDED", body, "drains++; } finally { boundedLaunchActive=false; } }",
        section(tick, "private void RefreshRuntimeSettings(out int interval, out int currentTick)",
                "// An isolated, opted-in replay only"), "} }",
        "internal partial class CompPairedJet : BaseJet {",
        section(jets, "public override void PostSpawnSetup(", "public override void CompTick()"),
        section(jets, "public override void PostDeSpawn(", "public override IEnumerable<Gizmo>"),
        "} internal partial class LocalAtmosphereEngine {",
        section(enclosures, "private void RequireBoundedReceiverCells(", "// Before the map consumes sources."),
        section(preparation, "private bool GeneralPortSelected(", "internal AffineDispatch CaptureGeneralDuctDispatch("),
        section(enclosures, "internal void RequireBoundedSupportBudget(", "private bool BoundedReachesEdge(")
            .replace("RequireBoundedSupportBudget(", "ReviewSupportBudget(")
            .replace("LocalAtmosphereSettings settings", "Settings settings"),
        "} }"))
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "Owner.cs").write_text(generated, encoding="utf-8")
        (path / "Cases.cs").write_bytes((HERE / "Cases.cs").read_bytes())
        for name in ("AffineCycleAdmission", "AffineCycleFence", "GuardedPortBlock", "RestrictedAtmosphericSupport"):
            (path / f"{name}.cs").write_bytes((AO / f"Simulation/{name}.cs").read_bytes())
        (path / "Map.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
          <OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings>
          <TargetFramework>net10.0</TargetFramework><NoWarn>CS0649</NoWarn><DefineConstants>AO_B10_BOUNDED</DefineConstants>
          </PropertyGroup></Project>""")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", str(path)], check=True)


if __name__ == "__main__":
    main()
