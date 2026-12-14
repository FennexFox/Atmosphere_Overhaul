# B10-0110 — fixed powered commands and strict stores

## Budget before launch under 0099

[239](239-b10-dispatch.md) changed selection and command binding.
[214](214-b10-powered-transitions.md) recorded a strict store failure
at R06 solve 19. Historical Immediate and detached controls cannot verify
live compact flow, rebuilds or queue joins on the bounded backend.

At most three serial isolated RW1.7 launches, R06 first, then R05 and R07
only after the previous execution and numerical checks pass. Use the
[238](238-b10-bounded-cadence.md) pinned B v4 200/200 Pa base, checksum and
ordinary clock, Off profile, zero warmup, one replay per arm. Fresh Release
with B10ImmediateIntegration, B10StructureTrial, B10InteriorIntegration
and B10BoundedDirect, no interval switch. Budget 40 synchronized cycles,
24 guarded sweeps each, 960 per arm, 1–2 minutes each based on 238,
180 s timeout. No floor discard, timing-only, pacing or speed probe.

Use RunRegression.ps1 with -Fixture B -Solver RhsOnly -B10BoundedPowered
-B10CycleFault OrdinaryDirectFan -Measure 40 -FanSchedule '0:100'.
Pin the temporary game, matching manifest and prepared base. Add only
the command below to the ordinary defaults.

| Arm | Change at completed steps 10 and 30 |
| --- | --- |
| R06 | -GrillePort insideA -GrilleSchedule '0:1,10:0,30:1' |
| R05 | -DoorSchedule '0:0,10:1,30:0' |
| R07 | -GrillePort outside -GrilleSchedule '0:1,10:0,30:1' |

Use inspect_b10_immediate_powered.py ROOT ARM --bounded --output SUMMARY.
Check actual fan, supports, effective openings, working limits, closed
flows, independent references and projected groups at 1/10/11/30/31/40,
Record, Finish/queue and synchronization. Report source gaps separately.
Stop on identity, execution or numerical failure or a new unexplained
physical outlier. Preserve prior physical HOLD and investigate its scope
before continuing if it recurs. A queued amount is not accepted delivery.

## Result

Three launches on e0a25b4, RW1.7 1.7.5028 rev893 Release, SHA256
841F2C4E7B49F8C37AE294C55240E04EE5771075F667782D201E60D47DC292D9,
MVID 890271e1-6929-4d25-a6ec-46fd560a2e0a. Python discovery 1,063 tests
with two skips. Local roots under isolated-regression in actual order:

- R06 `20261214_000602_659_9b362b7556b3475f8c2660eba1d2fe45`
- R05 `20261214_000703_844_b7b4195b4b4a41eb9fc6113fa454febe`
- R07 `20261214_000803_163_89a6046f7eeb41bd94ccd68a3a08424e`

All three completed 40/40 on strict stores. Each used 40 direct builds,
960 guarded sweeps and zero MIC iterations. R06 passed the historical
failure point. All 18 selected independent references and projected
groups passed. Max absolute pressure error .002505 Pa, max flow error
.00001398 Q. Peak working flow 25.52 Q. Four synchronized flows per cycle
matched the Finish queue receipts, including exact zeros at the closed
grilles (R06 cell 4846, R07 cell 2355). Max absolute signed queue volume
imbalance below 5.74e-15 per cycle. Actual species delivery remains open.

| Arm | Launch ticks at edits | Source ticks / 240 | Late of 39 | TPS / Hz | Peak absolute gauge Pa | Peak Q | Peak wind m/s | Min °C |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R06 | 156 / 318 | 396 | 20 | 59.88 / 5.99 | 372.69 | 1.275 | .0523 | 19.50 |
| R05 | 162 / 312 | 384 | 16 | 60.04 / 6.17 | 363.87 | 1.742 | .3864 | 16.50 |
| R07 | 150 / 294 | 354 | 13 | 60.17 / 6.69 | 349.71 | 1.275 | .0523 | 19.60 |

The original B04 arm-specific physical screens passed. Recheck each with
audit_b10_powered_bathroom.py ROOT --bounded. Sealed bathroom total gauge
changes −272.68/−263.85/−249.71 Pa respectively. Thermal source dominates,
estimated diagonal effect under 2.37 Pa, unassigned magnitude under .00063 Pa.
No 500 Pa crossing in these shorter elapsed histories. Preserve the historical
HOLD and strict failure. Different forcing durations preclude attributing
this to solver accuracy alone. Cadence, general transitions, survival of
device replacement, and authorization to activate remain separate.
