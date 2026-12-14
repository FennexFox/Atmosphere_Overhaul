# B10-0228 — warm prepared kernel and observer limits

## What is inside the timer

Delegated under 0099 and 0197. Zero launches. At 76d89a6 plus
MapMic changes, run the following from the repository root.

~~~powershell
python -B Tests/B10NoCoarseSchedule/MapMic/run.py --warm
~~~

Release .NET 10 on 250² manufactured passive maps. One untimed
unpacked control with all per-update assertions, then six warmups
and 16 measured solves per layout on fresh equivalent fields. Require
every packed result, including warmups, to match the control's
pressure and terminal flow bitwise and its MIC work exactly. Check
seven epochs, 24 pairs, all six changes, stored guards, independent
row and flow errors, Record, Finish and queue outside the timer.
Normal MapMic and --historical also passed, including the sweep 23
rejection before publication.

Time the linked RunPreparedPassiveAffine only. It takes the bound
dispatch, current preparation, fixed-input and support checks, packed
flow evaluator and live Choke. No regression trace, inner timers,
custom update assertions, per-call counters or reference formatting.
The solver retains real guards. Preparation, checkpoints, scratch
allocation, terminal comparison and publication are outside. Settings
and engine fields are test inputs. Excluded jet and open-block branches
throw. This is neither a Native worker nor an equal-input solver race.

| Room | Backend | MIC steps | Median ms | Range ms | Median allocated bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| 13 × 20 | Direct | 0 | 14.160 | 12.562–17.140 | 19,309,216 |
| 114 × 20 | MIC | 68 | 21.417 | 20.060–24.065 | 23,005,296 |

Raw counts in local ao228/tier.log. Divide ticks by printed frequency.
With default tiering the large case shifted from 27.31 to 20.14 ms
between halves despite preheating. Pin DOTNET_TieredCompilation=0
only for the warm subprocess. The corresponding halves were 21.82 and
20.77 ms. No causal attribution from one short sequence. Do not use
these medians to rescale previous builds or game deadlines.

## Can diagnostic work explain the misses?

[309](309-b10-deferred-reference.md) and [310](310-b10-unheld-speeds.md)
retain instrumentation. MIC timing-only suppresses direct references
but keeps raw input maxima, identity and schedule checks, stage stamps,
compact summaries and sync reporting. The independent branch also
retains selected captures and source audits. The single trace-free
restore in [318](318-b10-oxygen-residual.md) cannot establish cadence.

Use audit_b10_service_margin.attempt_rows with parse_cycles(expected_count
equal to sample count), parse_due(held=False) and worker_stages. Join
ordinal, launch, sync and source ticks, require timestamps inside each
map receipt. From worker seven, exclude only the terminal case without
a next launch. For each missed first due attempt subtract the local
task end from the actual due timestamp. Add the whole stage 11–12
duration, including real Record work, to model even its complete removal.

| Run prefix 20261214 | Missed first attempts / all later misses | Median body margin ms | Still late without 11–12 | Still late without 10–11 alone |
| --- | ---: | ---: | ---: | ---: |
| 084531 v5 Normal | 7 / 7 | −9.13 | 7 | 0 |
| 085145 Vent Normal | 1 / 1 | −16.87 | 1 | 0 |
| 085508 Vent Fast | 33 / 60 | −42.54 | 33 | 13 |
| 085640 Vent Superfast | 33 / 107 | −44.16 | 33 | 31 |

These single-span subtractions keep the original timeline. No
rescheduling, collection savings or proof that a span is removable.
All eight Normal first misses had the local worker busy and gas
absent. Compact post-kernel work alone cannot account for them.
The 10–11 span includes the actual prepared solver. Removing even
that would leave accelerated deficits. Separately toggle the six
inner timers in [320](320-b10-window-cost.md)'s steady control.
Six warmup then 16 alternating pairs, 10 faster without timers,
median paired saving 1.06 ms, range −9.24 to 10.57. No estimate
of total Native observer cost. Stop pursuing timer removal as
the solution to sustained overload. Keep ordinary clocks unchanged.
