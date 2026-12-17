# B03b technical summary — current retained implementation

> Retained B03b-specific implementation summary. For the B04 extension and current next action see [59](59-b04-closure-and-b05-handoff.md); the old B04 handoff is a historical reproduction reference.

Companion to the [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md).
The following describes the reviewed 0042 source tree, not the production
default. The shared C# tree is `1.6/Source/AtmosphereOverhaul/`; RW17 consumes
it recursively. No common-source relocation was performed.

## Equation and represented arithmetic

At a prepared pressure solve, define `p` in solver pressure units, `A` as
represented atmospheric stencil, `b = rhs + alpha*pn`, `S` the injection map
from ordered grille ports to cells, `Y` the prepared native response matrix
and `F0` its affine offset. `F(p) = F0 + Y S^T p` and
`B = A + S Y S^T`; `r = b - A p - S F(p)`. A cell may own multiple ports in
the general algebra; current Native fixture has two floor grilles, fixed
order and one component. `DuctNetwork.EvaluateFlows` writes only supplied
output; `Record` stores exact flow and pressure for `FinishStep`. Do not
mix pressure in Pa with solver units or standard-volume flow: gauge Pa is
`p*PaPerUnit`, standard-volume Q is `F/FPerQ`.

`GuardedPortBlock.cs` uses the sequential represented float32 diagonal
`X[c-1]+X[c]+Z[c-w]+Z[c]+alpha[c]+beta[c]` rather than an unrounded
symbolic identity. Implicit unique-port block uses `B_PP` and fixed current
neighbor values; direct factor/store is guarded by interval energy on
actual stored values. Eligible coarse uses `Z^T B Z` and fresh `Z^T r`
(here Z denotes basis, not the face array), not legacy independent enclosure
shift. Coarse groups are existing native closed-component membership, frozen
inside the transaction; absence of groups is legitimate base-only solve.
No unsupported topology is made eligible simply by current zero nozzle rate.

Nonport SOR uses original red/black omega map. Unit Jacobi retains direct
store; WeightedJacobi23 uses `old + JacobiWeight*(gs-old)` with binary32
`2f/3f` (0.6666666865348816). `Omega` remains null for Jacobi and separate
from weight. Weight valid `(0,1]` and must be 1 when Omega is present.
Port and coarse direct corrections are NOT damped by Jacobi weight. The
weight is part of `DynamicOperatorEpoch.Change.Relaxation`. It was selected
by matched 0030 counterfactuals, not a universal optimization claim.

## Retained schedule and epoch

| Method | Window ends | Real coefficient updates | Coarse if eligible |
| --- | --- | --- | --- |
| SOR24 | 4,8,12,16,20,23,24 | 4,8,12,16,20,23 | 8,16,24 |
| Weighted23 / unit Jacobi23 | 4,8,12,16,20,22,23 | 4,8,12,16,20,22 | 8,16,23 |

Each 1–4-sweep window calls `GuardedPortBlock.Solve` independently;
coarse-before-update on coincident boundaries, no extra sweep, no committed
post-final coefficient update. Reassemble `B_PP` and projected matrices for
current epoch. `DynamicOperatorEpoch` owns exact finite numeric snapshots of
X/Z/alpha/beta/mask, pn/rhs, Y/F0/ordered ports, groups, air/prepare metadata,
scales, limits, relaxation configuration. Signed zeros compare equal for
numeric identity; exact restore checks use bitwise equality separately.
Pressure/flow changes alone do not renew epoch; no-op cache initialization
is not operator change. Invalid captures leave prior lease; stale/foreign
leases and unobserved changes reject. Do not key factors by relative drift
or topology stamp alone. Current `DuctPrepareSerial=1` means a single
prepared transaction, NOT a real multi-cycle generation counter.

## Native call path and ownership

- `RimWorld/AtmosphereMapComponent.cs`: owned fixture setup, PrepareDuctStepUnsafe,
  `ProjectAndFinalize`, post-solve gradient and transport; map synchronization
  guards quarantine disposable trials. Ordinary ambient refresh unchanged;
  owned trial uses the shared expected ambient selector.
- `Simulation/LocalAtmosphereEngine.Compressible.cs`: pressure setup and
  `BeginChoke`/sky, native dispatch; `DynamicGuardedRequested` selects the
  explicit isolated candidate, not ordinary production. `B03bLiveStopAfterSolve`
  stops projection/fault trials before gradient. Transport allowed only by
  separate canonical proof authorization.
