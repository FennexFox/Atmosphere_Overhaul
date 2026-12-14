# B10-0076 — R01 initialization, continuity and transient attribution

The three C-v1 starts demonstrate the [original qualitative decay behavior](../../phase2-native-duct-pressure/02-regression.md) over the observed 40 cycles. The 35-cell closed room connects to the exterior through two grilles. No reset was observed. Generalized admission and the disposition of post-start physical flags remain open. The [owner exception](../03-decisions-and-backlog.md#physical-screen-dispositions) covers only the imposed cycle-zero pressure.

## Direct replay

Use the [205 command](205-b10-r01-transport.md#reproduction) on the three [187](187-b10-immediate-r01-native.md) roots. Base b6b43e2 with the extended inspect_b10_immediate_r01.py. No new Native launches, solver work or memory qualification. RuntimeRegression discovery ran 1,031 tests with two skips and no failures. Negative controls include an artificial port reset, loss of float conversion, regional moisture change and a cell swap preserving totals.

- Check cycle-zero region sizes, 21 °C, zero wind, duct seed, A/B at ±100 Pa and zero corridor pressure. All 105 initial room cell observations match the seed with zero pending thermal input. Both grille flows start at zero. The exterior starts at zero gauge.
- For each port reproduce the binary32 Pascal store and subsequent CompressibleSetupPass multiplication. Use dt 0.2, acceleration 2, density 1.2 and cell length 1. Evaluate each scale separately with float rounding. The trace expresses both solver values at 12 Pa per unit. All 234 terminal-to-next-input joins match exactly. Direct subtraction before conversion differs by up to 0.00001145 Pa.
- All 4,095 duct-room cell joins match afterDuctTransport to input for pressure, temperature, vapor and pending thermal change. All 468 regional joins match afterDuct to beforeSources for summed pressure, temperature and moisture. No claim about unobserved intervening writes.
- [186](186-b10-immediate-r01-entry.md) covers raw rejection and first stored guards. All 117 later entries met working bounds. The first-cycle exception remains specific to these starts. Keep [194](194-b10-r01-accounting.md) for signed flow, rebound and tail metrics and [205](205-b10-r01-transport.md) for accepted writes.

| Seed Pa | First terminal difference Pa | Last five peak absolute Pa | Independent first peak Q | Peak wind m/s | Elapsed source ticks |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | 58.5853 | 0.1657 | 4.590013 | 0.5754 | 732 |
| 1600 | 157.1459 | 0.4447 | 12.311982 | 0.5754 | 774 |
| 4000 | 515.6189 | 0.5379 | 29.800436 | 1.2222 | 738 |

All nine numerical and regional samples passed again. Reversals remain. No new tail threshold. Every first independent solution exceeds the nominal 2 Q screen. At 4000 Pa the only post-start gauge excursion is cycle 1. Cell 3074 reached 548.513443 Pa before storage and the full-field maximum error against the independent reference was below 0.000192 Pa. The 500 Pa crossing survives that error. The synchronized maximum was 548.513428 Pa. The same cell ended at 14.972838 °C on cycle 40. [187](187-b10-immediate-r01-native.md) attributes its net cooling to local adiabatic and wall stages.

## Historical controls and limits

Rechecked the three B09 archives by SHA-256 from audit_b10_r01_entry.PINS. Filter result/flows.csv at (78,10) for absolute Q above 2 and join result/trajectory.csv by cycle. The same four observations crossed in both schedules. Historical first values were 4.590050, 12.312031 and 29.800482 Q. The fourth was 4000 Pa cycle 2 at 3.731894 versus 3.731933 Q. This last observation has no independent cycle-2 export. First-cycle high gauge was 548.507629 Pa. The historical high minimum was 15.603171 °C. The paced arm covered 240 source ticks. Different source histories preclude a matched thermal comparison.

Replayed inspect_b09_tracer_control.inspect_repeat on the pinned [0020 archive](110-b09-high-pressure-checkpoint.md) with launch ticks from the queue, synchronization ticks from scenario and numeric thermal rows. The 100-unit smoke seed yielded 100 taken and 99 given initially, then 8 taken and 7 given across 15 later writes, final port densities 7 and 91. AtmosphereGasManager.Ducts.cs is unchanged between 9d72d4e and 491a0f4. Reuse this as a historical consumer control. Immediate had zero nonzero species writes. Neither full conservation nor nonzero Immediate delivery follows.

## Decision boundary

Recommend recognizing signed decay, continuity and selected scalar accounting only for the observed starts. Preserve the nominal R10 screen failures and the high thermal HOLD. A matched paced comparison would separate timing from solver effects if physical equivalence is required now. Do not infer a continuous safe seed range, automatic solver fallback or production policy from the three points.
