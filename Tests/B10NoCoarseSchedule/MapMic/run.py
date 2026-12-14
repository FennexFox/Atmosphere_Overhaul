"""Link the bounded map geometry and solver into an isolated managed test."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess


HERE = Path(__file__).resolve().parent
SIM = HERE.parents[2] / "1.6/Source/AtmosphereOverhaul/Simulation"
HISTORICAL_SOURCES = {
    # Caller of the historical cache signature with a separate coordinate list.
    "DynamicGuardedSolve": "2e0ef71b1fed1070559b42ba74c1c0cbfa00883f",
    "GuardedPortBlock.Interior": "8ef83f6798b54aa395384dbe38e2cc689be7062d",
    "InteriorFactor": "677f524cc4417387ef8a841b332b6ea128d278ae",
}


def section(file, start, end):
    source = (SIM / file).read_text(encoding="utf-8-sig")
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError(f"Source section changed in {file}")
    first = source.index(start)
    return source[first:source.index(end, first)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--warm", action="store_true", help="Measure the prepared packed kernel after six warmup solves")
    mode.add_argument("--historical", action="store_true", help="Reproduce the late direct-budget rejection from 3edd70a")
    args = parser.parse_args()
    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for name in (
            "AffineCycleAdmission", "AffineDynamicSolve", "AffinePortLayout", "BoundedDuctCycle",
            "DuctNetwork", "DuctNetwork.BoundedMigration", "DuctPreparationIdentity",
            "DynamicGuardedSolve", "DynamicOperatorEpoch", "DynamicStateCheckpoint", "GridOnlyGmres", "GuardedPortBlock",
            "GuardedPortBlock.Interior", "InteriorFactor", "InteriorKrylov",
            "LocalAtmosphereEngine.CoupledCoarse", "LocalAtmosphereEngine.AffineOperator", "RestrictedAtmosphericSupport",
        ):
            blob = HISTORICAL_SOURCES.get(name) if args.historical else None
            source = (subprocess.check_output(["git", "cat-file", "blob", blob], cwd=SIM)
                      if blob else (SIM / f"{name}.cs").read_bytes())
            (folder / f"{name}.cs").write_bytes(source)
        geometry = section("LocalAtmosphereEngine.Enclosures.cs", "using System;", "        private float[] coarseP")
        (folder / "Geometry.cs").write_text(geometry + "    }\n}\n", encoding="utf-8")
        supports = section("LocalAtmosphereEngine.PassiveAffine.cs", "        private int[][] ReadPreparedDuctPartition(",
                           "        private int[] PreparedPassiveSkyComponents(")
        classifier = section("LocalAtmosphereEngine.RestrictedAtmosphericSupport.cs",
                             "        private RestrictedAtmosphericSupport.Decision[] ClassifyAtmosphericSupports(\n",
                             "        private void FrozenWriteAtmosphericSupport(")
        preparation = "LocalAtmosphereEngine.DuctPreparation.cs"
        dispatch = section(preparation, "        internal enum AffineBackend", "        internal AffineDispatch CaptureAffineDispatch()")
        binding = section(preparation, "        internal AffineDispatch CaptureIndependentPassiveDispatch(",
                          "        private bool PrepareDynamicDucts(")
        recorder = section(preparation, "        private void RequireDynamicPreparation(", "\n    }\n}")
        end_solve = section("LocalAtmosphereEngine.Ducts.cs", "private void DuctsEndSolve(", "        // B05c-0011:")
        scratch = section("LocalAtmosphereEngine.Ducts.cs", "        private void EnsureDuctScratch(", "        private float DuctPortDiagonal(")
        mode = section("LocalAtmosphereEngine.CoupledDucts.cs", "    internal enum ExperimentalDuctSolverMode",
                       "    public sealed partial class LocalAtmosphereEngine")
        choke = section("LocalAtmosphereEngine.Choke.cs", "internal static float OpeningDischargeCoefficient",
                        "        private const int JetRadius")
        vent_fields = section("LocalAtmosphereEngine.Vents.cs", "        public sealed class VentCells",
                              "                private void ApplyVentConductance()")
        choke_guards = section("LocalAtmosphereEngine.DynamicGuarded.cs", "        private static void DynamicNeed(",
                               "        private LocalAtmosphereSolverPath SolveDynamicGuardedNative(")
        pressure_checkpoint = section("LocalAtmosphereEngine.PassiveAffine.cs",
                                      "        private DynamicStateCheckpoint CaptureAffinePressureCheckpoint(",
                                      "        private void CaptureAffineFixedInputs(")
        passive = "LocalAtmosphereEngine.PassiveAffine.cs"
        kernel = section(passive, "        private int[] PreparedPassiveSkyComponents(",
                         "        private int[] PreparedOpenBoundaryBlock(")
        kernel += section(passive, "        private void RequirePreparedCandidateFan(",
                          "        private DynamicStateCheckpoint CaptureAffinePressureCheckpoint(")
        kernel += section(passive, "        private void CaptureAffineFixedInputs(", "        // Independent live transaction.")
        kernel += section("LocalAtmosphereEngine.Compressible.cs", "        internal bool ProductionAffineScheduleEligible(",
                          "        private float[] sorRowDelta;")
        (folder / "Warm.cs").write_bytes((HERE / "Warm.cs").read_bytes())
        (folder / "Supports.cs").write_text(
            "using System; using System.Collections.Generic;\n"
            "namespace AtmosphereOverhaul.Simulation {\n" + mode + "public sealed partial class LocalAtmosphereEngine {\n"
            + supports + classifier + dispatch + binding + recorder + end_solve + scratch
            + choke + vent_fields + choke_guards + pressure_checkpoint + kernel + "}}\n", encoding="utf-8")
        (folder / "Cases.cs").write_bytes((HERE / "Cases.cs").read_bytes())
        (folder / "MapMic.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
          <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
          <LangVersion>7.3</LangVersion><NoWarn>CS0649</NoWarn>
          <DefineConstants>AO_B10_GMRES;AO_B10_STRUCTURE;AO_B10_INTERIOR;AO_B10_BOUNDED</DefineConstants>
          </PropertyGroup></Project>""", encoding="utf-8")
        command = ["dotnet", "run", "-c", "Release", "--project", str(folder)]
        if args.historical:
            command.extend(("--", "--expect-late-rejection"))
        env = None
        if args.warm:
            # Use fully optimized code from first JIT. Warm the same path before sampling.
            env = dict(os.environ, DOTNET_TieredCompilation="0")
            command.extend(("--", "--warm"))
        subprocess.run(command, check=True, env=env)


if __name__ == "__main__":
    main()