- `Simulation/LocalAtmosphereEngine.DynamicGuarded.cs`:
  `SolveDynamicGuardedNative`, `DynamicChokeCheckpoint`, `DynamicCheckChoke`,
  `DynamicApplyChoke`. Check prepared network, unchanged port mapping, exact
  Y/F0/scale and enclosure stamp; select support once. Checkpoint live pressure
  read/write, working/recorded flow, PortEvalUnits, duct scratch references,
  Recorded and sweep/coarse flags, face/sky and rhs, choke base/multiplier/cache
  references/stamps. Immutable inputs checked (mask, alpha, pn, omega, roof,
  enclosure, base coefficients, velocity, temperature). Current adapter
  explicitly restricts fixture C, RhsOnly, two floor grilles, one component,
  no sky/nozzle/active fan, divisor 1, 23/24 sweeps and known sample ordinal.
- `Simulation/DynamicGuardedSolve.cs`: `Run` detached-only, `RunNative`
  observational evaluator; `Detach` and `WindowInput` preserve weight,
  clone caller input, expose only coefficient scratch on update, copy again
  after callback. Actual native `UpdateChoke` uses copy of scratch pressure;
  check represented pre/post rows and copy live X/Z/beta/rhs into scratch.
- `Simulation/LocalAtmosphereEngine.Choke.cs`: actual coefficient changes
  update signed RHS (`rhs_i -= df*ubar/h`, `rhs_j += df*ubar/h`) and sky beta.
  `ReconcileChokeReset` restores represented face/sky and RHS before invalid
  stamp cache reset; return positive repack signal when rows change. 0042
  removed `UpdateChokeWithInputs` and the detached manufactured override,
  not the fix or ordinary limiter. Retain existing choke physics.
- Terminal: final window pressure and exact affine flow on final accepted
  epoch. Extra hypothetical choke update on final pressure for drift only;
  restore checkpoint in finally before publication. Require no premature
  Native write, exact final response and matching represented rows. Copy p
  and exact flow, set sweeps, `DuctsEndSolve` invokes actual Record; compare
  FRecorded and PortEvalUnits, publish proof only after validation.
- Rejection: `DynamicStateCheckpoint` restores coefficient and pressure/flow
  mutation sets independently, attempts diagnostic abort/acceptance deletion,
  quarantines fixture; never fall back to unsafe Legacy solve. Update4,
  Scratch8 and actual post-Record faults verified. Entry is after setup, not
  whole simulation step. Do not claim topology/fan/pump writes are covered.
- Transport: existing `CompleteDuctStepUnsafe`, `FinishStep`, `Advect`,
  pending gas step and ordinary main-thread completion. Isolated authorization
  binds canonical projection SHA-256 and accepted fixture; check producer /
  consumer identity, exactly one successful cycle and zero pending gas.

## Regression separation and reproduction

`Regression/B03b/` contains seven retained partials (see its README). Candidate
handles request authentication and binary/JSON; Observation captures matched
Legacy/CoupledCoarse and shared serialization; Live owns fixture seed,
ambient and quarantine; Rollback records snapshots; Transport stages
authorization, physical envelope and synchronization. Still compiled in same
assembly, still coupled by explicit hooks. This is a source-layout boundary,
not an independent production library. Native adapter generalization belongs
in B04, not an environment-flag bypass.

`Tests/RuntimeRegression/run_b03b_baseline.py` is the frozen collector, with
50 expected source blobs, 23 staged source blobs, exact branch/ancestry and
fixture identity. Python independent readers validate raw represented
coefficient updates, port/coarse certificates and terminal evidence. Candidate
v2 preserves original four-arm wire, v3 adds explicit weight and full-field
weighted replay. 0032 records canonical digests excluding only execution
MVID/run-ID strings. Rollback verifies actual mutated state and exact
restored entry; transport verifies exact projection authorization and
actual Advect/ledger/final arrays. Do not reuse those canonical digests for
a different topology. Historical screen scripts and manufactured reader are
retained for offline evidence; no live manufactured launcher mode. See
[handoff](45-b04-handoff.md) for executable commands.

The pre-merge A/C cleanup relocates the C fixed Native adapter to
`Regression/PhaseC/LocalAtmosphereEngine.GuardedPortBlock.cs` without changing
its contents. B still calls its shared equality/evidence helpers. See the
[A/C audit](../04-ac-integration-and-cleanup.md) and [C summary](../phase-c-base-coupling/29-c-technical-summary.md).
Historical paths in earlier evidence records remain valid at those revisions.

## Coverage limits and unresolved design

Live X change was actually observed; detached manufactured evidence covers
nonzero RHS/sky/reset but does not establish live RHS/Z/beta change. Fixed
coarse support, passive F0 zero, no topology change within a solve; one
cycle on a single mixing key, no actual species fields. Guarded C exact
port/coarse arithmetic is reused; SOR full nonport bitwise independent
replay is not claimed (weighted boundaries are independently replayed).
Small residual is not necessarily fast physical pressure decay. 50 m/s
regional exceedances, slow weighted lobe pressure relaxation and all
historical failures remain visible. No long-run physical, timing, general
stability, RW16 or production acceptance. Keep B04/B05/D separate.
