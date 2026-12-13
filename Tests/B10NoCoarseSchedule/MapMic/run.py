"""Link the bounded map geometry and solver into an isolated managed test."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess


HERE = Path(__file__).resolve().parent
SIM = HERE.parents[2] / "1.6/Source/AtmosphereOverhaul/Simulation"


def section(file, start, end):
    source = (SIM / file).read_text(encoding="utf-8-sig")
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError(f"Source section changed in {file}")
    first = source.index(start)
    return source[first:source.index(end, first)]


def main():
    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for name in (
            "AffineCycleAdmission", "AffineDynamicSolve", "AffinePortLayout", "BoundedDuctCycle",
            "DuctNetwork", "DuctNetwork.BoundedMigration", "DuctPreparationIdentity",
            "DynamicGuardedSolve", "DynamicOperatorEpoch", "GridOnlyGmres", "GuardedPortBlock",
            "GuardedPortBlock.Interior", "InteriorFactor", "InteriorKrylov",
            "LocalAtmosphereEngine.CoupledCoarse", "RestrictedAtmosphericSupport",
        ):
            (folder / f"{name}.cs").write_bytes((SIM / f"{name}.cs").read_bytes())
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
                          "        internal void ValidateAffineDispatch(")
        recorder = section(preparation, "        private void RequireDynamicPreparation(", "\n    }\n}")
        end_solve = section("LocalAtmosphereEngine.Ducts.cs", "private void DuctsEndSolve(", "        // B05c-0011:")
        scratch = section("LocalAtmosphereEngine.Ducts.cs", "        private void EnsureDuctScratch(", "        private float DuctPortDiagonal(")
        mode = section("LocalAtmosphereEngine.CoupledDucts.cs", "    internal enum ExperimentalDuctSolverMode",
                       "    public sealed partial class LocalAtmosphereEngine")
        (folder / "Supports.cs").write_text(
            "using System; using System.Collections.Generic;\n"
            "namespace AtmosphereOverhaul.Simulation {\n" + mode + "public sealed partial class LocalAtmosphereEngine {\n"
            + supports + classifier + dispatch + binding + recorder + end_solve + scratch + "}}\n", encoding="utf-8")
        (folder / "Cases.cs").write_bytes((HERE / "Cases.cs").read_bytes())
        (folder / "MapMic.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
          <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
          <LangVersion>7.3</LangVersion><NoWarn>CS0649</NoWarn>
          <DefineConstants>AO_B10_GMRES;AO_B10_STRUCTURE;AO_B10_INTERIOR;AO_B10_BOUNDED</DefineConstants>
          </PropertyGroup></Project>""", encoding="utf-8")
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", str(folder)], check=True)


if __name__ == "__main__":
    main()
