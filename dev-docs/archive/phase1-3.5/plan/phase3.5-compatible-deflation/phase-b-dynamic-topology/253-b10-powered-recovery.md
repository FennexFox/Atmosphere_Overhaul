# B10-0123 — independent powered edit and shutdown

## Decision and budget under 0099

[217](217-b10-immediate-fan-ramp.md) ended during coast-down.
[242](242-b10-independent-layout.md) covered full speed only. Check the
current bounded worker, source clocks and response to complete shutoff
under the conventional fan and grille scope. Keep the ideal-power fixture
separate from electrical-grid behavior. No policy or model change.

A typed endpoint request carries the one permitted grille owner. Require
the same connected fan and four ordered grilles, with a live mask and
target checked at registry, graph and preparation. Target zero remains
a powered command, even while spinning down. All open at zero. Full speed
may close only that grille. Reject intermediate targets, stale identities,
dirty graphs, lost hardware or historical ramp authority on this path.
Keep strict stored checks, 2000 Pa, 40/4 Q and no port discard.
NativeDuctPreparation Release on/off and RuntimeRegression 30 groups
passed, including the trace-free bind and command negatives.

One isolated RW1.7 BIndependent v5 ordinary Normal launch, fresh pinned
[242](242-b10-independent-layout.md) preparation. Use 251 flags, 200/200 Pa,
no warmup, 150 synchronized cycles × 24 sweeps (3,600 maximum),
seven windows and six live checks per solve. Expect 1–2 min from 242 and
251 plus about 20–40 s for the extra 110 updates and captures. Timeout
240 s. Stop on execution, admission, work or identity error. No repeat
of an unchanged failure. Preserve any partial evidence. No game time
hold, timing-only mode, save change or trace-directed solver selection.

RunRegression.ps1 -Fixture BIndependent -Solver RhsOnly -B10BoundedCoast
-B10CycleFault OrdinaryDirectFan -Measure 150 -FanSchedule '0:0,8:100,40:0'
-GrillePort insideA -GrilleSchedule '0:1,16:0,32:1' with the isolated
game, fixture base, manifest and -CloseOnCompletion. Completed-solve
commands give 32 powered and 110 recovery updates. At dt .2 and the
existing two-second response the stop should be observable before the
end. Check source ticks separately. Select 1, 8/9, 16/17, 32/33, 40/41,
80, 130, 140 and 150 for terminal comparisons. Join fan command, effective
speed, spin, head, modeled watts, pressure, Record, queue and observed
flow. Preserve disjoint and unported regions, actual structural outcomes
and the existing diagnostic scope. This is not a matched elapsed-speed
control, a full save/edit recovery test or a general playability pass.

## Results and limitations

One launch spent, isolated 1.7.5028 rev893 Release 5761706,
MVID d2f3a512-b527-49f4-a8fd-a960c1b93828, SHA256
240297E38485F8D173DF8E1A6AD7D071D5ECC49217C8BF50B599D77C4A05FC67.
Raw root 20261214_014847_560_5f41ddf3446347e9938c9058eba9e085. Reproduce with
inspect_b10_coast.py ROOT --output REPORT.

- 150/150 direct factors, 3,600 sweeps, 1,050 windows, 900 callbacks.
  All thirteen reference and projected checks passed. Max cell error
  .002505 Pa, max flow error .00001992 Q. All 600 ports joined Record
  through enqueue and sync. Closed grille exact zero. Maximum signed
  volume imbalance per queue 3.55e−15. No actual species credit.
- Full command and zero command published at 167 and 415. Peak head
  272.783 Pa and modeled 101.737 W. Spin reached exact zero at cycle
  132, tick 989. Head and modeled power stayed zero, while the signed
  chain flow was still −.13375 Q at that cycle. Keep that passive flow.
- Source 1,104 vs 900 represented ticks. 34 lost slots across 23 gaps,
  59.617 TPS, prior update age P95 25 ticks, sync gap P95 14 ticks.
  Main work P95 5.312 ms across 4,280 frames. The 174.00 ms stall at
  ticks 53–54 had no bracketed GC, the 59.43 ms stall at 413–414 saw
  three gen-0 collections. No causal attribution. Median allocation
  after five 27.24 MB including the instrumented source path. Heap
  1.68–3.63 GB including the game. Excluding terminal exports, recovery
  worker median 70.05 ms. Neither timing nor clocks close here.
- Across ticks 7–1113 the structural recorder had 188 buildings
  (121 walls) and 271 roof cells, no drops or HP loss, destruction,
  door or roof changes. Damage enabled. No long-run safety inference.
- Peak grille 1.8153 Q, peak regional wind .06867 m/s. Temperatures
  18.306–21.149 °C. The historical 500 Pa diagnostic is exceeded from
  cycle 80. At 150 the sealed disjoint room reached −760.38 Pa and
  unported bathroom −723.59 Pa. All three ducted rooms returned to
  means within 2 Pa by 80. The disjoint room had zero coupling faces
  at selected checks. Final step mean change −3.27528 Pa comprises
  −3.09928 RHS, −.176006 diagonal rounding and −.00000489 residual.
  This explains the stored pressure update, leaving source history
  and physical interpretation open. No transfer of thresholds or
  clearance of the historical physical flags.

## Bathroom source audit (same archive, no new launches)

Run `python -B Tests/RuntimeRegression/audit_b10_coast_sources.py <run>`.
All 15,000 cell/stage rows chain to synchronized extrema and means.
From −100 Pa, mean pressure fell 623.576443 Pa. Thermal input accounts
for −643.588820 Pa, delayed wall air +36.247962 Pa, net velocity below
.000001 Pa and estimated binary32 diagonal rounding −16.239919 Pa.
The sampled 13 terminals account for +.000291 Pa by gauge conversion
and signed residual. The remaining 137 steps leave +.004042 Pa
unassigned using the sampled stencil. This is no evidence for relaxing
solver criteria. Of the mean cooling to 18.914930 °C, only .000268 °C
accumulated from RHS through projection. The other 2.084802 °C accrued
between the previous post-projection and next after-oddity samples.
Individual thermal producers and physical validity remain unresolved.
