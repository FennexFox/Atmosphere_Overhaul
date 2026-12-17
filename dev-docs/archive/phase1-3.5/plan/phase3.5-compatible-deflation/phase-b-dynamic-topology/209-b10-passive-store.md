# B10-0079 — Passive Immediate port retention

**Matched nominal R10 passed.** The two affected fan-absent R02 paths also completed. Preserve both strict failures and the separate high-pressure physical HOLD in [208](208-b10-matched-r10.md).

## Policy

The owner selected option B. Apply the existing row-local unchanged-store rule at ordinary passive Immediate entry. Check the full graph before compaction and check the represented layout again at the solver boundary. Require closed coarse support, one connected component, two to four distinct separated open ports, WorkingOnly, 2000 Pa / 20 Q working and 6 Q Record. This covers the previously admitted two-, three- and four-port passive paths. A shared or neighboring port, closed branch, absent support, split, Jet, sky, powered or extended block has no new permission. Preserve the independent [202](202-b10-immediate-port-floor.md) stopped-fan opt-in. High-pressure R01 remains strict on every cycle. Three-room R02 keeps its detached first entry strict.

The kernel still checks the actual stored trial envelope. When the energy upper bound is positive, every singleton row must meet its own existing binary32 residual floor before and after the proposal. Discard the entire proposed block only in that case. Verify unchanged stores and zero retained energy change. Re-evaluate flow, later corrections and terminal guards normally. A material failure still rejects. Never retry a mutated cycle. The configured policy stays fixed through a solve. Bit zero in portFloorMask represents window 1. Zero records eligible but unused, absence records strict selection.

## Matched nominal R10

One pinned C-v1 200/200 Pa run under [208](208-b10-matched-r10.md) was budgeted for 40 cycles, 240 producer ticks and 280 guarded sweeps, about one minute. **Only cycle 3 window 4 discarded a port trial.** This is precisely the [208 rejection](208-b10-matched-r10.md#nominal-rejection). Compare header and cycles 0–2 against the diagnostic root 172912 in trajectory, flows, thermo, accounting clocks, Record, queue, thermal, state, use, sources and source stages. All 11 CSV prefixes matched, including 13,944 cell-stage rows. Cycle 3 terminal inside Q was −0.172668343 with exact Record and synchronization agreement. No coarse skips. No recovery or solver switch.

| Post-start measure | [87](87-b07b-selected-accounting.md) paced affine | Immediate |
| --- | ---: | ---: |
| Peak absolute gauge Pa | 287.617188 | 287.654999 |
| Peak absolute flow Q | 1.500948 | 1.501225 |
| Minimum °C | 19.428991 | 19.428959 |
| Maximum wind m/s | 0.573645 | 0.575382 |

All original nominal screens passed. Maximum absolute mean gauge differences in the duct room, A, B and corridor were 0.032136, 0.241613, 0.241614 and 0.005422 Pa. Peak port difference was 0.000427 Q. On solves 1/20/40 the sparse pressure and flow errors stayed below 0.000096 Pa and 2.15e-8 Q. Regional RMS stayed below 7.56e-6. The initial observations, six-tick launches, synchronization ticks, gas schedule and all actual use settings matched. Retain the cycle-1 pre-refresh humidity header difference. Only 12/480 source digests matched, all at launch 1. The evolving inputs prevent a full exogenous equality claim.

All 160 temperature and vapor proposals reproduced within 1.07e-15 model units. All 80 interior readbacks and 80 exterior local estimates agreed with accepted content. Gas visits had zero writes here. See 208 for actual nonzero delivery.

## Affected R02 paths

Use the prepared [189](189-b10-immediate-r02-native.md) B2 and B v1 bases. One ordinary launch each, 100 cycles and 700 guarded sweeps per launch, 1–2 minutes budgeted each. This verifies the new policy selection and three-room detached exclusion on actual layouts. The original [190](190-b10-immediate-r02-entry.md) disposition stands.

| Fixture | Eligible cycles | Port discards | Synchronized ports | Max sampled error Pa / Q | Median solve ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| B2 | 100 | 0 | 300 | 0.000137653 / 1.392e-7 | 192.73 |
| B | 99 | 0 | 400 | 0.000180666 / 2.383e-8 | 190.19 |

All exact, recorded and synchronized Q values agreed. All eight sampled independent comparisons completed. B first raw 23.50424 Q fell to 1.514175 Q at first storage. No retention flag on that detached step. B2/B coarse skips were 33/6 and are separate from port discards. Ordinary clocks averaged 15.82/15.49 ticks per cycle. Neither run qualifies timing or unrestricted support.

## Reproduction

Source 2c0e452 plus this change, isolated RW1.7.5028 rev893 Release, Immediate DLL SHA-256 68C8DFBCE289CB47CED5ABFBC1CD11FB29F59ED15D7818E3D1E7A2995AA4FBC6, MVID 0278df06-3914-40e4-bf84-27427fcda485. Use 208 nominal and 189 launch arguments. All 240 solves stayed at one factor, 36 GMRES steps, 50 full products, 43 grid solves, 86 projection products and seven guarded sweeps per solve on average. No allocation or retained-memory qualification. Default Release also built. AffinePortLayout, DynamicGuardedSolve and DynamicOperatorEpoch passed, including strict witnesses, material rejection and new topology exclusions. RuntimeRegression ran 1,045 tests with two skips and no failures.

| Root under isolated-regression | Wall seconds |
| --- | ---: |
| 20261213_173916_946_dfd60f40eb3541d18d2d1788abca0e9c | 57.1 |
| 20261213_174107_168_f910c7a106bf490aa3798013de1ac696 | 69.1 |
| 20261213_174228_292_cd556e77959347fcb0d49d25984afabf | 68.9 |

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
python -B Tests/RuntimeRegression/inspect_b10_matched_r10.py (Get-Item "$d/20261213_173916*").FullName --output "$env:TEMP/ao79-low.json"
foreach ($id in '174107','174228') {
    python -B Tests/RuntimeRegression/inspect_b10_immediate_r02.py (Get-Item "$d/20261213_$id*").FullName --passive-floor --output "$env:TEMP/ao79-$id.json"
}
~~~
