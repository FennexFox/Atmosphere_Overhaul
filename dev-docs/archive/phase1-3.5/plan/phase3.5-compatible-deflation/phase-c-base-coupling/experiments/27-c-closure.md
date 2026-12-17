# C closure — no-coarse full-system reference

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Status: COMPLETE within the agreed frozen passive scope. Developer-reported
managed execution on 2026-12-07: 29/29 passed (8/8 new reference cases).
No production algorithm change. Original AO_Test
and exact 31-cell replay are explicitly excluded by the user on 2026-12-07,
not waived as PASS. Generalized R01 remains in B/D.

## Existing evidence retained

Stationary comparisons, native first-sweep reconstruction, nominal SOR24
and Jacobi23, Scratch/Record rollback, and bounded integrated B v4 R14-C
(divisors 1/128) are recorded in 23–26. The rejected no-coarse B control
is still FAIL for finite-budget convergence, not an instability claim.
No new live run or stiffness escalation is required for this increment.

## Final managed gate

`Tests/GuardedPortBlock/Cases.cs` adds eight source-linked tests (four
inputs × two methods) to the existing 21. Each uses nine active interior
cells, zero fixed boundaries, unit shared faces, alpha=0.25, dyadic
initial pressure and nonzero signed RHS. No coarse group is supplied.
The full 9×9 B is assembled independently by adding each atmospheric edge
once and accumulating S Y S^T; Gaussian elimination with partial pivoting
is independent of the production Cholesky block solve. Test the backward
residual of the reference, then compare the actual managed Solve output.

| Case | Ports and response | Additional term |
| --- | --- | --- |
| 0 | one port, Y=0.75 | beta=0.5 on a nonport cell |
| 1 | two adjacent ports, Laplacian weight 128 | exact common-mode null |
| 2 | three grilles / two cells, Laplacian weight 32 per pair | duplicates and cross-port response |
| 3 | four ports in two separate networks, weights 96 and 64 | beta=0.5 on a nonport cell |

Each runs Jacobi23 and SOR24 (omega=1.25). The pre-execution gate for this
specific small manufactured system is reference backward residual <=1e-10,
final squared B-energy error / initial <=0.01, max pressure error <=0.005
solver units (0.06 Pa), max absolute equation residual <=0.005 solver
row units, all existing per-sweep bounds and block energy guards, no coarse
frames, exact final affine flow, and unchanged input pressure/flow. These
are case-specific finite-budget criteria, not universal convergence bounds.
They are selected from a separate Python preview and frozen before running
the C# tests. Beta/reservoir-like manufactured terms do not test actual
sky topology/assembly or evolving coefficients; those remain B.

Run without commit or game deployment:

```powershell
dotnet run --project Tests/GuardedPortBlock/GuardedPortBlock.Tests.csproj -c Release
```

Require 29/29, retain the printed eight C closure lines and the exit status.
Only then mark C COMPLETE within the fixed passive scope and enter B. Do
not mark Native general sky/open/nozzle, generalized R01–R04, physical
accounting, performance or production promotion PASS. Preserve Legacy default.

## Observed managed results (2026-12-07)

The developer supplied the console output after successful patch application
and the managed test invocation above. The analysis environment did not
independently run .NET; no new Native replay was requested. The complete
managed suite printed `29/29 managed guarded-port cases passed`. The eight
reference cases reported the following numerical results (solver units):

| Variant | Solver | Energy ratio | Max pressure error | Max equation residual |
| --- | --- | ---: | ---: | ---: |
| 0 | Jacobi23 | 8.482315238757016e-5 | 0.001256638571111599 | 0.000637776218354702 |
| 0 | SOR24 | 2.8366458545249192e-11 | 6.890776139889185e-7 | 8.25151801109314e-7 |
| 1 | Jacobi23 | 1.7915268300487883e-5 | 0.002218976840024525 | 0.0008779033087193966 |
| 1 | SOR24 | 8.294855432922699e-10 | 1.5103440094081655e-5 | 1.393142156302929e-5 |
| 2 | Jacobi23 | 3.328792473201217e-5 | 0.0022185555439529726 | 0.0008791894651949406 |
| 2 | SOR24 | 1.5417443205994997e-9 | 1.510596057671329e-5 | 1.393631100654602e-5 |
| 3 | Jacobi23 | 4.852051717290667e-7 | 0.0007466619173963403 | 0.0004573806654661894 |
| 3 | SOR24 | 4.534724485860367e-10 | 2.4023586042675946e-5 | 2.142786979675293e-5 |

Worst energy ratio 8.48231524e-5 (limit 0.01), worst pressure error
0.00221897684 solver units (limit 0.005; about 0.02663 Pa at the test's
12 Pa/unit convention), worst residual 0.00087918947 (limit 0.005). All
predeclared managed gates pass. The previously rejected no-coarse Native B
control remains FAIL; the integrated B v4 R14-C pair remains PASS only in
its bounded protocol. C closure is not general Native stability, physical
conservation, production or performance approval. Begin B; retain generalized
R01 and the remaining regression matrix. No original AO_Test replay.
