# B03a — detached epoch scheduling before Native transaction integration

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: implemented, independent exact-rational preview 4/4 PASS;
source-linked managed 12-case suite NOT RUN; Native integration NOT RUN.
Base remote HEAD `a538d538f8b1c18d3ee3e3797cfb0d3a4831db00` observed
2026-12-07 after B02 acceptance. Local connector returned HTTP 429;
no actual local worktree access, build, deploy, game DLL or fixture identity.
B03 is not closed. No new B matrix disposition or production promotion.

## Explicit candidate timing decision

Native source `LocalAtmosphereEngine.Compressible.cs` lines 12–13, 273–326
at the base revision: `ChokeEvery=4`, `DeflationEvery=8`. Legacy updates
choke after the completed sweep and before scheduled deflation, including
at the final sweep. This leaves the question of final consistency if the
last coefficient update changes the rows. For the bounded B03a candidate
choose a fixed-budget schedule, NOT a claim of Legacy-equivalent timing:

| Method | Completed sweeps at update | Coarse corrections (if eligible) |
| --- | --- | --- |
| Jacobi23 | 4, 8, 12, 16, 20, 22 | 8, 16, 23 |
| SOR24 | 4, 8, 12, 16, 20, 23 | 8, 16, 24 |

At coincident intermediate boundaries execute the existing guarded coarse
action first, then update coefficients on the resulting pressure. The next
sweep uses the new operator. Move only the terminal update to immediately
before the last sweep (after 22 or 23); that last sweep and its scheduled
coarse action use the final accepted coefficient epoch. No post-final
update and no extra smoothing/correction budget. This deliberately differs
from Legacy's update-before-deflation timing at 8/16 and at the end;
compare it against matched baselines before accepting a Native candidate.
Do not infer convergence or nonlinear self-consistency merely because
the final pressure and flows were calculated on the same epoch. A terminal
fixed-point/choke mismatch and physical trajectory remain B03b/B04 gates.
If this timing is unsatisfactory, evaluate a separate candidate rather
than silently changing iteration counts or tolerances.

## Implementation

`Simulation/DynamicGuardedSolve.cs` is a new detached adapter; not a Native
caller or production dispatch. It accepts only 23/24 sweep budgets, a fixed
prepared passive response, fixed eligible support, and no Native evaluator.
It clones the input and topology, preserves B02's epoch comparison, and
exposes only detached X/Z, beta and RHS arrays plus read-only pressure access
at update boundaries. The callback must have no external side effects.
Recopy its arrays after return to prevent retained-reference mutation.

Split at update and scheduled coarse boundaries. Window ends are
4/8/12/16/20/22/23 or 4/8/12/16/20/23/24. Every window has 1–4 sweeps.
Use the unchanged `GuardedPortBlock.Solve` with the original groups only
when the window ends at a scheduled global coarse action; otherwise pass
null groups to that call, WITHOUT changing the logical epoch's support.
Because windows are shorter than eight, C's internal modulo-8 action cannot
fire unexpectedly. C's local final action becomes exactly the scheduled
global 8/16/final action. No extra corrections at 4/12/20/pre-final, no
coarse action at all without eligible groups. No coarse factor caching.
Each window rebuilds the represented block factor and, where used, the
projected matrix. Validate the logical epoch lease before/after the solve;
validate the exact number of frames and presence of coarse evidence.

Pressure/flow change within an epoch does not renew it. X/Z, beta and RHS
changes renew it if their actual represented values changed. Y/F0 and port
mapping are frozen, so exact affine flow at the held pressure survives an
update; the next C solve rechecks it and recomputes residual. Each window's
rows, frames, residuals and epoch are retained. The final window must have
the final lease. Do not compare energy across epochs or treat the residual
of an earlier epoch as the final one. Return a detached final input with
accepted pressure/flow and coefficients only after all checks succeed.

