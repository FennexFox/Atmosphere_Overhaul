# Phase 3.5-A — restore isolated nonducted convergence acceleration

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Status: proposed implementation specification, ready for baseline
instrumentation first. No production code is changed by this increment.
Source baseline `ad440484a65bb01577c8d0015dbc2543251298dd`; compare original Phase 3 solvers unchanged.

## 1. Scope and decision

R10 shows loss of collective pressure response in a nonducted component
when active duct coupling elsewhere selects the experimental path.
Restore atmospheric aggregate/enclosure corrections **only on complete,
isolated, nonducted atmospheric components** in the first increment.
Do not change the governing equation, source scaling, duct impedance,
choke algorithm, defaults, pressure sweep count, or time step.
The proposed candidate is an explicit opt-in variant of CoupledCoarse
or diagnostic switch scoped to that mode; retain RhsOnly and original
CoupledCoarse for A/B reference. Follow repository conventions for the
switch after inspecting current branch; no new public default.

## 2. Support selection (fail closed)

`EnsureEnclosures` uses roofed air plus selected unroofed hole cells.
`BuildAggregates` splits passage cells. Neither an enclosure ID nor the
air-mover component ID alone proves isolation. Build membership from
actual current operator faces after vent/choke preparation.
For each complete Legacy enclosure E:
- every member is an interior active free cell, roofed for the first
  closed-case implementation, alpha positive and uniform, beta zero;
- every positive effective atmospheric face from E stays inside E,
  and all physical open faces are checked conservatively; no map-edge
  or sky path, no crossing fixed values, no nozzle endpoint/spread
  footprint, no duct grille cell (including closed grilles initially);
- E is disjoint from every active coupled coarse group and contains
  entire aggregate cell lists, no partial aggregate or overlapping E;
- verify the actual row assembly and symmetry of internal weights;
  unexpected geometry/coefficients skip with reason (not "converged").

Excluding all grille cells is intentionally stricter than necessary:
closed ports or algebraic null response may be supported later after
proof. "Excluded from coupled basis" does not mean nonducted.
Do not rely solely on cached topology stamp: current effective weights,
port state and nozzle footprint can change without the same membership
change. Recompute classification each solve initially; any later caching
must be keyed by actual coefficient/topology versions. If active
coefficient changes during a solve, invalidate or rebuild support.

