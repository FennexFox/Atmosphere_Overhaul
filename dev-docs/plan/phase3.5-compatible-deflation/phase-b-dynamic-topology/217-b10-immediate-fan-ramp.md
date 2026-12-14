# B10-0088 — Immediate FanRamp and coast-down onset

**Bounded PASS** for the approved [216](216-b10-powered-preflight.md) short schedule on B v4. No general speed support, power-grid simulation, combined changes, complete stop, long recovery, clock-policy or production claim.

## Scope and receipts

One connected fan, four open floor grilles and three duct groups throughout. Check the five eight-cycle stages independently at registry, graph, prepared solve and synchronized readback. Reuse the [215](215-b10-powered-store.md) powered retention and working limits. Keep stopped-only and fixed full-speed requests separate. Reject other schedules or topology changes. The existing [B06](73-b06-b-vent-affine.md) FanRamp reference and regional screens apply. Use the stricter per-metric intersection with R05 for selected references.

One isolated RW1.7 run 20261213_185909_605_dfc2bf29580948b4810316baeb6e0ea7. Revision aa07ccb4e9150ee36b9088039949f08b45fdc0a6 with this changeset, MVID a3f7d515-384b-4f80-b99d-85e3135cf343, DLL SHA-256 5ECD318F6EE1A873CE88EDEB33B5E2E7BC29B7B1AAC35FCDE3769B0BBF8E7A3D. Same save and isolated command as [215](215-b10-powered-store.md) R06 except -FanSchedule '0:0,8:10,16:50,24:100,32:0' -GrilleSchedule '0:1'. Budget and actual one 40-cycle run, 280 sweeps and 1440 steps. No retry. Inspect from Tests/RuntimeRegression with the run root.

~~~powershell
python -B inspect_b10_immediate_powered.py $root FanRamp --powered-floor --output "$env:TEMP/FanRamp.json"
python -B audit_b10_powered_bathroom.py $root
~~~

- All 40 matched command, two-second spin recurrence, fan head and watts with the captured queue dt. The same reconstruction passed the pinned [0020r](145-b10-open-boundary-candidate.md) short history offline. Independent terminal references and projected groups passed at 1, 8/9, 16/17, 24/25, 32/33 and 40. Max pressure error 0.000109 Pa or less, max flow error below 0.00000031 Q.
- All 160 exact/Record/queue/synchronized port joins matched. Maximum absolute net queued standard volume per cycle below 2.7e−15. No pending gas after sync. Working maxima 530.987 Pa and 1.492 Q, synchronized maximum below 1.492 Q. Entire trials retained the prior state on 19 (windows 5–7) and 29 (5–6). No material rejection.
- 40 factors, 2000 full products, 1720 grid solves and 3440 projections. Median worker solve 225.96 ms, max 391.26 ms including selected observations. No new allocation estimate or sustained performance inference.
- Default and Immediate RW1.7 builds each five warnings and zero errors. RuntimeRegression, NativeDuctPreparation, AffinePortLayout, GuardedPortBlock and DynamicGuardedSolve Release passed. Python discovery ran 1056 tests with two skips. Launcher controls used a missing game path.

| Cycle | Command % | Spin % | Head Pa | Fan m³/s | Reported W |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 | 0 | 0 | 0 | 0 | 0 |
| 16 | 10 | 5.51 | 3.58 | −0.24243 | 10 |
| 24 | 50 | 30.01 | 35.44 | −0.14039 | 10 |
| 32 | 100 | 68.55 | 126.13 | 0.10827 | 44.14 |
| 33 | 0 | 62.03 | 125.92 | −0.08467 | 10 |
| 40 | 0 | 30.80 | 56.71 | −0.45852 | 10 |

The signed fan flow reverses immediately on shutdown, also observed in 0020r. The existing head law includes signed flow, so positive head persists during reversal. DuctNetwork reports idle watts during negative flow with nonzero spin. CompDuctFan.SetDrawWatts requests zero draw at a zero slider setting. This is a source distinction, without a grid measurement.

## Physical and time boundaries

The original 2000 Pa, 8 m/s, 17–24 °C and 4 Q FanRamp screens passed (wind at most 0.05693 m/s, temperature 18.973–21.145 °C). Preserve the separate 500 Pa diagnostic at 37–40 only in the unported bathroom. At first crossing the mean change of −6.678 Pa included −7.088 thermal, +0.527 wall and estimated −0.117 diagonal. Across 40 cycles −448.651 thermal, +20.907 wall, negligible net velocity and estimated −3.223 diagonal explain −430.966 Pa within 0.001 Pa. Keep the original physical flags.

40 nominal six-tick steps cover 240 ticks against 732 elapsed source ticks. The final eight steps accumulated 1.6 simulation seconds, with sync ticks 622 to 749. This test verifies the recorded discrete response. The command schedule is indexed by solve count. Keep the paced [R03/R04](90-b08-paced-fanlong-admission.md) result, ordinary-clock failures and [timing gap](204-b10-subcycling-scope.md) distinct.
