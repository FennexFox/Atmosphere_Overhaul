# 126 — Production admission and recovery: post-merge contract audit

**Current B10 execution-boundary checkpoint (0012r verified):** [137 — verified scope and next-agent handoff](137-b10-execution-boundary-checkpoint.md). 947 Python PASS / 2 SKIP, five managed suites, RW17 Release and 40 ordinary-owned nominal collections PASS; 0011a AfterQueue/AfterDrain containment PASS. Execution-boundary development checkpoint only, not B or production closure. Legacy default; generalized R01 and integrated A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED. Older current/next/pending statements below are dated historical snapshots; 137 governs next actions.

Status: B10-0001 proposed designation, static design increment after PR #4.
No runtime implementation, cap change, gate amendment, production enablement,
physical approval, or new simulation. Legacy remains default. Generalized R01
and integrated A/B OPEN; D NOT RUN; Phase 4 BLOCKED.

## Baseline and evidence boundary

PR #4 merged into develop on 2026-12-10 at 04:06:07 UTC, merge commit
`b0434ce8c169791c996c942c3574466306e8477e`. Its final head
`21ac85112139a58ff1c9aae3b7ed64ccea42526a` follows tested local commit
`766b5da0657e6bc5be72e5ee8b8eabe524cd9308` by one removal of `.coderabbit.yaml`;
GitHub comparison from PR head to develop reports no changed files. All eight
original inline threads are resolved. Review-0009 verification is recorded in
PR comment 7574597170 and [125](125-pr4-consolidated-review-closure.md):
934 Python PASS / 2 SKIP, five Managed suites, RW17 build/deploy and 120 new
Native cycles. Raw archive and DLL were not independently replayed in B10-0001.

Read [116](116-b09-pr-readiness-and-handoff.md), [93](93-b09-integration-audit.md),
[110](110-b09-high-pressure-checkpoint.md), [111](111-b09-admission-contract-audit.md),
[94](94-b09-r01-decay-contract.md), [125](125-pr4-consolidated-review-closure.md)
and the [matrix](../02-regression-matrix.md). Keep earlier owner amendments,
including AO_Test/exact 31-cell exclusion, SOR24 critical path and powered
WeightedJacobi23 deferral. No C# relocation or generated-file cleanup.

## Source findings at merged HEAD

Paths below are relative to `1.6/Source/AtmosphereOverhaul`. Line numbers refer
to the pinned merged revision; verify against the exact blob inventory.

| Boundary | Observed implementation | Implication |
| --- | --- | --- |
| `Simulation/LocalAtmosphereEngine.Ducts.cs:20–55` | Dynamic preparation selected by regression/guarded request; otherwise ordinary preparation. `PrepareDuctsCore` mutates network preparation and room resistance. | A production request must own preparation and dispatch consistently, not merely select a solver later. |
| `Simulation/LocalAtmosphereEngine.DuctPreparation.cs:15–98` | Response captures topology stamp, port identities, order, openness, Y/F0 and conversion factors; lease acquired, Record receipt marked, Finish consumed. Prepare failure can clear Ducts; abandoning tokens is not restoring all network state. | Reuse lease, distinguish authority from response validity. Do not treat token retirement as whole-cycle rollback. |
| `Simulation/LocalAtmosphereEngine.Compressible.cs:189–270` | Vent/choke setup, pressure copy and DuctsBeginSolve precede dispatch. Affine selected by B04/B05/B06 flags; otherwise dynamic guarded, ordinary coupled or Legacy. Choked jets recorded after dispatch. | A rejection at affine entry is already after mutations. A route change after setup needs explicit state equivalence. |
| `Regression/PhaseB/LocalAtmosphereEngine.AffineAdmission.cs:99–166` | Request classification plus active diagnostic identity, exact marker/fixture/settings checks. | Regression authentication and arbitrary-map numerical eligibility are different predicates. |
| `Simulation/LocalAtmosphereEngine.B04Affine.cs:154–240,525–605` | Shared affine transaction validates fixture before checkpoints; Record, pressure and rates written before evidence/session completion; catch restores selected coefficients and pressure/Record arrays and abandons preparation. | Reusable mathematical core, but transaction remains diagnostic-owned and its checkpoint is local to solve. A general fallback cannot reuse it as a full-step checkpoint. |
| `Simulation/LocalAtmosphereEngine.Ducts.cs:176–235` | Finish consumes receipt, mutates duct state, advects node fields, and updates room fields. | Record receipt is necessary but not a proof of transport atomicity. Finish failure is a separate recovery class. |
| `RimWorld/AtmosphereMapComponent.cs:2390–2490,2511–2600` | Worker applies ground, sources, provisional advance, air movers/jet/duct, projection, wall leakage and transport before publishing snapshot. Subcycling repeats mutations. Ordinary CompleteFinishedSimulation logs exception, then proceeds to synchronization, gas completion and increments completedSteps/lastSynchronizedSimulationTick; only regressionLastCycleSucceeded records failure. | A solver-local throw/rollback cannot authorize retry of the same cycle or guarantee ordinary completion is safe. This is a static observation, not a reproduced ordinary-gameplay fault. |

