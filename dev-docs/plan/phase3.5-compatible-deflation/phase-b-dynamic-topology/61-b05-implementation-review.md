# B05 implementation discipline — B04 retrospective and owner-directed review

Date: 2026-12-08. Prepared for inclusion in the next B05 implementation/review
increment, after the existing B05a-0001 collection. This note does not change
that package, its source hashes, collection protocol or the approved original
B/D gates. It is not a new experiment, candidate approval or production
promotion. Legacy remains the default. The owner's supplied independent-agent
review is the basis for these implementation constraints.

Read [master plan](../00-master-plan.md), [progress](../01-progress-and-handoff.md),
[matrix](../02-regression-matrix.md), [decisions](../03-decisions-and-backlog.md),
[B04 closure](59-b04-closure-and-b05-handoff.md), [B04 trial history](57-b04d-native-sor-review-and-joint-basis.md),
[B05a control contract](60-b05a-boundary-controls.md), and the relevant
[simulation model](../../../simulation-model/README.md) pressure, duct, nozzle,
choke, transport and ledger chapters. This review supplements these documents;
it does not supersede their evidence dispositions.

## 1. Retrospective and limits of accepted evidence

- Keep B04's accepted preparation ownership, affine layout, guarded port block,
  dynamic windows and restricted joint basis. Do not reopen A/C/B03b/B04 absent
  a concrete new defect. B04's four SOR24 arms (160 cycles, 24 selected independent
  reference comparisons) and two fault arms are bounded results, not a general
  convergence, full-step rollback, end-to-end gas inventory or performance proof.
- All accepted B04 solves ended at epoch 1 despite six update calls. B03b's
  actual six X transitions (epoch 7, passive F0=0) do not establish the combination
  of changing coefficients with powered/generalized affine response. This is an
  integration gate, not merely an additional diagnostic. B05 may carry it to B06
  explicitly if nominal physical conditions do not trigger it; integrated B/D
  acceptance remains blocked without real Native evidence or separate owner
  review of the blocker. No artificial update counted as real physical coverage.
- R05 maximum normalized residual 0.983794 Pa / 1 Pa and RMS 0.019249 Pa /
  0.02 Pa: 98.38% and 96.245% of their limits. This is a warning about limited
  convergence headroom, not a failed gate, nor proof that every open boundary
  behaves like R05. B05b must test actual open-boundary rows, not preemptively
  invent a new smoother or alter a passing B04 candidate.
- B04's 500 Pa first screen was insufficient for the represented thermal-source
  solution; 0013's independent fixed-operator reference justified the narrowly
  scoped 2,000 Pa replacement. Preserve both failures and the rationale. This
  correction was not proof of physical conservation or a universal safety bound.
  Fixed omega 1.65 was selected after the 0014 results and replayed on new Native
  trajectories, so it is a data-informed bounded trial, not a blind holdout or a
  general optimum. Do not automatically transfer B04 fixture limits or omega. Reuse the existing represented-roundoff admissibility and structural contracts when applicable; no repeated roundoff research merely because the phase changed. Respect core hard caps;
  changing them requires evidence and explicit review, not bypassing admission.
- The early skew-certification design (0007) exceeded the need shown by bounded
  raw-response roundoff. Keep the accepted 0008 alternative and raw Y/F0/evaluator
  agreement. Do not develop a general nonsymmetric solver. The 0018/0019 audit
  exposed a missing CoupledPressure test-double method; the earlier targeted
  suite had omitted the affected source-linked test. Check source-link dependencies
  when changing an interface; test impacted projects rather than counting tests.
- The number of packages, checker assertions, manifest checks and successful
  unit tests is not a measure of feature completion. Prior incremental debugging
  and provenance remain useful; avoid repeating settled questions or the same
  Native matrix for unrelated documentation/observation-only changes.

## 2. Code boundary and implementation rules

