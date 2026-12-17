# Phase 3 — R13 temporal compatibility probe

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Status: controlled R13 compatibility gate PASS (2026-12-06). Eight 10-cycle
runs and four 40-cycle runs completed. This is not a general temporal physics
validation. See [runtime results](05-temporal-validation.md).

R13 is a regression check of the pre-existing temporal domain against the new
native duct solver. It is not a rewrite of the temporal domain or its pressure
projection, or proof of mass/energy conservation. R14-C's divisor-128 failure
and untested kappa > 9 regime remain separate Phase 3.5 items.

## Controlled experiment

Reuse prepared fixture C v1 with its existing geometry and initial pressures.
Use R09 (all grilles closed) and R10 (open grilles). The `-TemporalProbe` switch
requires an isolated prepared replay, Profile Off, zero warmup, 2–40 measured
global cycles, six-tick global cadence, no Jacobi or stiffness override.
The switch enables temporal patches on the instance-local coarse settings,
sets the detection activation interval to 6 and the fine cadence to 3
(allowed native intervals). It does not change global tuning or a save schema.
Before each native detection commit, offer the existing detector a risk of one
at the inside grille's map cell. This is manufactured **detection only**; it
does not write pressure, heat, momentum, or the source journal. Native
detection, mask building, domain creation, projection, merge and rebase must
still execute. This is not evidence about naturally triggered activation.

Only explicit probes may retain an active domain in the regression window;
initial arm still requires no active domain. Global fallback is unsupported,
must not silently count as a successful probe, and should be investigated in
a separate follow-up. A fine-task fault invalidates the window. Do not resume
or save a disposable replay after completion or failure; close the client.

Start with two to ten measured cycles (recommend 10); retain the same prepared
save, settings and DLL for matched control runs. R09 does not use MatrixTrace;
R10 does. Existing validators remain mandatory.

```powershell
$since = Get-Date
foreach ($solver in @('Legacy','CoupledCoarse')) {
    foreach ($scenario in @('R09','R10')) {
        foreach ($probe in @($false,$true)) {
            .\Tests\RuntimeRegression\RunRegression.ps1 `
                -FixtureBase $fixtureC -Solver $solver -Scenario $scenario `
                -TemporalProbe:$probe -MatrixTrace:($scenario -eq 'R10') `
                -Profile Off -Warmup 0 -Measure 10 -CloseOnCompletion
        }
    }
}
.\Tests\RuntimeRegression\ExportRegression.ps1 -Since $since -AllRuns
```

If a validator fails, close the client, retain the failing run, and export
`-IncludeIncomplete -IncludePlayerLog` if needed. Do not automatically repeat
a destructive or unexplained failed run. Check the launcher MVID and fixture
hash. Unflagged controls use the existing normal settings (at the ordinary
six-tick interval the default activation threshold is 20); compare with the
probe's manufactured activation, not as a matched change in source forcing.

## Interpretation and gates

`simulation-observation.json` adds ordered temporal lifecycle evidence;
see [contract](../../simulation-validation/observation-contract.md).
The independent Python checker binds target identity to fixture coordinates,
verifies actual core/port overlap, positive fine-step budget, contiguous fine
time between synchronized coarse cycles, no fallback or task fault, one
detection/merge/projection/rebase/synchronization per completed cycle, and
finite sampled state. Primary dispatch, sweep count, correction and final
flow continue to use existing evidence/MatrixTrace; no temporal projection
is miscounted as a primary compressible solve.

This is necessary consistency evidence, not a physical PASS. Compare paired
trajectories, temperatures, pressures, winds and flow, investigate new
instability in CoupledCoarse versus Legacy, record expected differences and
limitations. Bounds in existing fixture validator remain in force. Record
actual tick boundaries rather than assuming equal wall-clock/game elapsed
time across repeats. The probe covers one manufactured overlap, not every
topology, patch retirement, expansion, source ownership, gas transfer or
global fallback. Patch pressure is reported in raw representation, not Pa.
The current project does not modify temporal projection or conservation logic.

## Follow-up

If compatibility fails, first distinguish instrumentation failure, pre-existing
Legacy behavior and new regression. If successful, record matched evidence and
close this narrow R13 gate. Later work can extend the semantic observation
contract to true boundary fluxes and inventories before refactoring; no
blanket physical validity claim. Update 00-master-plan and 04-special-settings
status only after native results are reviewed.
