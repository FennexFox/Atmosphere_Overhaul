# B10-0069 — Gameplay targets and speed sensitivity

## Provisional goals

Owner direction, 2026-12-13. Judge the candidate by player-visible cost and the atmosphere experienced per game tick. Keep these numbers provisional until representative sustained runs. They confer no numerical, physical, admission or rollout credit.

| Matched observation | Preferred | Tentative range for review |
| --- | ---: | ---: |
| Sustained TPS loss vs Legacy at the same requested speed | ≤5% | ≤10% |
| Increase in P95 main-thread frame time | ≤5% | ≤10% |
| Ordinary synchronized updates per wall second | ≥5 Hz | ≥3 Hz |
| Stress synchronized updates per wall second | ≥3 Hz | ≥2 Hz |

Report median spacing alongside throughput (ordinary 200/333 ms, stress 333/500 ms), tails and stalls. Require bounded outstanding work, no new persistent stalls or sustained memory growth. Compare identical saves and inputs, including a capacity-limited workload. A speed cap can hide lost headroom. At six ticks and 60 TPS, 100 ms describes a nominal launch interval. At 180 and 360 TPS the equivalent intervals are 33.3 and 16.7 ms. None is a universal solve deadline.

Check pressure relaxation, thermal and moisture response, cumulative accepted flows, sources and vent/fan response against elapsed game ticks on applicable fixtures. Separate delayed publication from differences after publication. Preserve the numerical guards and existing physical screens. Use Legacy for incremental player cost and context. Test speed sensitivity within each solver independently of Legacy agreement.

## Matched Native replay

Six serial isolated launches budgeted at 1–2 minutes each. RW1.7.5028 rev893, da81c031 plus the speed instrumentation in this change, AO_B10_GMRES, MVID e007cff9-7420-4b5c-9f57-7913aa8ae4b5, DLL SHA-256 C8BF831684E78F3CA64F09CEFF3F5C43D7C1AEFD19F85175D8DB7E0A518857B9. Reuse the [191](191-b10-immediate-vent.md) B v4 save (SHA-256 989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD) and [196](196-b10-matched-vent-cost.md) inputs. Zero warmup, 40 ordinary synchronized cycles per launch, interval six, 200/200 Pa, stopped fan. Legacy uses 24 Packed SOR sweeps. Immediate uses 36 GMRES iterations and seven guarded sweeps per cycle. No change to solver, settings, admission or scheduler. Omit bulky selected terminal reference snapshots only for these timing probes. Retain 196 for reference checks.

Use RunRegression.ps1 with the isolated game, manifest, saved fixture base and these arguments per arm.

~~~powershell
-Fixture B -Measure 40 -FanSchedule '0:0' -VentSchedule '0:0,10:1,30:0' -CloseOnCompletion -SpeedProbe <Normal|Fast|Superfast>
-Solver Legacy
# or
-Solver RhsOnly -B10ImmediateGmres -B10CycleFault OrdinaryDirectFan
~~~

Run python Tests/RuntimeRegression/inspect_b10_speed.py with all six launch roots and --output outside the repository. Wall time runs from measurement setup at tick 6 to the last synchronized sample. TPS uses the game tick difference and Hz counts all 40 synchronizations. Spacing uses 39 adjacent gaps. Relative loss is 100 × (1 − Immediate TPS / Legacy TPS). Short windows include startup effects and ordinary lightweight instrumentation.

## Results

All 240 samples had the requested speed at synchronization. Run IDs below are unique prefixes under AO-DuctDiagnostics/isolated-regression on 20261213. Parentheses give TPS between first and last synchronization. Worker time is the median. Wall gaps show median and maximum. Tick gaps show the median.

| Speed | Arm / root | TPS (adjacent) | Hz | Gap ms | Gap ticks | Worker ms | TPS loss |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Normal | Legacy 155556_450 | 60.29 (60.06) | 8.32 | 100 / 246 | 6 | 4.3 | — |
| Normal | Immediate 155643_783 | 56.58 (56.38) | 3.49 | 284 / 440 | 17 | 203.9 | 6.14% |
| Fast | Legacy 155828_124 | 176.67 (177.15) | 15.57 | 42 / 213 | 7 | 4.2 | — |
| Fast | Immediate 155736_629 | 138.45 (141.87) | 3.72 | 242 / 423 | 47 | 219.7 | 21.63% |
| Superfast | Legacy 155911_007 | 327.33 (353.84) | 21.15 | 33 / 188 | 11 | 4.3 | — |
| Superfast | Immediate 155953_974 | 219.79 (229.29) | 3.68 | 251 / 442 | 60 | 231.7 | 32.85% |

