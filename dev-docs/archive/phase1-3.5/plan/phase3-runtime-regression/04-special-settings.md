# Phase 3 — Special solver settings (R13/R14)

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Status: R14-A/B runtime dispatch and schedule PASS; R14-C controlled probe
reproduced a numerical stability FAIL at divisor 128. See [04-stiff-port](04-stiff-port.md).
Stop escalation; the scalar kappa > 9 regime remains NOT RUN. R13 has a bounded
runtime compatibility PASS; see [05-temporal-compatibility](05-temporal-compatibility.md)
and [05-temporal-validation](05-temporal-validation.md). Natural activation,
retirement and global subcycling remain unverified.
No changes to pressure equations, coarse eligibility or relaxation.

## R14: nonmultiple-of-eight Jacobi budget

Reuse prepared B v4 (three-room fan) or B2 v2 (two-room fan) fixture. Use
`-JacobiSweeps 23`, Profile Off, MatrixTrace and at most 40 measured cycles.
The setting is process-local, applied after scaled tuning and activated only
inside the isolated replay bootstrap. Legacy and CoupledCoarse share the
requested local solver and iteration budget. The launcher records the request;
run.json records the actual captured settings and MatrixTrace validates every
solve's dispatch and fixed budget and all coupled correction indices (8, 16,
23), including exactly one final partial correction. Evidence samples are
cross-checked. Existing guards and validation still apply. The exporter keeps
Jacobi runs distinct from default SOR runs. A setting of 25 requires at most
30 measured cycles (four corrections per solve, trace cap 120).

```powershell
foreach ($solver in @('CoupledCoarse','Legacy')) {
    foreach ($fan in @('0:0','0:100')) {
        .\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver $solver -FanSchedule $fan -JacobiSweeps 23 -MatrixTrace -Measure 40 -CloseOnCompletion
    }
}
```

Two-room B2 comparison remains NOT RUN (optional extension of the B v4 result). Inspect
trajectory, exact/recorded flow, rejection/skip reasons, maximum pressure and
wind, and the reported port stiffness (Y_ii / atmospheric diagonal). Existing
trace stiffness is an observed diagnostic, not a controlled stiffness knob.
A 4000 Pa initial pressure stress is not equivalent to a stiff-port test.
The manufactured passive impedance probe in 04-stiff-port increases Y_ii/d
through native network preparation. Do not claim unconditional stability from
ordinary Jacobi or a successful correction. If a guard or validator aborts,
retain evidence and close the client before the next run.

## R13: temporal patches (separate bounded compatibility increment)

Normal regression arming rejects active temporal patches and global subcycling.
The subsequent explicit R13 temporal probe permits active patches in the runtime
context guard; global subcycling remains prohibited. The primary-engine trace
cannot establish temporal-domain correctness. Do not remove these guards to
simulate a pass. First map the patch manager lifecycle,
domain creation/ownership, boundary transfer and synchronization. The domain
uses its own Jacobi projection, not another LocalAtmosphereEngine. Instrument
primary dispatch, domain projection/substep count, duct overlap, sweep budget
and boundary transfer at synchronized completion. Use stable patch
identity/geometry, not regenerated IDs. Separate temporal-patch enablement
from global subcycling; compare matched active and inactive duct cases and
Legacy vs CoupledCoarse. Preserve abort evidence and never conflate patch
substeps with primary completed cycles. Add tests for context transitions and
missing engine evidence before relaxing the isolated window guard.

## Gates

The normal evidence and matrix validators remain mandatory. Dispatch/schedule
success is not a physical verdict. Record observed stiffness, physical response
and guard failures; compare with the frozen Legacy reference and carry known
nonselected-region or excluded-basis convergence findings into Phase 3.5.
