# B03b bounded Native regression partials

These seven partials are compiled with the shared AO C# tree. Their original
namespaces and partial classes are retained. This directory is a source-layout
boundary, not a separate assembly or compile-time exclusion. Requests remain
isolated, explicit, and fail closed. Do not enable them in production.

- Candidate: authenticated trial, coefficient observation and proof emission.
- Observation: legacy/CoupledCoarse matched-control wire; also provides shared
  evidence serialization helpers used by the candidate and transport recorder.
- Live (map and engine): disposable fixture ownership, seed, envelope, quarantine.
- Rollback: actual mutation-set observation and injected-fault audit.
- Transport (map and engine): approved single-cycle authorization, stage evidence
  and normal synchronization verification.

The production-model `UpdateChoke` and reset reconciliation remain in Simulation;
`DynamicGuardedSolve`, `DynamicOperatorEpoch`, `DynamicStateCheckpoint`,
`GuardedPortBlock` and `LocalAtmosphereEngine.DynamicGuarded` retain the solver
and transaction logic. The latter is still bounded by the fixture-only adapter;
B04 has a separate fixture-bound affine adapter in Simulation. Do not bypass
the B03b isolation checks. B06 passive projection also uses these helpers
(`Regression/B06/LocalAtmosphereEngine.B06Projection.cs`); retain that
proof dependency. See the [current handoff](../../../../../dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md).

Detached manufactured override removed. For historical reproduction use the
verified pre-cleanup Git checkpoint and corresponding archived evidence.
See the [cleanup record](../../../../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/42-b03b-regression-isolation.md).
