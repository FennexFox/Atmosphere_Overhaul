# PR #4 — paced collection and quarantine boundary

Follow [117](117-pr4-evidence-review.md) and [116](116-b09-pr-readiness-and-handoff.md).
Review base `6703746d86155a59293947bb7af04cb26a80e6aa`, with Review-0001 locally
verified (888 PASS / 2 SKIP, same DLL, replay PASS), not yet pushed. This is a
bounded regression-harness correction, not production fallback, new pressure
exploration, or a change to transport/numerical algorithms.

## Inline review disposition

- [4865853817](https://github.com/FennexFox/Atmosphere_Overhaul/pull/4#discussion_r4865853817): valid. Both `CompleteScheduledBatchIfReady` (through
  air-mover transfer) and `CompleteFinishedSimulation` can drain gas before
  completion classification. Wrap the original ordered collector only for the
  paced harness. First exception is retained, pause/quarantine before export,
  do not run `RegressionAfterSynchronization` or launch another task. A partial
  storage mutation is not rolled back or replayed; the disposable trial is failed.
  Successful order, gas take/give and receipt schema remain unchanged.
- [4865853840](https://github.com/FennexFox/Atmosphere_Overhaul/pull/4#discussion_r4865853840): valid. Check local, patch and gas task settlement
  before clearing ownership or taking engineLock in `FinishRegression`. No wait
  or task consumption in quarantine. Retain the first cause/stage. Manual cancel
  and map removal share this guard; map removal reaches existing bounded waits
  (250 ms each), attempts cleanup only if settled. Map update retries only the
  failed export/cleanup after all handles settle, not simulation/gas collection.
  A never-settled worker remains quarantined; exit the isolated client. Do not
  save or resume a quarantined disposable map. No claim of general save/teardown
  recovery, production rollback or an enforced bound on filesystem I/O.
- [4865853832](https://github.com/FennexFox/Atmosphere_Overhaul/pull/4#discussion_r4865853832): not supported by the reviewed source. At exact
  base the empty-value loop contains **B04_CONTROL_ROWS**, not B05_CONTROL_ROWS.
  The latter is already role-checked against v2-r10 for paced CoupledCoarse
  (not FanLong), empty otherwise. Do not remove the B04 conflict check or widen
  admission. Verify the unchanged exact control path by Native replay.

## Verification contract

Full Python suite, existing five Managed suites, including two source-linked
boundary cases (fault after simulated debit; all three unsettled task handles),
structural wiring tests, RW17 build/deploy and two existing authorized isolated
C v1 replays: ordinary 200 Pa paced CoupledCoarse R10 40-cycle control with
v2-r10, and 4000 Pa v13 single-cycle tracer/SelectedV1. Require pacing and
control evidence, first tracer take/give, bounded reference and regional gates.
The Managed fault is synthetic and tests the actual boundary helper, not a
live RimWorld gas-grid I/O fault or live engineLock teardown. A successful
Native run is not a native fault-injection test. If actual fault-path coverage
is required before resolving, keep those threads open and design a separate
bounded isolated fault probe; do not weaken safeguards to pass.

Remaining runtime review (arm rollback, applied weather capture, evidence
publication, queue ownership, store-floor issue) and remaining Python reader
findings stay pending. No change to historical experimental envelopes, Legacy
default, integrated A/B and generalized R01 OPEN, physical HOLD, D NOT RUN,
Phase 4 BLOCKED. Do not merge until review changes are verified and pushed.
