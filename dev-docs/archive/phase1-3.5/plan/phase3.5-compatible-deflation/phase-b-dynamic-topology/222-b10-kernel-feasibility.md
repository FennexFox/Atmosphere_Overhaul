# B10-0092 — Fixed-work kernel feasibility

The owner selected the bounded offline exception in [221](221-b10-overload-design.md). **Real kernel savings, insufficient projected service at 60 TPS.** Stop after this batch. No Native launch, production edit, supported-domain decision, scheduling change or new numerical credit.

## One paired comparison

Base 2891006 plus this test change. Reuse [220](220-b10-full-map-capacity.md) warm B v4 inputs and SHA-256 pins. The disposable build uses SDK 10.0.404, net10.0 Release, tiering off, hardware vectors with four doubles. Both build steps passed without warnings. Local ao92.jsonl SHA-256 971872442D168404133004C150A7EFBC4171525BDA40081F780440343B1F2F34. The RW1.7 project targets net8.0 and links GeneralizedGmres only under B10ImmediateIntegration. Runtime vector support, generated code and game timing are unverified.

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$root = (Get-Item "$d/20261213_192445*").FullName
python -B Tests/ElapsedTime/CostProbe/run.py $root "$env:TEMP/ao92-repeat.jsonl" --kernels
~~~

Without the flag the original 220 comparison remains available. Here B and C both run the staged baseline. D retains the original copying and adds only the following changes.

- Cache the adjacent result during forward/backward IC substitution. Reload the neighbor at gaps. Keep both divisions.
- Derive contiguous active spans per factor. Widen face coefficients to doubles before the vector stencil. Vectorize independent scaled additions, retain scalar ordered dot reductions, sparse projection rows and port order.
- Unroll the face residual in place order, visit the selected smoothing color directly and traverse rows without index division. Use the same exact-add test for nonnegative singleton faces, with the full interval path for inexact or all-zero sums. Preserve finite, storage and combined dominance checks.

Three warm-up triples then nine measured rotating triples per input, 81 timed solves. Every solve matched Native pressure and Record flow bits. All seven intermediate pressure and flow arrays, guard flags and energy bounds matched the first baseline bitwise. Original seeds unchanged, one factor, 36 Krylov steps, 50 products, 43 grid solves, 86 projections, seven guarded sweeps and six unchanged callbacks. No live coefficient changes, adverse-input qualification, transport or cross-runtime equivalence claim.

| Cycle | B / C / D median ms | Paired B−C / C−D ms | Median paired reduction vs C | Projected through sync ms |
| --- | ---: | ---: | ---: | ---: |
| 8 | 160.62 / 160.35 / 130.09 | 0.55 / 32.82 | 20.79% | 234.28 |
| 24 | 161.32 / 162.77 / 129.62 | 0.51 / 33.15 | 20.37% | 235.32 |
| 33 | 165.37 / 161.33 / 126.28 | 8.65 / 30.52 | 19.56% | 237.31 |

D beat C in 27/27 pairs. Cycle 33 shows baseline noise. The direction is consistent across inputs, the precise percentage is workload-dependent. Median C → D ms across the three inputs for matrix 19.55–19.71 → 3.92–4.13, vector 19.26–20.07 → 12.47–12.81, IC 25.57–26.14 → 21.41–21.65 and guarded sweep 40.68–41.78 → 35.88–36.35. Other window work still costs 31.60–32.40 ms. D allocated 58.3–60.0 MiB per solve, about 23–27 KiB above C by median. Do not add an assumed speedup from 220's allocation trial.

## Integration consequence

Use the same 30 ordinary 12-tick Native observations as 220. Mean 285.301 ms through sync includes 245.395 ms of solve and 39.906 ms elsewhere. At unchanged non-solve time, the solve must fall by **34.76%** to reach 200 ms. Apply each median paired D/C ratio to the entire solve, including work outside these kernels, and add back the remainder. The projected 4.21–4.27 updates/s clears the [199](199-b10-speed-goals.md) tentative ordinary 3 Hz floor but covers only 50.57–51.22 game ticks/s. This is a sensitivity calculation. Neither FPS nor TPS loss was measured. Even this scenario needs another 34–37 ms per update at Normal before headroom. A larger step would change dynamics and eligibility. Preserve the [219](219-b10-elapsed-time.md) reversal delay, 220 cold seed rejection and separate thermal holds.

The local save directory contained 15 maps of 250 × 250 and four of 325 × 325 by size metadata. No smaller saved control was available. Do not extrapolate a cutoff. No existing test justifies integrating the prototype or implementing a scheduler now.

## Next decision

- Keep fixed work and prioritize the existing game-time objective. A larger Phase 4 effort could target repeated full-grid validation, window work and memory traffic with the same numerical contract. This preserves prior numerical evidence where parity holds but spends engineering effort before broad acceptance. It offers no guarantee of fast-speed coverage.
- Reopen only the work budget. Assess a lower Krylov budget against existing independent references, including changing Choke and difficult seeds, while retaining all seven sweeps and their update order. This can reduce work across multiple passes but changes intermediate states and requires renewed numerical qualification. It cannot by itself remove the fixed sweep and transport costs.
- Retain phase order and Legacy gameplay. Keep Immediate as a bounded reference until the performance stage, with elapsed-time integration explicitly open. This limits near-term implementation risk but leaves the practical blocker unresolved.

Keep the single Immediate candidate, no post-mutation fallback and no new startup exception. After credible throughput evidence, verify cold eligibility separately, then require paired Native transport and speed tests before any live admission. Backpressure and save ownership in 221 remain necessary even for a faster solver.
