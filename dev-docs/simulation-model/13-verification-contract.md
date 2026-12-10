# Numerical and physical verification specification

> Historical implementation delta (2026-12-08, B04 closure): The original schema/tier proposal remains historical. B03b has separate bounded binary evidence and B04 has selected full-row references, exact Record/Finish queue and post-setup rollback evidence. Neither is a completed general stage-budget sidecar. Actual changing affine epochs, excluded boundary cases and physical accounting remain open. See [B04 closure / B05 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) and [current gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md).

Status: **Proposed** Phase 3.5 contract, not implemented native telemetry.
The static model study is closed for the bounded duct solver scope.
This contract deliberately does not declare all underlying physics correct.

## 1. Evidence tiers

| Tier | Evidence | Scope |
| --- | --- | --- |
| E0 | algebraic derivation / deterministic manufactured arrays | specified frozen mathematical model only |
| E1 | source-linked native unit test | actual implementation of an operator and support selection |
| E2 | isolated frozen-system capture / independent solve | actual native coefficients, actual iterate |
| E3 | controlled runtime trajectory / stage budget | complete measured conditions, not unrestricted gameplay |
| E4 | repeated matched profiling | costs, not numerical correctness |

Keep PASS, FAIL, BLOCKED, NOT RUN and NOT APPLICABLE explicit per gate.
Missing or truncated evidence is BLOCKED, never zero. Native numerical
diagnostics must be off in E4. Phase 3's R14-C remains FAIL.

## 2. Reuse existing evidence contracts

The current [observation sidecar](../simulation-validation/observation-contract.md)
(`ao.simulation-observation.v1`) records completed temporal/global operations,
sequence, tick, membership fingerprint and sampled extrema. It does not
record full pressure coefficients or conservation inventories.
The current `ao.coarse-matrix-trace.v1` captures port F0/Y, projection
pressure units, exact/working/recorded flows, ZtAZ/ZtSYSZ/C, correction
outcomes and regional diagnostics, bounded to 40 solves, 120 corrections
and 64 ports. It is not a full-cell operator export.

