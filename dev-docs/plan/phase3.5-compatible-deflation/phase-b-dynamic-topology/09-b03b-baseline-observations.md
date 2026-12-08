# B03b — reviewed matched Native baseline observations

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

2026-12-08 (KST). BASELINE_COLLECTED accepted; existing solver controls only.
Candidate Native NOT RUN. No physical acceptance, numerical limit change,
regression matrix disposition, production promotion, C reopening or B04 entry.

## Evidence and provenance

- `AO-phase35-b03b-baseline-20261207T220359Z-ap1jkz0a.zip`, SHA256
  `f65cec89c2fc450e5de4be7c584bb8446666739f6dc4073aca826c6c8b204fc7`.
  Independently checked exact archive membership, 19/19 outer and 84/84 inner
  manifest sizes and hashes. Before/after source JSON, staged/unstaged diff,
  status and untracked path lists are byte-identical. The 21 reported frozen
  identities agree with the baseline wrapper; all ten untracked-file SHA256s
  independently reproduced from patches 0006/0007/0008-fixed with CRLF.
  Source snapshot HEAD `29632fd7a93382f42420e8267a0ded770829ab80`, branch
  `feat/phase35-a-atmospheric-correction`, accumulated uncommitted patches.
  Staged diff empty; unstaged diff SHA256
  `a7070b6f0cbe6b37af412962c53ad28468c9f431b85381e1457c3e6648eba0bf`.
- Actual AO_DevTools manifest: RimWorld `1.7.5028 rev893`, SDK 10.0.404,
  ref pack 10.0.15, Release, exit 0, five warnings, zero errors. AO DLL MVID
  `9d76e98b-2ce0-446f-a87b-af67e1e5f46a`, SHA256
  `d6d285e53cb507d136e306da5bf5f9fb78460ac06faa30d63a4e5dd80d789cfd`.
  Perf81 MVID `bf3880a1-ba50-4df6-8492-0f0399cc55e9`, SHA256
  `63124ca1e65d7fa29f5eec2d13b1315cfb9b8697f32c0e6de512f4c63067cf0c`.
  All four launch/runtime/trace identities agree for AO. AO deployment hash
  was checked by the wrapper; DLL bytes and save bytes are not exported,
  so these binary/save hashes are not independently recomputed in review.
  Dirty source manifest linkage beyond the recorded fields remains limited.