Paced regression quarantine and prior queue-publication fixes are valuable but
are not general production recovery. The source audit does not yet establish
all side effects of gas, temporal subcycling, save or external APIs. Do not
claim a verified full mutation ledger or an existing arbitrary-map failure.

## Proposed design: separate three contracts

1. **Selection/authority**: a single immutable per-step selection captured by
   the owner before preparation. Ordinary Legacy remains unchanged. Regression
   protocol authorization stays in its existing adapter. Production opt-in is
   a distinct future entry point and must not be derived from diagnostic
   environment variables, marker, fixture ID, or measurement ordinal. Carry
   selection through Prepare -> Solve -> Record -> Finish; do not independently
   re-read mutable request flags for the new path. No public setting yet.
2. **Numerical eligibility and cost**: derive from actual prepared operator,
   current topology, selected support and physical boundary model. Validate
   membership, finite conversion factors, component ordering, response/epoch
   identity, exact terminal flow law and the existing residual/energy guards.
   Check cheap resource bounds before expensive allocations; recheck actual
   compact/block/coarse sizes after assembly. Coarse acceleration may be
   omitted only if the remaining operator and terminal evaluator are unchanged
   and the base path is independently qualified for that topology. Do not
   split a coupled block or truncate basis solely to meet an arbitrary cap.
3. **Publication and recovery**: authorize Record only for an accepted
   solution with current preparation. Carry a matching receipt to Finish.
   Classify faults by actual mutation boundary and recovered state, not by
   exception-message substring. No automatic retry, gas replay, or fallback
   after partial mutation without proved restoration/alternative ownership.

Keep B = A + S Ys S^T, actual r = b - Ap - S F(p), Z^T B Z and exact terminal
flow semantics. The regression per-Solve policy remains separate: its fixed
historical values are not universal production constraints. Prefer a small
common numerical input contract and thin adapters over a second parallel
solver. Do not introduce abstractions merely for the sake of generality.

## Failure decision table (proposal; no live behavior authorized)

| Failure/decision stage | Required safe outcome for future opt-in |
| --- | --- |
| No active duct coupling | Existing ordinary non-duct route, no affine lease. |
| Unsupported topology/resource before any cycle mutation | Structured unsupported reason. Select only a separately qualified alternative for this domain, otherwise do not start experimental cycle. |
| Preparation/assembly rejection after sources or provisional advance | No new Record/Finish. Retire only owned lease; distinguish partial cycle state. No same-cycle Legacy fallback or retry based on local rollback. |
| Solve rejection with proved local restoration | No Record or receipt; classify as solve-local restoration, not complete step restoration. A same-operator alternate solve may be considered only after proving setup-state equivalence and bounded cost. |
| Record failure | No Finish with stale or missing receipt; record whether live pressure/rates/flow restored. |
| Finish/thermal/queue/gas failure | No replay of partially applied work; distinguish committed/partial/unknown. Quarantine future opt-in work and prevent false successful-cycle bookkeeping. |
| Worker unsettled, cancellation, removal, save | Do not enter lock-taking cleanup while workers can own it; define safe settled-state save/reload behavior before enabling this route. |
| Repeated failure | Latch a bounded, visible reason per map/step; no retry storm or unbounded widening. Re-entry only at explicit safe boundary after qualification. |

