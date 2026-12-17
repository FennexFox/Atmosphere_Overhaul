# B04a — topology lifecycle audit and preparation identity contract

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

Date: 2026-12-08. Status: **static audit / proposed B04b contract; no implementation or Native evidence**.
Audited remote `develop` merge commit `15cdc92b225829a8123835649a23ffe63a0e82df`
(PR #3). Actual local branch and worktree are not assumed. This document is the
first B04 increment following [45](45-b04-handoff.md); it does not replace the
B03b closure, [master plan](../00-master-plan.md), or [gate matrix](../02-regression-matrix.md).
Read the [A disposition](../phase-a-atmospheric-correction/21-a-consolidated-disposition.md)
and [decisions](../03-decisions-and-backlog.md) as well. C stays closed, Legacy
stays default, A integrated acceptance remains OPEN; B04–B06 and D Native NOT RUN.

## 1. Audit anchors and reproducibility

All C# paths below are relative to `1.6/Source/AtmosphereOverhaul/` at the
pinned merge commit (the inherited source layout, not a new RW16 runtime claim).
Line numbers refer to that commit. Blob IDs identify the inspected source;
`git rev-parse <commit>:<path>` can independently check them. No historical
B03b payload digest is changed. This is a targeted audit, not proof of all
callers, thread safety, or a full repository re-audit.

| Source | Blob | Relevant anchors |
| --- | --- | --- |
| `RimWorld/AtmosphereMapComponent.cs` | `c7a532742c0bb00cea38595d39a8ae9ab3de1664` | 2363–2445 launch/worker; 2504–2508 substep; 2512–2558 synchronization |
| `RimWorld/AtmosphereMapComponent.Ducts.cs` | `c0b51bf902744c538ccf8f08d1116c5038f30a80` | 146–249 registration, launch, rebuild; 251–314 transfer; 391–433 completion |
| `Simulation/DuctNetwork.cs` | `9d9e80f08cb83b66dedd834b965e518677f87c03` | 437–588 PrepareStep; 754–783 EvaluateFlows/Record; 808–865 FinishStep |
| `Simulation/LocalAtmosphereEngine.Ducts.cs` | `5ac06326fd6955c97e0fcee6b54c72d3663f5c38` | 21–44 preparation; 58–67 initial evaluation; 120–170 Record/finish |
| `Simulation/LocalAtmosphereEngine.AirMovers.cs` | `677d237425da69f141c266446360d013bd69f990` | 357–456 dirty/rebuild/stamp |
| `Simulation/LocalAtmosphereEngine.Enclosures.cs` | `68feb99b8615c5d5ab26d897d488996b38f9e332` | 51–55 EnsureEnclosures stamp |
| `Simulation/LocalAtmosphereEngine.Compressible.cs` | `f6c04db9ac6b35dd635803a144bd3a2bd2d763a6` | 215–245 setup/dispatch |
| `Simulation/LocalAtmosphereEngine.CoupledDucts.cs` | `2c877ea30dfdf835045cdb1f35a4e129fa2b079b` | 20–95 active coupling/port slots/RHS |
| `Simulation/LocalAtmosphereEngine.CoupledCoarse.cs` | `97b29bb1da98a41a1f5462f5e7c06fd59ce38a24` | 98–253 support and projected operator |
| `Simulation/LocalAtmosphereEngine.DynamicGuarded.cs` | `5a883fd555366cac6b5560c75cb8a702bb0642d9` | 55–118 guards, checkpoints, topology; 132–209 update/Record/recovery |
| `Simulation/DynamicOperatorEpoch.cs` | `a9cf6686679b396df97a4178ffe292ef3eaae2a5` | 18–24 topology; 67–106 capture; 129–169 difference/lease |
| `Simulation/DynamicGuardedSolve.cs` | `50846ff9718b26bc2b089737f44d5c09f283ddca` | 100–162 solve-local epoch and windows |
| `Simulation/GuardedPortBlock.cs` | `157b575f5bb06cdbfc026ae187a58122a8c5e822` | 265–340 validation and unique-cell block |
| `Gases/AtmosphereGasManager.Ducts.cs` | `e265c004061d9e2ce764734946cddb158aa539a1` | 15–28 pending/idle; 53–76 dequeue and consumption |
| `RimWorld/AtmosphereMapComponent.Regression.cs` | `b684f9fae42b8ce749c13f78678be0df4e6acb2a` | 153–173 before-launch ordering |
| `RimWorld/AtmosphereMapComponent.RegressionFixture.cs` | `5a02431fa68c71167d26eebce2146665351e524e` | 213–229 schedule guards; 646–710 commands/evidence |

Scenario sources: [RuntimeRegression README](../../../../Tests/RuntimeRegression/README.md)
(blob `f065067e628c0396c314596240d230eab9de5559`, R05–R09 around 470–540),
[basic controls](../../phase3-runtime-regression/02-basic-duct-controls.md)
(blob `22ffe3ff8d982450282f473b652f000f777dd2c7`), and
[canonical regression matrix](../../phase2-native-duct-pressure/02-regression.md).

## 2. Actual lifecycle and ownership

1. Before the measured launch, `RegressionBeforeLaunch` checks conditions,
   calls `FixtureTopologyReady`, then applies topology, vent, fan commands
   using `MeasuredCompleted`, before advancing the launch window. The R08
   fixture waits for the gas task and drains pending gas before replacing
   the graph; a deferred launch is not a completed measurement.
2. Main-thread `StartSimulationTask` calls `PrepareLocalForcings`, then
   `PrepareDuctLaunch`. The latter clears `preparedDucts`, rebuilds dirty
   `ductNetwork` if no pending duct gas, samples effective grille openings,
   fan speed and sky inputs, then publishes the chosen network reference to
   the worker. Register/deregister/layout notifications mark duct topology
   dirty. Rebuild creates a different object, including different ordered
   grille/component arrays, or nulls it if no duct nodes remain.
3. Worker under `engineLock`: provisional advance, air movers, shaft/jet
   inputs; then `PrepareDuctStepUnsafe` -> `engine.PrepareDucts` ->
   `net.PrepareStep`. `PrepareDucts` first clears `engine.Ducts`, refreshes
   enclosure-based grille room resistance, sets the engine reference only
   on successful preparation. `PrepareStep` clears Prepared/Recorded,
   samples obstacle/opening eligibility, zeroes closed flow, builds
   conductances, inertia, fan spin and head, assembles/factorizes the duct
   system, predicts throttles and rebuilds Ys/F0s. A failed factorization
   returns unprepared. A successful preparation sets Prepared true.
4. `ProjectAndFinalize` enters compressible solve; initial pressure and
   `DuctsBeginSolve` are set before dispatch. `DynamicGuardedRequested`
   presently takes precedence over `HasActiveDuctCoupling`; this is a
   B03b-specific opt-in, **not** a general inactive-dispatch policy. The
   ordinary experimental dispatch requires a prepared network with at
   least one open mapped grille. Legacy remains the default.
5. Native dynamic transaction checkpoints pressure, flow, Record and choke
   state after setup. It requires one component/two open floor grilles,
   no sky/nozzle, stopped fans, divisor 1, fresh enclosure/air stamps and a
   B03b request/diagnostic ordinal. It snapshots raw Y and component order,
   counts, starts, offsets, open flags and port cells; checks those plus
   F0, scales and network reference on evaluation. It holds those fixed
   across coefficient windows; only X/Z/beta/RHS are updated. After the
   restored terminal probe, exact affine evaluation is copied to Fs and
   `DuctsEndSolve` calls `net.Record`; on rejection its owned state is
   restored and the exception propagates. This is not a whole-step rollback.
6. After projection, wall leakage and jet completion, `CompleteDuctStepUnsafe`
   takes `engine.Ducts`, clears the engine reference, invokes `FinishDucts`.
   `FinishStep` solves with `PortEvalUnits`, updates flow histories, pressure,
   throttles and fan state, clears Prepared; `FinishDucts` performs existing
   transport. A completed gas record clones ChainQ, GrilleQ, Amount, Dt,
   Substeps, PortAbs and SkyQ, and is queued on that network under GasLock.
   `CompleteFinishedSimulation` eventually calls `CompleteDuctsMainThread`,
   applying pending gas if idle and consuming readouts. `ApplyPendingDuctGas`
   dequeues records into scratch under lock, then consumes them against the
   same network's indexing. An empty pending queue alone is not proof that
   no consumer owns the dequeued batch.
7. Global subcycling can call Prepare/Project/Finish repeatedly under one
   launch; temporal paths also have preparation calls. B03b forbids these
   in its pilot. Thus a launch ordinal or game tick is not a preparation
   identity; do not expand temporal/subcycling coverage during B04a/b.

### Mutation boundary ledger

| Owner / lifetime | Owned state / mutation | Required B04 handling |
| --- | --- | --- |
| Map main thread, between synchronized launches | registered nodes/grilles/fans/cowls, dirty flag, network reference and component arrays, sampled commands | publish a consistent graph; do not replace a gas-owned network; prove same-size replacement detected |
| Air connectivity and enclosure cache | obstacle/face topology, connectivity membership and open flags, connectivity stamp, enclosure arrays/stamp | refresh before prepared snapshot; membership is not proved by count or stamp alone |
| Network preparation | open mask, room resistance, physical histories used for linearization, factor, Ys/F0s and scaling, Prepared/Recorded | new successful preparation identity; previous lease invalid even if values equal; failed preparation publishes no usable lease |
| Solve-local guarded transaction | pressure buffers, Fs, FRecorded/PortEvalUnits, Recorded, scratch, sweep counters, represented choke faces/beta/RHS and caches | freeze topology/response; exact epoch check before use; retain B03b transaction checkpoint boundary |
| Coarse assembly | ordered support, port-to-group map, matrix, factor, residual | reconstruct from current preparation/support and window coefficients; no reuse across preparations; no group is legitimate, not a solver failure |
| Finish + gas consumer | physical Q/history, node fields, throttles, readout, queued/dequeued gas | consume recorded response once with original network; not covered by solve rollback; preserve current transfer semantics pending D |

`TransferDuctState` carries cell temperature/vapor/mist/oxygen/gas by cell,
chain flow by first edge and grille/sky flow by building ID. It does not
copy all prior physical arrays, e.g. fan spin/history or old factorization.
The transfer is not a conservation proof; do not change it merely to make
B04 pass. R08 fan-off is intentional. `PrepareDuctLaunch` checks pending gas
but not explicitly the running-task flag at that line; the fixture checks
both. Before broadening production behavior, audit the general scheduler's
consumer ownership and any dequeued batch, rather than assert a race or
change production gas threading from this observation alone.

## 3. Existing gates and exact event cadence

Commands use the prepared **B v4** geometry and a 40 measured-cycle window
for R05–R08 (see existing runner README, not B03b's prepared C pilot).
At completed=10 the command changes before the next measured launch; at
completed=30 it restores. The corresponding completed-cycle rows are 11 and
31 in a one-based trajectory; verify row convention and actual elapsed ticks
from the new evidence, not from assumed real-time duration. Preserve the
pre/open/after/reconvergence windows and record rejected/deferred launches.

| Scenario | Existing schedule | Effect and minimum observation |
| --- | --- | --- |
| R05 | fan `0:100`, door `0:0,10:1,30:0` | actual vanilla DoorOpen/DoorTryClose, refresh masks/wall leakage/connectivity; closed support may disappear then return, graph may stay same |
| R06 | fan `0:100`, insideA grille `0:1,10:0,30:1` | same graph, opening command changes prepared active mask/Y/F0; closed flow zero, reopen rebuild response |
| R07 | fan `0:100`, outside grille `0:1,10:0,30:1` | same graph, different affected port; same independent response/Record check |
| R08 | fan `0:0`, duct `0:1,10:0,30:1` | actual destroy/spawn AO_VentDuct, dirty required, gas idle/drained, rebuild network; split components then merge, old array indices invalid |
| R09 | prepared C, scenario R09, 40 cycles, no matrix trace | both floor grilles closed, no sky, experimental mode set but actual Legacy dispatch; no stale prior coupled writes |

**Important conflict to resolve in B04c/d:** the original R05–R07 controls use
100% fan command, whereas B03b forbids nonzero fan speed/spin. Even R08 may
have nonzero affine forcing from inherited Q/inertia with a stopped fan.
A passive fan-off variant can be a staged diagnostic but cannot substitute
for the original powered R05–R07 gates. Certify the actual linearized response
and affine term before powered candidate trials; keep fan equations unchanged.
Do not turn off the existing B03b request guards to reach these scenarios.
R09 is a positive *inactive* Legacy dispatch control, not fallback from a
rejected active candidate. Add an inactive control and active unsupported
negative control separately. Phase 3 historical passes do not confer B04 PASS.

## 4. Proposed B04b preparation contract (no code yet)

Use separate identities for distinct lifetimes, not a single magic stamp:

- **Graph identity:** current network object plus ordered port identities
  (building ID, cell, component mapping, component counts/start/offset/order),
  and structural membership. New object/rebuild, including equal-sized
  replacement, is a different graph. Null network is explicitly absent.
- **Preparation identity:** owner-local monotonically increasing checked
  generation on successful preparation publication, bound to graph and exact
  response. A failed attempt first invalidates any previous preparation and
  does not publish a lease. Same graph/same coefficients across steps still
  receive different successful generations. Avoid a global/persisted ID;
  reference identity plus owner-local serial is sufficient for in-process
  checking. Design detached tests to exercise two distinct owners with the
  same numeric serial. Evidence records owner/graph/preparation identity
  explicitly (not runtime object hashes as cross-process proof).
- **Solve/window epoch:** keep `DynamicOperatorEpoch` solve-local exact finite
  numeric comparison (signed zeros compare equal), with reference lease
  identity. It snapshots ordered ports, Y/F0, support, air stamp and
  `DuctPrepareSerial`; its `Current.Version` starts at 1 for a new solve.
  Wire a real preparation identity in place of constant 1 for a *new B04
  protocol*, not a reinterpretation of B03b evidence. The epoch is not a
  graph generation, and neither a tick nor equal array length is a lease.

Lifecycle proposal: invalidate on attempt entry; publish only after final
factorization/Y/F0/valid preparation; freeze the identity throughout solve;
check owner, network reference, serial, exact response and support before
use and Record; retain identity long enough for Finish/transport handoff;
retire at Finish/clear/replacement or rejected preparation. Any in-solve
structural mutation is rejected, not accommodated by reselection mid-sweep.
If an active solve rejects, do not transport its flows or silently switch
algorithms. Recovery retains the existing solve-local mutation boundary;
preparation/finish state is outside it until separately designed/tested.

B04b first increment should be narrowly scoped to identity lifecycle and
source-linked managed tests. Inspect the exact implementation locations and
callers before editing; keep candidate launch and F0 guard unchanged. A small
pure contract helper may be linked into existing `Tests/DynamicOperatorEpoch`
and used by new B04-specific observation plumbing. Do not introduce a global
cache, a persisted save field, or change a solver's numerical outputs. If
minimal lifecycle wiring requires changing `DuctNetwork`/`PrepareDucts`,
verify all callers, preserve legacy behavior, and isolate that change from
new solver policy. Do not modify the historical B03b collector pins to accept
new source; historical replay uses the verified historical branch/revision.
New B04 evidence protocol must use explicit source/build/fixture identities.

### B04b required reference cases (proposed, not executed)

| ID | Case | Required result |
| --- | --- | --- |
| P01 | repeated successful prepare on same graph/values | new identity; old lease rejected; within a single solve unchanged epoch stays unchanged |
| P02 | replace graph with equal array lengths, reordered ports/components | old graph/prepare lease rejected regardless of equal dimensions/stamp |
| P03 | close/reopen grille, same object; preparation input changes | active mask and response refreshed; previous lease rejected |
| P04 | failed/unprepared/null preparation after success | no live lease, old lease invalid; successful retry has distinct identity |
| P05 | same numeric generation on two owners | cross-owner lease rejected |
| P06 | attempt structural change during solve / use after Finish | reject before pressure/Record mutation; no stale factor consumption |
| P07 | atmospheric support/stamp change with unchanged graph | old support invalid, new snapshot; coefficient-only epoch changes distinct from preparation identity |
| P08 | inactive dispatch vs unsupported active candidate | Legacy for legitimate inactive state only; active unsupported case rejected, not fallback |

P01–P07 target lifecycle contract tests first; P08 requires dispatch-level
wiring/verification and must remain NOT RUN if not in B04b. No Native PASS
or matrix status follows from managed tests. Generation overflow must fail
closed; test it if a checked counter is introduced. Record what is linked
production code vs test double. Existing B02/B03a/C tests and fixed-topology
no-op controls must retain their stated coverage; require build/Native smoke
when changing C# as appropriate to the increment.

## 5. B04c/d handoff: reconstruction and validation, not implementation here

Use the native solver units: port gather `q = S^T p`, represented
`F(q)=Y q + F0`, and `r=b-Ap-SF(S^T p)`. `S` maps ordered grilles into cells;
multiple grilles on a cell must accumulate, not overwrite. The combined
operator is `B=A+S Y S^T`, effective RHS `b-S F0`; F0 changes the gradient and
Record, not Hessian at fixed Y. For coarse basis Z use `Z^T B Z` and `Z^T r`.
Retain exact represented float32 row convention, not idealized diagonal.

- Current `GuardedPortBlock` already groups by unique cell but validates every
  supplied port as an active interior cell, max 16 ports, F0 exactly zero,
  finite exact symmetric nonpositive off-diagonal Y, PSD/combined positive
  dominance certificate and bounded condition. Duplicate-cell summation can
  itself break exact represented symmetry. Do not simply remove F0 or symmetry
  guards; compare full small-system reference, outward storage/energy bounds
  and conditioning, including multiple disconnected components, reordered and
  duplicate ports, closed/no-longer-valid port rows, nonzero affine forcing.
  Explicitly reconstruct active rows and full native Record order (zero for
  inactive/unmapped rows) or reject until a certified mapping exists.
- `BuildCoupledCoarseSystem` selects eligible closed **air-mover** components,
  not duct graph components, excludes nozzle endpoints/footprints (even zero
  rate), can select by closed/inactive grilles, represents sky in beta, and
  optionally refines multi-aggregate support. Opening an exterior door can
  remove a group without changing duct graph. Closing a grille alone need not
  remove the air support by the current rule. Do not silently conflate or
  change these semantics; preserve A's separate exclusions and document any
  justified policy change. No eligible coarse group must still allow the
  certified base solve. Preserve C's isolated closed scope.
- Reconstruct Y/F0 and ordered port mapping from actual prepared response,
  compare native evaluator with an independent reference, reject incorrect
  factor/lease/support and record zero closed-port flow. Validate terminal
  pressure/flow/Record and actual accepted transport with the original graph.
  Freeze scenario-specific numerical and physical limits from matched controls
  before candidate runs; no transplant of B03b's low-pressure thresholds.
  Native exact response proof is separate from nonlinear convergence and
  conservation. Existing six-update 23/24 schedule and weights stay fixed
  unless a separately documented defect justifies changing them.

## 6. Scope, open questions and next action

This audit identifies restrictions and lifetime hazards, not a confirmed new
production defect. Remaining inspection before implementation: all non-fixture
prepare/clear/finish callers, ordinary gas scheduler ownership during rebuild,
actual graph/port order and powered fan response of B v4, preparation failure
path and how an identity survives handoff to Finish without remaining a solve
lease. Confirm these with source-linked tests and targeted observation.

Next: B04b design/implement the minimal preparation identity lifecycle and
managed test pack on the actual post-merge branch. Then review evidence before
B04c generalized affine reconstruction. B04d matched Native topology trials
must include the original R05–R09 gates, not merely passive substitutes. B04e
closure/cleanup is a proposed work split, not a new acceptance requirement.
These names are working subdivisions of the existing B04 handoff.

No C# change, solver activation, new fixture, build/deploy or Native test is
part of B04a. No gate matrix disposition changed. Keep unit Jacobi23 HOLD,
SOR24/WeightedJacobi23 bounded status, B05 open/sky/nozzle, B06 integrated
regression, D accounting and Phase 4 blocked. No general low-pressure feature,
codec rewrite, running-fan graph rebuild escalation, temporal expansion,
source relocation or performance refactoring. If a genuine defect requires
scope extension, document and review the amendment before implementing it.
