# B10-0140 — ordinary bounded FanLong

## Decision and preflight

[217](217-b10-immediate-fan-ramp.md) stops at coast onset. The bounded
independent coast does not cover 10% or 50%. Under 0099 test sustained
commands and recovery through the ordinary bounded map on B v4. Keep
the paced [90](90-b08-paced-fanlong-admission.md) controls within their
own clock and preserve the earlier energy failure and pressure rejection.

StagedFan accepts only one settled fan with four fully open floor grilles,
three prepared duct groups and effective target 0, 0.1, 0.5 or 1. Snapshot
actual devices, layout and target at registry, graph and launch. Keep the
fan policy active at zero. No ordinal on the solver command. Reuse the
powered preparation, transport owner and comparison observers. FixedFull,
OpenFan and the historical ordinal ramp retain their original domains.

Managed preparation checked all four without an active solve trace,
including changed targets at graph binding, disallowed masks, missing or
wrong owner and out-of-scope commands. Both preparation builds, bounded
AffinePortLayout and 31 managed runtime groups passed. Launcher preflight
checked this and two previous arms with 26 negative controls.

## Native budget

One isolated RW1.7.5028 rev893 client. Same B v4 save as 90, 200/200 Pa,
unheld Normal, six-tick target, 350 measured cycles without warmup.
Estimate 115–126 seconds from comparable long clients, 300 s timeout.
Use RunRegression.ps1 against the disposable game and matching manifest.

~~~powershell
& ./Tests/RuntimeRegression/RunRegression.ps1 -GameDir $iso -BuildManifest $manifest -FixtureBase $base -Fixture B -Solver RhsOnly -B10CycleFault OrdinaryDirectFan -B10BoundedFanLong -Measure 350 -FanSchedule '0:0,50:10,100:50,150:100,250:0' -TimeoutSeconds 300 -CloseOnCompletion
~~~

Keep fixed vent, door, grilles and duct. At most 8400 exterior sweeps,
2450 windows and 2100 callbacks. Stop on first identity, work, guard or
evidence failure. Keep the prefix and never retry a mutated cycle.
Working limits 2000 Pa and 40 Q, Record 4 Q. Check ten terminal references
at 1, 50/51, 100/101, 150/151, 250/251 and 350 and all observed port joins.
Use the original FanLong spin, head, stop and recovery checks and 2000 Pa,
8 m/s, 17–24 °C and 4 Q physical screens. Preserve the separate 500 Pa
diagnostic. No matched clock or new timing policy inferred.

## Ordinary outcome

One launch spent, 20261214_032645_468_af69676d48dd4a7988f66ebc30fd4e91, 2e2ec71, MVID
15adc3db-c351-4815-9db8-04275afbf9c8, DLL SHA-256
355C4A930D06F51FE45FF3D429E401B64F696C252341F09FD2206B362F72D39D.
Use inspect_b10_fanlong.py ROOT --output REPORT and
audit_b10_powered_bathroom.py ROOT --bounded --fanlong from Tests/RuntimeRegression.
Default and isolated builds passed. Python discovery ran 1151 with two skips.
The old short ramp reader rejected ordinal 50. A separate long schedule
reader verified the existing bytes, leaving the short limit unchanged.

- All 350 direct factors, 8400 sweeps and 1400 four-port Record, Finish
  and sync joins completed. All ten references and projected screens passed.
  Largest pressure and flow errors .002505 Pa and .00001756 Q or less.
  Maximum net queued standard volume below 1.01e−14 per step. Drain
  completion does not establish individual species payment.
- Spin at 100/150/250 reached .09933/.49730/.99998. Heads 4.66,
  83.29 and 313.85 Pa. Exact fan stop at 343 with residual passive chain
  flow −.05459 Q. All three connected room means within 1.24 Pa at 350.
- **Original physical screen FAIL, disposition HOLD.** Peak 1.492 Q,
  .05693 m/s and 1223.65 Pa. Only the bathroom crossed below 17 °C
  at 325, tick 2273. Minimum 16.854959 °C at 350. All 26 affected
  samples follow the historical paced final tick 2101. The separate
  500 Pa crossing starts at 69. No screen transfer.
