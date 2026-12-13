# B10-0073 — VentCycle launch and synchronization clocks

**Decision boundary.** C1 removes a map-thread wait but leaves two different measures of simulated progress inside each cycle. Reducing publication lag alone cannot reconcile them. A new time integration or pacing policy would change gameplay and needs owner direction. No schedule, forcing or acceptance changes here.

## Existing evidence

At 47cc411 plus this offline audit, replay the Immediate roots from [199](199-b10-speed-goals.md), [200](200-b10-integrated-cost.md), [201](201-b10-completed-mist.md) and [202](202-b10-immediate-port-floor.md). Same pinned save and six-tick setting, different builds, probes and worker histories. Compare the first three synchronized duct-room observations before either vent transition. Repeated rows at equal gaps agree to the displayed precision. The 0071 quarantine supplies successful prefix data only.

| Launch 1 → 2 gap, ticks | Runs | Cycle 2 minimum °C | Cycle 3 mean gauge Pa |
| ---: | ---: | ---: | ---: |
| 42 | 3 | 20.384184 | −26.15288 |
| 48 | 1 | 20.336868 | −27.63059 |
| 54 | 5 | 20.289553 | −29.10741 |
| 138 | 1 | 19.627131 | −49.73373 |
| 210 | 1 | 19.059341 | −67.33721 |

Cycle 1 minimum was 20.759056 °C throughout. Cycle 2 mean gauge varied by less than 0.0000002 Pa around −14.760605 Pa. The minimum temperature already differed by 1.325 °C. The line through the 42 and 210 tick temperature observations has slope −0.007886 °C per tick and maximum absolute deviation below 0.000001 °C across the five gaps. This is a fixture observation, not a model constant. The clock difference predicts a thermal difference before the major pressure divergence. Regional minima need not identify the same cell.

## What the clocks measure

- **Launch.** AtmosphereMapComponent.MapComponentTick records the registry/graph pair and sets lastSimulationLaunchTick before StartSimulationTask. Use matched pairs and exclude the uncompleted launch on the quarantine. The elapsed source interval starts at six, then counts ticks between launches. Check each launch against the prior and current synchronization.
- **Coarse step.** One step uses settings from the configured six-tick interval. Count six nominal tick equivalents for each completed step. This is an inferred integration budget. The speed probes did not log every transport dt. Prior [151](151-b10-ordinary-selected-accounting.md) shows why a recorded flow must be integrated with its own dt.
- **Wall exchange.** ApplyWallLeakage receives elapsedTicksForCycle after ProjectAndFinalize. Heat and air increments use the elapsed interval with per-step caps. Roofed temperature changes can feed later thermal expansion. This ordering fits the observations. Other elapsed-sensitive sources and external conditions can also differ. No per-cell wall ledger was captured in these runs.
- **Publication.** Synchronization follows completion and drain. Synchronization spacing includes worker and collection timing. It must not be substituted for the interval used by the producer.

| Run | Nominal tick equivalents | Sum of elapsed source ticks | Median launch gap after first |
| --- | ---: | ---: | ---: |
| Normal C1 0072 | 240 | 690 | 18 |
| Fast C1 0071 | 240 | 2274 | 54 |
| Superfast locked 0071 | 240 | 2340 | 60 |
| Superfast C1 0071 | 240 | 4002 | 96 |

## Consequence for implementation

A full six-tick projection at every nominal step needs 10/30/60 updates per second at 60/180/360 TPS. At the measured 3.53 Hz, strict pacing would sustain roughly 21 TPS if throughput stayed constant. Covering a 96-tick gap by 16 complete projections at 236 ms each takes about 3.8 worker seconds. These are cost illustrations, not launch limits.

A fixed cap on lag alone still leaves unequal source and pressure clocks. The locked 60-tick control also missed the physical screen. Scaling only the wall update to six ticks would slow that effect relative to gameplay. Setting the whole interval to elapsed ticks changes solver pressure conversion and other numerical work (AtmosphereTuningManager.ScaleForInterval and LocalAtmosphereEngine.Compressible). Avoid either shortcut.

**Recommendation pending owner choice.** Target elapsed game time with bounded integration work. First compare the existing mixed clocks against a nominal-substep reference and a bounded elapsed-step candidate offline on one closed stopped-fan input at 60 and 96 ticks. Reconstruct full input or request a targeted capture if unavailable. Preserve source totals, track signed accepted transport, pressure, temperature, moisture, convergence, stability and work. Stop if the candidate cannot honor guards or preserve useful response within budget. No adaptive production schedule or hard lag threshold is authorized. Alternatives are retaining nominal integration with explicit slowdown, or deferring high-speed admission until Phase 4 with unresolved drift tracked even at Normal.

## Reproduction

~~~powershell
$base = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$roots = foreach ($id in '155643','155736','155953','161056','161149','161408','162730','162849','163115','163208','164703') {
    (Get-Item "$base/20261213_$id*").FullName
}
python Tests/RuntimeRegression/audit_b10_vent_clocks.py @roots
~~~

No new Native work. Source revisions, DLLs, saves and budgets are in the four linked records. RuntimeRegression ran 1,025 tests with two skips and no failures.
