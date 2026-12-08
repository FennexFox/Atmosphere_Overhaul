# Phase 3.5-A — 0006a rejection and exact endpoint diagnostics

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Base: `820fe2617995c4af5670afb28c21e793276b6e59`.

No change to correction scheduling, support eligibility, pressure arithmetic, or
acceptance thresholds. The final-candidate guard retains the previous predicate
priority and splits `energy_or_nonfinite` into `nonfinite_candidate` and
`energy_increase`. A manufactured two-cell case tests actual rounded energy
ascent and retention of the original pressure. Early shift-cap reasons remain
unchanged.

Runtime evidence schema v2 records the final rounded candidate's linear and
quadratic terms, energy, tolerance, signed residual, scale sum and shift size.
Rejected candidate metrics are not committed pressure metrics. The inspector
checks the arithmetic and decision from the reported values, not a fresh
independent stencil reconstruction; v1 evidence remains readable but cannot
resolve the old combined rejection reason.

`compare_atmospheric_roundoff.py LEGACY_ROOT CANDIDATE_ROOT` validates both
original frozen run roots, matches the build/fixture/operator/initial state and
evaluates the energy difference using exact rational arithmetic on the captured
binary floating point values. The final-store envelope is deliberately
conservative and does not bound the different intermediate arithmetic histories.

Existing clean 41411c1 comparison:
- Legacy: 20261207_083520_867_516d9a2d52dc4d53bec73461bdf11942
- Candidate: 20261207_083039_104_cbb2bd14443d4519b1beafea08bba461
- Exact energy gap: 67584662426476400553/618970019642690137449562112
  (positive, approximately 1.0918891106469207e-7).
- Conservative final-store-only energy envelope: approximately
  1.6446197505537867e-7.
- 211/297 cell differences exceed the sum of the two half-ULP envelopes.
- The scalar energy inequality does not establish the assumed per-cell bound.
  Intermediate rounding/operation-order propagation remains UNPROVEN.
  Do not mark the strict Legacy energy gate PASS or relax its threshold.

Next: run C Default runtime correction for 40 cycles (extend to 500 only if
needed to observe the rejection). Verify v2 diagnostics and compare trajectories
to the prior 820fe261 baseline. Do not require a fixed rejection count across
independent climate/game tick schedules. Keep vent-transition capture and
profiling as distinct subsequent increments. Profiling should distinguish
algorithm cost from JSON serialization, capture and full-field verification;
do not label a capture-heavy run as production performance.