Quarantine is containment, not physical recovery; pausing the game or disabling
experimental progression cannot count as passing a scenario. No silent fallback
to a known unstable coupled Legacy case. A duct-off operator is not equivalent
to the coupled one and would require an explicit model/coverage decision.

## Limits and initial iteration

`GuardedPortBlock.cs:12–14,133–139,465–489,577–596`,
`DynamicGuardedSolve.cs:115–148`, `AffineDynamicSolve.cs:28–47,100–160` show
current implementation resource bounds: 262144 cells, 16 compact ports, 64
block cells, 16 coarse groups, 4096 coarse support cells and <=64 sweeps;
core 2000 Pa / 200 Q configuration bounds coexist with much narrower historical
experiment limits. Treat resource limits as actual implementation restrictions
until redesigned, not physical laws. Do not assert arbitrary-map support.
`detachedHighSeed` is tied to 24 sweeps, 40Q, 2000Pa, initial coarse and a
special core scope (including passive two-port F0=0); it is not a general
initializer. A new policy must separate seed inspection, accepted iterate and
Record/transport, preserve all existing guards, and justify any change before
implementation. Initial improvement should depend on current state and
represented operator, not first ordinal. No higher-pressure test is proposed.

## Next implementation sequence and validation

B10-0002: complete mutation ownership audit of prepare, projection, duct
Finish, main-thread gas, save/removal, and temporal subcycling; identify the
last provably safe boundary for each fault. In the same increment design and
unit-test a small pure decision model for selection, typed rejection and
publication authorization, using existing Managed projects where appropriate.
Do not add an unused parallel gameplay implementation; if the audit changes
the contract, adjust the model before wiring it. Establish no-active-duct,
unsupported/pre-mutation, locally restored, partial/unknown and unsettled
cases, stale identity and no-Record/no-replay tests. No Native run for a purely
detached model. Then choose the smallest integration seam and test actual
worker/Finish failure handling with isolated fault injection and nominal
controls; combine independent boundaries in a single build/verification batch.
The exact number of Native arms must be predeclared once the mutation audit
identifies the actual integration seam. No general live admission until both
unsupported and post-mutation outcomes are defined. General resource or
physical envelope changes require owner disposition; don't hardcode fixture
caps as gameplay policy.

Retain original R01, A/B and D gates. Existing 600/1600/4000 Pa results justify
not pursuing another pressure escalation; they do not supply an arbitrary-map
admission domain. Reuse prior reference/trajectory/transport evidence with
proper identity checks. Resolve R10/Jet/600 Pa physical HOLDs and complete
accounting separately; no new physical model or performance optimization here.

B10-0001 local execution: verify pinned HEAD/source blobs and patch scope,
apply documentation-only patch, whitespace and reverse-apply checks, capture
source identity and status in Downloads evidence ZIP. Zero Native launches,
cycles, ticks and sweeps; zero builds/Managed/Python regression reruns required
for this docs-only increment (package-local static audit only). No automatic
commit/push/merge. Prior evidence remains historical, not requalified.

B10-0002: [127 — cycle mutation ownership and detached decision contract](127-b10-cycle-mutation-and-decision.md). B10-0001 document application independently verified; original runner failed on concurrent generated paths. Cumulative owner-side revalidation and B10-0002 compile/tests pending. No live admission or new Native execution.
