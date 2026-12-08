# Phase A — retained frozen regression partials

Three partial files are relocated byte-for-byte from Simulation. They are
measurement-owned frozen capture/proposal/post-smooth/terminal code, not a
production path. Keep original guards and schemas; the SDK projects compile
these partials recursively in the same assembly. Runtime correction,
`FrozenPressureRows`, `RestrictedAtmosphericCorrection`, classifier and
coupled coarse implementation remain in Simulation because they are reused.
No historical replay mode is retired by the layout change.

See the [A technical summary](../../../../../dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/22-a-technical-summary.md)
and [A handoff](../../../../../dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/23-a-handoff.md).
