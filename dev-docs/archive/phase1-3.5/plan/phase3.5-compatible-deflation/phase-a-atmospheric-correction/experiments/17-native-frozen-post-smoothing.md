# 08g: opt-in native frozen post-smoothing experiment

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

08b–08f selected 4/12/20 as a discovery candidate, not a universal schedule.
The alternative improved all six native-input offline comparisons against
Legacy's original 8/16/24 schedule, but only three of four synthetic SPD cases.
It must not replace the production default or change the strict comparison gate.

## Contract

`RunRegression.ps1 -FrozenPressure -FrozenCoupled -AtmosphericCorrection
-FrozenPostSmooth -Measure 1` adds an independent launcher request. Existing
FrozenCoupled restrictions (prepared C Default, 12x12 rooms, 9x1 corridor,
no conflicting probes) apply. The session additionally requires 297 isolated
cells and 35 duct-room cells; the coupled loop rejects anything except SOR24
with enclosure deflation and CoupledCoarse. Normal runs (including Jacobi,
MultiAggregate and Legacy) keep the existing schedule. The alternative applies
to the coupled coarse event, including its existing restricted atmospheric and
duct corrections, not just the isolated correction. There is no new tolerance,
no extra sweep, and no change to correction acceptance or final recording.

The experimental loop performs the three existing correction calls after
sweeps 4, 12, 20 and then four ordinary sweeps. The session exports an explicit
`frozenPostSmooth` marker in both frozen captures. Launcher metadata and native
markers must agree. A ninth coupled snapshot, `postSmooth` at sweep 24, precedes
the final exact duct flow refresh and recording. The old final-pressure identity
check is now against that snapshot; old captures still compare against the last
correction. Final signed group residual is independently checked against the
final conditional equation, not against the sweep-20 projected residual.
The original coupled correction acceptance, group identity, flow and shift checks
remain unchanged. The isolated history must replay all 51 stages with exact
binary32 output equality and rational sweep spot checks. The existing 08a
fixed-schedule propagation audit remains a historical 8/16/24 audit; use
`audit_schedule_native.py` for the alternate schedule, not the old fixed schedule
history validator.

## Predeclared runtime experiment

With one clean build and one prepared C base, run each pressure 50, 200, 400,
800 Pa (duct room 200 Pa) for Legacy, original restricted CoupledCoarse,
and post-smoothing restricted CoupledCoarse. Preserve failed and incomplete
runs; do not select on observed outcomes. No default changes, no tolerance
relaxation, no additional iterations. `audit_post_smooth.py <extracted export>`
checks all 12 arms, exact input identity within each triplet, archive integrity,
independent arithmetic replay and exact energy gap for both Candidate arms.
Strict legacy non-regression requires the post-smoothing energy gap <= 0 in
every triplet. Separately report final duct conditional errors, flow recording
and accepted/rejected correction outcomes. The strict comparison is scoped to
the isolated 297-cell support; it is not a whole-map or physical gate, and does
not compare to a Legacy implementation using the changed schedule.

## Validation status

Python regression suite 357 tests and CoupledPressure 12 tests passed locally.
Existing 08a native pair and all six 08f frozen pressure runs passed the
updated validators. The C# harness includes a synthetic outer-loop test for
both schedules, final capture ordering and invalid SOR/Jacobi budgets. Native
C# compilation, PowerShell execution, and new game results are pending on the
Windows runtime. The geometry holdouts, runtime MultiAggregate, Jacobi and
performance gates require separate later evaluation. No production promotion.
