# Simulation validation infrastructure

This directory is the durable handoff for AO numerical validation, independent
of the temporary duct-solver project plan. Start with [architecture](architecture.md),
[observation contract](observation-contract.md), and
[extension guide](extension-guide.md).

Implementation entry points:
- `Tests/RuntimeRegression/RunRegression.ps1`: isolated prepared replay.
- `Tests/RuntimeRegression/inspect_run.py`: independent launcher/window and fixture checks.
- `Tests/RuntimeRegression/inspect_matrix_trace.py`: primary pressure/duct matrix checks.
- `Tests/RuntimeRegression/inspect_temporal.py`: temporal compatibility consistency checks.
- `Tests/RuntimeRegression/ExportRegression.ps1`: byte-preserving evidence package.
- `1.6/Source/AtmosphereOverhaul/Debugging/SimulationObservation.cs`: bounded
  run-local observation recorder.
- `Simulation/Patches/TemporalPatchManager.Observation.cs`: temporal adapter
  within the shared AtmosphereOverhaul source directory.

See [Phase 3 records](../plan/phase3-runtime-regression/00-master-plan.md)
for historical scenario evidence and the [current handoff](../plan/phase3.5-compatible-deflation/01-progress-and-handoff.md) for current status. The observation
instrumentation introduced in R13 has native runtime evidence for the
controlled probe; see [R13 runtime results](../plan/phase3-runtime-regression/05-temporal-validation.md).
A successful evidence validator does not prove the physics.

## Phase B evidence

Use the [acceptance contract](../plan/phase3.5-compatible-deflation/02-regression-matrix.md) and [topic index](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/README.md) to select checks. For the R10 source-to-RHS observation see the [protocol](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/166-b10-selected-source-stage-ledger.md) and [measured readback](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/170-b10-r10-content.md).

## Historical bounded affine validation (PR #4 review)

See [125](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/125-pr4-consolidated-review-closure.md) for review dispositions and verification status. B07 timing v2 binds the three captures to the run; historical v1 remains explicitly unbound.

See [116](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md) for actual high-pressure, policy, evidence ownership and dispatch results. `Regression/PhaseB` holds typed request/classification, per-Solve policy, admission and evidence partials; not a separate compiled assembly or production authorization. Preserve the independent historical readers, source pins and wire schemas. Selected transport readback does not prove complete accounting. Legacy default; general admission/fallback OPEN.

## Historical bounded B03b regression (2026-12-08)

The [technical summary](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/44-b03b-technical-summary.md)
and [historical B04 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/45-b04-handoff.md)
describe the existing isolated candidate, rollback and transport evidence.
For historical B04 closure see [59](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md).
The B06-0002 passive actual coefficient gate passed; B05/B06 Record/Finish
queue checks still do not establish actual gas consumption or conservation.
See [historical B06 review](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md) for exact limitations.
Seven compiled regression partials live under `1.6/Source/AtmosphereOverhaul/Regression/B03b/`.
Python collectors and independent readers live in `Tests/RuntimeRegression`.
Do not confuse candidate binary v2/v3, rollback and transport proofs with the
R13 observation sidecar, or treat one passive cycle as full physical acceptance.

B04-B06 receipt serialization was isolated in `Regression/PhaseB/`; the
0019 layout smoke passed; see [82](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/82-b06-bounded-engineering-checkpoint.md). Existing schemas and independently replayable
readers remain unchanged. No general production admission.
