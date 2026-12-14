# B10-0213 — can late work drain without stopping game ticks?

## Capacity screen

Under 0099 and 0197 reuse seven unheld histories. No launches. Ask
whether immediate serial service of already sealed six-tick inputs
could absorb recurring spikes. Stop considering a simple queue as a
general solution if demand exceeds capacity or if producer results
depend on publication order. No gameplay clock or speed policy change.

Use the bounded samples in [305](305-b10-ordinary-observers.md),
[307](307-b10-sustained-observers.md), [309](309-b10-deferred-reference.md)
and [310](310-b10-unheld-speeds.md) in recorded order, before 311.
Check 24 pairs, seven windows, six callbacks, .2 s, launch through
sync ordering, nonoverlap and agreement of successive launch tick
differences with sourceElapsedTicks. For each micTiming record divide
taskEnd minus taskStart and sync minus launch by frequency. Include
selected captures. These histories differ in layout and instrumentation.

| Arm | Mean body / through sync ms, 7 onward | Peak late ticks, 7 onward | Peak late ticks, full | Late ticks at end, 7 onward |
| --- | ---: | ---: | ---: | ---: |
| Normal 305 v5 | 51.87 / 60.70 | 10 | 73 | 0 |
| Normal 307 FanLong | 44.51 / 53.53 | 2 | 52 | 0 |
| Normal 309 v5 | 63.42 / 73.45 | 8 | 84 | 0 |
| Normal 309 FanLong | 46.05 / 56.36 | 2 | 49 | 0 |
| Normal 309 Vent | 59.87 / 68.95 | 2 | 50 | 0 |
| Fast 310 Vent | 75.89 / 80.81 | 303 | 458 | 303 |
| Superfast 310 Vent | 57.87 / 62.55 | 579 | 987 | 579 |

Reproduce the three lateness columns with each sequence independently
starting empty at worker 7 or 1. Integer tick ceilings at requested
60, 180 or 360 TPS. Allow dispatch on the tick of previous collection.

~~~python
def lateness(samples, tps):
    end = peak = 0
    for i, sample in enumerate(samples):
        t = sample["micTiming"]
        ticks = (t["sync"] - t["launch"]) * tps
        end = max(end, 6*i) + (ticks + t["frequency"] - 1) // t["frequency"]
        late = max(0, end - 6*(i+1))
        peak = max(peak, late)
    return peak, late
~~~

This is an arrival model, with one new input per period and no banking
of spare capacity. It is not a reconstruction of the original missed
slots. No unmeasured steps in the live histories receive credit. Real
admission, delivery, input capture and contention can change the costs.
Adding one dispatch tick after every collection raises full 309 v5
peak lateness to 120 ticks and leaves 57 ticks at the end. The full
histories describe storage exposure even when startup latency is
exempt. On either faster history even the worker body alone exceeds
capacity on average. Queueing cannot repair sustained overload.

## Why a pending flag or a queue of deltas is insufficient

MapComponentTick launches after collection and admission. A busy
worker can miss a hash interval. StartSimulationTask derives elapsed
ticks from the last synchronized launch. DrainBoundedIncoming consumes
current inputs and ApplyContinuousSourcesUnsafe advances source
cursors. Repeating this drain later cannot recover the earlier cuts.
The detached single-interval Seal in Tests/ElapsedTime/Sources also
refuses a new cut until delivery.

Run python -B Tests/ElapsedTime/Sources/run.py. Add a source-linked
witness for a target wind of 4, initial 0, blend .5, first six-tick
output 3.9375. Stop at tick 8. FlushContinuousIntervalToQueues samples
the published field before enqueueing the two-tick adjustment. With
publication before the stop it adds .046875. With publication after
the stop it adds 3. The exact same tick-6 output then receives that
amount at tick 12. Results 3.984375 and 6.9375 respectively. No second
payment at 18. With another target of −2 registered at 6 and removed
at 8 the corresponding results are −.46875 and 5.4375. Both edits
read one snapshot. Sequentially blending into the previous edit's
output would also be wrong. All source tests passed.

The detached receiver models publication by copying the worker value
to the sampled field. No transport or physical evolution in this test.
This demonstrates sensitivity to ordering, not incidence in 309 or
a new supported rate class. Preserve the actual accepted delta and
its cell. Do not reinterpret an already accepted edit against a future
velocity. The partial codec excludes target wind. Before any prototype
can promise ordinary catch-up, distinguish immutable additive inputs
from state-dependent edits, actual publication, and gas and topology
ownership. Do not adopt a queue or enlarge persistence on these results.
