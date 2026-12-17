# Phase 3.5-A — expanded multi-aggregate regression window

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Baseline b1b4d58c70dbb3addf299186f81a97aaf6a399f1 (0007b).
No numerical algorithm, group budget, tolerance, or production default
change. Measurement-owned opt-in remains mandatory.

## Scope

- Prepared A/B/C, CoupledCoarse + AtmosphericCorrection, numerical
  Profile Off, zero warmup. Short windows 1-40 cycles require full
  MatrixTrace (SOR24 or Default Jacobi23).
- The original detailed B VentTransition request retains its original
  strict independent validator and 40-cycle protocol.
- General short B windows allow door, grille, duct and vent schedule
  changes; the independently specified room sets are checked per
  correction. R11Open/R12 require the original no-eligible skip and
  unchanged recorded/working state. Existing advanced and topology
  validators still run. R09 requires Legacy dispatch-only evidence.
- Long C Default 41-500 cycles without MatrixTrace uses the original
  absolute projected-residual gate. Sampled groups must be unrefined.
  No all-correction exact rounding proof is claimed in this mode.
- The full exact audit remains bounded to the known fixture's 101 cells
  and five groups, 120 corrections and 16 MiB. A partial or oversized
  trace cannot relax the original residual limit.

For a short accepted correction require independent raw stencil, energy,
full Galerkin step rounded to float32, per-component 1e-6 residual,
refined storage-roundoff bound and cross-check of summary and retained
samples. Unrefined 1e-6 limit remains. Material coarse rejection fails
the new full audit. No physical mass conservation or overall runtime
performance verdict is implied.

## Verification order

1. Source-linked CoupledPressure cases (including reserved group slots,
   malformed partition and cross-component fallback from 0007a).
2. A Default SOR and Jacobi23; B open/close and dynamic door, grille,
   duct transitions; C Default and all R09-R12 cases.
3. C Default 500-cycle strict numerical trajectory (not a profiler run).
4. Compare matched control and candidate, keep prior failures visible.
   Phase 3.5-A Legacy accumulated-roundoff gate remains open.
5. Separate numerical operations from expensive diagnostic capture before
   E4 profiling. C/B/D gates and Phase 4 compatibility/release review
   precede any production default change.

No R14-C stiffness escalation. No temporal production enablement.
This patch changes only regression activation and validation.
