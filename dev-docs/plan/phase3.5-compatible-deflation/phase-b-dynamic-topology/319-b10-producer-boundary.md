# B10-0226 — the next producer boundary

[318](318-b10-oxygen-residual.md) checked accepted queues and one
worker launched before the next plant update. Test whether saving
only a cursor could also preserve later offers. One detached replay
of ApplyFluxes and EnqueuePlantFluxBatch from 42ba6e8, no game.
Stop if either cursor or rate history alone is insufficient.
Run python -B Tests/ElapsedTime/Sources/run.py.

Map 0 active at every 30-tick boundary from tick 30 to 900.
Last flux 900, last breathing offer 870. Controlled nonzero rates
start at the cut. Night at 930, day at 960. No fuel tank, no water
cap, no pawn simulation. Count only elapsed ticks passed to
AddBreathing. The duplicate 930 call is inert.

| State at 901 | Accumulated oxygen at 930 / 960 | Moisture at 960 | Breathing ticks offered by 960 |
| --- | --- | ---: | ---: |
| Uninterrupted or both rate and clocks | −.1171875 / 0 | .234375 | 60 |
| Neither | 0 / 0 | 0 | 0 |
| Clocks alone | 0 / 0 | 0 | 60 |
| Rates alone | 0 / .1171875 | .234375 | 0 |

The endpoint zero hides opposing contributions. Both-state heat
was −.5859375. These are manufactured input totals. They do not
measure 318's post-load incidence or accepted gas transport.
SoilWaterMapComponent.ExposeData retains initialized soil and
rebuilds terrain and capacity. Plant.TickLong refreshes rates from
the current plant, water supply and local air. Those values can
change after a load. Recomputing them prematurely, replaying a
prior queued batch, or adding just two tick stamps would not restore
the original producer history. Additional state would need to bind
plant ownership and invalidate stale rates across edits.

Keep this inherited producer reset visible for ordinary save and
matched-source review. No evidence that the partial checkpoint
dropped a previously accepted input here. No blanket equivalence
claim. Avoid changing plant or pawn rules as part of the duct fix.

## Return to the recurring cost

Reused bounded Vent workers 7–40 in [309](309-b10-deferred-reference.md)
and [310](310-b10-unheld-speeds.md). Median ms at Normal / Fast /
Superfast, using adjacent workerStages ticks and micTiming.frequency.
The affine interval is ticks[11] minus ticks[10]. Subtract the six
interior spans per sample before taking medians.

| Affine | Factor | Endpoints | Exterior | Observe | Correct | Guard | Remaining affine |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 36.41 | 4.74 | 4.04 | 6.61 | 1.92 | 1.63 | 1.08 | 15.52 |
| 41.36 | 5.56 | 4.44 | 7.17 | 2.10 | 1.34 | .57 | 19.50 |
| 37.31 | 4.94 | 4.25 | 6.32 | 1.85 | 1.04 | .40 | 17.79 |

These historical spans include instrumentation. The remaining
interval includes construction and validation. It is not all
removable. The full residual calculation checks every row for
finiteness. Retain it, stored energy and current lease checks.
Use a warm matched test to isolate a demonstrated recurring cost
before allocating another common-build trial.
