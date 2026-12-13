# B10-0074 — Elapsed time and the cost of subcycling

[Upstream #8](https://github.com/h7lu/Atmosphere_Overhaul/issues/8) asks whether the mixed clocks are intentional and how the maintainer plans to handle them. Open without a reply at review. The upstream code at ecb798d and this branch at 9c14ac8 share the schedule and global loop. The measurements below belong to experimental Immediate builds on the stopped-fan B v4 save. Upstream performance remains unmeasured.

## What faster execution could buy

[201](201-b10-completed-mist.md) removed the mist wait in C1. [202](202-b10-immediate-port-floor.md) supplies the completed Normal arm with its bounded store exception. Each ran 40 cycles. The earlier Normal quarantine still stands.

| C1 speed | Game TPS | Sync Hz | Median worker solve ms | Throughput gain to 5 Hz | Six-tick steps/s at target TPS | Mean budget per step ms | Throughput gain to keep up |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Normal | 60.06 | 3.46 | 218.8 | 1.45× | 10 | 100 | 2.89× |
| Fast | 180.24 | 3.13 | 282.6 | 1.60× | 30 | 33.3 | 9.60× |
| Superfast | 358.12 | 3.53 | 236.0 | 1.42× | 60 | 16.7 | 17.02× |

Divide the desired rate by unrounded synchronized Hz. The [provisional ordinary floor](199-b10-speed-goals.md) of 3 Hz was reached in these short windows. The preferred 5 Hz requires a 200 ms mean publication interval. Six-tick fidelity at 60/180/360 TPS is a separate capacity question. The gains assume one publication per step. Batching can amortize publication but still repeats the worker solve. Even the fastest measured solves in each arm (172/182/180 ms rounded) exceeded the respective six-tick budgets. These are workload comparisons, not universal deadlines or sustained performance predictions.

[200](200-b10-integrated-cost.md) saved about 13.1 MiB gross allocation per frozen solve with small timing gains and mixed Native results. In [197](197-b10-frozen-cost-attribution.md) even subtracting the largest measured bucket left at least 114.74 ms on a different frozen R01 workload. Neither experiment establishes sufficient headroom for full catch-up. Keep broad optimization in Phase 4. Improving publication frequency remains useful but 5 Hz alone would still advance only 30 nominal ticks per second with one six-tick solve per update.

## Replay of the existing splitter

Use the [203](203-b10-vent-clocks.md) loader and launch_intervals on the four completed arms below. In a temporary .NET 10 Release console build include the unchanged Simulation/Patches/TemporalPatchSubstepSchedule.cs. For each of 40 gaps including the initial six ticks, call Build(gap, cadence) separately for 3, 6 and 12. Check positive lengths bounded by cadence, exact sum and count equal to ceiling(gap / cadence). Sum lengths in ticks and counts by arm. All 480 schedules passed. No Native launches or new solver work.

| Arm and root prefix | Elapsed ticks | Steps at 3 | Steps at 6 | Steps at 12 |
| --- | ---: | ---: | ---: | ---: |
| Normal C1 164703 | 690 | 230 | 115 | 71 |
| Fast C1 162849 | 2274 | 758 | 379 | 199 |
| Superfast C1 163115 | 4002 | 1334 | 667 | 345 |
| Superfast locked 163208 | 2340 | 780 | 390 | 196 |

These counts hold recorded launches fixed. A slower worker could widen subsequent gaps further. Twelve ticks changes the integration interval and has no equivalence credit. At the Superfast C1 median solve cost, 60 and 96 ticks require about 2.36 and 3.78 worker seconds at six ticks per step, before additional transport. The splitter has no work cap or overflow policy.

## Reuse boundary

- **Scheduling.** Reuse exact tails and the ordering in AtmosphereMapComponent.RunGlobalSubcyclingUnsafe for a fixed-input offline reference. AtmosphereTuningManager.ScaleForInterval disables temporal patches under compressible pressure. The patch trigger depends on active footprint and a stock 20-tick activation interval. AffineCycleAdmission excludes this route. Stock RW1.7 settings scale 16 iterations at 30 ticks to 24 at 3/6/12 ticks and their shorter tails. An exact interval above 13 ticks falls back to 16 and fails Immediate's 24-iteration guard. Ordinary interval selection clamps 60 and 96 to 30.
- **Sources.** The loop partitions prepared deltas and repeats ground, projection, wall and duct work. Launch-time inputs freeze fan speeds and openings. Outdoor relaxation and thermal divergence are prepared once. Ordinary LocalForcing.BeforeStep beam heating is absent from the loop. Wall caps act on evolving fields. Check each source's units and total before inferring elapsed-time equivalence. [203](203-b10-vent-clocks.md) does not isolate wall exchange as the sole cause.
- **State.** Preserve ordered signed flow times each record's own dt. Each step mutates live fields and can queue gas before collection permits drain. Solve-local restoration cannot undo earlier transport. A bounded live design would need a budget and explicit handling of excess time before consuming sources, per-projection receipts within each synchronization, and containment of later failures. Current regression collection expects one solve per synchronization. Preserve quarantine and prohibit retries on partial state.

## Recommendation

Keep Legacy default and C1 experimental. Avoid enabling global catch-up or assuming Phase 4 will eliminate drift. If elapsed-time fidelity is the intended contract, the smallest useful next comparison is one detached sealed input at 60 and 96 ticks, with the current path, six-tick reference and a bounded candidate. First establish whether full source and state inputs are available. Compare accepted transport, thermal response, pressure, guards and work before considering any live change. If upstream intends slowdown, quantify the gameplay cost of pacing instead. No timing policy, support restriction or screen change follows from this assessment.
