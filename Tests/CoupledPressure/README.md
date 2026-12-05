# Coupled pressure tests (Phase 2)

Run from repository root. The standalone console harness links the **actual**
three native partial files (`CoupledCoarse`, `CoupledCoarseSolve`, `CoupledDucts`)
without editing or copying them. It uses test doubles for topology, affine duct
evaluation, pressure buffers, local sweeps, native recording and diagnostics/
profiling. No RimWorld installation, Harmony or NuGet test framework required.
.NET 10 SDK is needed. A nonzero exit code signals failure.

```powershell
 dotnet run --project Tests/CoupledPressure/CoupledPressure.Tests.csproj -c Release
```

Five groups exercise the real linked methods: single and coupled rooms,
independent dense projection, duplicate/same-group ports, exterior fixed,
closed/disconnected ports and multiple duct blocks, nozzle exclusion, empty
network, pivot/singular/nonfinite checks, collective shift cap, forced
backtracking/rejection/exception rollback, RHS preservation and final-flow
orchestration with SOR/Jacobi test seams. Fault injection deliberately makes
mock flow response inconsistent to exercise defensive code. These tests do
**not** run the real atmospheric sweeps, native duct response construction,
connectivity rebuild, native recording internals, transport or full engine.
The C# harness was statically reviewed but not compiled/executed in the patch
preparation environment (no .NET SDK). Run it locally before reporting success.

The original v4 NumPy reference checks are preserved, independent of C#:

```powershell
python -m pip install numpy
python Tests/CoupledPressure/coarse_reference.py
```

The following checks use only Python 3.9+ standard library and accept UTF-8 BOM
exports. The first tests the checker with positive and mutated fixtures; the
second validates a real exported log. Use the actual path to your JSON.

```powershell
python Tests/CoupledPressure/test_check_diagnostics.py
python Tests/CoupledPressure/check_diagnostics.py "C:\path\to\coupled_export.json" --sweeps 24
```

`--allow-no-coarse` allows RHS-only or no eligible coarse groups. `--projected-limit`
changes the empirical absolute residual gate for a documented scenario. A pass
checks consistency and selected numerical criteria, not all physical behavior.
The checker may warn about rejected/skipped attempts or nozzle-excluded terms.

Observed at patch preparation: NumPy 3/3 reference cases passed; checker
self-tests 8/8 passed; Commit 07 JSON 554 solves / 56 retained samples passed
with no failed checks. No game assets or user logs are committed.

See `dev-docs/plan/phase2-native-duct-pressure/02-regression.md` for game tests.