Normal falls in the tentative TPS band. Both higher speeds exceed it even excluding startup. Immediate meets the lower ordinary frequency target at every speed and misses 5 Hz throughout. Every adjacent Superfast Immediate gap is 60 ticks. Collection peaks below 8 ms do not measure whole frames or waits elsewhere. These are observed incremental differences with divergent trajectories, one short window per arm (1.89–11.47 s), without an AO-off control. They cannot isolate worker causality, estimate sustained capacity, cover a late-game modpack or settle P95 frames, transient pauses, backlog or memory growth.

## Game-time consistency

Elapsed ticks start at the identical cycle-zero observation (game tick 1). Hold the most recent synchronized state at each tick. At elapsed tick 90 the last synchronized vent state is closed in all six arms. The first open and reclosed receipts correspond to cycles 11 and 31. Commands are cycle-based, so later forcing histories diverge.

| Speed / arm | Completed at 90 | Duct room mean gauge at 90, Pa | First open / reclosed / final elapsed ticks | Original B06 screen |
| --- | ---: | ---: | ---: | --- |
| Normal Legacy | 10 | +0.17 | 97 / 242 / 295 | FAIL |
| Fast Legacy | 1 | +37.71 | 234 / 406 / 459 | FAIL |
| Superfast Legacy | 1 | +37.71 | 310 / 525 / 624 | FAIL |
| Normal Immediate | 3 | −26.15 | 226 / 534 / 654 | PASS |
| Fast Immediate | 1 | +37.99 | 474 / 1242 / 1494 | PASS |
| Superfast Immediate | 1 | +37.99 | 654 / 1854 / 2394 | FAIL |

Speed-dependent response is visible before opening in both implementations. At 90 ticks Immediate has a 10-tick-old sample on Normal and a 36-tick-old sample on each faster setting. The same first-cycle room pressure (~38 Pa) arrives at elapsed ticks 45/54/54. This distinguishes the availability of updates from first-solve agreement.

Aligning on the first synchronized opening instead, compare 308 common open ticks with Normal Immediate. Fast / Superfast peak absolute differences were 16.37 / 20.45 Pa in duct-room mean pressure, 0.81 / 1.31 °C in bathroom minimum temperature and 0.80 / 1.36 in outside standard volume flow. At offset 30 the vent wind was 0.067 vs 10 m/s on both faster arms. These held observations include different sample ages and prehistories. They demonstrate different player-visible response without identifying a solver defect. Instantaneous flows do not establish cumulative accepted transport. Moisture, powered fan and source equivalence remain untested here.

Preserve the original screen. Superfast Immediate failed only the minimum temperature check (duct room 16.391 °C at cycle 40, tick 2395, floor 17 °C). Normal and Fast minima were 19.320 and 17.811 °C. All Legacy arms exceeded pressure and flow limits and fell below the temperature floor. The unequal duration precludes attributing cooling to a physical defect. Hold Superfast physical qualification and compare matched elapsed histories before changing any criterion. Keep [191](191-b10-immediate-vent.md) bounded to its original conditions.

## Sequencing decision

- **A — finish B and D before optimizing.** Preserves stage order and minimizes early engineering. Clock-independent accounting remains reusable. Higher-speed losses and thermal sensitivity make repeating integrated trajectory checks likely.
- **B — bounded integrated cost reduction first (recommended, pending owner choice).** Use [197](197-b10-frozen-cost-attribution.md) to target repeated grid work and temporary buffer ownership together. Preserve solve count, guards, physical model, interval and scheduling. Compare one prototype offline for numerical and work parity before repeating affected speed checks. Retain it only with a material gain in TPS and game-time response without new regressions. Stop if faster solves leave the clock mismatch intact. The old one-stage exception is exhausted.
- **C — redesign scheduling, work budget or eligibility.** Can directly bound response age or restrict unsupported conditions. It could trade TPS for consistency, change numerical work or narrow supported gameplay. Requires renewed admission, failure-boundary and affected numerical/transport checks. Reconsider if B cannot address game-time drift or if a hard tick-age guarantee is required.

Legacy stays default. No optimization or policy change implemented. Continue independent Phase B accounting. Keep clock-sensitive qualification open.
