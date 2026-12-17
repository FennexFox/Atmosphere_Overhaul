# B06-0004 — nominal R10 joint affine candidate

## Contract frozen before candidate execution

The [0003/0003a controls](67-b06-r10-control-plan.md) are accepted as
observation evidence. R10 remains a required integrated A/B gate. Do not
change solver math, sweep budget, physical model, production selector or
existing quality criteria of other arms. One explicit `-B05Affine -Scenario
R10 -Solver RhsOnly` run, 40 cycles, warmup 0, Profile Off, C v1
66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d, 12/12/9/1, 200/200 Pa. The existing B05 umbrella
request routes only this R10 arm to `v5-r10`; additional launch/run marker
`b06R10Affine`, distinct `b06-r10-*` receipts / `ao.b06.r10.*.v1` schemas.
No MatrixTrace, sky, fan, nozzle, low-pressure projection, other probes,
or topology events. This is fixture-owned test dispatch, not a default
production change. Reuse the common affine transaction, nominal B05
2000 Pa/20 Q intermediate and 6 Q Record hard limits, exact passive two
ports, finite balanced F0 (history is legitimate), native pressure-to-Finish
receipt and 6 update/3 coarse correction schedule. Existing atmospheric
eligibility and energy guards unchanged. Support contract: 35 duct cells,
297 A+B+corridor cells and 163 other atmospheric cells (exact IDs derived
from the 0003a control and prior 0002 joint support size). Unexpected
membership is HOLD, not permission to alter the support. All 40 Record/queue
pairs, 960 sweep frames, 240 masks; selected full rows and independent
epoch receipts at 1/20/40. Discarded finite coarse trial counts reported
under existing certificates; do not reclassify as applied corrections.

## Numerical and trajectory screens

Each selected Record sparse reference: RMS/max pressure error <=6/90 Pa,
normalized RMS/max residual <=0.011/0.2 Pa, flow error <=0.001 Q. These are
rounded ceilings above the control maxima 5.16333/81.41914/0.00973228/
0.17109333/0.00020158. For A, B, corridor independently, maximum RMS of the
three selected Record face-form residuals must be <=50% of the maximum
of the same three CoupledCoarse control samples. Fixed limits respectively
0.021629866114320256, 0.020959532949702472,
0.004763080304237742. Regional max abs and signed
sums reported separately. This is a proposed bounded numerical improvement
screen, not a physics accuracy threshold, and is not a comparison against
all 40 control trace samples. On the three raw control records the
independent regional implementation reproduces trace RMS within 7e-18.
No all-cycle regional residual proof or identical later state/source history
is claimed. Whole-field RMS cannot substitute for regional gate.

Separate conservative trajectory screen (all completed cycles incl seed):
abs gauge <=500 Pa, wind <=8 m/s, temperature 17..25 C, grille <=2 Q.
These round the observed nominal control envelopes and retain the earlier
500 Pa nominal pressure screen; they do not certify physical accuracy or
replace the hard limits. Preserve actual timing and temperature/pressure
trajectories. Compare equal cycle indices as numerical work only; no matched
physical time, no exact thermal/mass/energy conservation proof. Failure
retains all evidence, no automatic retries or limit changes.

## Execution and next boundary

One Native x 40 cycles, ~900–1500 elapsed game ticks, ~60–100 s Native,
~2–3 min whole script, based on existing active affine 40-cycle controls
(e.g. 0013 62.53 s / 1007 ticks) rather than Legacy/CoupledCoarse 6-tick
cadence. Four managed projects, full Python, RW17 build/deploy, original
run export, structural and 3 independent reference checks; no commit/push.
Previous evidence archive is pinned, not rerun. Offline reconstructed
patch verification and selected Python tests only; actual Windows compile
and Native NOT RUN. Review separate numerical and physical dispositions
before proceeding to B-v3 R01–R04, R09/R13/R14 or closure. Jet physical HOLD
unchanged; no new scope. Retire/consolidate fixture hooks during Phase B
closure audit.

## 0004 disposition

Native 40/40, direct/trajectory screens PASS, regional HOLD. Preserve
this original pretrial contract and historical protocol. The result,
diagnosis, independent frozen-row comparison and next restricted
aggregate-basis protocol are recorded in [69](69-b06-r10-aggregate-refinement.md).
No threshold or sweep changes.
