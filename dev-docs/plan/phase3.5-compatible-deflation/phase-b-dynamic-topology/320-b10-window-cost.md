# B10-0227 — recurring checks and pressure copies

## Two decisions under 0099 and 0197

Base 6512e70. Zero launches. Local ao227, .NET 10 Release. Follow
[319](319-b10-producer-boundary.md) with one redundant-check trial.
Require convincing time savings on both manufactured and archived
inputs before removing a guard. Separately, retain a read-only Choke
path if it saves the six map copies while preserving ownership, exact
results and all validation. Do not infer a deadline fix.

Six warmup pairs then 16 measured pairs per case in one executable,
reversing order each round. As in [311](311-b10-private-rows.md)
use 250² MapMic width 13, packed RunPassiveCandidate, preparation
including fixed field checks and applicable entry/exit Choke checks.
Disable the four fixture assertions in measured update callbacks.
No stage timers, setup, terminal digests or transport checks in the
interval. Check pressure SHA256 and exact terminal flows after every
run. Archived timings use [315](315-b10-packed-exterior.md)'s
LocalComparison.Solve boundary, including in-solve guards. Compare
pressure and flow against the first result outside the timer.

## Keep the outer lease check

Skip only the outer post-window RequireCurrent for coupled MIC.
The cache has just checked that lease, with no intervening callback.
Pressure and flow matched. Median paired savings and faster pairs
from pair.py and ab.py, old minus trial.

| Input | Median old / trial ms | Saved ms | Faster |
| --- | ---: | ---: | ---: |
| MapMic frozen without Choke | 11.062 / 10.573 | .925 | 10 |
| MapMic six changes | 18.816 / 17.151 | .670 | 10 |
| B06-0010 OpenAggregate 200/1 | 16.777 / 15.580 | .358 | 10 |
| B06-0010 CycleAggregate 200/11 | 17.461 / 18.016 | −.745 | 6 |
| B04-0015 R05/1 | 17.044 / 16.731 | .198 | 9 |
| B04-0015 R08/11 | 15.950 / 17.094 | −.268 | 6 |

Only 31/64 faster on archived inputs. Stop. Keep every lease check
and the full endpoint residual finiteness check.

## Retain the allocation reduction

Choke indexes the accepted pressure synchronously. Pass a read-only
span. Keep a private copy for any mutable projection or source hook.
Require support after Choke and before source and coefficient publication.
Independent review checked disjoint writes, lifetime and callback order.
Derive replay coordinate history from the existing frame flag. Remove
the second list from the cache. Pin the matching old caller for the
historical MapMic refusal.

In copy.py force the old copy or use the span with identical support
checks. For steady.py use the same pocket with a zero initial probe,
unchanged face, sky and RHS, one factor and six Choke calls. The
frozen arm above lacks these calls and cannot measure their cost.

| Choke | Median copy / span ms | Paired saving ms | Faster | Median bytes saved per solve |
| --- | ---: | ---: | ---: | ---: |
| Steady | 14.533 / 14.759 | 1.080 | 10/16 | 1,499,936 |
| Six changes | 18.389 / 18.512 | −.597 | 7/16 | 1,500,352 |

Allocation fell in all 32 pairs. Expected payload 6 × 62,500 × 4
bytes. Identical digests within each case, flow ±.14983953474365602.
No consistent time gain. These are managed component costs.

## Verification

* Compare the linked replay (SHA256
  233BAB6520C4E3301463583A93941F3D80D689B17ECCC2A90AC311DCE8790169)
  to the ao212 baseline as in 315. Raw results identical apart from
  timing and memory fields, including three seed refusals and both
  three-method vent openings. MIC passed 23/23 and powered 24/24.
  This covers the coordinate cleanup, not live Choke.
* NativeDuctPreparation passed, including different accepted and
  live pressure, mutable source isolation and support failure before
  row copy. MapMic passed current Record, Finish and queue checks.
  Historical direct still rejected after sweep 23 before publication.
  AffinePortLayout default and bounded, bounded --interior-checks,
  32 runtime groups and Python discovery (1,245, two skipped) passed.
  RW1.7 Release default and opt-in built with six and five warnings.
  No change to admission, clocks or saves.
