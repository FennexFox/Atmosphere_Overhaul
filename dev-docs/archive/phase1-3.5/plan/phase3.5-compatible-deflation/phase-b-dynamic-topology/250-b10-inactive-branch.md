# B10-0120 — inactive selection after dispatch separation

## Decision and bounded budget under 0099

[239](239-b10-dispatch.md) changed the shared map selector since
[151](151-b10-ordinary-selected-accounting.md). Source-linked topology
and lease checks pass with a stale active request, closed registry and
graph, null dispatch and ordinary Finish. A closed graph cannot promote
a powered request missing its fan. NativeDuctPreparation Release with
and without B10BoundedDispatchTest passed. RuntimeRegression 30/30
groups passed. These tests cannot observe live selection or a true
zero-flow network. The active open tests in [249](249-b10-bounded-open.md)
cannot cover this branch either.

One Normal launch on a fresh build of 249's unchanged game sources
and C v1 base under the same isolation.
Use -Scenario R09 -B10CycleFault OrdinaryDirect -Solver RhsOnly at
200/200 Pa, no observer schedule or selected accounting, no warmup,
40 × 24 sweeps. All inactive requests return before backend capture.
Allow 1–2 min based on 249 and 151, timeout 180 s. Stop at identity
or execution failure, nonzero flow or any affine receipt. Require
80 paired registry/graph NoCoupling decisions, 40 ordinary Sor or
PackedSor cycles and all 41 closed observations. Do not infer active
solver eligibility or new supported scope.

## Result

Rebuilt at 4cca5ba to match the required manifest HEAD. Same game sources
and flags as 249, MVID c3965019-459b-49eb-9c8d-7ec5bafcdc80, SHA256
F648EF8B798D03EFDC665D561B4E40A044834EC46001F41AF57E61BA9DD69348.
Isolated run 20261214_012941_004_dab3c28622e94abd9a70ba99b28742a0, one launch spent.

Cross-checked each production topology pair in launch order against
adjacent synchronized observations. 80/80 ExistingSelection, NoCoupling.
All 40 synchronized paths were PackedSor × 24 without a numerical
schedule. Both named ports were zero at every one of 41 closed samples
on matching ticks. No affine Record or terminal artifacts. Final receipt
40 collections, local and gas consumed, no pending gas or failure.
Final launch 264 and sync 266. This checks the shared inactive branch.
The separate bounded-request negative is source-linked. No active
transport or timeliness credit.
