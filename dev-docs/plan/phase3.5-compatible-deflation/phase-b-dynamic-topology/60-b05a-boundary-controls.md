# B05a-0001 — boundary and nozzle source audit / matched controls

Date: 2026-12-08. Historical collection contract; 0001 actual controls 10/10 complete. See [62](62-b05b-sky-open-first-trial.md) for results and subsequent trial.
Base branch `feat/phase35-b04-dynamic-topology`, exact closure commit
`3fb1da7dae330b9ff0dd26cf4d11d516d6ce76d2` (parent `e246a39556c9e65e5a386f563c183d36d6962c79`).
Read [B04 closure](59-b04-closure-and-b05-handoff.md), [master](../00-master-plan.md),
[matrix](../02-regression-matrix.md), [backlog](../03-decisions-and-backlog.md),
[advanced C procedure](../../phase3-runtime-regression/03-advanced-scenarios.md),
[nozzle/choke model](../../../simulation-model/08-nozzle-and-choke.md),
[duct coupling model](../../../simulation-model/08-duct-coupling.md) and
[local source ledger](../../../simulation-model/12-local-source-and-ledger-contract.md).
No prior conversation is required. The remote closure commit is confirmed;
0019's local result ZIP was not submitted. This increment independently gates
HEAD, source identity, fresh build and deployed DLL. No B04 replay required.

## Source audit and design constraints

Source paths below relative to `1.6/Source/AtmosphereOverhaul/` at the exact
closure commit. Retain the upstream physical model; do not implement new CFD.

- `Simulation/DuctNetwork.cs` (`9d9e80f08cb83b66dedd834b965e518677f87c03`):
  PrepareStep solves the network using sky conductance/head as a terminal
  in the hydraulic system (lines 489–507, 692–701), then obtains the packed
  grille response Y and F0 (582–587). Sky terminals do not become additional
  atmospheric port cells. Capture original grille ordering including the
  closed room grille corresponding to the sky cowl; `SkyGrille` and `SkyKey`
  link that topology. A sky-connected response can have nonzero row sums;
  do not require the passive closed-network common-mode null. Reuse actual
  Y/F0, do not synthesize an atmospheric sky row from a cowl. `EvaluateFlows`
  (752 onward) and `Record` (777 onward) use the full original ordering.
  `FinishStep` (808 onward) obtains current SkyQ from the recorded port
  pressure and prepared network. Before FinishStep, SkyQ is history, not
  current accepted transport. Atmospheric `compBeta` is distinct from the
  duct hydraulic sky terminal.
- `Simulation/LocalAtmosphereEngine.CoupledCoarse.cs` (`97b29bb1da98a41a1f5462f5e7c06fd59ce38a24`):
  groups are derived from current air-mover components; open components and
  all nozzle-touched components are excluded. A zero requested nozzle does
  not remove its footprint exclusion. Existing control group status and
  cell IDs are recorded; do not bypass this predicate. B05 candidate may
  still accelerate disjoint eligible A supports, not the excluded duct group.
- `Simulation/LocalAtmosphereEngine.Compressible.cs` (`5bcd0ff06a2d2657d46dff8f897f8ab6ff10d9c5`):
  vent conductance, choke setup, full storage/RHS construction and DuctsBeginSolve
  precede dispatch. Legacy updates choke within the solve; existing
  CoupledCoarse path in `LocalAtmosphereEngine.CoupledDucts.cs`
  (`67e047fd7688462c313a3942582744019c56a141`) uses fixed rows, lagged duct RHS,
  original nozzle pressure edges per sweep, then exact terminal flow/Record.
  A matched trajectory difference is not attributable to one algorithm alone.
- `Simulation/LocalAtmosphereEngine.Nozzles.cs` (`27a160d92c29e8a4ae13458412d768e88acc729c`):
  `NozzleDiagonal` is face sum, not alpha+beta+face sum. `SolveNozzlePressureEdges`
  first applies the old rate (with omega), reconstructs free pressures using
  unweighted resistance and computes a clipped affine response including
  optional inlet-availability limit. Spread inlet uses actual normalized weights
  and weighted resistance; pressure updates have particular ordering. Do not
  replace this with a guessed symmetric conductance in B or count the old-rate
  adjustment twice. At R12Zero footprint remains even if rate is zero.
