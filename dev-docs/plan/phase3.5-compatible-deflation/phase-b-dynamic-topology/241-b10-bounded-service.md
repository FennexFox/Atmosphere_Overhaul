# B10-0111 — bounded lead and worker service

## Delegated selection under 0099

Use capped interior direct with preselected MIC for out-of-budget factors
as the isolated B development lead. Retain Immediate 36/7 as control.
After independent review, [233](233-b10-local-comparison.md) and
[237](237-b10-bounded-interior.md) support the cost and storage choice.
[238](238-b10-bounded-cadence.md) and [240](240-b10-bounded-powered.md)
show vent and strict powered trajectories, including the prior R06
failure point. The ordinary clock still misses its workload interval.
No change to Legacy, 0052 history, admission, working limits, physical
screens, release scope, clock policy or save format. Entry, changing
topology, accepted transport and matched second layout remain open.

## Prelaunch budget

One isolated RW1.7 1.7.5028 B v4 replay from the exact [238](238-b10-bounded-cadence.md)
prepared save, new [239](239-b10-dispatch.md) dispatch and 240 flags,
timing-only with nested stage clocks and worker allocation counters.
Use RunRegression.ps1 -Fixture B -Solver RhsOnly -B10BoundedVent
-B10CycleFault OrdinaryDirectFan -Measure 40 -FanSchedule '0:0'
-VentSchedule '0:0,10:1,30:0' -B10MicTimingOnly. Normal, interval six,
no hold, no exports, zero warmup. 40 × 24 sweeps in seven windows each.
Expect 1–2 min from 238, 180 s limit. Stop on identity, work, safety,
timing or completion mismatch. No other launches in this batch.

Existing traces cannot separate pre-solve phases, waiting or allocation.
Compare first five with cycles 6–40. Determine whether a narrower
pressure change can plausibly restore deadlines and where the remaining
time goes. No numerical or production performance credit from timing only.
