"""Exercise the current private Legacy transfer methods on real detached duct graphs."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
AO = HERE.parents[2] / "1.6/Source/AtmosphereOverhaul"


def extract(source, start, end):
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("Legacy transfer sites changed")
    return source[source.index(start):source.index(end, source.index(start))]


def main():
    legacy = (AO / "RimWorld/AtmosphereMapComponent.Ducts.cs").read_text(encoding="utf-8-sig")
    methods = extract(legacy, "private void TransferDuctState(", "private void ExposeDucts(")
    fields = extract(legacy, "public sealed class DuctCellSave : IExposable", "public void ExposeData()")
    stubs = extract((HERE.parent / "Trial.cs").read_text(), "namespace AtmosphereOverhaul.Simulation",
                    "sealed partial class Trial")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "Transfer.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <LangVersion>7.3</LangVersion>
  </PropertyGroup>
</Project>""")
        (folder / "DuctNetwork.cs").write_bytes((AO / "Simulation/DuctNetwork.cs").read_bytes())
        (folder / "Legacy.cs").write_text(
            "using System; using System.Collections.Generic; using AtmosphereOverhaul.Simulation;\n" +
            stubs + "partial class BoundaryTransfer {\n" +
            fields.replace(" : IExposable", "") + "}\n" + methods + "}\n", encoding="utf-8")
        (folder / "Cases.cs").write_bytes((HERE / "Cases.cs").read_bytes())
        (folder / "Migration.cs").write_bytes((HERE / "Migration.cs").read_bytes())
        (folder / "SaveCases.cs").write_bytes((HERE / "SaveCases.cs").read_bytes())
        opened = (AO / "Simulation/LocalAtmosphereEngine.Dissipation.cs").read_text(encoding="utf-8-sig")
        engine = (AO / "Simulation/LocalAtmosphereEngine.cs").read_text(encoding="utf-8-sig")
        blocked = extract(engine, "public void SetBlockedCellsToAmbient(", "public float GetTemperature(")
        (folder / "Mask.cs").write_text(
            "using System; partial class Mask {\n" + opened[opened.index("internal void ReconcileOpenedCells("):
            opened.rindex("    }")] + blocked + "}\n", encoding="utf-8")
        (folder / "MaskCases.cs").write_bytes((HERE / "MaskCases.cs").read_bytes())
        subprocess.run(["dotnet", "run", "-c", "Release", "--project", str(folder)], check=True)


if __name__ == "__main__":
    main()
