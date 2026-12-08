# Phase 3.5-A 08d — frozen precision interventions

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

## Scope and method

Use the matched 08a frozen C pair (revision d52abf771b25bfe0aa0adc366f941a53bf8caef6, MVID aa295d83-47b8-42a2-a889-0fb42f296dc7). Require the 08c native replay certificate before running the intervention. Keep 297 isolated cells, fixed physical operator, initial iterate, omega, 24 red-black sweeps and corrections at 8/16/24. Compare exact dyadic energy gaps against the recorded PackedSor + Legacy endpoint. The two original paths must reproduce their recorded endpoints. No native dispatch or proposal acceptance gate is modified or reproduced for hypothetical paths.

The widened SOR paths construct the diagonal and RHS from the stored physical coefficients (not the already-rounded packed diagonal), use binary64 intermediate operations and store once per cell update. Packed64 evaluates the widened packed formula; it does not measure the cost of caching its coefficients. ExactStore performs a rational update and nearest-even binary32 store. The other color sees stored binary32 values. SingleStore uses the existing Candidate coarse GS shifts, but calculates the constant correction on the unrounded intermediate and stores once. This changes the correction proposal and would require fresh native acceptance/roundoff validation before adoption.

## Observed offline results

Energy difference from the recorded Legacy endpoint, in solver units:

| SOR | Legacy coarse | Candidate coarse | SingleStore coarse |
|---|---:|---:|---:|
| PackedSor | 0 | +4.260331e-8 | +2.797651e-8 |
| Sor | +1.144311e-7 | +1.091889e-7 | +1.089156e-7 |
| Sor64 | +4.564116e-8 | +3.644537e-8 | +2.337649e-8 |
| Packed64 | +4.564116e-8 | +3.644537e-8 | +2.337649e-8 |
| ExactStore | +4.564116e-8 | +3.644537e-8 | +2.337649e-8 |

All 45 scheduled coarse corrections have nonpositive exact stored energy changes. This does not establish native acceptance or physical stability. No non-baseline 24-sweep combination satisfies strict Legacy endpoint non-regression. Widening and single storage reduce the original positive gap by about 78.6%, but do not remove it. Equality of the widened/exact endpoints on this one operator is not a general equivalence proof.

A separate exploration appends 1–3 regular SOR sweeps after the 24th correction, keeping the same three coarse corrections. The existing Candidate at 25 sweeps yields -6.970152e-4 relative to the 24-sweep Legacy endpoint; at 26 and 27 sweeps the gaps are -1.202418e-3 and -1.531163e-3. This is a different work budget, not a matched strict-gate pass. Do not introduce an extra sweep merely to force a pass. Compare equal wall-clock/work budgets and investigate a shared precision/convergence contract on independent fixtures before any production change. The strict native Legacy gate remains open.

## Verification

Run `audit_precision_candidates.py LEGACY_RUN CANDIDATE_RUN` on the original extracted 08a roots. The JSON records exact gaps, coarse ascent lists and separately labeled different-budget exploration. Python: 331 RuntimeRegression tests and 11 CoupledPressure tests passed in the audit environment, including nine new unit tests. No C# changes or new RimWorld run. Source and evidence scope are restricted to the 08a matched operator; no duct, transient, or performance conclusion.
