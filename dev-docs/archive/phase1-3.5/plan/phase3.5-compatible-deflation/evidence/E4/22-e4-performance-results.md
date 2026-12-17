# E4 — performance attribution results and disposition

## Evidence and scope

Completed the predeclared finite E4 batch (protocol 21): 19/19 isolated
launches, 3,283 measured cycles and 600 warmup cycles, 384/384 file SHA-256
checks, no missing or substituted run. `summarize_e4.py` passed with
`completePlan=true`; batch plan/attempt order and exported run IDs also
match. All runs used clean revision `29cd98bbdefb6c214df98849f6f0f2a46b54a5d2`,
MVID `390a0976-1f57-425b-8d12-992b8e3f9492`, RimWorld 1.7.5028 rev893,
SOR24, on i5-13600KF (20 logical processors), balanced power plan. C and B
have separate, internally consistent prepared save identities. The mixed
base-save warning is expected. Batch elapsed time: 19m 41s.

Evidence: `AO-E4-performance.zip`, `AO-E4-performance.batch.json`,
`AO-E4-performance-audit.json` (external run artifacts, not committed).

## Clean profiles

Values are means within each run, then medians across runs; P95 is median
of run P95 values. Times are ms per simulation cycle (one pressure solve).

| Stratum | Arm | n | Solve median [min, max] | Step median | Solve P95 | Process MB/cycle |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| Summary | Legacy | 2 | 1.4705 [1.3636, 1.5775] | 6.0792 | 2.1233 | 4.3991 |
| Summary | Coarse | 2 | 2.8078 [2.5745, 3.0411] | 7.6251 | 4.9157 | 5.1899 |
| Detailed | Legacy | 1 | 1.3241 | 5.7190 | 2.0567 | 4.4203 |
| Detailed | Coarse | 1 | 2.5519 | 6.9721 | 4.0798 | 5.1711 |

Summary Coarse vs Legacy: solve +90.9%, local step +25.4%, process-wide
allocation +18.0%. Detailed agrees in direction (+92.7% solve, +21.9%
step). This is not game-wide MSPT. With a six-tick simulation interval,
step difference / 6 = 0.258 ms per game tick as arithmetic amortization,
not measured main-thread stall or total tick cost.

Detailed identifies packed SOR execution 1.0135 ms/cycle (Legacy) versus
ordinary red/black SOR passes 2.1509 ms/cycle (Coarse). The latter runs
19,200 half passes across 400 cycles; both use 24 full sweeps per solve.
Their measured difference (1.1374 ms) is the major contributor to the
1.2277 ms pressure solve difference. Packed preparation costs 0.0895 ms.
Coarse correction costs 0.2043 ms/cycle including assembly 0.1951 ms;
assembly allocates 752,352 bytes/cycle on the measured thread, 99.85% of
coarse-correction allocations (753,481 B) and 85.8% of solve allocation
(876,612 B). Dense solve only 0.0020 ms/cycle. Detailed results are one
run per arm and identify priorities, not a universal cost decomposition.
One rejected correction in Coarse Detailed (1199 accepted) is an observed
numerical outcome, not a failed launcher/validator or silently omitted run.

## Capture-heavy strata

| Stratum | Arm | n | Solve ms/cycle median [min,max] | Measured-thread MB/cycle |
| --- | --- | ---: | --- | ---: |
| Runtime C | Legacy | 2 | 3.7395 [3.6405,3.8384] | 0.1668 |
| Runtime C | Coarse | 2 | 11.7336 [10.0966,13.3707] | 0.9102 |
| Runtime C | Atmospheric | 2 | 14.4085 [13.7254,15.0915] | 5.9738 |
| Runtime C | Multi | 2 | 13.4286 [13.2286,13.6286] | 5.9749 |
| Trace B | Atmospheric | 1 | 24.6340 | 6.6578 |
| Trace B | Multi | 1 | 27.0605 | 7.5423 |

