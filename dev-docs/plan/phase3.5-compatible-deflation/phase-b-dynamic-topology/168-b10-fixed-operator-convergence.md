# B10-0044 — finite-budget convergence on represented passive operators

## Decision and scope

The isolated 36-step IC(0)-GMRES starter followed by the existing SOR24
passed the selected numerical screens for both admitted R10OpenPassive
seeds. This qualifies two bounded experiments. The ordinary ExistingMap
route retains its historical first-solve failure, and the staged 1.92
schedule retains its late failures. Algorithm adoption, general numerical
eligibility, physical approval and production admission remain open.
Legacy stays default. See [164](164-b10-owner-approved-convergence-and-gate-plan.md),
[167](167-b10-jet-stage-attribution.md), [169](169-b10-original-gate-evidence-reconciliation.md)
and [170](170-b10-r10-content.md).

The experiment keeps the represented operator, F0, pressure and flow
limits, physical support, original atmospheric updates and Record/Finish
path. The additional work is an initial pressure estimate. At each restart
the test recomputes the true initial residual from the rounded pressure,
solves for a correction using double workspace, stores float pressure,
re-evaluates the original affine flow and checks the working envelope.
The basis vectors are algebraic directions. Only the end of each block is
a pressure iterate. The ordinary guarded sweeps retain the original
block and final publication checks. No fallback or partial-state retry.

## Archive and matrix checks

[Offline comparison](../../../../Tests/RuntimeRegression/audit_b10_convergence.py)
pins the outer SHA-256 and checks every listed member and exact member set
before reading each archive. It validates the two open ports, packed
response, scenario, selected Record equality and the same pressure-to-flow
law. Inputs are 0030, 0032 and 0037 solves 1/20/40, plus 0025 R10
200 and 4000 Pa solve 1 (13 eligible groups each). The 0032 solve 1
witness supplies the actual initial pressure and all seven windows.
The other ten are **additional corrections from archived terminal pressure**.
In particular the high-pressure R10 terminal samples cannot qualify
initialization at the original pressure.

The stencil uses native left-associated float32 diagonals, shared faces,
fixed zero exterior rows, and the unmodified port matrix B = A + S Y Sᵀ.
The right side is rhs + alpha × pn − S F0. Sparse direct reference maximum
diagonal-scaled residual was required below 1e−8 Pa. The symmetric part
has positive diagonal and minimum strict row dominance margin
0.0002999305725 across the 11 cases. This gives a positive-definite
symmetric part. Eight matrices have exact represented symmetry. The
maximum entry of |B−Bᵀ| is 1.388e−17 at 0037 solve 20 and 0025 R10
4000, and 2.776e−17 at 0037 solve 40. PCG was restricted to the eight
symmetric matrices. Restarted left-preconditioned GMRES uses raw B even
on skew inputs. Only the IC(0) factor uses the symmetric part. The
two-port graph is bipartite, so adjacent rows share no earlier neighbour
and zero-fill off-diagonals need only pivot scaling. The script checks
parity and positive pivots. This shortcut requires a fresh review for
other port graphs. No physical coarse group was introduced.

### Detached and source-linked results

All methods used the same starting pressure on each problem. Budgets
12/24/48 count Krylov steps. For 0032 solve 1, at 24 steps the flow
errors Q were 0.545611 (diagonal PCG), 1.064627 (diagonal GMRES),
0.006449 (IC PCG) and 0.017125 (IC GMRES). At 48 steps both diagonal
methods still exceeded 0.1 Q. ExistingMap SOR24 measured 0.917771 Q.
IC GMRES 24 used 27 matrix applications and 27 preconditioner calls in
SciPy including residual work. The 0037 solve 40 terminal correction
reduced RMS pressure error from 9.07990 to 0.35872 Pa and flow error from
0.07179 to 0.01216 Q. The 0025 samples are cross-checks of fixed rows
only. Use their original regional gates for actual R10 acceptance.

A limited Native control extended the read-only seven-window capture
to selected solves 20 and 40 to obtain missing real starts. All three
SOR24 source-linked controls reproduced the Native terminal pressure
exactly. The [managed experiment](../../../../Tests/B10NoCoarseSchedule/FixedKrylov.cs)
uses DynamicOperatorEpoch and GuardedPortBlock, tests an unobserved
one-ULP beta change, rejects stale use, and checks a separate guarded
one-sweep trial on each rounded proposal. A restart at every archived
window (4/4/4/4/4/3/1) gave first-solve Q error 0.021807 versus
0.017125 for 12/12. The trajectories of residual and terminal flow error
are not monotone. At 20 Pa, moving from one to two 12-step blocks reduced
first-solve RMS pressure error from 0.61247 to 0.16032 Pa but increased
flow error from 0.01264 to 0.01713 Q.

## Isolated Native results

RW 1.7.5028 rev893, C-v1, OrdinaryDirect RhsOnly, 40 measurements,
zero warmup, Profile Off, two active floor ports, no duct or joint coarse
support on every cycle. Each launch uses a fresh isolated copy. The test
DLL inserted the starter into detached state before the first ordinary
window and required a matching starter count on each completed solve.
The archived trial window pressureIn is therefore **post-starter**.
Each launch has 960 guarded SOR sweeps in addition to the starter work.
Clocks differ, so this is a same-operator comparison at each sampled
Record. The original R11Open thresholds used by the existing inspector
are diagnostic for this geometry.