Use `DuctPreparationIdentity`, `AffinePortLayout`, `AffineDynamicSolve`,
`DynamicGuardedSolve`, `GuardedPortBlock`, `DynamicOperatorEpoch`, the existing
restricted A classifier and joint basis, and the actual Native preparation / Record /
Finish contract. B04/B05 admission guards stay separate and narrow. No whole-copy
B05 Native solver. Extract only the shared Native execution responsibility that
B05 actually needs (lease, detached solve, current operator/support, Record,
rollback, Finish receipt); keep fixture flags, thresholds, diagnostics, fault
selection and historical evidence formats in adapters. Do not preemptively
introduce a production dispatch or broadly refactor unrelated paths. Preserve
B04 accepted behavior and old archive readers. New common numerical code must
not depend on a phase name, fixture, historical hash or experiment ID.

Concrete current seams (B04 closure 3fb1da7dae330b9ff0dd26cf4d11d516d6ce76d2):
`LocalAtmosphereEngine.B04Affine.cs::SolveB04AffineNativeCore` mixes admission,
checkpoint, solve, Record and evidence; it requires a nonempty duct basis and
joint support for its specific fixture. `GuardedPortBlock.BuildCoarse` already
supports null groups; empty groups are not equivalent. For B05 make the shared
execution handle no eligible duct group, and no coarse groups at all when
appropriate. Keep independently eligible A supports only if the actual strict
predicate permits them. A skipped/ineligible coarse action is not a reason to
skip the implicit port block. Existing support membership checks may reject
changes within a solve; do not claim general support reselection/rebuild without
actual implementation and evidence. If a genuine change invalidates membership,
rebuild under the current epoch or reject safely; do not reuse stale groups.

Sky: the prepared hydraulic Y/F0 already incorporates cowl conductance and
head. Atmospheric beta is distinct. Check the current represented response and
active cowl/grille mapping under lease, Record and actual Finish ownership. The
existing `CaptureDynamicResponse` contains ordered grille identity/open state,
component partition, Y/F0 and units; it does not explicitly snapshot every
sky terminal field. Inspect whether newly admitted sky state needs additional
immutable identity or owned-state checks; do not extend the lease gratuitously
or assume all sky-private state is already checked. Never treat pre-Finish SkyQ
as current transport; synchronized sky Q alone is not proof of gas consumption.

Nozzle: preserve the physical law, spread weights, clipped rate and optional availability limit. Use actual native split ordering and face-only diagonal as the starting contract; change numerical splitting or order only if needed for correct coupling, with explicit rationale and evidence. `DynamicGuardedSolve`
currently updates X/Z/beta/RHS only at window boundaries; it does not implement
native nozzle actions on every fine sweep. Determine the minimum compatible
integration seam before writing a hook. Do not substitute a four-sweep nozzle
update for per-sweep behavior merely to fit the old interface, assume symmetric
nozzle conductance, or count the previous rate twice. Track newly mutable pump
rate/owned state, check support exclusion even at zero request, and validate
rollback. If the split state is not an affine operator coefficient, distinguish
its identity from operator epoch; if it changes a represented equation, use the
correct version. Never call a nozzle-omitting residual full-equation evidence.
Separate manufactured R12 pressure-only results from real building registration,
pressure-side accepted rate, time/units/direction, accepted transport volume,
and post-Finish state; document inherited mismatches rather than rewriting AO
physics. A limited actual building/jet trial is required for the B05 claim.

## 3. Work and verification discipline from B05a onward

Keep the already-issued B05a-0001 ten-arm SOR24 control collection (existing C v1,
40 cycles per arm, three selected setup/Record pairs per CoupledCoarse arm).
Do not add Jacobi controls or repeat old matrices. Its observer reuses MatrixTrace;
its new checker is scoped to added fields and bindings. Some generic identity,
completion and cadence checks overlap existing validators: consolidate reuse
where practical when extending, not a separate validation refactor. 0001 is now collected and independently checked (400 cycles, 10 arms); see [62](62-b05b-sky-open-first-trial.md). This document is included with the next patch, not retroactively in 0001.

