# B10-0007 — Launch-owned affine dispatch (prepared)

## B10-0006 verified

Archive `AO-phase35-b10-0006-20261210T053039Z-a68d119e.zip` SHA256 `582a446e416426181ae0f6a3380a4f46d45e8a79e9ceb82cd67153a3c8127e1a`.
CRC and 198 manifest entries match; 38 source pins and 32 postimages reported matching.
938 Python PASS / 2 SKIP, five Managed suites, RW17 Release build/deploy PASS.
DLL SHA256 `EB82CCFE6926F55A5694A8718BC41EB4E4404EABBC00DA3CF1F03D6612CB6643`, MVID `89586fec-4565-449b-a550-38317dbe8931`.
Nominal paced R10 40/40, 240 producer ticks, 960 sweeps; original numeric/regional/limited physical screens PASS.
Existing v12 detached high seed 24 sweeps, one initial coarse, 0 completed cycles:
seed 3999.999756 Pa / 231.181846Q; terminal 548.507629 Pa / 29.800482Q,
reference RMS/max 0.002205683 / 0.021232900 Pa; restored owned state and retired lease,
no Record/queue/transport. Native 60.433 + 45.453 s; batch 162.259 s.
No new high-pressure authorization or physical approval.

## Scope and actual implementation

Audit the existing `PrepareDucts`, `SolveCompressible`, `SolveAffineNativeCore`,
`ConsumeDynamicFinish` and `StartSimulationTask` at b0434ce8 and the cumulative B10 images.
The previous selector repeatedly evaluated regression flags; preparation could own a lease
for a different route than the one chosen after vent/setup. Freeze the affine route before
`PrepareTemperatureSources` (after existing regression arm/fixture commands), validate again
before local forcing/graph launch, then install one scope under `engineLock` for the worker.
Route contains engine identity, diagnostic session, regression trace, active B04/B05/B06
family, relevant protocol/arm/tracer/repeat strings, and development mode. Null means existing
selection; ordinary mode still sampled at solve, and non-affine dynamic path remains unchanged.
Prepare uses selected `RequiresPreparation`, joint physical faces and Solve use selected route,
Record requires same route immediately before publication, Finish checks before receipt consumption.
Mismatch throws; never reselect Legacy on partial work. The existing numerical and fixture gates,
checkpoint/lease and paced failure containment remain mandatory. Scope is worker-local under lock,
not a global switch or serialized field; cleanup uses `using` even on exception. No new authority
from environment or fixture, no production opt-in. The existing regression adapters still validate
full request and actual topology. This snapshot is not an immutable full settings/coefficients policy;
only the named route/identity fields are frozen. Direct engine calls outside the global map worker
retain previous semantics and remain outside the new launch contract. Earlier tick/fixture mutations
and source preparation failure still require full cycle containment; this is not pre-mutation recovery.
No change to C# source location, pressure/flow caps, solver physics or default.

## Verification

Source-linked NativeDuctPreparation scope group checks same snapshot, late request, changed mode,
protocol/session/trace, wrong engine, overlapping scope, exception disposal, no Finish after route
change, inactive B04 and projection. Existing static PR4 order guards updated for the explicit
parameter; one new wiring check. Full Python and five Managed suites, one RW17 build/deploy.
Two existing C-v1 R10 PreTickV1 arms: Legacy/MatrixTrace and RhsOnly/B05Affine, 40 each, 480 producer
ticks, 1920 scheduled sweeps. Existing pacing and candidate screens, same DLL; no new fixture,
no high seed repeat, no fault repeat, no commit. Expected ~2.5–3 min based on 0003a/0006.

## Next

The actual existing route is pinned, but the B04 core is still diagnostic-owned. Extract a common
non-diagnostic numerical/Record transaction from it, with explicit immutable solve policy and
separate evidence observer; preserve exact existing authorization and stops. Only then admit an
explicit opt-in on actual state and plan pre-mutation graph/resources and containment. Do not
manufacture a second solver or label a regression snapshot a production token. Legacy default,
generalized R01 and integrated A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

## 0007 execution / 0007a correction

Archive `AO-phase35-b10-0007-20261210T054219Z-02e78701.zip`, SHA256
`63ea1e4523bca9ae815625c965fc384ca4e421fae6b299f9bab4fcab9eef1aab`:
CRC, 55 manifest entries, prior revalidation and 36 cumulative postimages PASS.
Python 938 PASS / 1 ERROR / 2 SKIP; Managed, RW17 and both Native arms NOT RUN.
The PR4 pacing metadata test searched for the literal parameterless
`StartSimulationTask()` declaration, which no longer exists. Update only its
method locator (not the weather ordering assertions), bounded to the method;
verify actual submitted source and negative ordering controls. No C# change.
Repeat the original full verification plan, no extra Native launches or commit.
Before future signature edits, search structural test callers as well as C# callers;
source-text guards are not substitutes for runtime evidence.

0007a verified; see [133](133-b10-common-affine-record.md) for result identity and next increment.
