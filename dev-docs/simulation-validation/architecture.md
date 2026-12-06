# Architecture and design decisions

## Existing paths

The primary LocalAtmosphereEngine runs the compressible pressure projection
and native duct solve. TemporalPatchDomain is not a second
LocalAtmosphereEngine: it uses its own local Jacobi projection and advances
at a different cadence. The manager merges selected fields into the global
state before global projection and rebases pressure/velocity (and non-core
scalar fields) afterward. Global subcycling is a distinct fallback path.
Gas transport has separate task/ownership lifecycles.

## Separation of concerns

1. Prepared replay/launcher declares independent input identity and settings.
2. Existing MatrixTrace and numerical evidence report primary solve details.
3. Run-local observation events report semantic stages at actual producer
   hooks; adapters translate implementation-specific state. A completed fine
   step is not a completed global cycle.
4. Python validators inspect raw artifacts independently. Cross-run physical
   interpretation is separate from structural checks.
5. Exporter copies the whole result directory and launcher, including unknown
   future result files; file hashes preserve provenance.

The current recorder is a small bounded event collector, not a general event
bus. It does not own engine state, mutate arrays, subscribe global workers,
or serialize into game saves. Diagnostic adapters are inactive except for a
validated isolated probe. Capture only under the engine lock at native
completion points; the recorder also serializes its own append/export.
Do not call the game thread API from a worker or retain mutable field arrays.
No I/O in worker hooks. Overflow and capture errors make evidence invalid
rather than changing physics or silently dropping a PASS. Performance
windows must keep numerical instrumentation off.

## Scope and decisions

A deterministic detection-only seed is preferred to an explosion or large heat
impulse for the first R13 test: it isolates coexistence from an unrelated
large physical forcing. It must be explicitly labeled manufactured, never
used to claim natural detector correctness. Legacy is a comparison, not a
physical oracle. Patch/global pressure representation may differ; do not
compare raw patch pressure and Pa as equivalent quantities.

Future stages may cover native gas transfer, global subcycling, topology
changes, conserved inventory and interface fluxes. Add their producers only
when needed, before the corresponding refactor, and retain old evidence
readers. Do not introduce unused abstraction hierarchies now. Numerical
stability, conservation, and performance are separate gates.
