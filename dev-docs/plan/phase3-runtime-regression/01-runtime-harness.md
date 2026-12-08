# Commit 01 — Runtime harness design and review

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Scope: single-map isolated A/C fixtures, exact completed-cycle windows, native
numerical or timing evidence. No default change, new solver mathematics, or
save schema change. Usage: [RuntimeRegression README](../../../Tests/RuntimeRegression/README.md).
Evidence and outstanding verification: [01-validation](01-validation.md).

## Lifecycle and responsibilities

- `RunRegression.ps1`: validate build/deployment identity, create a unique
  save-data/config root, launch only Harmony/Core/AO, record request and dirty
  diff, poll progress, validate evidence before optionally closing that process.
- `RegressionAutoload`: explicit replay loader, copied save SHA-256 and root
  checks, replay-only `Game.LoadGame`/`DoSingleTick` hooks. Hold ticks at load
  until initialization completes. No time rewind, fallback map or relaxed identity.
- `RegressionFixture`/`RegressionFixtureBase`: pure layout, pressure parameters
  and immutable versioned geometry/identity/hash descriptor. A: 35-cell duct
  room, six duct cells and two passive floor grilles. C: same duct room plus
  two 12x12 lobes joined by a 1x9 open corridor by default.
- `AtmosphereMapComponent.RegressionFixture`: prepare once, validate actual
  buildings/roof/connectivity, explicitly enable configured compressible mode,
  seed neutral fixture cells and save while paused. Replay copies the prepared
  save, checks identity and topology, reseeds requested pressure/temperature/
  oxygen/velocity (preserves existing vapor), then arms without construction.
- `RegressionWindow`/`AtmosphereMapComponent.Regression`: main-thread window
  ownership, track launch/completion transitions; do not count pre-arm work or
  failed tasks. No next launch while the old task handle remains unconsumed in
  regression mode. Reset diagnostic/profiler instruments at measurement boundary.
  Pause at the target before new local work, export evidence then publish
  `run.json` by rename. Abort data is not a success.
- `inspect_run.py`: independent evidence validation. Final review adds binding
  to launcher request and geometry, cross-CSV cycle tick and port coordinate
  checks. Does not award a physical scenario PASS.

## Final source review (against uploaded cumulative diff)

18 non-generated source/test/document files in the submitted diff, excluding
55 tracked `obj` artifacts. Scheduler race guard is regression-owner-only;
ordinary scheduling remains unchanged. There are small unconditional hooks
(owner/null checks, success field assignment, per-map lists and update call),
so do not claim zero ordinary-play overhead. Replay Harmony hooks have an
explicit opt-in Prepare gate. Pressure-mode change is only method visibility;
new use is fixture initialization. Native diagnostic addition exposes active
session identity. No production numerical algorithm changes found in the diff.

| Finding | Disposition |
|---|---|
| Self-consistent result could describe a different requested solver, profile or cycle count | Bind checker to launcher manifest; add negative tests. |
| CSVs could disagree on cycle tick or port coordinate; geometry counts were not bound to request | Check shared ticks, initial/terminal boundaries and strictly increasing completion ticks; check ports against origin and region counts against request. Test mismatches. |
| Polling may miss final milestone | Print verified final counts after validation, before optional close. |
| Dirty checkout diff is not proof of compiled source; build manifest HEAD may omit staged edits | Keep MVID/SHA-256 as binary identity; require a clean committed build for formal comparisons. |
| README/roadmap contained superseded runtime-pending claims | Update and preserve historical failures in validation record. |

Final review changes only Python, PowerShell and documentation, not C# or the
runtime DLL. No speculative scheduler or solver refactor after successful smoke
runs. C# review is static, not an exhaustive concurrency proof. The 15-second
notice is advisory, not a watchdog that kills or pauses a stalled client.
Incomplete export may still time out. Manual mode is deliberately a disposable
single-map debug path; it can replace existing profiler/diagnostic sessions.
Normal isolated launcher runs use the dedicated root/marker and explicit replay
has additional parent/marker-content checks; this is not a security sandbox
against arbitrary manually supplied environment variables or filesystem aliases.

## Limits and subsequent increments

Neither all tuning nor the global/pawn workload is frozen. Measurement records
selected settings and actual cycle ticks, but async completion jitter remains.
The base hash covers saved bytes, not every in-memory cache; atmosphere save
quantization and reseeding are expected. Profile mode validates initial/final
topology but does not sample physical response each cycle. Numerical mode uses
abort guards, not physical acceptance thresholds. Nozzle/temporal, comparable Legacy
equation residual evidence, mixed-region residual attribution, B/D, scripted fan/door/
grille actions and full tuning fingerprints remain later work. Use matched
repeat runs with the same instrumentation; do not compare short warmups with
longer steady windows as a causal performance result. Preserve known physical
questions for R01/R10/Phase 3.5 and allocation optimization for Phase 4.
