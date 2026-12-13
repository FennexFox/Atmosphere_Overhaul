# B10-0127 — collect an owned worker during pause

## Decision and budget under 0099

[255](255-b10-paused-delivery.md) only saved after the last completed
drain. [256](256-b10-accelerated-vent.md) held a due tick without
servicing the worker while paused. Neither answers whether an already
launched step can publish once without a tick, producer pass or save.
Calling the full task collector would call TickWorkers again.

Use the isolated RW1.7 1.7.5028 rev893 B v4 full-reference bounded
VentCycle from [238](238-b10-bounded-cadence.md) with
`-B10MicIntervalGate -B10PauseCollector`. No frame or timing-only
selector. One Normal launch, stopped fan, 200 Pa, zero warmup, 40 × 24
sweeps, six updates per solve. 1–2 min from 238/256, timeout 180 s.
One real live worker at tick 6, pause before it finishes. No independent
gas handle or patch. Poll the pinned handle on the main thread, no
blocking wait, 15 s watchdog. After successful settlement verify one
queued step, unchanged commands, clean topology, no mover transfers.
Call only local completion and synchronized observation. Keep tick
and save vetoes through a later frame, check one collection and empty
queue again before resuming. Require the next launch at tick 12.
Stop on first discrepancy, lost ownership, no live worker or timeout.
No retry of partial writes, ordinary cadence claim or save.

The managed interval gate now tests paused polling, handle replacement,
fault, cancellation, reentry, timeouts and off-tick collection.
All 31 RuntimeRegression groups passed. Independent review restricted
the collector to an absent independent gas handle. Global climate can
still run frame work while paused. This only binds the fixture and its
owned tasks. No all-map freeze or recovery claim.
