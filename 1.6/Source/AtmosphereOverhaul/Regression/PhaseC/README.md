# Phase C — retained guarded native regression adapter

The fixed-operator adapter is relocated byte-for-byte from Simulation.
`GuardedPortBlock.cs` remains in Simulation as the shared mathematical core.
This partial also owns helpers used by the B03b adapter and its regression
partials; do not remove the file or introduce an independent assembly without
resolving those dependencies. Native RhsOnly nominal/fault and R14-C guards
are unchanged. The B03b collector pins the new path to the identical blob.

See the [C technical summary](../../../../../dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/29-c-technical-summary.md)
and [C handoff](../../../../../dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/30-c-handoff.md).