On reviewing controls, record the actual operator differences, minimal shared
implementation delta, fixed numerical and physical criteria, and outstanding
coverage, then implement R11Sky/Open. Use existing reference, trace, source
identity and verification tools whenever sufficient. A new schema, observer or
checker requires a missing fact needed for an existing gate; if existing raw
exports can answer it, analyze those first. Do not repeat live trials merely
because an offline report needs revision. Investigate a failure once with
available evidence before adding a bounded diagnostic. Do not optimize toward
a PASS through repeated sweep/omega/limit searches; a genuinely invalid
criterion may be amended only with independent justification, retaining old
failures and distinct reviewed limits. Compare actual elapsed ticks/sources and
reference error; Legacy is a comparator, not physical truth.

Tests: identify every source-linked project affected by changed production
interfaces before choosing the suite. Run focused managed/Python tests, build /
deploy and affected Native arms for numerical changes; maintain unchanged
sentinel coverage when a shared path is changed. At logical commits/phase
closure run broad compatible tests and required regression gates. Reuse
previously verified archives for unchanged paths, preserving source/DLL and
fixture identities and clearly distinguishing archive replay from a fresh run.
Do not mandate a new independent full-field reimplementation if the existing
reference solver can answer the current question. A successful validator is
not a physical verdict. Record exact revisions, dirty diff, DLL identity,
fixture, execution settings and outcomes; no new generalized evidence platform.

Maintain a small debt list rather than a separate optimization workstream:
whole-map cloning and equality scans in `AffineDynamicSolve` evaluation;
array detachment and repeated window assembly in `DynamicGuardedSolve`;
`GuardedPortBlock` full-map observation/temporary evidence allocations;
`B04RequireAtmosphericBasis` repeated classification; regression flags and
serialization intertwined with the Native adapter. These are code-observed
costs, not measured MSPT findings. Do not add gratuitous copies/reclassifications
or mandatory diagnostic materialization to shared paths. Preserve correctness,
state ownership and actual numerical guards. Separate optional evidence from
numerical execution as part of the smallest necessary changes; major allocation,
packed SOR and cache optimization remain Phase 4, fixture-path retirement and
final structural cleanup remain Phase 5. No new physical equations or broad
refactor without an explicit scope amendment and owner review.

## 4. Completion criterion

B05 implements the existing SOR24 critical path for actual sky and open
boundaries, implicit no-coarse duct coupling, nozzle pressure response and
exclusions, bounded real jet transport, exact final Record/Finish and safe
failure recovery for any newly owned mutation. It meets predeclared reference
and physical screens and protects prior accepted behavior. Nontrivial Native
affine epoch change must be proven or explicitly inherited by B06. Record
remaining blockers/HOLD/NOT RUN, especially powered WeightedJacobi23 and
inherited physical approximations. B06 owns generalized integration and larger/
longer cases; D owns operation-scoped physical accounting/conservation where
defined by AO. Neither is silently replaced by B05 tests. Do not reopen settled
research, increase scope, promote production or start Phase 4 merely because
B05 passes. Review each increment for functional progress, proportionate
verification cost, reuse and future integration cost; proceed when evidence is
sufficient.

## 6. Disposition of independent review and owner follow-up

The owner accepted the following qualified interpretation, not a wholesale new gate:

- R11Open excludes the open duct-connected support, not all independent A
  supports. Actual strict eligibility remains authoritative. Zero total groups
  is allowed, not forced.
- R05 near-limit residual warns about finite-iteration headroom; it does not
  establish an open-boundary mechanism. Diagnose actual R11 rows.
- Preserve the nozzle physical/transport laws, not an incorrect numerical
  coupling at all costs. A justified minimum numerical change is in scope.
- Fixture acceptance thresholds and relaxation choices differ from reusable
  structural and represented-roundoff contracts. Reuse the latter where valid.
- Demonstrate the combined generalized affine response and nontrivial Native
  epoch change by B06, without demanding a Cartesian product of all coefficient
  changes when prior evidence already covers individual mechanisms.
- Extract shared Native execution when this lowers actual integration cost;
  avoid unrelated refactors and speculative general dispatch. Cheap broad
  managed suites are acceptable; prioritize reducing redundant live runs and
  duplicative evidence collection.
- B05 requires limited real Jet registration, direction, pressure/transport
  compatibility and handoff; full source/mass/heat/gas ledger remains D.

These clarifications preserve the original matrix and do not approve new physics,
new coarse eligibility, relaxed guards, default dispatch or production promotion.
