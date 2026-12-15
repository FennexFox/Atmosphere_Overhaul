# Phase 3.5 — regression matrix and original implementation gates

This file owns acceptance criteria. Consult [03](03-decisions-and-backlog.md#owner-decisions) for owner amendments and the applicability of empirical screens. [01](01-progress-and-handoff.md) owns the live disposition. The [historical results table](checkpoint-history.md#historical-gate-results) preserves previous decisions and failures.

Use the [A support and partition disposition](phase-a-atmospheric-correction/21-a-consolidated-disposition.md) when applying the integrated A/B requirements.

Use [Phase 3 historical matrix](../phase2-native-duct-pressure/02-regression.md)
and [Phase 3 closure](../phase3-runtime-regression/06-validation-closure.md)
for the complete R01–R14 history. No blanket authorization to modify physics.

Apply the [RW1.7 warmup clarification](03-decisions-and-backlog.md#b10-0197-owner-clarification--2026-12-14)
when interpreting playability. Retain full histories for the other gates.

Under [0231](03-decisions-and-backlog.md#b10-0231-owner-decision--2026-12-14), B requires **Normal** playability.
Fast and Superfast performance shortfalls alone do not block completion.
Keep correctness, safety, save, delivery and regression gates intact.

Under [0263](03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14), temporary Normal
delays are acceptable if ordinary cadence and player response recover
without persistent lag. Report actual elapsed and represented time,
update age and delivery. Exact replay of every interval or transient
environment is optional. Preserve meaningful applied and accepted
inputs, actual quantities, recipient identity, stability and data
safety. Exercise ordinary building, removal and controls. Verify safe
save and reload with Vanilla backup and autosave policy. Keep the AO
and packed gas state consistent. Reuse bounded evidence and target
affected paths. Excess performance margin belongs in Phase 4.

[0266](03-decisions-and-backlog.md#b10-0266-owner-decision--2026-12-14)
allows exceptional overload recovery to remain a pre-activation item
if Normal does not saturate, existing data are protected and no simple
safe time approximation covers it. Use a safety stop only to prevent
state corruption. Preserve the risk to unsaved play in the handoff.

## Gate contract (original text retained except explicit scope amendment)

Original-save verification is OUT OF SCOPE across C/B/D/Phase 5. The
controlled R01 high-pressure decay test remains mandatory. The 0018 scope
amendment defers powered/dynamic WeightedJacobi23 qualification only; the
SOR critical path must still satisfy every applicable B/D scenario gate.
Actual nontrivial live affine epoch change remains mandatory by B06.


## C — robust base coupling independent of coarse eligibility

1. Freeze actual A, S, Y, F0 and the native sweep. Construct M,N from
   real Jacobi or red-black SOR (including omegaMap), and build the
   block iteration matrix in chapter 08b. Compare one-step map against
   source-linked outputs. Compute rho(T) and finite-power norm/transient
   gain on small systems; assess scaling in Pa and flow units explicitly.
2. Compare at least adaptive relaxation and implicit port-cell blocks.
   For frozen SPD B, an exact sequential block update
   `B_PP delta_P = r_P` decreases quadratic energy; group by **cell**,
   not grille. Include duplicate ports, off-diagonal Y and atmospheric
   edges. A block may be singular or expensive in unsupported cases;
   declare the guard and safe behavior before applying writes.
3. Verify no dependence on an eligible coarse basis. Sweep tests:
   one/multiple ports, common-mode null, sky, stiff diagonals and
   cross-port modes, both iteration methods, nonmultiple-of-eight
   budgets; include no-coarse and exact coupled reference. Assess
   spectral radius only for the corresponding frozen stationary map;
   coarse scheduling and changing coefficients require composed maps.
4. Pre-register safe bounded intermediate-state limits and rollback
   semantics (copy/restore pressure and working flow; include any mutated
   coefficients or pump state if in scope). Nonfinite or rejected severe
   iterations cannot be committed to transport. A rollback is not PASS.
   Use manufactured matrix tests first; repeat R14-C divisor 128 only
   after guards and recovery are validated, with a stop condition.
   No higher stiffness live escalation by default.
5. Gate: nominal and independent small-system references pass; controlled
   regression evidence replaces the excluded original save requirement; known
   R14-C fails no longer under approved bounded protocol, no new runaway
   in coarse-excluded cases. Report intermediate vs actual transported
   flow separately. Choose production algorithm after correctness/cost
   comparison; do not select universal omega from scalar kappa=9.

## B — dynamic and excluded conditions

- Start from stable C candidate. Inspect iterative choke update and all
  row/RHS changes. Refresh operator version and reassemble/invalidate
  coarse matrices, lagged or implicit response and support when required.
- Separate open edge, sky beta, nozzle endpoints/spread, zero-request
  nozzle and topology changes. Do not enable a group simply because its
  current requested nozzle rate is zero. Verify derivative/footprint
  conventions and actual step ordering. Compare pressure-side accepted
  rate to transport-side accepted volume; document momentum mismatch
  or explicit legacy approximation rather than silently correcting it.
- R05, R06–R08, R11Open/R11Sky, R12Inlet/Outlet/Zero: record before/open/
  after transition and reconvergence; finite intermediates, exact affine
  consistency on correct operator version, scoped reference error and
  accepted transport. Repeat generalized R01–R04; the original AO_Test
  save is excluded. No assumption that Legacy is physical truth.
- Gate: no unexplained large transients, source/flow accounting complete
  for selected fixtures; thresholds set from matched pre-change baselines
  and reference scale before candidate trials. Preserve A support gates.

## D — staged physical accounting and consolidated regression

**Required at entry.** [Queued oxygen mixing](phase-d-physical-accounting/README.md#required-early-fix-for-queued-oxygen-mixing)
passed the [focused managed/Scribe verification](phase-d-physical-accounting/01-queued-oxygen-verification.md),
including delayed cuts and detached cold restore. No Native release trajectory
or D01–D10 accounting credit follows from this result.

Use the [verification contract](../../simulation-model/13-verification-contract.md)
and [producer inventory](../../simulation-model/12-local-source-and-ledger-contract.md).
Measure pressure equation independently from the post-store and transport
states. Freeze/log weather and topology, actual dt, elapsed ticks, all
enabled source families, pending and completed transfer amounts. Compare
the actual AO convention, not an invented common mass/energy variable.

- D01 closed no-source control; D02 known signed heat/vapor source;
  D03 paired duct standard-volume exchange; D04 wall leak delay;
  D05 open/sky reservoir; D06 nozzle/jet accepted transport;
  D07 varying acceleration setting (a=2 control and separately approved
  alternatives); D08 ambient-frame transition isolated reference shift;
  D09 registered gas transfer/quantization; D10 temporal compatibility
  where forced by R13 only, and normal production exclusion.
- Report stage-local proxy and residual budgets, signed discrepancies,
  clamps/overwrites, membership changes and queues. Verify actual scalar
  conservation only in the operation whose assumptions establish it.
  Distinguish physically motivated pressure/temperature proxy from
  measured physical mass. If exact full energy in joules is undefined in
  the existing model, mark that property NOT APPLICABLE or BLOCKED with
  reason, rather than passing an invented quantity.
- Runtime compare Legacy, prior experimental paths and final candidate on
  equivalent starts, matching time/source conditions; separate native
  correctness, physical proxy changes, and inherited limitations.
- R01–R14 full disposition, preserving every Phase 3 failure and not-run
  item until new evidence resolves it. Repeat nominal compatibility and
  longer controlled trajectories. R13 does not authorize normal
  compressible temporal mode or certify a fine compressible equation.
- Gate: no material regression within stated model and scope, open
  physical questions documented, reference evidence independently
  reproducible. Do not promise exact conservative CFD without separately
  approved model redesign.

## Phase 4 entry

Carry the [accelerated-play backlog](../phase4-performance-optimization/00-master-plan.md#accelerated-play-handoff)
forward with the measured update deficits. Start 4-A from the accepted
operator. Rank compatible packed SOR/port work and reduced-operator
assembly allocation alongside measured whole-simulation alternatives.
Retain Phase 3 raw benchmark data; match settings, iterations and
actual workload, and separate Summary from Detailed instrumentation.
Any optimization changing iteration semantics returns to numerical gates.

## Deferred inherited-model investigations

Pressure gradient/divergence mismatch; density/mass and energy conventions;
ordinary scalar and gas diffusion; ambient reference rebase; duct scaling
outside tested a=2; wall leakage and reservoir accounting; roof solar
term; nozzle/shaft forcing approximations; temporal core/ledger scopes;
full planetary GPU physics and backend parity. Prioritize a deferred
item only if required to resolve a new defect or explicitly extend scope.
These are not accepted as intentional merely because inherited.

## Historical C comparison

### Integrated R14-C revision (Native PASS)

| Gate | Required evidence | Status |
| --- | --- | --- |
| Same represented operator | independent projected matrix, direct shift, actual stored energy at 8/16/23 | PASS bounded Native runs |
| Global safety and regional convergence | <=16 Pa whole field, <=32 m3/s intermediate flow; <=5 Pa exact fixture regions, <=0.05 m3/s final flow, <=0.2 m/s final regional wind | PASS bounded Native runs |
| Historical stiffness, residual, final recording | matched B v4, divisor 1 then 128 only after control pass; unchanged original gates | PASS bounded Native runs |

The earlier divisor 1 no-coarse failures remain FAIL. Integrated R14-C
passes; the managed reference checks above also passed. C is complete
within the agreed frozen passive scope. Actual Native sky/open/nozzle,
dynamic topology, generalized R01 and production gates remain B/D or later.
