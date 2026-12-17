# B09-0023 — typed B05 protocol classification

## Evidence and scope

0022 archive `AO-phase35-b09-0022-20261209T232110Z-31560602.zip`, SHA256 `c2eea7d9a7241b4a94170909574ab0ccd7de8961cb919168e45c008d3d097279`: CRC, 68 manifest entries, 62 normalized source/document images independently verified; 3 layout tests PASS, 2.270 s. HEAD `9d72d4ee6558694792544da6f978dc017e9da616`, four uncommitted documentation paths. See [111](111-b09-admission-contract-audit.md) and [110](110-b09-high-pressure-checkpoint.md).

Introduce a pure readonly `AffineRegressionRequest` and enum for the twelve recognized B05 protocol strings (v1/v2/v3/v4/v6–v13). Absent and unknown are distinct; flag decoding remains exact `"1"`. Consume classification in fixture setup, pacing, run metadata and solver admission predicates. Preserve raw evidence strings/keys, existing B04/B06 dispatch and all scope/fault checks. No new permissions, no numeric kernels, caps, Record or rollback edits. Classification is not authorization. Solver wrappers intentionally sample the same environment fields as before; no new process-global cache. Map call sites use a local immutable value. Per-Solve immutable policy is a separate next increment.

## Verification plan

Source-linked C# test compares 648 protocol/flag combinations against historical predicates, including null/empty/unknown/case/whitespace and invalid tracer/repeat combinations. Full Python and four existing managed suites plus this new suite; RW17 build/deploy with assembly identity. Two existing approved bounded Native checks: v12 4000 Pa detached (24 sweeps, zero Record/transport) and v13 4000 Pa single tracer cycle (24 sweeps, six producer ticks, existing pressure/regional and tracer accounting validators). No new pressure/flow limits. No extra repeated high-pressure exploration. Stop on failed verification; no commit or push. Reuse old schema validators. Ordinary no-duct/Legacy and other protocols remain for later policy integration verification; this is not a whole-runtime equivalence proof.

Integrated A/B and generalized R01 OPEN; physical HOLD, D NOT RUN, Phase 4 BLOCKED; Legacy default. No scope amendment. Source snapshots accompany results. Next: derive explicit per-Solve policy only after validated scope and ordinal, including separate publication permission, preserving [111](111-b09-admission-contract-audit.md) table and historic receipt ordering.
