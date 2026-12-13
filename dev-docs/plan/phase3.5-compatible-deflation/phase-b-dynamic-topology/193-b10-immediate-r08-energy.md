# B10-0062 — R08 diagnostic replay

**R08 HOLD.** The sole authorized replay completed both transitions. The original [solve 14 rejection](192-b10-immediate-r08.md) did not recur. No rejected operands were written, so neither the original exact energy sign nor the Native failure writer is verified. These were independent ordinary-clock launches. Even solve 11 inside flow differed (-0.124627 versus -0.126315 Q).

## Observed recovery

Same B v4 save, commands and 40-cycle window as 0061. The stopped fan supplied zero head and power. The closed vent had zero wind. Registry and graph each recorded 40 candidate admissions. Generations 1–40 matched solves. All 160 port observations agreed across exact, Record and synchronized flow under unchanged 40/4 Q working/Record bounds. All 40 collections consumed local and gas work without pending gas or failure.

| Solve | Nodes / components | Inside Q | B Q | Bathroom minimum Pa |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 42 / 1 | -0.08997 | -0.04263 | -232.51 |
| 11 | 41 / 2 | -0.12463 | -0.00125 | -243.97 |
| 30 | 41 / 2 | -0.07062 | -0.00248 | -456.25 |
| 31 | 42 / 1 | 0.24779 | -0.70908 | -463.22 |
| 40 | 42 / 1 | -0.07925 | -0.03956 | -531.74 |

Solves 1, 10, 11, 30, 31 and 40 passed independent sparse and projected group checks on the matching packed response (4 → 2+2 → 4). Selected terminal epochs stayed at 1. This tests preparation changes between solves. The transient at rejoin decayed within the observed window.

## Physical screen FAIL

Only the unported 15-cell bathroom exceeded 500 Pa, at solves 36–40. Its minimum fell from -100 Pa at arm through -496.03 at 35. The last sparse reference reached 531.738249 Pa absolute versus 531.738281 stored. This confirms the excursion on the supplied equations without establishing the cause of their inputs. The three ported regions peaked at 227.461 Pa absolute. Global peak wind 0.06413 m/s, temperatures 18.9766–21.1448 C and peak absolute flow 2.05966 Q passed. Prior [FanLong drift](90-b08-paced-fanlong-admission.md) provides context only.

**Owner approved this limited disposition on 2026-12-13 (B10-0063).** Credit bounded topology and synchronized transport coverage. Retain the original physical FAIL for source accounting and the rejection as an execution HOLD before admission. Keep operand capture for the next independently justified run. Another ordinary replay cannot reconstruct the lost operands. A paced control would change elapsed game time and cannot resolve that failure either. No change to guards, Choke, default solver or production scope.

## B10-0063 offline pressure accounting

At 1/10/11/30/31/40 the same 15 active bathroom rows have no port, external face conductance or beta term. Internal faces cancel in the sum. For uniform storage alpha, mean pressure change in Pa equals the sum of RHS plus the diagonal rounding correction minus the projected row residual, scaled by 12/(15 alpha). The correction uses the exact face sum plus alpha minus the stored binary32 diagonal, multiplied by terminal pressure per row.

| Solve | Mean change Pa | RHS Pa | Diagonal Pa |
| ---: | ---: | ---: | ---: |
| 1 | -1.31425 | -1.29080 | -0.02345 |
| 10 | -11.56917 | -11.51535 | -0.05382 |
| 11 | -11.46743 | -11.41096 | -0.05647 |
| 30 | -6.99396 | -6.88837 | -0.10561 |
| 31 | -6.96841 | -6.86117 | -0.10722 |
| 40 | -9.34126 | -9.21817 | -0.12308 |

Absolute residual contribution stayed below 0.000012 Pa. At 40 the entering mean was already -522.382 Pa. Forcing dominates these six individual steps. The exports lack separate thermal inputs and rows for the first crossing at 36. Do not extrapolate an integrated source ledger or infer a physical cause. The same inspector checked the three original prefix snapshots. Local negative controls changing an exterior face, beta and RHS independently failed the respective checks. No new build or launch.

## Reproduction

RW1.7 Release Immediate at 4b6b9159538de206a8e715919b66e56de4239b09, DLL SHA256 CE5025A19AC8E1CC654BA26625FA753412F617955637B6D38682788D82E3CDF6, MVID 6a8ecfb4-0216-453f-bf61-2b8c36da3270. Same isolated procedure and launch arguments as 192 with the rebuilt diagnostic assembly. One launch, 7 sweeps per solve, ticks 1–749, about 54 seconds to result. No new allocation measurement. Local isolated-regression root 20261213_145511_672_056d1e56c7c24fa4a2ea19f1b29cef68.

Run the offline inspector command in 192 against both roots. The original remains HOLD_ENERGY_REJECTION at 13. COMPLETED_REPLAY means execution only. Check prefixReferencePass and physicalScreenPass separately. RuntimeRegression discovery ran 1012 tests with two skips and no failures.
