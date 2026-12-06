# Extending numerical validation

1. Define a falsifiable regression question and matched reference; distinguish
   structural evidence checks from numerical tolerances and physical invariants.
2. Reuse an existing prepared replay if geometry is appropriate. Add an
   explicit isolated launcher option when a new condition is needed; bind it
   to independently requested settings and actual observations. Keep manual
   and ordinary game paths unchanged. Preserve original save/assembly hashes.
3. Add a native producer hook at the actual completion/ownership boundary.
   Record primitive snapshots under the existing lock. A new adapter must
   not force a solve, publish a snapshot solely for observation, alter
   numerical settings outside an isolated probe, or invoke Unity/game APIs
   from workers. Early-return when disabled. Bound capture and report losses.
4. Specify units, clock, coordinate frame, identity, absent values, and whether
   the metric is measured or inferred in the contract. For multi-domain
   extension introduce operation/parent IDs and stable region keys.
5. Add an independent Python validator with positive and negative synthetic
   tests (missing/duplicate events, wrong identity, nonfinite values, gaps,
   overflow, aborted tasks). Do not count incomplete runs as passes. Add
   native-linked tests for pure arithmetic or serialization where useful.
6. Run normal Python/C# tests and build/deploy; run matched isolated experiments
   with numerical diagnostics. Keep timing runs separate. Export original
   evidence through the existing Exporter, and record revision, MVID, fixture,
   actual settings, failures and untested conditions in the phase document.
7. Before structural refactoring, collect pre-change reference evidence.
   Extend this contract for actual conserved inventories/flux integrals,
   not merely pressure or temperature proxies. New physics and refactor
   should be separately reviewed.

## Example follow-up: boundary transfer

Define a specific control volume by fixed map coordinates and ownership mask,
define time interval and sign convention, and distinguish advective,
diffusive and explicit source/sink terms. Capture integrated boundary flux,
before/after inventory and independent source terms at their actual
producer/commit stages. Verify conservation balance with an explicit
absolute/relative tolerance and uncertainty. Preserve time and ownership
across merge/rebase; do not compare domain pressure raw to global Pa.
This is future work, not implemented by the R13 probe.

## What existing evidence does not establish

- Small projected residual: not full local equation convergence.
- Exact/recorded flow equality: not physical flow correctness.
- Short bounded window: not long-duration stability.
- Ideal dry mass proxy: not actual transported gas mass.
- Legacy agreement: not physical validity.
- Temporal coexistence/clock consistency: not a complete temporal-domain
  validation or conservation proof.
