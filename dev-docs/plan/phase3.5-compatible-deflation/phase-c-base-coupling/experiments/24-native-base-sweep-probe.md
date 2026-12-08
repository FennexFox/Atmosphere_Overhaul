# Phase 3.5-C — native nominal base sweep probe

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

This increment preserves the existing solver, including its .2 working-flow
relaxation, coarse correction schedule and final flow recording. It collects
one before/after sweep pair (before the first coarse correction) from the
nominal passive C fixture. This is a source-linking probe, not a new algorithm
or a gate closure. The prior stationary study is included in the same patch.

## Requested evidence

One prepared C Default replay each for SOR24 and Jacobi23, 200 Pa duct and lobe
seeds, no warmup, one numerical cycle, MatrixTrace and CBaseSweep, no other
probes or stiffness overrides. SOR uses the actual per-cell omega, Jacobi
uses 1. Both grilles must be open floor ports in one passive duct component;
no sky duct ports, fans running or nozzle pumps. The surrounding atmosphere
may be open or have beta terms. The trace records both the initial and relaxed
working flow, affine Y/F0 and recorded state without committing transport.

The captured support consists of active cells within a 7-by-7 patch around
each port plus their nonzero-face one-cell halo. Each halo row includes its
old neighbour pressures so the first red colour can be independently
recomputed even at the edge of the target patch. The binary32 validator
replays all target cells and the red halo for SOR; for Jacobi only the target
cells are required. It verifies fixed row data, exact native diagonal
rounding, face/pressure consistency, effective RHS, affine flow and lag
update, unchanged unrecorded transport state, trace identity and dispatch.
An invalid capture fails the evidence validator, not the existing solver.
This bounded diagnostic is opt-in and captures no additional solver sweep.
The validator checks the exported support/halo consistency; it does not
independently inspect the entire map to certify mask completeness.

The full C external air component was previously observed to contain ~58k
cells; this probe does NOT capture its complete operator. Spectra and finite
powers computed from the recorded patch hold the exterior halo fixed and are
conditional stationary-map diagnostics. The actual one-step replay does not
hold the red halo fixed: it reconstructs its update from recorded old values.
Do not conflate these two comparisons or use conditional rho to certify the
whole-map, coarse-composed or dynamic iteration. The native first-sweep
results must be supplied before any claim of source-linked agreement.

## Offline tests

`audit_c_base_coupling.py` compares lag factors .2, .1, .05, .02, .01 and an
exact unique-port-cell block with frozen coefficients, reporting finite-power
norms through 24 sweeps in explicit Pa / flow-Q coordinates. Mixed-unit norm
magnitudes are scale-dependent and are not physical energy. Six additional
manufactured operators (12 method combinations) include no ports, duplicate
ports, stiff cross-port modes and positive sky storage; prior 08i 200/800 Pa
conditional 35-cell records are also accepted (assumed SOR omega 1.5 there).
The original `audit_base_coupling.py` study retains its own static-adaptive
comparison and dimensionless characteristic scales. Neither is an exact
native implicit implementation. The guard rejects non-SPD or ill-conditioned
implicit blocks. No native rollback is implemented or certified here.

### Recorded offline comparison results


The tested relaxation grid is `.2,.1,.05,.02,.01` for both methods. This is a
parameter sensitivity test, NOT an implemented adaptive relaxation policy.
The other candidate smooths nonport cells, then exactly solves the block of
unique port cells of `B`. For an exact SPD block, the energy decrease is
`-0.5 r_P^T B_PP^-1 r_P`; duplicate grille ports must share a pressure DOF.
The offline candidate rejects singular/ill-conditioned blocks (condition
number above 1e10) and unsupported atmospheric rows. The hypothetical block
solve adds work; equal sweep counts do not imply equal cost.

Six independently specified 6-cell SPD systems, each with Jacobi and
heterogeneous-omega red/black SOR: single port, passive common-mode null,
duplicate ports, sky/boundary diagonal, stiff cross-port response, no ports.
All 12 implicit comparisons had rho < 1 and nonincreasing energy along the
specified nonzero test vector for 24 iterations (23 included). Three current
lambda=.2 maps had rho >= 1: duplicate-port Jacobi (1.01973), stiff Jacobi
(13.11055), and stiff SOR (13.42741). The stiff case has max Y_ii/d=47.9452;
its implicit rho values are 0.95778 and 0.90886. None of the five tested
relaxations stabilized that Jacobi example. A tested SOR relaxation .02 was
stable there, but this is not a general selection rule.

Two previous 08i baseline captures (200 and 800 Pa, run IDs
`20261207_140542_522_6f507a6e4c2e424da6375972990357de` and
`20261207_140837_283_62e86ed7f1cd44a3821611f2498dacbd`) have the same
35-cell conditional operator and measured max Y_ii/d=0.0238138866.
Their external port is in open atmosphere, not in a second complete enclosed
room. The external port is held fixed for this diagnostic. Conditional
Jacobi with lambda=.2 has rho 1.0000011063; illustrative SOR omega=1.5 has
rho 0.99456710. These are not native sweep replays, since the duct-room
omegaMap and changing outside field were not captured. The near-neutral
Jacobi result must not be called a native runaway. Existing frozen validators
were run before reusing these rows.

## Run and acceptance

Use `RunRegression.ps1 -FixtureBase <C> -Solver CoupledCoarse -MatrixTrace
-CBaseSweep -Measure 1 -CloseOnCompletion` with the normal SOR24 fixture,
then repeat with `-JacobiSweeps 23`. The launcher checks the same constraints
and its existing evidence gate calls the new first-step validator. Preserve
both runs, including any failure, in an export. The offline CLI accepts the
original run directories via `--native` and reports conditional metrics;
no R14-C stiffness experiment is authorized by this patch.

Acceptance here: both nominal native first sweeps reproduce the observed
binary32 target stores, and working/recorded flow checks pass, without
changing the existing regression gates. If unsupported or failed, preserve
the trace and investigate before implementing a native implicit block.
The original Phase 3.5-C gate still requires guarded rollback, nominal
references and bounded R14-C verification; full-map stability and performance
are not established by this probe. No new phase or production switch.
