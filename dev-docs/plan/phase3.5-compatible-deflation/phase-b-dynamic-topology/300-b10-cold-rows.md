# B10-0196 — cold provisional rows

## Decision under 0099

[299](299-b10-packed-scratch.md) leaves startup service blocked even
with internal solver clocks removed. In 0194 diffusion alone was
52.47/56.96/51.54/51.93/54.67 ms, then 5.25 ms. Several parallel
stages fall together while serial prepared work stays much closer
to its recurring cost. RW17 BurstBackend.Initialize returns false.

Disposable .NET 10 Release ao196-fields compares DiffuseScalar with
per-iteration array references and row offsets. Keep evaluation order.
Both buffers match bitwise at 400 checks over four dimensions through
321×253, mixed fractional masks, four rates, five iteration counts
and five steps. Fresh ABBA BAAB processes using the 250² inputs of
[248](248-b10-early-rows.md) without thread logging all matched its
final digest. First five summed median 19.74 to 11.98 ms and recurring
median .637 to .575 ms. This cannot explain the game magnitude. Do
not integrate the loop change or retry the retired compiler trial.

## One diagnostic launch

Distinguish parallel startup availability from per-row throughput.
The old clocks lack thread IDs and row spans. One isolated Normal B v4
elapsed VentCycle as 0194 arm 1, no hold, 200/200 Pa, six-tick target,
.2 s, stopped fan, requests 66/186, zero warmup, 40 updates of seven
windows and 24 pairs each. Expect 1–2 minutes from 0194/0195, 180 s
timeout. Stop on identity, guard, stage, work, clock or row coverage
failure. No repeat. No numerical or product speed credit.

Temporary opt-in Release patch ao192/row196.patch on ff451ff, SHA256
d02be989a166db54bccf48c8040ea242682a0ca864eb86ab1e7e4ac6aa992cc7.
Sample the first temperature diffusion pass in each worker. Compare
participating threads, elapsed row spans, overlap and caller work.
If per-row costs dominate, investigate code generation. If concurrency
dominates, assess a local alternative without global pool changes.
Keep the two effects separate and retire the probe.

## Result — budget spent and probe retired

Archive 20261214_075250_198_02dd7ae6599c42f7b23490e14dae8212,
MVID 2a78c6ac-60b2-4dad-9f00-c89c151109ed, SHA256
0b2fda36e6d6e10a6163f45d57970a3c7710e2cb4c3052c2005da469d44e8eda.
Elapsed vent, service margin and worker inspectors, plus local
ao192/audit196.py verifying all 248 row IDs and spans within each
diffusion stage. Overlap is summed elapsed spans divided by pass
duration. It includes descheduling and does not measure CPU use.

| Worker | Threads participating | Overlap | Median row µs | Pass ms | Diffusion stage ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 16 | 13.50 | 371.35 | 8.140 | 54.63 |
| 2 | 19 | 16.23 | 368.60 | 7.605 | 53.16 |
| 3 | 19 | 16.36 | 392.85 | 7.955 | 50.99 |
| 4 | 17 | 15.22 | 152.10 | 3.062 | 21.17 |
| 5 | 19 | 13.12 | 118.60 | 3.305 | 23.02 |
| 6 | 19 | 16.16 | 130.30 | 3.115 | 22.37 |
| 7–40 median | 12 | 7.79 | 12.65 | .384 | 2.61 |

20 logical processors. Pool size 24 then 29, zero pending items at
the first six samples. Increasing worker count lacks support. 13 missed
slots across eight gaps, 318/240 ticks, 60.09 TPS. Main P95 7.10 ms,
max 28.13 ms. Short screen within limits. Row clocks perturb the loop.

Offline, a private runtime copy from the isolated RW1.7 tree loaded
its own Waylith coreclr.dll per host trace. Same 400 checks pass.
Also instantiated the actual 0194 engine in three fresh processes
and invoked its private DiffuseScalar with the same two fields and
three passes each. First pair 9.39/9.80/9.98 ms including reflection,
same final digest. This does not replicate full game load, input
or the stage including oxygen and conservation. No causal JIT claim.

## 0197 — post-load interpretation

[Owner clarification](../03-decisions-and-backlog.md#b10-0197-owner-clarification--2026-12-14)
ends the cold optimization work. No detached warmup on the game path.
The launcher still records from the first tick. For B v4 elapsed Normal,
audit_b10_frame_clock.py --elapsed now adds afterStartup. Count launches
7–40, their 33 internal gaps, complete frames within that window, and
any final due observations separately. Worker 6 can delay launch 7.
That incoming miss stays in its source ticks and is reported separately.

| Arm | Incoming missed slots | Later missed slots | Source / represented | Worker P50 / P95 ms | TPS | Frame P95 ms | Age / sync gap P95 ticks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0194 stage clocks | 0 | 1 | 210 / 204 | 63.09 / 94.91 | 59.61 | 5.45 | 13 / 9 |
| 0195 external | 1 | 0 | 210 / 204 | 59.01 / 77.98 | 60.02 | 4.56 | 11 / 7 |
| 0196 row probe | 1 | 2 | 222 / 204 | 60.26 / 157.47 | 60.09 | 5.21 | 16 / 11 |

Nearest ranks. Worker durations use micTiming taskStart to taskEnd, not
stage clocks. No final due ticks in these three windows. 0195 prepared
solve P50/P95 42.26/57.73 ms. This short window cannot rule out later
stalls. In the older [264](264-b10-bounded-fanlong.md) ordinary powered
trace, retaining cycles 7–350 still gives 41 missed slots across 343 gaps.
The old build and its selected exports preclude a current timing claim.
Keep its thermal FAIL and HOLD. Python discovery 1,227 tests, two skipped.
