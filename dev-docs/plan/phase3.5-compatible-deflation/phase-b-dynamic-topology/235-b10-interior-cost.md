# B10-0105 — cost of fixed-work interior MIC

## Choice under 0099

[234](234-b10-interior-runtime.md) missed 28/39 subsequent launches.
The 34 non-export cycles account for 168 of the 222 excess source ticks
inferred from registrations. Median prepared start to sync was 107.83 ms.
Cost has to fall even without the large terminal exports.

Five detached probes on 1a9564c (OpenAggregate 1/11, CycleAggregate 11,
R05/40 and R08/40) attributed roughly 9–12 ms to local correction,
6 ms to exterior SOR and 5–6 ms to endpoint residuals. A window-end-only
local solve lost stored raw contraction on both opening starts and R08.
Strong-interface error rose from .000007585 to .003401. Reject it.
A vector exterior pass with scalar tails preserved color results but
the paired five-case medians did not justify maintaining a second stencil.
Removed both probes. Keep all 24 corrections.

Avoid copying unchanged rows when observing an identical validated epoch.
Carry the final diagnostic over a shared endpoint only with matching lease,
pressure and native flow, using private copies. Preserve the entry evaluation,
guards and terminal residual. Reuse the existing network evaluator with
detached all-grille pressure values for intermediate MIC evaluations only.
Every grille value remains checked, including repeated and inactive ports.
The independent final full-grid evaluation remains mandatory before Record.

Release B10NoCoarseSchedule B33EEA525508D6D5CAA91C0453E40809719AB87425D425ABA1EF773556E5161E,
same commands as 234. In ao105-scalar{23,24}.json all 47 reports match
ao104-halo except elapsed, allocated and peak bytes, including the same
detached-only high seed limitations. Median 34.18/33.16 ms, 24.89 MB
per solve. This meter excludes the Native adapter. Boundary unchanged,
both 86-row controls and compiled feedback passed as in 234, imposed row
failure retained. Six related suites passed including the new all-grille
adapter controls. Interior checks passed with and without hardware vectors.
RuntimeRegression discovery ran 1056 tests with two skips and no failures.

## Budget before launch

Use the exact [234](234-b10-interior-runtime.md) command and clock on one
new identified build. Two serial isolated Normal launches at most. First
verify the optimized evaluator with all six exports. Only after all original
checks pass, add `-B10MicTimingOnly` to measure service without exports.
The old run lacks launch-to-sync stamps and actual source and pressure
time. Each has 0 warmup, 40 cycles, 960 sweeps, 240 callbacks, ≤61,440
inner steps. Expect 1–2 minutes each from 234's 54.48 s, timeout 180 s.
Stop on any rejection, identity or clock inconsistency, timeout, missing
evidence, numerical or physical failure. No retries. Inspect with pinned
MVID and SHA and `--require-timing` or `--timing-only`. Timing alone
cannot establish accuracy. Preserve 0097/0098 and existing scheduler.

## Result — exports do not explain missed launches

90c9cb7, RW1.7.5028 rev893, SDK 10.0.404. MVID
33a3cf37-c11e-4216-a149-104e80d97c20, DLL SHA256
65DB12FF5EA9D9349269A4B988F8BC07937A38AE0EAEEF799F4962DAE6767173.
Same unrelated dirty inputs as 234. Both 40/40, ordinary synchronized,
all 160 exact/Record/observed joins and original B06 physical screens
passed per arm. Six independent references and projected groups passed
on the full arm. No reference credit for timing-only. Under the 234 root:

- Full `20261213_232117_692_db8b85105aa046c4b31b29833a3b51f8`
- Timing `20261213_232210_497_7a563e40fe414c678600bb66fd4d2fd8`

| Normal | Full | Timing only |
| --- | ---: | ---: |
| Source elapsed ticks over 40 cycles | 408 | 420 |
| Actual pressure dt each / nominal ticks total | .2 / 240 | .2 / 240 |
| Subsequent intervals over six ticks | 19/39 | 24/39 |
| Elapsed gameplay ticks through last drain from tick 6 | 409 | 421 |
| Observed TPS / synchronized Hz | 59.75 / 5.84 | 60.10 / 5.71 |
| Median worker SolveCompressible ms on common 34 | 80.94 | 83.46 |
| Median launch to sync ms on common 34 | 99.91 | 114.26 |
| MIC steps, no caps | 38,019 | 37,958 |

Timing-only had 30 skipped opportunities between launches. Its first four
service spans **outside** SolveCompressible were 252/164/167/149 ms.
Even a free pressure solve would miss these six-tick periods at 60 TPS.
The 34 common cycles took median 11.54 ms from task entry to solve,
2.82 after solve to task end and 8.32 from task end to main-thread sync.
Do not sum marginal medians or infer player FPS. This is the measured
source interval, not proof of every producer's applied quantity.

A deadline experiment is justified on this workload by the source-time
mismatch even without exports and the independent non-solver misses.
A wait can cost gameplay progress, and commands issued during a partial
interval still need safe ownership. No policy, activation or save change.
