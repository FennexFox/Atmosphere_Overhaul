# B10-0059 — Four-port Immediate entry and R02 completion

**Bounded passive R02 complete.** Retain the failed B start and successful B2 in [189](189-b10-immediate-r02-native.md). The same three-room v1 seed now completed 100/100 with the authorized detached first correction. This covers the two fan-absent layouts only. No production, fan, model or physical-screen change.

## Entry and execution

The isolated B v1 hash, default 200/200 Pa scenario and first solve select DetachedFourPort. Require the four open ports (96,9), (103,9), (96,19), (96,29), three exact 7 by 5 cell sets, one passive component, zero offset and existing protected coarse support. Never pass this permission to SOR initialization. Initial inspection uses 2000 Pa / 200 Q. GMRES checks stored pressure and flow before SOR or a Choke update.

| Quantity | Observed | Bound |
| --- | ---: | ---: |
| First raw peak Q | 23.50424018 | 200 |
| First stored peak Q | 1.51417497 | 20 |
| First stored peak Pa | 19.274121 | 2000 |
| Largest raw Q cycles 2–100 | 2.08748367 | 20 |
| Largest Record Q | 1.51379342 | 6 |

The raw peak reproduced the rejection in 189. Cycles 2–100 used WorkingOnly. Every stored checkpoint respected the original limits. All 400 exact, recorded and synchronized port flows agreed. Maximum absolute summed flow was 6.11e-16 Q. All 100 registry and graph pairs admitted passive support, all collections drained and none left pending gas. This does not verify nonzero species acceptance.

The four sparse references (1/20/40/100) found worst absolute pressure error 0.000200952 Pa and flow error 2.38214e-8 Q. Duct groups matched the three 35-cell rooms. An extra 163-cell atmospheric group belongs to the joint basis. Peak gauge magnitude and room-mean spread including the seed were 200 and 300 Pa. Final means were -1.75337, -1.74108 and -1.71644 Pa, a spread of 0.03694 Pa. Final standard flows in grille order were -0.0825944, +0.251307, -0.0835391 and -0.0851730 m³/s. The minimum room temperature was 17.54355 C. No physical approval inferred.

## Practical cost

B used 100 factor builds, 3600 Krylov steps, 5000 full products, 4300 grid solves, 8600 projection products and 700 guarded sweeps. Three coarse proposals were skipped on energy grounds. Every solve remained at epoch 1. Median / maximum solve time was 186.78 / 352.17 ms and solve-end to synchronized observation was 9.13 / 152.30 ms. Solve spans included 21 process-wide generation-zero collections. The measured window took 26.007 s with 19.790 s in prepared solves.

| Layout | Ticks per cycle | Historical Legacy | Ordinary spans | Minimum / median solve ms |
| --- | ---: | ---: | ---: | ---: |
| B2 | 15.74 | 6.31 | 72 | 165.70 / 184.60 |
| B | 15.26 | 6.37 | 69 | 167.73 / 179.96 |

The inspector excludes the first ten cycles, snapshot cycles and spans with observed GC0 increments for this timing breakdown only. Both layouts had median launch spacing 12 ticks, launch to sync 12 ticks and sync to next launch 1 tick. Medians are independent. Even the shortest retained solve exceeds the roughly 100 ms available at six ticks and 60 ticks/s. The scheduler requires consumed handles before another launch. Diagnostic snapshot export and startup alone cannot explain the cadence gap. The asynchronous solve measurement includes safety checks and does not measure frame stalls. Historical Legacy runs use different revisions. Preserve the matched gameplay comparison before production selection. Phase 4 optimization remains deferred.

## Reproduction and negative controls

Base fb293f9 plus this increment, SDK 10.0.404, RW1.7 1.7.5028 rev893. Default and Immediate Release builds passed. Immediate DLL SHA256 CF56230337513D6F586645964FC9B0813FD9224E4CD6D417773B98719B43AAF5, MVID fa53c4d8-05ad-4f22-83bd-931636987d16. Repeat only B from [189](189-b10-immediate-r02-native.md) with this build, one isolated launch budgeted 1–2 minutes, 100 cycles of up to 36 GMRES steps and seven guarded sweeps. Local result 20261213_122513_437_c775786fb53047cba0f7f8a969df974c. Use inspect_b10_immediate_r02.py ROOT --output SUMMARY for both successes. Use --expect-seed-rejection only on the original 121427 failure.

AffinePortLayout passed working-only rejection at 40 Q, detached rejection at 201 Q, malformed/duplicate port rejection and injected failure after corrections without caller pressure or flow mutation. This is solve-local evidence. All six pinned R01 comparisons passed on the shared selector. Python discovery ran 1009 tests with two skips. Both v1 successes and the original failure were inspected separately.
