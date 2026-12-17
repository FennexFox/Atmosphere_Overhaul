# E4 — performance and diagnostic-cost attribution

Freeze the numerical implementation at 08i; retain the 08j correctness result.
Do not promote post-smoothing/terminal projection or generalize their supports
before this performance measurement. No new numerical gates are prerequisites.

## Finite batch (19 isolated launches)

All use prepared C or B (OriginalVent), Default, SOR24, 200 Pa duct and lobe seeds, one clean
build, and the original independent correctness/dispatch validators.

| Stratum | Arms | Warmup / measured | Repeats |
| --- | --- | --- | --- |
| Clean Summary | Legacy, CoupledCoarse | 100 / 400 | 2 each |
| Clean Detailed | Legacy, CoupledCoarse | 100 / 400 | 1 each |
| Runtime C, E4Timing | Legacy, CoupledCoarse, Atmospheric, MultiAggregate | 0 / 100 | 2 each |
| Trace B, E4Timing + MatrixTrace | Atmospheric, MultiAggregate | 0 / 40 | 1 each |
| Frozen C, E4Timing | Baseline, PostSmooth, Terminal | 0 / 1 | 1 each |

B uses the original 0:100 fan, 0:0,10:1,30:0 vent schedule and VentTransition on both arms. Require 60 refined corrections in Multi, zero in control.

Run `RunE4.ps1` with original prepared C and B roots. Close unrelated game
clients first; keep hardware/power settings fixed. Preserve partial/failing
runs and batch record; do not substitute runs or quietly drop failures.
`python Tests/RuntimeRegression/summarize_e4.py <archive>` verifies the manifest,
identity, counts, native timing scopes, original numerical validations, and
profile metrics. Report median/min/max across independent runs, not a pooled
per-cycle sample. Single-launch strata are exploratory. No invented timing
threshold or pass/fail production promotion.

## Attribution contract

The E4Timing switch activates an independent stopwatch/thread allocation sink
only inside the existing numerical window, with no warmup and no other probes
beyond the existing frozen or matrix evidence. Counts must match the measurement
and correction schedule. No change to solver defaults, pressure math, acceptance,
JSON bounds, or safety checks. Unselected scopes do not read the clock.

Solve includes setup, iterations and finalization (plus existing evidence).
CoupledCoarse is inclusive of the runtime atmospheric call, and may include
sampled diagnostic groups. AtmosphericSupport and AtmosphericProposal isolate
classification and proposal work; AtmosphericRows and PhysicalSnapshot include
required numerical inputs (not pure diagnostic overhead). AtmosphericReportAndVerification
includes final serialization, whole-field clones and checking; AtmosphericCommit
is nested within it. Earlier report assembly is not separately attributed.
AtmosphericSolveReport measures per-solve JSON. FrozenHistory and
FrozenCoupledSnapshot are diagnostic capture scopes; FrozenTerminalTotal includes
pre/post snapshots, input capture and writes; FrozenTerminalTargets isolates the
actual target calculation. All scopes are inclusive and nested; never sum them
as independent costs. Whole process allocations from the clean profiler and
thread-only E4 allocations are different measures.

The clean profile strata describe Legacy and unmodified CoupledCoarse only.
The numerical strata are capture-heavy and not comparable by subtracting their
wall times from clean profile times. They support attribution and matched arm
comparison within the same stratum, not uninstrumented production timing,
full-game MSPT, or a global speedup guarantee. Frozen one-solve timings are cold
and not steady state. Candidate uninstrumented performance is not proven.

After collecting this batch, evaluate results and only request additional
measurement if needed to resolve a decision-critical uncertainty. Generalized
terminal correction/Jacobi promotion remain backlog, not E4 prerequisites.
