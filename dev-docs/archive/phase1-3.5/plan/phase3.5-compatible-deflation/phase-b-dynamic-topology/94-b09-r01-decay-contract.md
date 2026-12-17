# B09-0004 — R01 pressure-decay evaluation contract

Status: owner approved distinct R01 evaluation after B09-0003. B09-0004
offline evidence reviewed; B09-0005 proposes a diagnostic screen and coverage
decision. Formal R01 and physical acceptance remain OPEN. Read [93](93-b09-integration-audit.md),
[92](92-b08-bounded-checkpoint.md), [91](91-b08-r01-admission-audit.md),
[original R01](../../phase2-native-duct-pressure/02-regression.md) and
[verification contract](../../../simulation-model/13-verification-contract.md).
No new Native launch or production admission.

## Checkpoint identity

B09-0003 archive `AO-phase35-b09-0003-20261209T122659Z-5f6fc84e.zip`,
SHA256 `4062285500a52cedd5c07975690acb3b333eb8d6fc7ee82130e362e0ad6e9524`.
CRC, eight outer and nineteen prior manifest entries checked. Submitted
commit and post-build verification report ten exact images; HEAD
`0a397bb0138acadde115b7a1265b3c07d0c8ed20`, parent `525b14c12e871fcf1cdedbe7d0f3a7cea1cd34af`.
RW17 build/deploy PASS, unchanged DLL SHA256
`D08FAB39013251B19F3D7398F60FB2DC29D9006DFE53AC450BAB9DDBC9985CC3`,
MVID `e163f1e0-a9d7-46d2-b972-27fb2d349903`; 17.245 s, reused 851 Python
PASS / 2 skip and four managed suites, zero Native launches. This closes
the admission layout checkpoint, not the B/A gates.

## Separate evaluation levels

1. Numerical admission: all existing 2000 Pa / 20 Q scratch / 6 Q Record,
   operator, energy, reference, epoch, rollback and publication guards remain.
   The isolated v9 first-solve 64 Q exception is unchanged and is not general
   admission. A guard failure cannot be reclassified by a decay metric.
2. R01 decay: the original positive pressure difference should decay rather
   than grow, with no artificial reset during the run. Use signed terminal
   pressure difference, not the whole-field pressure maximum or absolute
   room mean as a substitute. Preserve the original R10 physical screen
   (including its 600 Pa initial seed and first >2 Q grille flow HOLD) as
   historical evidence. A distinct R01 evaluation is not a waiver.
3. Physical accounting: establish direction and actual accepted transport,
   actual elapsed ticks, relevant source contributions and no unexplained
   wind/thermal excursion. A Record, a queue receipt or a numerical pressure
   reference does not prove accepted mass, energy or volume. Use the existing
   model conventions, not an invented conservation equation.

## Observables frozen before replay

For the exact C-v1 passive two-port fixture, map inside/outside by coordinates
(78,10)/(85,10), cells 2578/2585, never by transient network order. At each
completed Solve, use actual terminal evaluated pressure (ordinary trace
`final.portPressureUnits` or affine `recordedPressure`) times `paPerUnit`.
Also retain ordinary recorded pressure separately to expose stale Record.
Define signed delta = p_inside - p_outside. Record both endpoint values,
signed exact and recorded Q, dt and the synchronized game tick. Distinguish
synchronized grille flow and room mean/min/max gauge from terminal pressure.
No interpolation, fabricated cycle 0 or inferred accepted volumes.

For any actual same-stage positive seed delta0, report absolute delta/delta0.
The 0006 prepared witness is a separate run; 0008 does not contain its own
full pre-sweep pressure witness, and 0011 traces begin after smoothing.
Do not substitute the nominal 600/1600 Pa seed or the separate 0006 witness
as a measured same-run endpoint. Terminal-series ratios use |delta_1|
explicitly; report first terminal, last, maximum absolute terminal, max
adjacent increase of absolute delta, max rebound above the preceding running
minimum, negative delta extrema/count, strict nonzero sign reversals and
last five terminal maxima. Report actual synchronized ticks; no half-life
fit or monotonicity requirement. Report complete signed series, not only
summary metrics. Zero denominator yields NOT_DEFINED, never a fabricated ratio.

Retain per-port exact/recorded flow mismatch and signed terminal delta times
inside exact Q as directional diagnostics. No sign convention verdict from
this product alone. Do not multiply Q by dt and label it accepted volume:
Finish/queue and synchronized flow are not the accepted transport ledger.

## Evidence reuse, before freezing quantitative acceptance