| Seed Pa | Starter | Q error 1 / 20 / 40 | Outcome |
| --- | --- | --- | --- |
| 20 | None | .917771 / .009261 / .003670 | first flow FAIL |
| 20 | 12 | .008344 / .001820 / .000300 | bounded PASS |
| 200 | 12 | .290158 / .002533 / .000617 | first flow FAIL |
| 20 | 36 | .007339 / .001070 / .000671 | bounded PASS |
| 200 | 36 | .007128 / .000859 / .000114 | bounded PASS |

The 200 Pa 12-step arm cleared the transport check that rejected 0029.
Its first recorded magnitude was 0.110206 Q. The independent flow error
still exceeded 0.1 Q. On that same stored first-window input, a further
12 steps plus SOR24 left 0.173542 Q error. A further 24 plus SOR24 gave
0.007128 Q. This motivated three equal restart blocks at both seeds.
No relaxation, fixture ordinal or pressure-dependent rule was introduced.

| 36-step seed / solve | Pressure RMS / max Pa | Scaled residual RMS / max Pa |
| --- | --- | --- |
| 20 / 1 | .029796 / .575015 | .00005601 / .00128492 |
| 20 / 20 | .008232 / .164310 | .00001387 / .00035138 |
| 20 / 40 | .004797 / .096628 | .00000816 / .00022190 |
| 200 / 1 | .128074 / 2.395520 | .00023600 / .00493059 |
| 200 / 20 | .003768 / .075366 | .00000682 / .00017150 |
| 200 / 40 | .002623 / .052054 | .00000438 / .00011000 |

The 36-step managed 20 Pa control replays took 151–152 ms including
SOR24 versus 93–94 ms for SOR24 alone (single warmed measurements,
not gameplay timings). Three 12-step blocks require 39 operator and
preconditioner applications, 234 orthogonalization dot products, and up
to 13 basis vectors per block, about 6.5 MB of basis storage alone on this
grid. Allocating this scratch anew each solve is costly. The bounded
trial establishes an accuracy/cost point. A production work limit, stable
scratch ownership and a runtime unresolved-error policy remain undecided.

All 15 observed Native solves had six unchanged operator
boundaries each. Y and F0 did change between solves. For example the
control balanced F0 progressed from zero to ±0.033147 and ±0.038092.
0037 also changes active-cell membership between samples. Each new
solve rebuilt the factor and basis. Actual within-solve coefficient
changes, other port graphs, and resource saturation remain unqualified.
Retain the original update callbacks and reject stale factors. A future
test needs a genuinely changing operator before extending this scope.
The 36-step Native temperature minima were 10.9214 and 10.9145 °C.
Physical HOLD remains separate from all six numerical comparisons.

## Evidence and reproduction

Downloads bundle `AO-phase35-b10-0044-convergence-80459208.zip`,
SHA-256 `8a83695cd30edb71d216de2d6bf87c27b80b105b38348fd354b54714ffba513e`.
All 137 payload hashes rechecked. Extract to $evidence. Directories
control, ic12-20, ic12-200, ic36-20 and ic36-200 contain the raw data.
The audit directory holds the temporary compiled source variants,
preimages, build identities, run logs, comparisons and the R02 summary.
The temporary trial source is intentionally outside the normal build.
The 12-step DLL SHA begins B1D739CD and the 36-step DLL B81F5098.
Inspect the bundle's source snapshots for the actual kernels. The game
receipts count only ordinary SOR sweeps. The experimental build identities
and completion-counter assertion distinguish those arms.

```powershell
dotnet build Tests/B10NoCoarseSchedule -c Release
python Tests/RuntimeRegression/audit_b10_convergence.py "$env:USERPROFILE/Downloads" "$env:TEMP/comparison.json" --native-root "$evidence/control"
foreach ($arm in 'ic12-20','ic12-200','ic36-20','ic36-200') {
    python Tests/RuntimeRegression/inspect_b10_no_coarse.py "$evidence/$arm" --output "$env:TEMP/$arm.json"
}
python -m unittest discover -s Tests/RuntimeRegression -p 'test_*.py'
```

The original managed schedule replay passed, including the balanced F0
tests. Python ran 1004 tests with 2 skips. The ordinary RW17 build
reported five warnings (CS0219, CS0162, CS0618) and zero errors.
The final deployed DLL matches the control SHA-256
`E264FFD1D8AEED1E2B1FD1E7AE75DBDB78ACCFC0CD7E70FB933EC05CA865F6CD`.

A separate 200 Pa launch at 21:29:04 failed before fixture load. Steam
login completed at 21:29:10 and Workshop refresh at 21:29:14. The supplied
log reports Steam initialization failure and six missing Harmony
CodeInstruction loads. The isolated ModsConfig reverted to Core plus
expansions. With Steam ready the identical trial DLL loaded Harmony,
Core and AO, then completed a fresh 40-cycle window. No in-flight state
was resumed. The failure and successful measurements are separate.
