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