Runtime C Atmospheric relative to Coarse +22.8%; Multi relative to
Atmospheric -6.8%. Runtime C does not exercise refinement; do not infer
that refinement accelerates the solver from this result. Trace B has 60
refined corrections in Multi and zero in control; its capture-heavy solve
cost is +9.85%, and thread allocation +13.3%. The one-run B comparison
cannot distinguish refinement from trajectory, capture size, or runtime noise.

| Scope (ms per solve, inclusive) | C Atmospheric | C Multi | B Atmospheric | B Multi |
| --- | ---: | ---: | ---: | ---: |
| CoupledCoarse | 4.0170 | 3.7055 | 3.5099 | 3.7240 |
| AtmosphericTotal | 3.4901 | 3.1736 | 3.2822 | 3.4350 |
| AtmosphericSupport | 1.4428 | 1.3399 | 1.1934 | 1.2098 |
| AtmosphericRows | 0.5974 | 0.5297 | 0.5531 | 0.5615 |
| AtmosphericProposal | 0.4614 | 0.4266 | 0.4401 | 0.4312 |
| AtmosphericReportAndVerification | 0.8826 | 0.7862 | 0.9328 | 1.1194 |
| AtmosphericCommit (nested) | 0.0106 | 0.0100 | 0.0057 | 0.0057 |

Support classification and reporting/verification cost substantially more
than proposal arithmetic. Rows and physical snapshot include numerical
inputs; reporting/verification includes commit and safety checks. Do not
subtract these indiscriminately or add inclusive parent and child scopes.
Earlier serialization is outside that reporting scope. Do not subtract
clean profiler timings from capture-heavy timings to estimate diagnostic cost.
Thread allocation excludes other threads and is not resident memory or
comparable to process-wide allocation in clean profiles.

## Frozen exploratory measurements

| Arm | Solve ms | FrozenHistory ms | FrozenCoupledSnapshot ms | TerminalTotal ms | TerminalTargets ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 237.3784 | 21.3927 | 16.3925 | 0 | 0 |
| PostSmooth | 266.2853 | 22.4896 | 23.4257 | 0.9512 | 0 |
| Terminal | 260.4170 | 25.0254 | 25.7368 | 2.8300 | 0.0869 |

TerminalTargets is nested in TerminalTotal, 2 target calls in one cold
solve. Target work allocated 3,000 bytes; total terminal scope allocated
1,860,952 bytes and includes input capture, snapshots and writes. PostSmooth
terminal scope is a snapshot/finalization path, not a projection. One cold
launch per arm cannot estimate incremental cost reliably; do not infer a
speedup because Terminal total solve is lower than PostSmooth. These results
are consistent with a cheap target calculation but do not measure production
projection overhead. 08j correctness remains bounded to the frozen supports.

## Disposition

E4 measurement and diagnostic attribution complete under protocol 21. No
production promotion or performance pass threshold was predeclared; no
unmeasured uninstrumented Candidate or game-wide MSPT claim is made. The
observed clean Coarse slowdown is a real cost, not a pass on performance
parity. Keep experimental defaults, acceptance rules, and numerical paths
unchanged. No extra E4 prerequisite or mandatory additional runtime batch.

Backlog, in priority order for future performance work (not new E4 gates):

1. Recover packed SOR efficiency for the coupled path, preserving RHS/choke
   refresh and arithmetic/evidence contracts. Revalidate if changed.
2. Reuse coarse assembly buffers and topology metadata with explicit
   invalidation; avoid repeated managed allocations. Do not cache changing
   coefficients as if invariant.
3. Separate atmospheric numerical execution from diagnostic serialization and
   full-field evidence checks without removing numerical storage guards;
   reuse support metadata only with validated topology/coefficients.
4. Generalized terminal correction and Jacobi extension remain optional
   backlog. If promoted, validate coupled conservation and production timing.

Resume the original roadmap with Phase 3.5-C (base coupling / R14-C), then
3.5-B and 3.5-D as previously planned. A bounded performance experiment is
complete, not a claim that all Phase 3.5 compatibility or physical gates pass.
