# 128 — B10-0003 isolated cycle execution fence

Status: prepared for owner-side verification, not yet a Native PASS. Legacy default;
production admission/fallback, generalized R01 and integrated A/B OPEN; physical
HOLD, D NOT RUN, Phase 4 BLOCKED. No numerical limits, physical equations, default
selection, regression authorization, new public setting or new pressure arm.

## B10-0002 reviewed

`AO-phase35-b10-0002-20261210T043021Z-47e0e948.zip`, SHA256
`46387cfb3b867e59244e1a3aeca07315c5794bb893942c0dcae171dcb89bb127`.
CRC, 34 manifest entries, 12 cumulative normalized images and 27 reported pins
checked; previous seven docs revalidated, no reapplication of 0001/0002. Python
934 PASS/2 SKIP, five Managed suites, RuntimeRegression 19/19, RW17 Release
build/deploy zero errors/five inherited warnings; 39.751 s, no Native. Build
manifest MVID `9b85bdc4-e785-4271-8324-0fd17e603280`, SHA256
`1EA9BEA14C91377D9CDD700A4E32886C583354456D87461AC119021021D3D2A1`.
The repo Debug output hash differs from the actual AO_DevTools Release artifact;
use the latter and deployed identity, not stale repo Assemblies. No production
behavior change from detached 0002 helper; no numerical acceptance claim.

## Scope decision and implementation

Use the existing authenticated PreTickV1 harness as the first live execution
adapter. Keep the ordinary scheduler/solver and all non-paced paths unchanged.
This is a containment/failure boundary, NOT a production fallback, whole-cycle
transaction, or new solver admission. `AffineCycleFence` is main-thread owned;
worker state is observed via the exact Task reference and completion status. It
never waits for workers, takes engineLock/GasLock, or authorizes Record/Finish.

- Begin after existing fixture/measurement preparation and before source capture
  and launch bookkeeping. Earlier fixture commands/settings are already mutable;
  a failed launch is never labeled pre-mutation safe. Remember actual local task
  and completed-step baseline; reject missing/replaced handles or duplicate launch.
- At paced collection, check exact owned local handle, no temporal task, all
  local and scheduled gas workers settled and successful BEFORE any collection
  callback. Idle ticks may collect independent settled gas tasks but must not
  increment local completion. A busy task defers with no callback. A failed/canceled
  task prevents collection. Keep existing tick gate, deadline and quarantine.
- After the single collection callback, require consumed handles, exactly one
  increment for an owned local cycle (zero for idle tick), and successful local
  completion. Hold the owner until existing pacing synchronization/queue-empty
  observations are written. A second launch before observation fails closed.
- Preserve first failure, no retry/replay/fallback. The existing B07b quarantine
  owns pausing, marker and deferred settled-only cleanup; the fence owns decision
  and the exact local handle. No new duct receipt: DuctPreparationIdentity and
  existing terminal checks are unchanged. Failures inside worker remain opaque
  cycle-mutation risk (no invented solve-local restoration). Collection callback
  can already have mutated physical state; do not undo counters or claim atomicity.
- Isolated armed/quarantined save rejects BEFORE existing Scribe path can wait,
  collect or serialize live state. This is a deliberate isolated harness behavior
  restriction, not a save/reload solution for ordinary maps. Existing map removal
  waits and quarantine remain. No general handling of independent external API,
  gas worker state after partial failure, or full safe checkpoint restoration.

The next production adapter must still define pre-mutation selection, actual
operator/topology/resource validity, per-stage Record/Finish ownership and safe
handling of unsupported/faulted active ducts. The fence only proves coarse
launch/collection/observation ordering in the isolated non-temporal harness.
Do not promote it into a normal-game rejection policy without those decisions.

## Verification

Exact cumulative preimages from 0001/0002, pinned HEAD and empty real index;
new patch only. Full existing Python suite, five Managed suites (new three
RuntimeRegression groups, exact callback counts, live local/gas defer, worker
fault/cancel, handle substitution, post-collection mismatch, launch failure,
first exception preservation and no replay); one RW17 Release build/deploy.
Two existing isolated C v1 R10 PreTickV1 nominal arms, Legacy + MatrixTrace
and RhsOnly + B05Affine, each 40 cycles, 240 producer ticks, no new flags or
pressure/flow limits. Verify pacing and existing affine structural/reference
reader; retain original physical screens. Run only on exact existing prepared
C hash; do not auto-create a new fixture or retry failures. Capture both raw
run results and current build/deployed identity. No live fault injection:
source-linked callback tests are deterministic model/integration seam tests,
not a RimWorld timeout/partial transport reproduction. No commit yet.

## B10-0003 verification interruption / 0003a

Evidence `AO-phase35-b10-0003-20261210T044500Z-a5e1f91e.zip`, SHA256
`8dccb3f0bb7aaafced4ce76dce43666e92363a6fa035875ad9b80b99e25eea37`. CRC and all 31 manifest entries passed;
17 cumulative normalized postimages and prior revalidation passed. The patch
is already applied. Python discovery ran 936 tests: 932 pass, two errors, two
skips. The two PR4 paced-boundary source-string tests still expected the old
collection and first-failure assignment expressions. No Managed tests, build,
deployment, or Native launch occurred. Elapsed 15.837 s.

0003a updates those wiring checks to retain their ordering constraints and
check the actual fence callback, defer/failure return, launch/observation,
first-cause propagation and isolated save guard. Two new wiring tests supplement
(not replace) the source-linked Managed behavioral tests. No C# changes or
relaxation of the numerical gates. Revalidate all 0001–0003 postimages and
apply only 0003a, then execute the original full verification plan (two existing
40-cycle nominal paced arms, zero live faults). Native status remains NOT RUN
until that evidence is reviewed. No commit or promotion.