- Pinned B06-0011 original archive: 4 ordinary arms (600/1600 Pa x
  Legacy/CoupledCoarse), 40 cycles each. Reuse `inspect_b08_r01_controls`
  identity and matrix-trace audit. Extract terminal signed series by exact
  per-solve port coordinates. Keep controls separate by seed and solver.
  Legacy is evidence, not an absolute physical oracle; control observations
  alone cannot authorize a cap increase or prove a new candidate PASS.
- Pinned B08-0006 pre-sweep frozen witness: revalidate the actual two endpoints
  and unconditional rollback with existing admission reader. It is a
  separate zero-cycle experiment, not the measured initial state of 0008.
- Pinned B08-0008 actual 600 Pa 40-cycle transport (not the 0008a repair
  as a replacement for raw bytes): reuse `inspect_b08_r01_transport`
  and the existing reference, cap and pacing checks. Report its terminal
  signed series, observed schedule and original screen, with physical HOLD.
  Its own comparison stage is terminal; no claim of full source history.
- Replay raw archives by exact SHA256 (recorded in [91](91-b08-r01-admission-audit.md)).
  Missing originals are explicitly NOT RUN, mismatched bytes or failed
  readers are errors. No silent substitution or new simulation.

Derive proposed bounds from the controls and physical/model rationale,
independently of the candidate series; the current collection reports no new
numeric PASS/HOLD thresholds. Historical controls are not PreTickV1 matched:
compare decay shapes only as descriptive observations, not clock-matched
nonregression. Assess whether an initial-delta witness or selected accounting
is missing before requesting any more runs. Do not mandate a new run merely
to recover a metric if the existing evidence is adequate for the decision.
No thresholds derived from candidate extrema, no retroactive release of HOLD.

## Remaining coverage and scope

Generalized R01 remains mandatory. 1600 Pa historical ordinary terminal flow
exceeds the 6 Q Record cap; the candidate has not been admitted. 4000 Pa
exceeds the 2000 Pa hard pressure limit if retained at admission. Do not
escalate limits, clamp, reset or select an unsafe Legacy fallback. The owner
approved the separate evaluation contract, not changed numerical limits or
reduced high-pressure coverage. Decide the intended supported domain and
safe rejection/recovery separately. R10/Jet physical HOLDs, selected
accounting, integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED; Legacy default,
RW17 primary. No new gate family beyond original R01 and accounting.

0004 modifies documentation only and uses a package-local offline reader,
not a new persistent runtime protocol or validator family. Zero new Native
launches/cycles/ticks, at most 200 historical completed cycles and one
pre-sweep witness re-read, three existing sparse references in the 0008
reader. No managed/build/deploy rerun for docs-only replay. Estimate 15–90 s
depending on archive availability and sparse references. No automatic commit.

## B09-0004 reviewed — B09-0005 proposed terminal decay screen

Submitted `AO-phase35-b09-0004-20261209T123522Z-0f6dd3e1.zip`, SHA256
`5824fd873a4fd1818d4d804b49f390392ad3d380430602ceb55958ea24993163`.
CRC, 13/13 manifest entries and six normalized 0004 postimages independently
verified. Local report: raw replay collected for all three pinned archives,
200 historical cycles, one separate zero-cycle witness, zero new launches,
7.172 s. Author reviewed submitted derived series, not original Native bytes.

| Seed / arm | First terminal Pa | Most negative Pa | Max rebound Pa | Last 5 max abs Pa | Tail / first | First sustained <=1% cycle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 Legacy | 58.64059 | -31.99436 | .64886 | .09673 | .16496% | 6 |
| 600 Coarse | 58.57725 | -31.50532 | 1.05121 | .11534 | .19691% | 7 |
| 1600 Legacy | 157.29388 | -39.92531 | .28042 | .15657 | .09954% | 6 |
| 1600 Coarse | 157.12400 | -40.07665 | 2.21602 | .23581 | .15008% | 6 |
| 600 Affine v9 | 58.57397 | -31.48797 | .60178 | .12164 | .20767% | 6 |