- `RimWorld/AtmosphereMapComponent.RegressionFixture.cs`
  (`5a02431fa68c71167d26eebce2146665351e524e`): advanced C replay only supports
  Legacy/CoupledCoarse in existing scope. R11 modifies exterior cowl/open room;
  R12 injection (893–897) creates an unpinned pressure-only pump after ordinary
  jet preparation, requested .02 solver units (zero for R12Zero), head 100,
  inlet spread 2 for inlet/zero only. This is NOT a real building transport
  trial. Scenario CSV captures actual synchronized active sky count and SkyQ.
- `Simulation/JetTransport.cs` (`3c882609fd3776d671918cf49fa1637528583537`):
  separate limited accepted volumes and mixing/momentum/volume source path;
  actual building registration, accepted volumes and rate conversions remain
  B05c obligations. No inference of conservation from a pressure-only nozzle.
- `Simulation/LocalAtmosphereEngine.Choke.cs` (`595413a68348ef2bab7eb14412b9dc5c9235ad29`):
  pressure-ratio threshold .9 and low upstream threshold 1000 Pa; nominal
  200 Pa seed may not trigger coefficient changes. Setup/Record equality on
  fixed CoupledCoarse is an observation control, not actual nontrivial epoch
  coverage. Need actual Native changing coefficients in B05/B06 before B/D.

## Frozen collection protocol (not candidate limits)

Use the same prepared C v1 save, SHA256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`,
geometry 12/12/9/1, default 200/200 Pa seeds, 40 measured cycles, zero warmup,
SOR24, Profile Off, MatrixTrace, RimWorld 1.7.5028 rev893. Same source, DLL,
fixture, mod set and scenario commands across all arms. Legacy and
CoupledCoarse for R11Sky, R11Open, R12Inlet, R12Outlet, R12Zero (10 arms,
400 cycles). Equal cycles do not imply equal elapsed game ticks; compare
actual elapsed ticks and sources. No new fixture, no seed escalation,
no B04 trial flag, no fixed165 or B04 pressure/flow cap. Keep all old
validators. Stop on unexpected failure and export the exact aborted run.

Extend only existing `B04CaptureControlRows` / `MatrixTraceSession` observation
with distinct `B05_CONTROL_ROWS=v1`, scoped to C v1 advanced CoupledCoarse.
Historical B04 protocol and selected ordinals remain unchanged. Selected
B05 solves 1/20/40 (no in-window topology commands): setup and recorded full
represented stencil, pressure, omega, exact/working/recorded flow, raw Y/F0,
ordered incidence, roof/component/enclosure membership, ambient/dt, actual
sky terminal identity/active state and nozzle request/head/rate/pinning/
footprint/weights. No pressure, RHS, topology, nozzle, or flow writes by
observer. Retain `ao.coarse-matrix-trace.v1` with optional independent
`b05ControlRows` section schema `ao.b05.control-rows.v1`. Six snapshots per
CoupledCoarse arm; 30 arrays total. Selected group cell IDs in existing trace.
Legacy uses existing matrix trace/trajectory only, NOT B05 full rows. B05
observer captures no sky network-private factor or current pre-Finish SkyQ;
use synchronized scenario.csv for actual sky flow. No in-solve epoch or
actual transport acceptance is inferred. No worker evidence output beyond
existing trace accumulation/export. Native observation flags off by default.

`inspect_b05_controls.py` validates evidence identity, complete 40 solve
ends, actual method/dispatch, scenario sky/nozzle counts, fixed operator
pairs, ordered raw affine evaluation, final Record, selected group membership
and excluded duct-group behavior. It intentionally does not impose candidate
quality/physical thresholds. All existing launcher validators still run.
Use this and raw `trajectory.csv`, `flows.csv`, `scenario.csv`, `thermo.csv`,
trace, run/launcher/evidence metadata and exported failure logs to derive
pre-candidate gates. For R11 independent direct reference, include actual
represented fixed boundary values and native float32 diagonal, raw Y/F0.
For R12 do not label a nozzle-omitting reference a full direct solve; separate
pressure-edge response and residual from actual transport accounting.

## Next decision after data review

Review matched controls, actual boundary support, raw row validity and
terminal flow. Freeze scenario-specific numerical/physical/intermediate
thresholds in a new documented protocol BEFORE arming B05b candidate. Do
not reuse 2,000 Pa or omega=1.65 merely because B04 used them. R11 first:
minimal actual affine/sky support with no eligible duct-group case.
R12 next: actual pressure edge ordering, compatible operator/split handling,
source/transport ownership and real building trial as specified in 59.
No Jacobi tuning, new physics, general solver research, or performance refactor.
No commit in this observation increment. User runs locally, uploads evidence.