- 26,250 bathroom source rows. Mean pressure changed −1123.636 Pa,
  thermal −1226.869, wall +168.478, negligible net velocity and
  estimated diagonal −65.262, leaving +.0173 Pa. Mean temperature
  fell 3.97319 °C between successive projection and after-oddity
  samples, rose .00574 °C from RHS through projection and ended at
  17.03256 °C. The minimum is a cell observation. These measurements
  cannot isolate the effect of the missed intervals.
- Source 2418 vs 2100 represented ticks, 53 missed slots across 46
  gaps. First launch to last sync 40.802 s at 59.31 TPS, median worker
  73.98 ms, sync gap P95 12 ticks and launch to sync P95 167.13 ms.
  No matched wall frame or allocation series on this arm.

## B10-0141 — distinguish elapsed cooling from solve count

At tick 2100 the ordinary world had published 299 steps. The bathroom
minimum was 17.18828 °C and mean gauge −1139.445 Pa. Step 300 launched
that tick and published at 2105. Historical pre-tick Affine reached
17.15158 °C after 350 steps, publishing at 2101. Neither shows whether
the changed candidate crosses the floor at full represented service.
The archived terminal rows cannot advance producers under a new clock.

Under 0099 allow exactly one new isolated deadline-veto prototype run.
Same 264 fixture, DLL flags, B v4 schedule, 350 × 24, 2450 windows,
2100 callbacks and ten references. Add only -B10MicIntervalGate.
Normal with deadline at launch plus six, no warmup, no saves, no pause
or speed changes. Expect 90–130 s from 264 and 90. Timeout 300 s,
existing 15 s watchdog and first-failure stops. Require 350 aligned
six-tick launches through 2100, all polls, holds, sync deadlines,
264 gates and both source/flow joins. Preserve the ordinary FAIL and
separate the clock experiment from policy adoption. No historical
control reruns. Opt-in build and 1152 Python tests (two skipped) verified
the extended path offline, including crossed receipt rejection.

## Controlled outcome

One launch spent. 20261214_033209_472_bce894156a2f40539b619f6039b1a481, 1c32896, MVID
9e9d0e70-6c3d-400f-b060-e3737d0cdb65, SHA-256
D7331404DFD49BD0D63CA16DD2E9125B2D3144E49B4B5290C20177AE35D8657C.
Add --interval-gate to the 264 inspector. Use the same bathroom audit.
No solver or command change between these builds.

- 350 × six ticks through launch 2100 and sync 2106. No missing
  nominal slots. All work, deadline, ten terminal and 1400 port joins
  passed. Same maximum pressure and flow errors to the reported precision.
  Exact fan stop again at 343. Final connected means within 1.18 Pa.
  Peak 1.492 Q, .05693 m/s and 1154.194 Pa. Range 17.15158–21.14474 °C.
  Original FanLong screens passed. The earlier ordinary thermal FAIL stands.
- Bathroom −1154.191 Pa final vs −1154.208 in the historical paced
  comparison. First 500 Pa flag at 95. Thermal −1133.041, wall +137.222,
  negligible velocity, estimated diagonal −58.390, +.01652 Pa remainder.
  Mean cooling 3.66970 °C between projection and next after-oddity and
  .00034 °C through projection. The difference is consistent with extra
  elapsed thermal exposure in the ordinary case. No claim of identical
  exogenous histories, matched publication times or broader physical PASS.
- Median worker 72.07 ms. 52 held deadlines and 172 busy vetoes.
  2783 ms total observed holds, longest 529 ms. Sync gap P95 seven
  ticks and previous age P95 twelve. First launch through last sync
  38.092 s, 55.13 TPS and 9.19 Hz. Map frame spacing P95 7.46 ms,
  max 110.18 ms and four above 100 ms. This spacing includes waits,
  not a main-thread work profile. No Legacy TPS comparison on this arm.
- Recheck the two unheld VentCycle roots from 247 and 254 with
  audit_b10_service_margin.py ROOT1 ROOT2. At the observed due stamps
  11/9 first deadlines missed and 17/15 total slots skipped. All had a
  busy local worker. Subtracting observation and guard time still leaves
  7/5 body-late deadlines. Even subtracting the complete solve leaves
  4/3 cold misses. This arithmetic neither reschedules later tasks nor
  deletes checks. A body end does not establish a consumed handle.

