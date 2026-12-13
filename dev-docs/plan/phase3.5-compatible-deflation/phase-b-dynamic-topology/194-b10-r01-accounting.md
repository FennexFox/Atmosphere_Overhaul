# B10-0064 — Signed R01 flow and pressure history

Replayed [187](187-b10-immediate-r01-native.md) using its original three roots, build, clocks and command with the extended [inspector](../../../../Tests/RuntimeRegression/inspect_b10_immediate_r01.py). No new launch. All nine numerical and regional checks still pass. Original physical screens remain HOLD.

Positive inside Q enters the duct at cell 2578. Opposing means the signed queued volume times the terminal inside-minus-outside pressure is negative. Join Record by cycle, launch tick and Q using actual enqueue dt. These are standard volumes.

| Seed Pa | Last five peak / first terminal | Opposing cycles of 40 | Absolute queued volume | Absolute opposing volume | Net volume |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | 0.2829% | 8 | 2.113895 | 0.319535 | +0.034474 |
| 1600 | 0.2830% | 17 | 3.840429 | 0.730272 | +1.805411 |
| 4000 | 0.1043% | 19 | 7.488542 | 0.273793 | +6.164161 |

Each positive first terminal magnitude bounds all later values. All tails satisfy the retrospective 1% diagnostic in [94](94-b09-r01-decay-contract.md). Keep this descriptive. Sign reversals and rebounds in 187 stand.

Reconstruct inside Record Q as (F0 + Y p) / fPerQ at solves 1, 20 and 40. Initial F0 is zero in all three. At 600 Pa both later terms are negative. In the four opposing snapshots the retained flow term dominates the pressure response.

| Seed / solve | F0 in Q | Pressure term Q | Record Q |
| --- | ---: | ---: | ---: |
| 1600 / 20 | -0.115631 | +0.010120 | -0.105511 |
| 1600 / 40 | -0.103823 | +0.002329 | -0.101494 |
| 4000 / 20 | -0.090114 | +0.023492 | -0.066622 |
| 4000 / 40 | -0.095068 | +0.042146 | -0.052923 |

All nine sums agree with Record within 1e-12 absolute or relative. The other 40 opposing observations lack a full response export. Pressure sign alone cannot diagnose stale flow.

Generalized R01 remains open. Record, enqueue and synchronization agree. Neither observed species had nonzero requests or writes. Retain the high-case exterior temperature gap in 187, accepted source questions and initialization scope. Reuse the three runs for bounded decay. No production eligibility or new threshold follows.
