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

## Bounded B03b regression (2026-12-08)

The [technical summary](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/44-b03b-technical-summary.md)
and [historical B04 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/45-b04-handoff.md)
describe the existing isolated candidate, rollback and transport evidence.
For historical B04 closure see [59](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md).
The B06-0002 passive actual coefficient gate passed; B05/B06 Record/Finish
queue checks still do not establish actual gas consumption or conservation.
See [current review](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md) for exact limitations.
Seven compiled regression partials live under `1.6/Source/AtmosphereOverhaul/Regression/B03b/`.
Python collectors and independent readers live in `Tests/RuntimeRegression`.
Do not confuse candidate binary v2/v3, rollback and transport proofs with the
R13 observation sidecar, or treat one passive cycle as full physical acceptance.

B04-B06 receipt serialization is being isolated in `Regression/PhaseB/`; the
0019 layout smoke passed; see [82](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/82-b06-bounded-engineering-checkpoint.md). Existing schemas and independently replayable
readers remain unchanged. No general production admission.
