# Phase 3.5-C — stationary base coupling comparison

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Status: offline study only. Follows the [C gate](../../02-regression-matrix.md).
No production algorithm or native stiffness change; E4 stays concluded as a
measurement milestone. Compatible packed SOR, assembly reuse and diagnostic
separation remain optimization backlog items rather than new C prerequisites.

## Source-linked real-arithmetic map

`LocalAtmosphereEngine.CoupledDucts.cs`: `PrepareCoupledDuctRhs` maps each
grille to its port cell; `RefreshCoupledDuctRhs` subtracts the sum of lagged
working flows; `RunCoupledCompressibleIterations` executes the two red/black
passes or Jacobi sweep (then nozzle processing, excluded here); and
`RefreshCoupledDuctFlows` uses lambda=0.2 before the final exact evaluation.
`LocalAtmosphereEngine.cs`: `CompressibleSweepPass` and `CompressibleSorPass`
use face weights, storage alpha, sky beta and alpha*pn+rhs. Freeze A, incidence
S (including duplicate port cells), response Y and F0. Define the sweep by
p'=M p+N(b-S f); f'=(1-lambda)f+lambda(F0+Y S^T p'). The homogeneous error
map has blocks M, -NS, lambda Y S^T M, (1-lambda)I-lambda Y S^T NS.
M,N are constructed from diagonal Jacobi or the ordered red/black update
matrices with the supplied per-row omega. Independent scalar-loop tests check
one-step algebra; this is not a replay of the native float32 arithmetic.

Comparison: (i) native lag factor .2; (ii) conservative static impedance
bound lambda=min(.2,1/(1+trace(Y S^T diag(A 1)^-1 S))); (iii) hold port cells
fixed while sweeping nonport atmospheric rows, then solve the unique port-cell
principal block of B=A+SYS^T with current nonport values, refresh exact affine
flow. The exact SPD block step decreases quadratic energy. Red/black SOR on
nonport coordinates also decreases energy for 0<omega<2. Jacobi on nonport
rows with nonnegative symmetric faces and positive storage is contractive in
the corresponding energy norm (its diagonally scaled SPD spectrum lies in
(0,2)); the following block step remains nonexpansive. These are ideal real
arithmetic arguments, not float32 store or dynamic-operator guarantees.

## Fixed comparison and results

`audit_base_coupling.py` runs eight deterministic manufactured systems (single
reservoir, two-port common-mode null, adjacent ports, duplicate port cells,
sky storage, two stiff cases, heterogeneous storage) and optional 35-cell
conditional snapshots. Both Jacobi23 and SOR24, no coarse correction. All
three algorithms start from the same p and exact initial working flow, and
use the same coupled direct reference. Spectral radius is reported only for
this stationary map. Finite power induced 2-norms are reported both in the
numerical Pa/Q coordinate convention and after dimensionless normalization by
initial/reference characteristic scales; mixed-unit norms are not a physical
energy metric. Manufactured scales are unit conventions only. Offline stop
if a nonfinite iterate or pressure/working flow exceeds 100 times the
initial/reference characteristic envelope. A stopped run is not a pass.
The offline cap is NOT a proposed native safety limit.

Input snapshots: 08i terminal ZIP, baseline runs
`20261207_140542_522_6f507a6e4c2e424da6375972990357de` (200 Pa) and
`20261207_140837_283_62e86ed7f1cd44a3821611f2498dacbd` (800 Pa). The duct
rows and response are reconstructed using the prior restricted validator;
the exterior port is held at its *initial* pressure and folded into F0.
The native per-cell duct omega was not captured; the SOR comparison assumes
1.5. These two cases use the same conditional operator, not independent
native operators. Both are models derived from already-audited records,
not an actual full native sweep. See AO-phase35c-base-coupling-offline.json
for all numeric results.

20 combinations per method: lagged .2 spectral radius <1 in 12/20,
static adaptive in 20/20, implicit in 20/20. Lagged .2 stops on the four
stiff manufactured combinations. Static adaptive does not stop under the
chosen offline cap, but both stiff cases retain energy errors hundreds to
thousands of times their initial values after the budget. Implicit completes
20/20, with no observed material per-sweep energy increase (numerical
comparison tolerance 1e-12*max(1,E0)). It is not uniformly faster to converge:
for the 200 Pa conditional SOR24 case final energy ratios are 0.7490, 0.7376,
0.7752 respectively. No candidate is selected for production.

## Outstanding C gate (not additional algorithm stages)

The present captures omit the full atmosphere connected to the outer port,
actual omega there, and per-sweep working-flow/pressure trajectories. Before
changing the solver, collect one complete bounded native operator and a
source-linked sweep at nominal settings: all represented port-connected
atmospheric cells, base RHS, native float diagonal and ordered face weights,
port incidence and full Y/F0, actual omega per cell, pressure and working flow
before/after a sweep, explicit coefficient-version/unsupported-nozzle checks.
Keep the old evidence gates intact. The model must reproduce native ordering
and account for float32 stores before claiming native one-step agreement.
Then implement/verify guarded implicit port block (reject unsupported or
ill-conditioned systems before writing, check actual stored pressure energy,
restore all affected pressure buffers and working flows on a failed trial;
no rejected state enters transport). Pre-register native intermediate limits
and rollback semantics against nominal and historical evidence before the
bounded R14-C divisor-128 repeat; no stronger live escalation. The original
C gate remains open. No performance or production conclusion from this study.
