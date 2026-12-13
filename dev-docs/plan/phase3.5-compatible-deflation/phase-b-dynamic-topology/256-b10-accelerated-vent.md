# B10-0126 — service at higher game speeds

## Delegated budget under 0099

[199](199-b10-speed-goals.md) measured Immediate. [247](247-b10-frame-clock.md)
covered Normal only. Neither establishes how the new bounded worker and
isolated deadline veto behave with more ticks due per frame. This checks
speed sensitivity before a timing policy decision. It grants no new
speed support, production scheduling, save behavior or default change.

Use the same B v4 SHA, isolated RW1.7 1.7.5028 rev893, flags, three arms,
200 Pa, stopped fan and launch-indexed VentCycle as 247. One DLL, fresh
process per arm. Add `-SpeedProbe Fast` then `-SpeedProbe Superfast`.
At each speed, one Legacy baseline, one ordinary bounded timing replay
and only if the latter misses a launch, one isolated veto replay.
At most six serial launches. Each uses zero warmup and 40 synchronized
cycles × 24 sweeps. Six callbacks per bounded cycle. Budget 1–2 min
each from 199 and 247, timeout 180 s each. Preserve 236 watchdogs,
no save, no other world edits. Stop on first speed, receipt, isolation,
work, safety or execution error. Do not extend a failing arm for tuning.

Compare actual speed at launch, due attempts and synchronization, source
vs represented ticks, timely starts, update age, throughput, TPS, frame
tails and stalls, memory and allocations where captured. Check pressure,
signed flow and cooling. No new numerical reference credit for timing
probes. Launch-relative edits and differing elapsed ticks do not give a
matched gameplay comparison. Keep 199 goals provisional.
