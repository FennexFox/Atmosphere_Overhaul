# Phase B affine evidence boundary

`LocalAtmosphereEngine.AffineEvidence.cs` is a compiled partial of the shared
local engine, not a separate assembly or compile-time exclusion. It owns the
existing B04/B05/B06 JSON receipt headers, selection, array serialization,
coefficient epoch digests, failure-envelope snapshot, Record and queued
transport receipt. The B06 move initially preserved method bodies; B09 added bounded receipts and shared policy ownership. The queue method
also retires its existing pending receipt fields after successful emission;
that ownership and call ordering must not change.

The bounded adapter and actual transaction still live in
`Simulation/LocalAtmosphereEngine.B04Affine.cs`; inline rejection witness
construction stays next to its rollback owner. Fixture admission and the
real-jet adapter are not generalized. The reusable solver/operator/lease
cores stay in Simulation. B06 low-pressure projection uses the retained B03b
ownership/proof helpers; do not remove them while that replay is supported.
Historical readers, wire schemas and source pins remain intact. Use the
[Phase 3.5 handoff](../../../../../dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md)
for current scope, not historical launch instructions.

`LocalAtmosphereEngine.AffineAdmission.cs` owns the exact B04/B05/B06/B08/B09
fixture request predicates and admission validation; this is a compiled
partial, not production authority. B10 freezes regression dispatch in
`Simulation/LocalAtmosphereEngine.DuctPreparation.cs` and separates the common
live operator bridge (`LocalAtmosphereEngine.AffineOperator.cs`) and Record
publication. The regression adapter retains fixture validation, special source
laws, evidence and solve-local rollback. See [137](../../../../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md).

B09 typed `AffineRegressionRequest` classifies the historical B05 protocol;
`AffineRegressionSolvePolicy` carries validated per-Solve scratch/Record limits,
initialization and stop stage. Neither grants admission. The same policy is
passed to the transaction and evidence writers. The legacy string/environment
boundary and fixture marker checks remain intentionally supported. No production
fallback or arbitrary-map admission exists here. See [116](../../../../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md).