Sources:
[trace envelope and limits](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.MatrixTrace.cs#L14-L55),
[coarse trace](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.MatrixTrace.cs#L127-L224),
[final solve trace](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.MatrixTrace.cs#L253-L359).

Do not mutate v1 meanings, overload raw pressure with Pa or encode an
unobserved quantity as 0. Extend the existing validation architecture
with an optional versioned frozen-operator sidecar and stage-budget
sidecar. Proposed names below are not existing schemas. Bind both to
run.json, launcher and evidence export using exact run ID, revision,
assembly MVID/hash, fixture/save hash and map ID. Retain the existing
R13 and matrix trace validators.

## 3. Proposed frozen-operator sidecar v1

Schema name proposal: `ao.frozen-pressure-system.v1`.

One capture at a declared solve or correction stage, on small isolated
fixtures only. Start with 1–4 solves, max 4096 captured free cells,
64 ports and explicit byte cap 16 MiB/run. Reject over-limit capture
with a reason; never silently truncate. If a chosen region is captured
rather than the whole map, include every crossing face and its fixed
neighbor pressure; label as conditional restricted reference, not a
full-map solve. For Phase 3.5-A use an isolated complete component.
R10 is suitable if actual membership is verified; the ordinary map
may have far more active cells than the fixture. Do not remove coupling
to an uncaptured free neighbor and call the result a full reference.

Envelope: schema/version, run identity, solveId, parent operationId,
stage, sweep, actual simulated start/end ticks, actual dt, a, h, pressure
mode, dispatch, iteration budget, geometry and coefficient version,
float precision, reference Pamb/Pref/Pstd/c and FPerQ/PaPerUnit,
counts, explicit validity/overflow and checksum.

Payload:
- row-major native map indices, fixed/free classification; original
  mask, roof, current face weights and boundary neighbor indices/values.
  Capture actual effective row weights and diagonal, not a reconstructed
  nominal mask; distinguish pre- and post-choke coefficient versions.
- raw atmospheric rhs, pn, alpha, beta, diagonal d, p_before/p_after;
  base b=rhs+alpha*pn (include any fixed-boundary contribution exactly
  once according to the exported representation).
- full prepared port membership including duplicates, F0, Y in solver
  units, working/recorded F, actual port pressure and recorded pressure.
  Outside support ports must be captured if they contribute to the
  restricted RHS. Frozen source and coefficients must refer to one version.
- actual aggregate and enclosure cell lists and coupled-coarse group
  membership, selected supports/reasons, nozzle inlet/outlet/spread
  footprint and rates, initial/dynamic choke state, sky coefficients.
- before/after numerical states at each selected correction; nozzles or
  coefficient changes invalidate a duct-only reference unless accounted.

Use finite JSON numbers with round-trip precision (float G9/double G17
or lossless equivalent). Array lengths, unique indices, canonical order,
shape, symmetry assumptions and matching hashes are checked before
solving. Store native raw arrays, not only producer-computed residuals.
Export with existing RunIds/manifest SHA-256 and include capture
configuration and validator result as separate evidence.

## 4. Independent reference and metrics

For the frozen, nozzle-free case:

    A = L_w + diag(alpha+beta)
    B = A + S Y S^T
    g = b - S F0
    r = g - B p

Fix exported boundary values in g if eliminated from B. Never apply
FPerQ or PaPerUnit to Y twice. Independently assemble B from raw row
coefficients and port lists; sum duplicate ports. Verify symmetry and
positive definiteness only where the stated assumptions hold.
Use float64 dense solve for small manufactured/isolated systems;
for larger systems use independently assembled sparse direct or converged
iterative reference, with independently checked backward error. If the
reference is ill-conditioned, report conditioning and residual bounds;
do not mistake small backward error for small pressure error.

Metrics:
- per-cell r, RMS and max |r|, signed regional sum and normalized signed
  residual, full error vs reference in pressure units and Pa;
- projected r on aggregate/enclosure/duct bases; do not combine incomparable
  basis norms as if they are full-cell residuals;
- energy error `0.5*(p-p_ref)^T B (p-p_ref)` and actual correction energy
  change `-delta^T r + 0.5*delta^T B delta` for frozen SPD systems;
- exact affine F, intermediate lagged F, recorded final pressure/flow
  agreement, peak intermediate magnitude and final transported flow;
- actual post-storage gauge/absolute pressure, clipping, thermal/source
  consumed and pending ledgers; physical proxy only under declared support.

## 5. Predeclared numerical gates (proposed)

These are initial engineering acceptance rules, not inferred upstream
physical tolerances. Fix them before candidate execution. If a baseline
fails or capture conditioning invalidates a rule, report that and revise
the protocol explicitly before testing the candidate. Do not tune gates
to make a candidate pass.

For each row define scale `q_i=|g_i|+sum_j |B_ij*p_j|`; let
`q_floor=1e-12*max(1,max_i q_i)` in solver equation units and
`q_i*=max(q_i,q_floor)`. Epsilon32 = 2^-23, epsilon64 = 2^-52.

| Gate | Rule |
| --- | --- |
| Reference backward error | max_i |r_ref_i|/q_i*(p_ref) <= 1e-12 on well-conditioned manufactured float64 systems |
| Algebra E0 | normalized signed balance and projected solves <= 1e-12 on well-conditioned arrays; use condition-scaled error check for pressure |
| Native isolated enclosure constant mode | abs(sum_E r_after) <= 64*epsilon32*sum_E q_i*(p_after), plus measured float-application bound if larger and independently computed |
| Actual correction energy | deltaE <= 64*epsilon64*max(1,abs(delta^T r),abs(delta^T B delta)) when evaluated in float64 using actual applied delta; reject material ascent; report rounding-only corrections |
| Support isolation | outside-support pressure bitwise unchanged by isolated correction; all duct-port pressures and working/recorded flows unchanged by that correction |
| Flow recording | retain Phase 3 exact affine-flow gap <= 1e-12 solver units and recorded projection pressure gap <= 1e-6 solver units for experimental paths, not a transport guarantee |
| Intermediate finite state | all captured states finite; no error, overflow, unexpected clamp, rollback or dropped event for nominal A cases |
| Native reference improvement | on same frozen input and equal sweeps, candidate reduces material R10 signed error and energy error relative to current CoupledCoarse; candidate energy error no greater than Legacy on isolated E plus independently evaluated roundoff bound |
| Dispatch | inactive ducts use unchanged Legacy path and counts; RhsOnly remains unchanged |
| Runtime | rerun matched scenarios and preserve existing Phase 3 bounded gates; do not require full-domain ideal-gas exact conservation |

The signed tolerance is an absolute, scale-aware sum, not a universal Pa
or RMS threshold. A constant-mode correction need not monotonically
reduce Euclidean residual norm. Report RMS and max residual independently;
if energy improves but local residual materially worsens, investigate
before promoting the candidate. For exact same frozen systems compare
reference errors rather than pressure endpoints from divergent nonlinear
trajectories. Native calibration is still NOT RUN.

## 6. Proposed stage-budget sidecar v1

`ao.stage-budget.v1` (proposed). Use run-local operation IDs and parent
IDs, sequence, stage/path, actual tick interval, geometry/support hash,
units and pressure representation. Record before and after raw inventories,
applied source/sink/exchange, pending before/after, clipping and explicit
unaccounted terms, with null + reason for unavailable measures. Distinguish
observed quantities from independently computed proxies and inferred terms.

Minimal A capture: Pamb, Pref, absolute/gauge/projection pressure, K/C
temperature, thermalExpansion before consumption, thermalStep consumed,
sourceVolumeByComponent, divergence, beta, wall leakage queue and
post-store pressure clamp. Freeze climate for manufactured tests.
For a closed fixed set with no external faces or ports/nozzles and uniform
alpha, the signed pressure balance in chapter 02 is an independent
identity. Record any actual nonzero external term instead of assuming
that a Legacy enclosure label means physical impermeability.

Later D capture: explicit water phase exchange, outdoor/ground/wall
reservoir terms, oxygen rounding, actual duct/jet/mover and registered gas
transfers, time-integrated accepted volumes, remaining queues, ambient
reference changes and post-projection forcings. Use initial/final
membership and operation-specific ledger scope. Do not derive joules from
temperature sums without a validated heat-capacity convention.

## 7. Execution and release gates

1. Land instrumentation/validator alone and verify disabled path unchanged.
2. Capture the frozen baseline with original Legacy, RhsOnly and
   CoupledCoarse (at identical settings and manufactured input); test
   malformed/missing/nonfinite/duplicate-index/overflow cases.
3. Implement A against the frozen E1/E2 checks. Run controlled E3 and keep
   comparison artifacts. If matched time is unavailable, report the
   limitation and do not infer physical equivalence.
4. C and B have separate feature flags/design decisions. D reruns full
   planned matrix and stage budgets. Phase 4 uses timing-only captures
   matched to the preserved Phase 3 baseline; no default switch before
   compatibility/release review.

No live instrumentation, native implementation or runtime validation is
claimed by this document. E0 checks are provided with the design. E1–E3
baseline establishment is the first implementation increment, not a
completed prerequisite.
