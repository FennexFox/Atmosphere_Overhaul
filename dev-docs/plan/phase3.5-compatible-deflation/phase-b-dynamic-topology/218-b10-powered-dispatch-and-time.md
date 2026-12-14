# B10-0089 — Powered dispatch ownership and clock decision

## Immutable command

[217](217-b10-immediate-fan-ramp.md) verified the actual short ramp. Its worker still selected retention from mutable trace metadata. The registry now captures the admitted target, open count and optional stage cycle by value. Graph binding requires the same command, including the distinction between initial rest, coast-down, fixed full speed and a full-speed ramp stage. The worker checks the prepared speed, effective open count and existing support restrictions. Powered retention follows the bound dispatch. Observation metadata must agree and cannot grant this permission. The existing port mapping, adjacency, inactive row and energy checks still apply. The count alone does not certify the identity of a grille. The isolated request and existing topology receipts still own event identity.

Preflight declarations, Immediate schedule selection, trace publication, stopped-fan opt-in and other fixture adapters still depend on the regression harness. There is no general admission or fallback. An effective count mismatch after preparation fails within the existing transaction. It is unsafe to retry the cycle.

Starting at fe9b0b2 with this change, both RW1.7 Release builds passed with five warnings and no errors each. Integration DLL SHA-256 2ED2ADA86B60A77DDD9D439CDC21249FF8E2AAAF0D34F398F670D3E571DC9BC7, MVID 641e8081-777d-489a-86fc-cd132e5ab81f. Run dotnet run --project Tests/NativeDuctPreparation -c Release for the 40-command dispatch replay, stale cycle, open count, mode and envelope negatives. It uses a graph stub. RuntimeRegression, AffinePortLayout, DynamicGuardedSolve and GuardedPortBlock also passed in Release. Python discovery ran 1056 tests with two skips. No further Native launch, allocation measurement or new solve budget. The preceding build owns the Native evidence. Recheck this binding on the next justified live run.

## Which time should fan spin follow?

Read the [217](217-b10-immediate-fan-ramp.md) fan and launch receipts. Start at the first observed spin after each switch. Use the seven subsequent constant-command intervals to avoid assigning the gap across a switch to either command. The comparison uses the same exponential law and the nominal conversion six ticks per 0.2 seconds. It changes only the time argument analytically. It cannot predict the resulting pressures, flows or watts.

| Cycles | Source tick difference | Actual final spin % | Spin % over elapsed ticks |
| --- | ---: | ---: | ---: |
| 9–16 | 126 | 5.51 | 8.89 |
| 17–24 | 132 | 30.01 | 45.54 |
| 25–32 | 96 | 68.55 | 87.21 |
| 33–40 | 108 | 30.80 | 10.25 |

~~~python
# root is the isolated run directory
import csv, math
from pathlib import Path
def read(name):
    with (Path(root)/'result'/name).open(encoding='utf-8-sig') as f:
        return {int(r['cycle']): r for r in csv.DictReader(f)}
fan, clocks = read('fan.csv'), read('b10-powered-cycles.csv')
for a in (9, 17, 25, 33):
    b = a + 7
    ticks = int(clocks[b]['launchTick']) - int(clocks[a]['launchTick'])
    target = float(fan[a]['sampledSpeed'])
    assert all(float(fan[i]['sampledSpeed']) == target for i in range(a, b+1))
    estimate = target + (float(fan[a]['spinFraction']) - target) * math.exp(-ticks / 60)
    print(a, b, ticks, fan[b]['spinFraction'], estimate)
~~~

[203](203-b10-vent-clocks.md) found the same clock split in wall and pressure histories. The eleven speed result directories contain regional and scheduling evidence, without complete state snapshots. Even 217 terminal files contain pressure-side coefficients and flow data without full prior thermal, velocity, scalar and duct node histories. A detached whole-step replay needs an additional state capture or a purpose-built controlled input. Do not infer thermal or transport equivalence from this spin calculation.

## Owner alternatives

The [upstream question](https://github.com/h7lu/Atmosphere_Overhaul/issues/8) was open without replies at this checkpoint. No time contract has changed.

1. **Use game time as the target and bound computational work (recommended investigation).** Preserve game speed where feasible. A late update should account for elapsed source and transport time together. First use a controlled detached input and compare 60 and 96 ticks against six-tick steps under [204](204-b10-subcycling-scope.md). Explicitly account for pending time and when commands change. Check source totals, pressure, signed accepted volume, heat, spin and work. Stop if a bounded approach cannot respect the existing solver and transport limits. No live scheduling change or automatic catch-up. Matching every six-tick step at high speed would require much more throughput.
2. **Slow atmosphere time consistently under load.** Keep a fixed step per completed update and align elapsed-sensitive producers with it. Lower compute demand and predictable numerical steps, but ventilation, leakage and temperature response could lag game events by a speed-dependent factor. Requires a policy for queued heat, gas and intermittent inputs. Retaining today's mixed clocks does not achieve this.
3. **Pace game progression to the simulation.** Preserve six-tick alignment and ordered effects by waiting before subsequent ticks. At the observed [C1](204-b10-subcycling-scope.md) 3.13–3.53 updates/s this implies roughly 19–21 TPS in that workload if sustained. That conflicts with the practical TPS objective. Keep as a reference unless the game-speed trade-off is acceptable.

The choice affects the accepted integration interval, producer buffers and recovery boundary. Keep current physical flags, Legacy default, activation and broader support decisions separate. The original A/B gate remains open.