Source:
[Legacy enclosure classification](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L18-L105),
[aggregate partition](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L123-L216),
[Legacy correction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L223-L353),
[coupled basis](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledCoarse.cs#L39-L195).

## 3. Mathematical correction

Let E be eligible, R the indicator matrix of its disjoint aggregate
partition and z=1_E. With frozen A and no coupling outside E:

    r = b - A p
    C_A = R^T A R
    g_A = R^T r

C_A is SPD under the eligibility assumptions. Use the existing atmospheric
aggregate structure and 24 coarse Gauss-Seidel sweeps as an initial
candidate, starting shifts at zero; one aggregate can use the direct
constant-mode path. Do not call the global Legacy DeflateEnclosures
routine, which mutates duct coarse state and performs a separate enclosure
update. Refactor or implement a pure restricted atmospheric helper, with
unit tests ensuring equivalent assembly.

    d_A = R * approximate_solve(C_A,g_A)
    p1 = p + d_A
    r1 = b - A p1
    d_E = sum_E(r1) / sum_E(alpha)
    p2 = p1 + z*d_E

Recompute r1 from actual applied pressure, not the original residual or
a stale lagged-flow RHS. Internal face terms cancel in the signed sum.
For a constant z, Az=alpha*z, so the second correction annihilates the
remaining signed residual in exact arithmetic. The two nested bases are
not independent; solving a single concatenated [R,z] system is singular
because z=R*1. Sequential corrections avoid that dependency.
Apply the actual float pressure update only after finite, shift and
energy checks. Evaluate frozen energy change from actual rounded delta;
do not promise monotonic Euclidean residual or physical state conservation.

For A SPD, exact coordinate Gauss-Seidel updates on C_A decrease the
coarse quadratic objective from a zero initial shift; a final exact
constant-mode correction also decreases energy. An implementation using
float, clipping, or changed coefficients needs separate acceptance.
Use existing coarse shift safety cap (20,000 Pa in Phase 3 evidence
convention) as a ceiling, not a physically validated bound. Reject the
entire unsafe proposal without partial writes; record proposed/actual
shift, reason and residual. Do not suppress the original experimental
error path or silently fall back to Legacy duct deflation.

## 4. Integration sequence

Inside SolveCoupledCompressibleIterations, after a completed full sweep
and existing nozzle/flow updates, at the original CoupledCoarse cadence
(8 completed sweeps and final partial group), run the restricted
atmospheric correction at an explicitly documented stage. With supports
strictly disjoint and no crossing operator terms, the two corrections
commute for frozen coefficients. Prefer atmospheric correction first,
then unchanged coupled correction; verify both orders in E0.
Do not affect RhsOnly, Legacy, inactive duct dispatch, or noncompressible
path. Respect UseEnclosureDeflation for the new atmospheric portion;
record disabled explicitly. Do not change the existing coupled
correction toggle semantics without separate review.

No new flow evaluation is required for the isolated correction itself
because all port pressures and the frozen response are unchanged. Keep
existing exact final refresh before DuctsEndSolve. Retain original
pressure storage, thermal ledger and transport ordering.
Profile new work separately in later E4, not in correctness windows.

Source: [coupled sweep schedule](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledDucts.cs#L125-L223).

## 5. Verification matrix

| ID | Input | Required observations / gate |
| --- | --- | --- |
| A00 | same native frozen input, independent reference | reconstruct A/b/alpha/pn, verify reference backward error |
| A01 | single isolated room; uniform known heating and cooling, zero net boundary | signed pressure/source identity, reference energy and pressure response |
| A02 | multiple aggregates connected by passage, zero and nonzero source | exact sum correction, reduced energy, residual distribution |
| A03 | same map, separate active duct room | eligible isolated E improves; outside/ports unchanged per correction |
| A04 | duplicate port, closed port, nozzle inlet/outlet/spread including zero rate | ineligible complete component; skip reason |
| A05 | open door joining E to duct/open region; close and reopen | reclassify at actual topology/coefficient version, no stale support |
| A06 | sky beta, edge faces, nonuniform alpha / malformed input | skip first-scope unsupported region |
| A07 | active original multi-aggregate duct reproducer (B fixture) | original coupled residual/flow safeguards; no Legacy global deflation |
| A08 | R09 inactive, R10 active C, RhsOnly control | unchanged inactive/negative control; R10 convergence gate |
| A09 | R14-A/B Jacobi 23 sweeps | correct final partial cadence; no introduced dispatch change |
| A10 | matched 40-cycle, then 500-cycle closed controls with frozen/logged climate | actual elapsed time, source, pressure and scoped proxy; no new runaway |

E0 deterministic arrays come with this increment. E1 source-linked unit
tests should check actual membership, masks, repeated IDs and float
application, not a separately rewritten predicate alone. E2 use
[verification contract](../../../../simulation-model/13-verification-contract.md). Baseline instrumentation and tests are
the next commit; only then implement candidate. Existing B fixture is
not interchangeable with the historical R01 reproducer; retain limits
stated in Phase 3. No R14-C escalation in A. R11Open/R12 remain open
for B/C; preserve previous evidence, do not mark PASS based on A.

## 6. Exit and rollback

All A required gates pass on fixed inputs and nominal isolated runtime
cases; independent validator and raw evidence are available. Match elapsed
time and source inputs or explicitly label trajectory comparison as
non-matched. Require no material regression in the preexisting duct
reproducer and preserve original dispatch. Numerical performance is
reported, not optimized in A. If support or correction fails, leave
the original experimental step unchanged and emit a bounded outcome.
Repeated safety skips in a required case are a failed gate, not success.
Keep Legacy default and record implementation changes in model reference.