- Same prepared C save SHA256
  `66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.
  Nominal 12x12 rooms, 9x1 corridor, 200 Pa duct seed and lobe difference,
  no events, zero warmup, one cycle, Profile Off, MatrixTrace. Same interval
  6 ticks, dt 0.20000000298023224, PaPerUnit 12, FPerQ 0.101325; divisor 1,
  F0=0, no nozzles, same passive two-port response at captured corrections.
  Game end ticks differ (25/33/29/31); each has one completed measured solve.
- Earlier attempt `AO-phase35-b03b-baseline-20261207T102426Z-2gxsmdnf.zip`
  remains NOT RUN (build manifest mismatch). No failed numerical trial.
- Developer-reported local synthetic tests 7/7 PASS. Reconstructed inspector
  independently rerun on this actual archive and reproduced every exported
  metric; synthetic tests also 7/7 in review. Each launch log reports ordinary
  and matrix-trace consistency PASS. Those two existing validators were not
  independently rerun in review. All four exports lack isolated Player.log;
  no global log substituted. Raw CSV and trace inspected separately.

## Run identity and measured values

| Existing solver | Sweeps | Run ID | Path |
| --- | ---: | --- | --- |
| Legacy | 24 | 20261208_070400_858_315bb23cf18848aab5d804ad0b9864f2 | PackedSor |
| CoupledCoarse | 24 | 20261208_070453_862_8d2938e6506d4896a3c9ca40c5fb5c36 | CoupledCoarseSor |
| Legacy | 23 | 20261208_070538_549_dba3e2974b4d45bd9e822459cfaf7398 | Jacobi |
| CoupledCoarse | 23 | 20261208_070622_131_062cd5488a6e41bb8a4b6a48fc1560f3 | CoupledCoarseJacobi |

All completed/target_reached, 1/1. Corrections 8/16/final, three per arm,
trace errors zero. Coupled accepted 3/3 per arm; no reported projected
residual amplification above the existing inspector noise floor. Recomputed
captured affine flow agrees with exactFlow (max difference zero in Python
binary64 arithmetic on the exported values, not a real-arithmetic proof).

| Metric | Legacy24 | Coupled24 | Legacy23 | Coupled23 |
| --- | ---: | ---: | ---: | ---: |
| Sampled peak port Pa | 199.681458 | 186.304916 | 193.167389 | 193.034843 |
| Sampled peak exact flow m3/s | 15.107577 | 14.074232 | 14.882637 | 14.863121 |
| Sampled peak working flow m3/s | 15.108227 | 14.543295 | 14.882637 | 15.087032 |
| Final recorded flow m3/s | 1.502649 | 1.501024 | 1.509204 | 1.509381 |
| Final exact/recorded gap m3/s | 7.2759703e-9 | 0 | 2.6418465e-8 | 0 |
| Sampled regional max abs Pa (includes seed) | 200 | 200 | 200 | 200 |
| Final regional max abs Pa | 26.971424 | 95.395142 | 28.038525 | 100.011314 |
| Final A-B mean pressure difference Pa | 40.921999 | 185.016231 | 43.219271 | 197.744040 |
| Regional peak wind m/s | 0.576699 | 2.659988 | 0.566669 | 2.920191 |
| Regional min temp C | 20.742588 | 20.742886 | 20.741447 | 20.741430 |

Sampled port extrema include correction before/after and final only; not
all-sweep whole-map limits. Regional extrema include cycle 0/1 only unless
explicitly final. The final duct flows differ by approximately 0.11% or less
between matching methods, but Coupled peak wind is 4.61/5.15 times Legacy.
Lobe pressure relaxation differs materially. Neither control is a physical
truth reference; no causal assignment to choke is justified by these data.
Do not tune limits to final flow alone or transfer historical R14-C limits.

## Next increment: observational coverage before candidate arming

1. Preserve current algorithm, C closure, Legacy default, 23/24 budgets,
   divisor 1 and passive nominal scope. Add bounded B-only measurement
   for whole-grid pressure and exact/working flow extrema at setup, each
   completed sweep, correction and coefficient boundary. Separate initial
   extrema from final regional bounds. Do not change numerical behavior.
2. Capture actual choke candidate stamps, base face/beta arrays, retained
   multipliers, represented rows, RHS changes, pressure/velocity inputs and
   geometry/support identity sufficient to replay UpdateChoke independently.
   Instrument actual existing Legacy updates; existing CoupledCoarse does
   not perform those iterative updates. Distinguish observation from a
   restored non-mutating terminal probe. Verify no-op/reset negative controls.
3. Repeat matched controls for the instrumented binary, retain exact save
   identity; determine whether nominal actually produces nonunit updates.
   If not, retain nominal as a no-op control and separately predeclare a
   bounded transition fixture, reference and matched runs. No arbitrary
   higher seeds/divisor, no new topology changes or active fans/nozzles here.
4. Freeze separate intermediate safety bounds, final regional/flow/residual
   criteria and nonlinear terminal consistency reference before any dynamic
   candidate trial. Add independent per-epoch block/coarse and choke replay
   inspector. Distinguish successful solve from injected abort/rollback;
   require independently observable restoration and no transport on rejection.

No complete all-sweep whole-grid maxima, actual choke transition or terminal
nonlinear drift evidence, or independent transport ledger exists in this
archive. CandidateAuthorized remains false. No commit boundary proposed;
continue the current B03b increment, then separate implementation/test and
reviewed documentation commits at a logical validation boundary.
