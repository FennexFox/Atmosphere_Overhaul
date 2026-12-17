# B10-0067 — Feasibility of one localized cost change

**Stop at attribution.** On every measured solve, even subtracting the entire largest exclusive time bucket leaves over 100 ms. No single measured stage qualifies for the conditional prototype in [196](196-b10-matched-vent-cost.md). This calculation assumes all other costs stay fixed. It cannot rule out a change affecting several stages. No guard was disabled, no algorithm changed and no second gameplay measurement was warranted.

## Measured work

Source f4394b4 plus the offline meter. Reuse the three pinned [188](188-b10-immediate-cost.md) R01 inputs and its paired harness. Three warmup and nine measured pairs per seed, alternating order. Only Immediate is attributed. Each candidate solve performs 36 steps in seven windows on a frozen operator. The harness compared every trial to its own uninstrumented pressure/flow outputs, checked input preservation and epoch identity. Both numerical arms passed at all seeds. The disposable build injects timing scopes at named sites and uses the existing eleven-stage sweep sink. No game assembly changes.

Medians in ms. Vector combines the displayed costs of Dot and Axpy. Window other includes checkpoint guards, residual and orthogonalization overhead outside measured kernels. Outer includes detachment, epoch checks, updates and orchestration. Neither remainder is assumed removable. Medians need not sum.

| Initial Pa | Total | Setup | Precondition | Matrix | Vector | Window other | Guarded sweeps | Outer | Median after largest subtraction |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | 158.18 | 2.47 | 25.55 | 19.13 | 18.67 | 30.84 | 42.11 | 19.42 | 116.07 |
| 1600 | 166.14 | 2.55 | 25.87 | 19.39 | 20.76 | 32.36 | 43.95 | 20.96 | 121.98 |
| 4000 | 164.95 | 2.64 | 25.95 | 19.56 | 19.09 | 32.55 | 42.73 | 21.80 | 120.62 |

Best hypothetical result among 27 trials was 114.74 ms. Sweeps include 19.52–20.36 ms of entry and row validation alone. Gross per-thread allocations split into 4.82 MiB setup, 14.64–16.31 MiB guarded sweeps, 8.43–8.44 MiB correction windows and 30.60–30.61 MiB outside those spans. No inference of retained memory or time saved by pooling. Frozen timings include observer overhead and exclude game preparation, real Choke work and transport. The [Native pair](196-b10-matched-vent-cost.md) is a different workload. Do not apply the frozen percentages directly to that run.

## Reproduction and boundary

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
python Tests/RuntimeRegression/audit_b10_frozen_cost.py "$HOME/Downloads" "$env:TEMP/ao67-final.json"
~~~

The output includes raw samples, archive digests, nested timing and allocation counters. Two focused tests cover double-counting, invalid scope totals and failed numerical controls. No production authorization follows. The six-tick interval at 60 ticks/s supplies the 100 ms feasibility comparison. It is not an approved universal admission criterion.

A credible performance trial would now need a joint budget across grid kernels, repeated guarded work and buffer ownership. That exceeds the one-change exception. Continue independent Phase B accounting while preserving Legacy default and the numerical schedule.