Each arm's maximum absolute terminal difference equals its first terminal
absolute difference. A retrospective **diagnostic**, restricted to these
40-cycle terminal series, is proposed: finite positive first terminal
difference, maximum absolute terminal difference no greater than its first
value, last five all <=1% of the first absolute difference. The last-five
window was already specified in 0004. Round the worst control-only tail
ratio (.19691%) upward to the next power of ten (1%); do not optimize against
Affine extrema or treat the threshold as a physical tolerance. All four
controls and the Affine record satisfy the screen. The same archive was
used for screen design and retrospective evaluation: no independent holdout
or clock-matched nonregression proof. Affine tail is slightly larger than
both 600 Pa controls; no claim of dominance or exact equality. No required
settling-cycle limit, monotone per-step decline, or zero crossings limit.
This screen does not prove initial-to-final decay, no resets, physical
accounting, or final R01 acceptance. Owner review required before using it
as a binding criterion; all existing guards/screens and original R01 gate
remain unchanged.

The actual Affine synchronized seed observation has ductRoom min/mean/max
600 Pa, zero sampled grille flow, and synchronized ticks 1 then 7..241
(6-tick cadence). Neither this room sample nor the separately captured
599.999954 Pa prepared endpoint witness is the same-run pre-sweep endpoint
pair. Terminal data are not the published field. The two ordinary controls
at each seed have unmatched sync ticks. Fixture source review identifies
`InitializeFixtureAir` in prepare and run setup, with `SeedCellAir` inside
that initialization; regular regression boundary calls are topology/vent/fan
commands. This supports the absence of a prescribed pressure reseed in the
R01 schedule, not a proof that all pressure state writes or sources were
observed in the historical binary. No new reset instrumentation requested
merely to fill an unavailable terminal-stage metric.

### Flow interpretation and remaining accounting

The Affine record has 20 negative delta-times-inside-Q products, including
cycle 2 (-31.48797 Pa with +.782204 Q). The 600 Pa Coarse arm also has 20.
The model's floor-grille law includes `E = I*Q0` and the coupled affine law
`F = F0 + Y*p` (see [network](../../../simulation-model/08-duct-network.md)
and [coupling](../../../simulation-model/08-duct-coupling.md)). Positive
grille Q is atmosphere to duct. Nonzero history-dependent F0 can sustain
flow against instantaneous pressure difference; the passive R10 reader
checks balanced F0 and represented Y/pressure/Record consistency in every
record. A negative pressure-flow product alone is not stale flow or physical
energy creation. The submitted summary does not expose the per-cycle F0
values, and exact accepted transport and source histories remain OPEN.
No physical approval or new conservation claim. Original R10 screen HOLD
(600 Pa seed and first 4.589122 Q), reference/regional PASS within scope,
first-only 64 Q exception and other safety limits remain unchanged.

### Historical 0005 coverage options (see 95 for owner-approved exploration strategy)

The original R01 goal is stable high-positive-pressure decay without an
artificial mid-run reset, with a historical reference around 3938 Pa. Only
the original save/exact 31-cell reproduction was excluded, not generalized
R01. 1600 Pa controls have good decay but first terminal 12.31/12.32 Q >6 Q;
no actual Affine 1600 Pa solve is qualified. 4000 Pa if retained at admission
is beyond the 2000 Pa hard pressure cap. 600 Pa itself is not ordinarily
admitted under 20 Q scratch; the v9 exception is fixture-only.

Option A: retain decay qualification at the higher sample levels. First
design a justified high-pressure policy, including how initial states and
actual terminal transport meet safety; 4000 Pa cannot be certified under
the unchanged hard cap. Any changed cap/physics/time integration requires
separate approval, not another blind experimental escalation.

Option B (recommended for the current bounded engineering objective):
explicitly amend required R01 coverage to safe supported-domain decay plus
separate out-of-domain admission/recovery obligations. Retain all historical
1600/4000 evidence and mark their actual decay qualification OPEN/unqualified
(or owner-approved out-of-scope, never PASS). Do not infer a production
rejection/recovery policy from the isolated rollback path; design and test
that policy separately if required for general activation. 600 Pa evidence
alone does not generalize admission. This is a proposed coverage amendment,
not an applied change. No implicit deferral of original obligations into D.

No further unchanged 600 Pa/FanLong run is justified. After owner disposition
prioritize the selected B source/accepted-flow accounting gap, using existing
evidence first; do not add a generic CFD ledger or repeat unchanged controls.
Keep R10/Jet physical HOLDs, integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED,
Legacy default. B09-0005 is docs plus offline review of the 0004 derived
series only (no raw Native archive replay, no new simulation, no build or
automatic commit).

## B09-0006 owner disposition

Owner approved A-first exploration without major redesign, conditional B
where needed, potentially mixed by pressure regime. See [95](95-b09-high-pressure-feasibility.md).
Neither coverage nor numerical ceilings are amended; physical HOLDs and all
original gates remain. Offline investigation precedes any scoped trial request.
