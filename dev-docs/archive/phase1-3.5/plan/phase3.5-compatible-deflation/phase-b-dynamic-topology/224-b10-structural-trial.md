# B10-0094 — Fixed-work structural trial and elapsed-time boundary

**Retain the structural trial for integration work. Normal mean service fits on this fixture. The running clock still misses intervals.** Owner selected [223](223-b10-work-budget.md) option A. Keep 36 Krylov steps, seven guarded sweeps, six updates and all original numerical gates. Legacy remains default. No support, startup, throttle, source ownership or physical change. Phase B remains open.

## Structure and safety

Base 06d4f7b plus this change. RW1.7 requires both B10ImmediateIntegration and B10StructureTrial to define AO_B10_STRUCTURE. It is a build comparison, with no runtime selector. The GMRES source is still linked from Tests. Consolidate the accepted implementation into shared source and retire the trial branches before production.

- Ordered active spans belong to each factor. Widen face coefficients before multiplying, preserve the scalar dot reduction, IC divisions, sparse projections and port order. Fold the maximum into pressure admission. On invalid data replay the ordered scalar witness. Use exact face additions with full interval fallback, ordered residuals including duplicate ports and direct color traversal.
- Compare live rows numerically against the finite detached lease. Equal rows including opposite signed zeros need no second finite scan. A mismatch still receives full validation before classification. Observe always detaches. Factor creation and Correct already check the lease before use without an intervening callback. Remove the redundant Immediate loop-entry check only. Preserve publication, evaluation, sweep and return checks. Measured 30 vs 37 calls for a one-factor solve. No cache across cycles.
- Eight fields at every position including vector tails, one-ULP changes, signed zero, NaN, infinities, later invalid rows, foreign and stale leases, pressure witness ordering and invalid tails tested. Both builds passed DynamicOperatorEpoch, GuardedPortBlock, DynamicGuardedSolve and AffinePortLayout. DynamicOperatorEpoch and AffinePortLayout also passed with DOTNET_EnableHWIntrinsic=0 on the trial. Python RuntimeRegression ran 1056 tests with two skips. Historical copy and kernel probes passed cycle 8 smoke checks.

## Same-input equivalence

Repeat the [184](184-b10-immediate.md) 0009 cold and post-Choke pair with the pinned compiled law and [186](186-b10-immediate-r01-entry.md) six R01 comparisons on original and trial builds. The two dynamic pair reports were byte-identical (SHA-256 41D0A85F8D8E1D8A634B184C95B512A3AFC927C3CF65210C1C87DA6A774A2CCC). One vs seven factors, six stale rejections on the changing branch. R01 reports differed only in time and allocated bytes. Existing projections, direct references and guards passed.

On [220](220-b10-full-map-capacity.md) use four fresh net10.0 Release processes in original/trial/trial/original order. Three warm-ups then five measured solves per input per process. 60 timed solves. At each window hash pressure, flow, initial/final row residuals, maxima and guard/energy results outside the meter. All hashes matched across builds and all terminals matched saved Native pressure and Record flow bits. Each solve had 50 full products, 43 grid solves and 86 projections. Hardware vectors held four doubles. Local ao94-structure.jsonl SHA-256 028D6F31DC7F1005595C8169BFB0071CD810F519CEBB9DC8317798F93EFDB035.

| FanRamp cycle | Original → trial median ms | Nested lease checks ms | Guarded sweeps ms | Trial allocation MiB |
| --- | ---: | ---: | ---: | ---: |
| 8 | 162.01 → 80.99 | 27.52 → 3.07 | 41.86 → 23.03 | 51.63 |
| 24 | 167.42 → 82.09 | 28.05 → 3.24 | 43.12 → 23.61 | 53.31 |
| 33 | 166.41 → 79.91 | 28.42 → 3.02 | 42.96 → 23.04 | 51.63 |

About 6.68 MiB less gross allocation per solve. The simple 220 projection gave 158–163 ms through sync. Native costs were higher. Do not extrapolate managed ratios to gameplay.

## Isolated Native verification

Two fresh RW1.7.5028 rev893 Normal runs on the 220 B v4 map and commands. Each planned for 40 cycles, 1440 steps, 280 sweeps, about 1–2 minutes. Both completed, 40 factors, 2000 products, 1720 grid solves and 3440 projections each. Same controlled six-tick entry then 39 twelve-tick steps. Preserve cold 12 rejection. Start-to-collection timing before sample export, including transport, as in 220. Temporary instrumentation in local tracked-diff.txt. Five warnings and zero errors per build. Removed instrumentation and restored isolated non-trial integration build a81a1e87-9d74-4564-b3a7-75dd551ac555.

