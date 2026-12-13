# B10-0117 — due-tick readiness and main-thread work

## Decision and prelaunch budget under 0099

[243](243-b10-bounded-stores.md) missed 20 adjacent deadlines. On that
ordinary trace 19 of 20 prior workers finished more than 100 ms after
launch. On solves 6–40, worker median/P95 94.95/153.73 ms and launch
through synchronization 101.36/166.60 ms. This approximates the Normal
budget but does not observe actual readiness at the game tick. It also
used a subsequently retired maximum reduction. No prior arm measures
the Waylith main-thread frame work interval. Distinguish actual busy
work at deadlines from late collection before choosing the next change.

On one isolated 1.7.5028 rev893 Release build with the [238](238-b10-bounded-cadence.md)
flags and pinned B v4, at most three serial launches. Each -B10FrameClock,
Normal, zero warmup, 40 synchronized updates, 24 pressure sweeps, fan
stopped and VentCycle 0:0,10:1,30:0. Target interval six. Budget 1–2 min
each from 238/243/245, limit 180 s each. Use Legacy first to validate
frame capture. Then ordinary -B10BoundedVent -B10MicTimingOnly and only
on a missed interval compare -B10MicIntervalGate. Apply 236 exclusions.
Stop on missing measurement, safety, identity, work or execution error.
Do not compare different launch clocks as matched game trajectories.
No adoption, speed policy, persistence or tuning.

Only in the explicit opt-in process, bracket main-thread work from
Waylith PrePollEvents to MainThreadWorkDone. Record FrameEnqueued
separately and omit incomplete endpoint frames. Wall spans include waits.
QueryThreadCycleTime counts CPU cycles, without conversion to time.
Process GC counters cover each observed bracket. No system-wide capture.
Collect task state immediately before each due tick attempt in the existing
replay prefix. Absent, busy and completed handles are distinct. The actual
launch and synchronization observations are separate. This short test
does not settle the sustained provisional goals or attribute GPU waits.

## All three arms completed

Release ebd654b, loaded MVID 960f0346-ff52-4a36-88ae-c9dca15208a6,
SHA-256 E8C1DB402EEF852CD93A898B1D187A5329FB00ECF10643372BA0E1C654754B6E.
Run audit_b10_frame_clock.py ROOT --output REPORT. For both candidates
use the 243 timing inspector with stage checks. Default and trial builds
passed, 1,095 RuntimeRegression tests with two skips.

| B v4 | Legacy | Bounded | Bounded with veto |
| --- | ---: | ---: | ---: |
| Run | `20261214_010859_543_7eedb80686cc406a8b4d65958e7c2ad2` | `20261214_010954_188_067b47e50e1e4e568ec0328a95577718` | `20261214_011047_345_afe06e156b534e10b76583b104ee55b8` |
| Source / represented ticks | 276 / 240 | 342 / 240 | 240 / 240 |
| Gaps with misses / 39 | 5 | 11 | 0 |
| Missed six-tick slots before last launch | 6 | 17 | 0 |
| Lag / sync gap / previous update age P95 ticks | 10 / 12 / 23 | 13 / 16 / 31 | 6 / 7 / 12 |
| TPS first launch to final sync | 59.94 | 60.08 | 49.08 |
| TPS launches 11–40 | 60.26 | 60.13 | 58.24 |
| Samples, all enqueued | 1,025 | 1,274 | 1,098 |
| Frame work P95 / max ms | 8.821 / 59.762 | 6.373 / 33.304 | 6.159 / 29.220 |
| Frame work over 50 / 100 ms | 1 / 0 | 0 / 0 | 0 / 0 |
| Frame CPU cycles P95 millions | 15.87 | 15.67 | 15.25 |
| Vent open / close ticks | 102 / 222 | 138 / 270 | 66 / 186 |

Every skipped ordinary launch found the local worker still busy at
the first due observation, no pending patch or gas worker. All three
had no pending gas at synchronization. Earlier collection alone cannot
resolve this. The prototype held 15 deadlines on 54 vetoes for 892 ms,
725 ms during the first six updates. Median worker time outside pressure
on ordinary cycles 1–5 vs 6–40 was 140.94 vs 12.79 ms. Worker allocation
after five was 33.30 MB median. Short-run TPS loss vs Legacy with veto
is 18.1%, falling to 3.4% between starts 11 and 40. Neither window is a
sustained comparison. Avoid extrapolating the better frame tails.

Both candidate arms passed the original physical screen. No adjacent
open B grille reversal, peak open B magnitude .414 vs .332 Q. Numerical
references NOT RUN for timing. Unmatched command times preclude a
gameplay comparison. Check the origin of the startup step before
attributing it to pressure or proposing clock adoption.