Fault injection after a scratch coefficient update, after the first
post-update window (sweep 8), and immediately before return tests failure
without publishing scratch state. This is **not Native rollback**: there
is no live choke state, pressure buffer swap, DuctNetwork.Record or transport
write in this increment. B03b must snapshot and restore the actual mutation
set and provide independent evidence, including post-Record rejection.
No changes to GuardedPortBlock.cs (blob `8462225585afb250657e25b3af0a8594dc3e7e01`),
DynamicOperatorEpoch.cs (`41b2962f0b5c3233712216f825a48068f1cc4b09`),
C dispatch, B02 tests, existing coarse eligibility, Legacy, or runtime harness.

## Predeclared managed verification

Run from repo root after patch application:

```powershell
dotnet run --project Tests/DynamicGuardedSolve/DynamicGuardedSolve.Tests.csproj -c Release
```

Require exit code 0 and `12/12 B03a dynamic schedule cases passed`.
Four unchanged-operator controls compare all port before/after, neighbours,
exact flow, final pressure/residual, scheduled coarse shifts/flows and energy
against one full frozen C solve. Require bitwise equality for array stores;
unchanged epoch 1; exactly 23/24 sweeps and 8/16/final (or no coarse).
This is a B adapter compatibility control, not a reopening of C closure.

Four manufactured dynamic cases use three active rows (5x5 grid), two
coupled ports, and a separate non-port row; both methods with/without
coarse. For antisymmetric rhs +/-b, shared face x and equal beta, exact
port pressure is +/-b/(2+beta+2*x+2). At sweep 4 change x from 1 to .5 and
rhs from +/-3 to +/-1.25 using the signed face RHS rule with ubar/h=-3.5.
At the pre-final update change beta from 0 to 3. Require exact float32 port
stores +/-0.5, +/-0.25, +/-0.15625 by epoch, final flow +/-0.3125, row and
epoch identity, nonpositive stored block/coarse energy, independent third
row smoothing/coarse store, and exactly the same global cadence. No-op
updates retain epoch. Confirm update at 8 observes the post-coarse state,
retained callback arrays cannot alter later state, and caller arrays remain
unchanged. The deliberately held old terminal pressure +/-0.25 has new
equation residual magnitude 0.75 (solver units), a manufactured negative
control, not a runtime acceptance threshold.

Three injected faults plus one invalid-update case require rejection and
unchanged caller pressure/flow/operator identity. Reject nonfinite rows,
negative beta, callback exception, nonzero F0 and a Native evaluator.
No scenario-specific Native acceptance threshold is introduced here.

Independent `preview_schedule.py` uses exact rational arithmetic with a
separate global sweep loop and the analytic fixture reference. Executed
in the analysis container: 4/4 PASS, final pressure 0.15625 and flow 0.3125
in all four variants, epoch 3, exact listed correction and update indices.
This does not execute or compile the C# code. No .NET SDK in this container.

## B03b boundary (not implemented)

After reviewing managed evidence, wire the real Native coefficient update
and observation to the bounded adapter or a separately validated equivalent.
First resolve BeginChoke/EnsureChokeCandidates ordering using actual stage
arrays and the B02 representation check; do not silently repair retained
multipliers without matching the represented face/beta/RHS. Account for
candidate cache, enclosure stamps, base/multiplier arrays, pressure and
working/recorded flows; restore the complete owned mutation set on fault.
An observational Native evaluator must verify the exact affine response.
Preserve actual A support selection, no topology mutation inside a solve;
no active fans, nozzle or nonzero F0 enablement in this increment.
Before a live trial freeze fixture-specific bounds and matched controls;
retain terminal residual/choke consistency and actual transport checks.
Do not transplant C R14 bounds to B. Keep no-active-duct dispatch and Legacy
unchanged, no automatic commit, exclude generated bin/obj and archives.

## Managed gate disposition (2026-12-07)

Developer-run source-linked suite 12/12 PASS, exit 0. See
[05-b03a-managed-verification.md](05-b03a-managed-verification.md) for
reviewed evidence, identities and scope limits. The frozen criteria and
candidate schedule above are unchanged. B03b entry permitted; Native B
remains NOT RUN.
