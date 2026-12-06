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
for actual scenario evidence and current project status. The observation
instrumentation introduced in R13 has native runtime evidence for the
controlled probe; see [R13 runtime results](../plan/phase3-runtime-regression/05-temporal-validation.md).
A successful evidence validator does not prove the physics.