Normal service at the cost of occasional holds remains a policy choice
for the owner. Keep [256](256-b10-accelerated-vent.md)'s high-speed losses
separate. No real hold, speed or persistence policy adopted.

## Unheld gaps after startup — 2026-12-14

Under [0191](../03-decisions-and-backlog.md#b10-0191-owner-clarification--2026-12-14)
check whether startup and terminal captures alone explain the missed
slots before spending another launch. Reuse only the ordinary root above.
At 1b3a050 the existing unrelated test README, generated build files and
graph output do not enter this audit. Zero launches. Rechecked identity
and clocks with inspect_b10_fanlong.validate_identity and verify_clocks.

Join each sample i to i+1 in evidence.json by ordinal. Skipped slots are
the next sourceElapsedTicks divided by six minus one, checked against
the launch tick difference. Cycle 350 has no successor. Split by the
**preceding** worker, keeping every gap. Convert micTiming stamp
differences with its frequency. P95 uses nearest rank.

| Worker | Gaps | Gaps over six ticks | Slots skipped | Task start to end median / P95 ms |
| --- | ---: | ---: | ---: | ---: |
| 1–5 including first export | 5 | 5 | 11 | 228.61 / 519.70 |
| 6–349 in LONG_SELECTED | 8 | 8 | 8 | 164.89 / 185.01 |
| Other 6–349 | 336 | 33 | 34 | 73.17 / 108.90 |

In the last row, solveStart to solveEnd median was 92.19 ms before
a missed slot versus 63.69 otherwise. Worker medians were 107.60 and
70.79 ms. Only 11 of 33 had a positive cost.gen0. Three of the first
five workers spent over 100 ms outside the solve. That interval is a
nominal six ticks at 60 TPS. Across all 349 gaps, syncTick exceeded
launchTick + 6 exactly when a gap skipped a slot. There are no wall
timestamps for due attempts here. Retain all 53 misses.
This split cannot remove spillover from exports, attribute GC pauses,
or predict service on a newer DLL. It rules out limiting investigation
to startup or to the export cycles. Measure recurring solve costs and
startup separately, including actual consumption and elapsed ticks.

Independent review reproduced the gap counts and pressure medians.
For prioritization only, the later [294](294-b10-branch-checkpoint-delivery.md)
held v5 and B v4 captures on its pinned DLL give post-five medians
of 17.70 / 17.09 ms in observe and 19.60 / 19.28 ms in otherAffine
(inspect_b10_interior_vent.worker_stages, 145 / 35 samples). These
are nested costs, not available savings. Keep the failed full-scan
[243](243-b10-bounded-stores.md) variant retired. Test whether exact
maxima can be maintained across a known write set while retaining
every observation, including nonfinite checks and ordered failures.
Require exclusive ownership and a full invalidation on unknown writes.

## B10-0192 — retire partial pressure scans

Base 047e83f with a temporary bounded observer and linked comparison.
No other source inputs. User test README and generated files excluded.
After red scan every cell, after black scan odd parity, after the local
correction scan all coupled rows. Keep every flow check, coordinate
observation, original failure witness and the full path for arbitrary
delegates. Review found an additional callback replacement hazard for
caller-owned low-level inputs. The live window is private.

Use [296](296-b10-choke-factor-budget.md)'s two --mic archives and
Release switches. Managed DLL E01A019D92B130AE5209F06B87EF3D456E0E2B09A7338CCED8F256CE2FACFAB7.
23/23 and 24/24 passed, including the unchanged high-entry controls.
Interior checks passed. The independent Python end-to-end quadratic
diagnostic differed at roundoff in 27 reports. To distinguish that from
a solver change, serialize each audit_b10_interior request once and run
--grid-replay against 296 and this trial, alternating process order by
case. Compare the entire parsed solver output excluding timing, allocation
and process peaks. All 47 matched including pressures, flows and frame
guards. See local AO-DuctDiagnostics/ao192/paired.log.

Medians 24.89 vs 24.56 ms overall. Paired median decrease 0.40 ms,
29/47 faster, 96 more bytes at the median. Insufficient evidence for
the extra ownership and scan paths. Retired before Native, zero launches.
Observation includes live preparation and fixed-field comparisons. Test
a private packed response within the detached solve next, retaining every
guard and all checks around actual live access.