- Full references 20261213_201050_113_caf90145f32d48a48bc4061d67787cb4, MVID e7441bb1-aea8-44a0-9103-0e06cebc7c1a, SHA-256 C4680B995EC558EE1B6D132C7B589991E172D7757EE45170134B4BFF172944EE. Ten independent direct and projected checks passed. All late launches after cycle 10 followed selected exports. This motivated a timing control.
- Timing only 20261213_201325_531_4e5adac1e8da4871af33979826eccd7f, MVID 25db1647-fa51-4bcc-9f3a-ee2080a71272, SHA-256 F95F903C6B59B24BD00A37D8A8BD8CCD01219477FB856E05C9534FA2EF0EC4CD. SelectFanReference retained only cycle 40. That endpoint passed. No ten-checkpoint credit. All 160 exact/Record/queue/sync joins per run and both B06 screens passed. No port floor discards. Two coarse skips on cycle 7 of full, one on cycle 29 of timing, within the existing FanRamp rules. Preserve the separate 0009 no-skip gate.
- Full bathroom diagnostic crossed 500 Pa at 38–40, peak 519.98 Pa. Mean change −419.979 Pa, thermal −448.374, wall +18.511, estimated diagonal +9.883, residual under .001 Pa. Timing peak 475.89 Pa. Keep the physical HOLD. Different source intervals prevent a same-time physical comparison.

| Normal history | Ordinary 12 samples | Solve median ms | Through sync median / mean / P95 ms | Observed TPS / Hz | Source ticks / nominal |
| --- | ---: | ---: | ---: | ---: | ---: |
| 220 Legacy | 30 | 3.94 | 32.64 / 43.02 / 166.59 | 60.05 / 5.07 | 486 / 474 |
| 220 Immediate | 30 | 240.57 | 266.14 / 285.30 / 459.84 | 58.46 / 2.46 | 966 / 474 |
| Trial full | 30 | 136.14 | 166.14 / 181.64 / 345.80 | 59.79 / 3.71 | 666 / 474 |
| Trial timing | 38 | 152.99 | 183.32 / 185.35 / 232.32 | 59.35 / 4.29 | 570 / 474 |

Ordinary excludes first and selected reference captures. Rates cover synchronization 1 through 40 including exports. All 39 twelve-tick means were 194.31 and 185.72 ms for the two trials. Small unpaired histories on one machine, no long-run, frame-time, hardware portability, multimap or speed-specific acceptance.

## Why the next decision is gameplay policy

On every history a missed 12-tick launch coincided with the previous sync taking more than 12 ticks. MapComponentTick checks IsHashIntervalTick and requires consumed handles. A 13-tick collection can therefore produce a 24-tick source interval while the solver advances 12. Full missed 14/39, timing missed 7/39 (cycles 2, 3, 4, 6, 8, 23, 30). Detailed sampling is only part of the problem. The timing run's 96-tick difference is not a persisted catch-up queue.

Replay the 39 timing costs at regular 12-tick arrivals. At 60 TPS 33 fit, peak serial debt 211 ms, ending debt zero. An ideal deadline hold without banking unused time would wait 258 ms total and yield 58.08 TPS. Compute 12,000 divided by the mean of max(service ms, 12,000 / requested TPS). At 180 and 360 none fit and the same model yields 64.61 TPS at both speeds. This excludes the first six-tick solve, assumes safe overlap and ignores producer, event, frame and hook costs. It is not a tested scheduler. Never advance a represented cursor by the launch gap alone.

- Recommended next experiment, if reduced speed under overload is acceptable. Prototype a bounded pre-tick deadline hold offline under [221](221-b10-overload-design.md), preserving each source span and command boundary. Prove safe overlap or report the stricter blocking cost. Include cold startup, paused collection, speed changes, topology, save and fault controls. No public enablement. A high speed request could be severely limited.
- If high speed takes priority, keep Legacy before admission and defer live integration while seeking enough throughput. At the current mean a full update needs about 2.8× / 5.6× throughput for 180 / 360 TPS. No mid-cycle switch. Smaller-map support is still unmeasured.
- A slower atmospheric clock could preserve game speed but changes the elapsed-time objective and demands coherent source, spin and transport policy. No dropped source time or selective fan adjustment.

## Replay

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$root = (Get-Item "$d/20261213_192445*").FullName
python -B Tests/ElapsedTime/CostProbe/structure.py $root "$env:TEMP/ao94-repeat.jsonl"
python -B Tests/ElapsedTime/audit_capacity.py $d --structure
python -B Tests/ElapsedTime/audit_capacity.py $d --timing
python -B Tests/RuntimeRegression/audit_b10_powered_bathroom.py (Get-Item "$d/20261213_201050*").FullName
dotnet run --project Tests/DynamicOperatorEpoch -c Release -p:DefineConstants=AO_B10_STRUCTURE
dotnet run --project Tests/AffinePortLayout -c Release -p:DefineConstants=AO_B10_STRUCTURE%3BAO_B10_GMRES
dotnet build Tests/B10NoCoarseSchedule -c Release -p:DefineConstants=AO_B10_STRUCTURE%3BAO_B10_GMRES%3BAO_B10_PCG_COMPARE
~~~

Use the last build for the 184 pair and audit_b10_r01_entry.py with AO_R01_COST=0. Repeat without the property for scalar controls. The trial build flag never grants map admission.
