# B03b — Jacobi23 smoothing and terminal timing screen (0030)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: detached counterfactual screen executed, original Native Jacobi23
still HOLD; WeightedJacobi23 Native implementation and execution NOT RUN.
No change to solver, transport, the accepted SOR24 path, or C closure.

## Evidence and reproduction

Use the accepted 0024 archive `AO-phase35-b03b-candidate-projection-20261208T004526Z-2ibh_g52.zip`,
SHA-256 `f7d8747626901d702f7cfca22ea264c8beb9193ada879e5b15330ef6434e1cd2`.
Outer and inner manifests rechecked. Both Jacobi23 arms are the 250x250
normalized C passive fixture: same initial rows, prepared two-port Y/F0,
actual choke velocity/temperature inputs (constant within each solve),
no topology changes, and native support (none or one 35-cell group).
`Tests/RuntimeRegression/screen_b03b_jacobi.py` is an optional detached
analysis utility (requires NumPy); no additional dependency for the normal
runtime or managed test suites. It uses vectorized binary32 operations in
the actual smoothing expression order, binary64 direct port/coarse solves
and the existing independent scalar choke replay. It holds pressure at
port cells during smoothing, solves the coupled block each sweep, rebuilds
represented rows on each update, and retains coarse cadence 8/16/23.
The terminal probe is evaluated but not applied.

Original (weight 1, original cadence) comparison requires full-array
bitwise pressure identity at all seven window boundaries for both arms,
exact coefficient/cache equality and exact reported change. Actual result:
14/14 on every item, zero pressure mismatches and 0 Pa error. The result
is only a reproduction of this archived fixture, not arbitrary C# or JIT
arithmetic equivalence. The approximate float64 energy diagnostic is not
the exact/outward-rounded Native certificate.

## Detached experimental matrix

Three weights (1, 0.8f, 2/3 rounded to float32), three schedules, with and
without coarse: 18 arms. All use 23 sweeps, six updates and the same
23rd-sweep terminal diagnostic. The original schedule is 4/8/12/16/20/22;
terminal21 is 4/8/12/16/20/21; terminal20 is 4/8/12/16/19/20 (move the
penultimate update as well to keep six distinct updates). Each row is
coarse ON; OFF has identical max corridor residual and terminal drift.
Quality criteria from 0022: RMS <=0.95 Pa, max <=38 Pa, drift <=0.10.

| Weight | Update schedule | RMS Pa | Max Pa | Terminal relative drift | Quality |
| ---: | --- | ---: | ---: | ---: | --- |
| 1 | original | .73797918 | 68.127295 | .21918420 | HOLD |
| 1 | terminal21 | .73092367 | 65.631993 | .00704103 | HOLD |
| 1 | terminal20 | .72273650 | 64.598763 | .21030058 | HOLD |
| .8 | original | .20471275 | 20.143117 | .04450553 | PASS |
| .8 | terminal21 | .20499663 | 20.141192 | .04570595 | PASS |
| .8 | terminal20 | .20491623 | 20.083365 | .04047490 | PASS |
| 2/3 | original | .06206244 | 6.182291 | .05076667 | PASS |
| 2/3 | terminal21 | .06226123 | 6.578043 | .06497585 | PASS |
| 2/3 | terminal20 | .06217819 | 6.596542 | .06776635 | PASS |

All 18 detached arms satisfy the existing pressure/flow envelope at
sampled stages; 12/18 satisfy quality. No Native authorization follows.
For weight 2/3 original cadence, both arms peak gauge 800.000061 Pa,
min active absolute 1199.999939 Pa, peak Q .07834746558 standard m3/s.
No approximate port/coarse energy ascent was observed in the screen.

## Interpretation and selected follow-up

At z=23, x=85..94, the alternating-sign projection of the unscaled
Pa-equivalent residual, abs(sum((-1)^x*r[x])/10), falls from 36.170617 Pa
(weight 1) to .259081 Pa (.8) or .216587 Pa (2/3). This is a local
indicator, not a full operator eigenspectrum. A near-minus-one Jacobi
error mode has weighted eigenvalue 1-w+w*lambda, which explains why
under-relaxation is a plausible remedy. Timing alone does not satisfy max
residual; terminal21 does suppress the diagnostic drift in the unweighted
case, but that does not imply a uniformly better nonlinear solution.
The evidence supports high-frequency smoothing as the principal observed
issue, not a stale epoch, port block or coarse-support failure.

Propose a separately named B03b WeightedJacobi23 candidate with weight
`(float)(2.0/3.0)` = 0.6666666865348816, original 4/8/12/16/20/22 update
schedule, 8/16/23 coarse schedule, unchanged limits and 23-sweep budget.
This selection is made from the tested alternatives for larger residual
margin, not claimed optimal outside this fixture. Formula is old +
weight*(JacobiTarget-old) using binary32 stores, not SOR or a blended
port/coarse update. Apply only to nonport Jacobi smoothing. Preserve the
existing exact port block and coarse energy proof. Do not reinterpret the
existing Omega array as a Jacobi option (it selects the SOR path); use an
explicit relaxation configuration and include it in immutable epoch/input
identity. Default weight 1 must retain the old direct store, not round
through old + (target-old). Keep Legacy, existing C behavior and SOR24
unchanged. New opt-in only, independently identify evidence. Confirm
unchanged-weight bitwise controls, then actual weighted Native projections
coarse OFF/ON, independent replay and existing quality gates. A subsequent
limited weighted-path fault/transport confirmation is required before
weighted Jacobi approval, using existing transaction and one-cycle
harness rather than building new general infrastructure.

No new acceptance bounds, no extra sweeps, no change to coarse membership,
no reopening C, no production default switch. Common C# relocation remains
separate. No Native run or C# build is needed to record this offline screen.
