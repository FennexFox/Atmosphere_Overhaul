# Phase 3.5 — Numerically consistent deflation integration

Status: implementation in progress. This document is the authoritative Phase
3.5 work queue and gate status. Technical derivations, raw experiment
protocols and evidence analyses remain under `../phase3-model-analysis/`.
Do not turn a new optional experiment into a prerequisite without recording
its effect on the original gate here.

## Active implementation status

Baseline: `e70aad125435fd2f174712deca6de2d3def732fa` on
`feat/phase35-a-atmospheric-correction`. The nominal native evidence was
built from its pre-cleanup counterpart `4010e92d8f2f5767f4d6efcc3f80ee4a7998542c`;
the coupled sweep, matrix probe and validators have identical blob hashes.
Retain the original build identities in all evidence; do not relabel ZIPs.

| Work | Disposition |
| --- | --- |
| 3.5-A experimental atmospheric correction, multi-aggregate and stored-energy checks | Bounded numerical investigations complete; no production promotion. See analysis 10, 20. |
| E4 performance attribution | Complete, 19/19 runs; performance parity not established. See analysis 22. |
| 3.5-C stationary study and nominal lagged native first sweep | Complete for measured scope, SOR24/Jacobi23 first-sweep float32 replay 94/94 and 79/79, 0 mismatches. See analysis 23, 24. |
| 3.5-C implicit base coupling | Guarded candidate built and exercised at `9fd6663`. Nominal SOR24/Jacobi23 pass; Scratch rollback passes corrected offline validator. Record rollback NOT RUN; see analysis 25. |
| 3.5-C original gate | Open: nominal/reference acceptance, safe bounded R14-C divisor 128 repeat and original reproducer/no-coarse disposition still required. |
| 3.5-B dynamic/excluded conditions | Pending stable C candidate. |
| 3.5-D physical accounting and consolidated regression | Pending B/C; preserve original unresolved Phase 3 items. |
| Phase 4 | Pending numerical acceptance. |

### Next action (not a new phase)

Apply the validator/launcher-only recovery patch; no native rebuild needed.
Run only the missing Record fault arm (`-JacobiSweeps 23 -GuardedPortFault
Record`) with the same prepared C fixture and deployed DLL. Preserve the
three recovered runs and the fourth run separately. Require the same DLL
MVID/hash and fixture hash across the arms; the script-only commit may
change the launch revision. The original Scratch false rejection is retained
in [analysis 25](../phase3-model-analysis/25-guarded-implicit-port-candidate.md).
If the Record fault does not pass, preserve the evidence and investigate.
Do not authorize divisor 128 until both rollback tests are verified.

The adapter deliberately forbids a stiffness override, nonpassive topology,
other probes and coarse correction. Only after nominal and rollback acceptance
may the existing C gate extend this adapter to the historical B/B2 R14-C
fixture at divisor 128, with separately pre-registered limits based on its
original initial state and a bounded stop rule. No higher live escalation.
The original C/B/D gates are in
[analysis 02](../phase3-model-analysis/02-phase35-follow-up-gates.md); they
remain mandatory. No extra mandatory full-map eigenvalue study is added.

### Deferred work (not C prerequisites)

Compatible packed SOR, matrix assembly reuse, diagnostics separation,
classification caching, generalized terminal correction, Jacobi terminal
extension and other optional improvements remain backlog. E4 remains closed.
Legacy remains the default; do not promote an experimental solver on the
basis of the nominal probe, guard rejection, or performance attribution alone.
Update this status and the last verified build with every subsequent gate
result. Preserve failures and not-run cases until superseded by evidence.

## Goal

Restore the useful convergence acceleration of the existing AO enclosure/
aggregate hierarchy on duct-enabled engines without reintroducing inconsistent
pressure/flow updates. Treat this as numerical compatibility, not merely a
runtime optimization. Preserve the validated isolated v4 path for A/B and rollback.

## Design and investigation

At fixed linearization, write `B = A + S Ys S^T`, `r = b - Ap - S F(p)`, with
`F(p) = F0 + Ys S^T p`. Each retained coarse level with basis Z must use
`Z^T B Z` and `Z^T r`, evaluated on the actual current pressure, including
boundary couplings and exact duct contributions. No extra unit conversion.

Inspect `DeflateEnclosures`, `DuctsCoarseBegin/Block/Enclosures/End`, and
`DeflateRegionMeans`. Reuse connectivity/aggregate arrays where valid; the
legacy first aggregate block already approximates the coupled operator, but
its later independent enclosure shift omits duct response in the denominator.
The fallback region-mean residual also omits ducts. Do not simply enable either
unchanged alongside the new correction or perform both legacy and native port
adjustments. Nozzle-touched groups and sky/open boundaries need explicit handling.

Compare candidate designs:

- A consistent coupled aggregate solve, including unducted aggregates; refresh
  residual after each correction and record final flow only once.
- A two-level hierarchy with coupled enclosure correction using the same
  operator and fresh residual after aggregate updates, if justified by measured
  finite-iteration convergence. An exact aggregate solve whose basis spans the
  enclosure basis makes an additional enclosure projection redundant in exact
  arithmetic; a limited approximate solve need not. Test, do not assume.
- A conservative hybrid acceleration for unrelated regions only, if coupling
  boundaries and exclusion rules can be proven consistent. Avoid independent
  scalar shifts that ignore cross-block response.

Choose the simplest design that meets the measured numerical gates. Review
fixed-linearization assumptions, topology changes, nozzle/choke interactions,
pressure-buffer ownership, and rollback/flow consistency before implementation.
Keep algorithm changes isolated from packed SOR, adaptive scheduling, broad
caching and physical model changes. Initial legacy fallback is not a general
safety fallback for the original unstable duct case.

## Acceptance and deliverables

Derive matrix/residual identities and verify against independent dense reference
or numerical derivative; test cross-level coupling, multiple networks, open
boundaries, singularity, cap and rollback. Re-run Phase 3 scenarios, especially
mixed maps, large rooms/narrow passages, nozzle/sky/temporal and topology changes.
Show restored nonselected-region convergence compared with the isolated reference
without loss of stability or exact final flow; no-duct dispatch stays unchanged.
Choose numerical tolerances and baselines from Phase 3 before implementation.
Deliver design decision record, isolated code/test commits, and controlled
comparison. Keep Legacy default until final review. Phase 4 entry requires
accepted numerical design and regression results, not merely faster timing.
