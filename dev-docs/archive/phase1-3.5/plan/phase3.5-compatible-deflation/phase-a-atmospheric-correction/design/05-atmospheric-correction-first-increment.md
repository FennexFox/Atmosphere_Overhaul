# Phase 3.5-A — first opt-in correction

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Baseline: 261f47d (0003 support audit). This increment changes the iterate only
when explicitly requested in the isolated one-cycle C Default FrozenCoupled
regression. It is not a production default, a general runtime switch or a
claim that E2/E3/E4 passed.

The actual coupled system is assembled once, then the classified disjoint
atmospheric supports are corrected **before** the original coupled residual
and correction. No duct flow refresh, source/tuning change or Legacy
deflation call is introduced. This first integration requires an existing
coupled basis and UseEnclosureDeflation; unsupported or failed capture is
not a successful experiment. The old solver modes and unrequested capture
remain unchanged.

For each eligible complete enclosure, extract actual rows and aggregate
membership. Assemble the sparse Galerkin matrix from storage and crossing
aggregate faces, start zero shifts, and perform 24 serial GS sweeps (one
aggregate: direct constant shift). Apply candidate shifts to detached
float32 pressure, recompute the signed residual using cancellation of
internal faces, and calculate the final constant shift. The second rounded
candidate is checked against finite values, proposed/intermediate/total
20 kPa caps, frozen energy and signed residual. Rejected regions remain
unchanged. All proposal computation and bounded report serialization
precede pressure writes; accepted regions are disjoint. No changes to
other solver fields.

The report is embedded in the existing `before` snapshot, whose meaning
remains *before the coupled correction*, now after the atmospheric
correction if opted in. `atmosphericCorrection` stores the preceding
pressure arrays and all eligible outcomes. The independent validator
reconstructs each region's operator, shifts, actual rounded application
and energy; duct/port/recorded states are compared before and after.
Required nominal rejection is FAIL, not PASS. Out-of-support invariance
is checked natively by bitwise comparison of the actual entire pressure
array against a detached expected array, with rollback on mismatch; the
independent validator checks the captured duct/port state, not a full-map
independent pressure export. Additional eligible
enclosures have full row and pre-vent/pre-choke face records here.

Run `RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse
-FrozenPressure -FrozenCoupled -AtmosphericCorrection -Measure 1`.
The request is bound in launcher and run metadata and the normal
inspector invokes the new validator. Nozzle, topology transition, inactive
dispatch, Jacobi, multi-cycle and performance expansion are later
increments. Compare actual capture with the preserved E1a/E1b baseline
at identical initial operator and pressure; require signed and energy
improvement, and evaluate the Legacy energy gate before proceeding.
Do not infer physical conservation from the above.
