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

## 40/40, timing only

Run `20261214_001452_350_1857e87179f94f97ab44dfe1ecb51c5a`, source 159df31
plus the in-progress independent geometry definition in RegressionFixture.cs
(Git blob d091b59b57afbe46b20d11a57348163a2886ebe5, B v4 selected).
MVID 71fd4ab5-e4b3-47d0-b5ad-0af4842e2298, SHA256
BA2F9AE7DD805CE57B33725EE217539C5DC1DD0E0B0AC9E298D0EEABEA72BCA9.
Run inspect_b10_interior_vent.py ROOT --bounded --require-timing --timing-only
--require-stages --mvid MVID --sha256 SHA --output SUMMARY. Original B06
physical screen passed. 427 game ticks in 7.131 s (59.88 TPS), 426 source
ticks for 240 pressure ticks. Independent terminal captures NOT RUN.

| Median worker ms | First five | 6–40 |
| --- | ---: | ---: |
| Whole worker | 235.41 | 100.30 |
| Outside compressible solve | 144.17 | 14.98 |
| Scalar advection / diffusion / thermodynamics | 24.93 / 53.33 / 21.15 | 2.58 / 2.74 / 2.29 |
| Affine transaction | 77.85 | 74.06 |
| Within affine, exterior / checks / correction | 8.15 / 20.66 / 1.86 | 6.80 / 18.88 / 5.96 |
| Other affine outside timed inner spans | 32.30 | 27.27 |

Medians do not add. In cycles 6–40 the median thread allocated 40.82 MB
(33.12 affine and 7.62 assembly). Four process gen-0 increments during
those solves. Sampled managed heap 1.75–4.10 GB includes the game.
No retention inference. No lock wait of consequence. Cold work outside
pressure alone breaks the workload budget. Its cause is not isolated.
Narrow the recurring redundant guard work without changing any store,
observation or limit. A faster kernel alone cannot guarantee the clock.
