# Phase 3.5-C — standalone maintenance handoff

C is closed; do not reopen without a concrete new defect. Read [closure](28-c-consolidated-disposition.md),
[technical summary](29-c-technical-summary.md), [gate matrix](../02-regression-matrix.md)
and [B04 closure / B05 entry](../phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md).
B04 owns the bounded topology/affine extension; B05 owns excluded conditions.
Generalized R01 remains required, original AO_Test/exact 31-cell reproduction
excluded. Do not bypass request guards.

## Existing replay and independent tools

From the repo root, SDK 10, use `dotnet run --project Tests/GuardedPortBlock/GuardedPortBlock.Tests.csproj -c Release`.
Historical 29/29 is the C-era suite, not a pinned count for every later
extension. Use actual test results and exact source identities. The current
B04 handoff supplies the full build/deploy and DLL/fixture checks. After
verified RW17 deployment, nominal isolated runs (no coarse):

```powershell
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver RhsOnly -GuardedPortBlock -Measure 1 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver RhsOnly -GuardedPortBlock -JacobiSweeps 23 -Measure 1 -CloseOnCompletion
```

Add `-GuardedPortFault Scratch` or `Record` only for intentional fault
regression; expected abort is verified rejection, not a completed solve.
`-Solver CoupledCoarse -MatrixTrace -CBaseSweep -Measure 1` on the same
fixture is the original lagged first-sweep probe, not the guarded candidate.
`inspect_guarded_port.py <run root>` checks native port/store/flow evidence;
use `--expect-rejection` for a fault arm. `audit_base_coupling.py`,
`audit_c_base_coupling.py`, `audit_guarded_port_block.py` contain independent
stationary and block-reference studies. Historical R14-C uses
`RunGuardedR14C.ps1` and the exact B v4 save; never substitute another save or
increase divisor above 128. No need to repeat R14-C merely for documentation.
See [26](experiments/26-r14-c-bounded-protocol.md) for protocol and limits.

## Maintenance and next owner

B03b owns new dynamic transaction checks; its accepted weighted candidate
is not a retroactive change to C's historical unit Jacobi or R14-C results.
Keep fixed adapter as a regression control. Validate the current operator,
ordered incidence, passivity/conditioning and actual rounded rows rather
than relaxing restrictions to support nonzero F0 or new topology. New actual
sky/nozzle/open and changing-coefficient evidence must pass B/D, not C's
manufactured beta cases. Do not claim a universal spectral guarantee, physical
conservation, general convergence, long-run stability or speedup from C.
Legacy remains default. Raw evidence and build artifacts stay outside Git.
