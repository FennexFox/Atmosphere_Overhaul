# B05c — nozzle integration plan (0007–0009 bounded trials and handoff)

## Entry and scope

Read 00-master-plan, 01-progress-and-handoff, 02-regression-matrix, 03-decisions-and-backlog, phase B 59–63, and simulation-model 02, 03, 08-nozzle-and-choke, 08-air-movers-and-forcing, 12 and 13. The reviewed B05a/b source is the exact 0005 worktree and 0006 closure patch. Remote branch `feat/phase35-b04-dynamic-topology` was still at `3fb1da7dae330b9ff0dd26cf4d11d516d6ce76d2` when inspected; verify the actual 0006 closure commit/evidence before applying the next implementation patch. Do not reset existing work. 0007 applies this plan only after verifying the exact 0006 closure commit and source tree.

Preserve SOR24, old B04/B05b admission, passive WeightedJacobi support, existing rate law, pins, spread, swept-volume limiter, duct preparation/Record/Finish and independent A eligibility. No production promotion, new physical model, general nonlinear solver, sweep/omega search or Phase D accounting. Real registered jet and transport are already in B05 scope. Actual affine plus nontrivial Native coefficient epoch remains mandatory by B06; a changed nozzle rate alone is not sufficient evidence.

## Evidence and first isolation

Reuse 0001 C v1 controls (40 cycles, SOR24, 200/200 Pa); no repeat of controls. The actual trace reports 13-cell inlet footprint for R12Inlet and R12Zero; R12Outlet is unspread. R12Zero solved rate is exactly zero on all 40 cycles in both controls. Native requested 0.02 in positive arms is a nozzle solver-unit rate, not standard duct Q. CoupledCoarse peak grille flows 12.955/12.969/12.970 Q vs Legacy 1.512/1.494/1.503 Q (Inlet/Outlet/Zero).

Reused audit_b04d_reference.reference on *final* captured rows of R12Zero CoupledCoarse cycles 1/20/40 (archive AO-phase35-b05a-0001-20261208T125536Z-60297b90.zip, run 20261208_220442_441_b5a82f60d3f148e292507a1d1978102f). Rate is zero, so omitted nozzle source is exactly zero within these samples. Direct normalized residual <3e-14 Pa. Results:

| cycle | actual max grille Q | direct max grille Q | max flow error Q | RMS/max pressure error Pa |
|---|---:|---:|---:|---:|
| 1 | 12.970166 | 1.501225 | 11.468941 | 6.428796 / 159.287086 |
| 20 | 2.730524 | .615068 | 2.115456 | 5.485687 / 81.419107 |
| 40 | .706065 | .049448 | .656616 | 2.482588 / 42.083476 |

The maximum flow error is over corresponding ports, not necessarily a difference of maxima in general. These are fixed final represented rows, not full trajectory/physical truth. Do not use the reference unchanged for nonzero nozzle rates.

## Proposed increments

1. First isolate R12Zero. Admit only the exact C v1 zero-request fixture through a new identified test policy; keep both grilles active, no sky or fan, validate actual footprint and zero solved rate. No touched-component coarse group. Preserve independently eligible A groups. Reuse the shared affine transaction, no cloned solver. Use captured rows to test existing port-only block first; if necessary screen the existing bounded additional-cell block for the actual nozzle-touched duct room, not a new basis. Freeze actual reference/trajectory gates before live candidate, then run only R12Zero 40 cycles. A zero rate is not a reason to relax exclusions. This is a pressure-only control, not real jet support.
2. Integrate positive nozzle rates for R12Inlet/Outlet. Audit the existing split and units using `LocalAtmosphereEngine.Nozzles.cs`, `LocalAtmosphereEngine.AirMovers.cs`, pressure operator and source contracts. Old split updates every sweep; face-only diagonal omits alpha/beta, and omega is present in the first pass but not free-pressure recovery. Do not infer equivalence to a fixed conductance or exact fixed point of a full represented linear equation. Prefer a small bounded per-sweep rate/source interface with a single source term seen consistently by fine smoothing, implicit block, coarse residual and final diagnostics. Evaluate existing clipped pressure/head relation and inlet-availability limiter, respecting pins and inlet weights. Derive and verify the precise source conversion and numerical fixed point before implementation. A frozen-rate RHS does not change the matrix; avoid needless factor rebuild, but bind residual/final Record to actual source revision. No double application via old split or thermal/transport source. No terminal rate mutation after final pressure without corresponding consistency check. Independent reference: fixed-rate sparse solves and a bounded scalar rate consistency check for single pump; full residual with signed source plus rate-law defect; label any partial residual. Only if this simple coupling fails with evidence, consider a bounded joint local block including the actual endpoints/footprint, not a general asymmetric solver. Run only the two positive R12 arms after predeclared gates; retain zero regression as required by actual shared changes.
3. Verify a minimal real registered jet. Actual path `CompPairedJet`/registration -> `ApplyJetTransportUnsafe` -> `AddNozzlePump`/spread/pins/SweptPerPa -> `PrepareDuctStepUnsafe` -> `ProjectAndFinalize` -> `ApplyWallLeakage` -> `CompleteJetTransportUnsafe` -> duct completion and main-thread handoffs. Real sealed ends are pinned and later update sealed-room pressure; manufactured R12 endpoints are unpinned. Test an actual supported building and power/direction, observed registration and solved rate, requested volume scaled by rate/request, actual AcceptedVolumes, proper direction and at-most-once queue/consumption. Do not assume every solved unit is transported. Include limited zero/power-off or pinned-end case only if needed to establish this contract, not a broad building matrix. Keep existing accepted-volume limiter and sealed-end update, no new conservation law.
4. Close B05c with rollback and regression: newly owned mutable nozzle Rate (and any added scratch/revision) restored on failure before Record; immutable registration, weights, pins, ambient, scales verified. Include a bounded failure after nozzle update; reuse existing Record fault coverage or test new-state post-Record path if materially changed. No Finish/jet/duct handoff on failed solve. Run affected source-linked tests and targeted sentinel(s) (R11Open/ R05 as warranted by shared changes) before logical commit; existing evidence for unchanged paths retained. Continue to B05d/B06 per master matrix, do not claim physical conservation or generalized production support.

## Gate policy

Before each live candidate fix exact fixture and source/DLL identity, numerical/reference and trajectory thresholds, finite and hard safety envelopes, and explicit pass/HOLD criteria. Use R12Zero and then nonzero independent reference values to establish numerical gates; do not simply inherit B04 omega or Sky/Open thresholds. Existing guard and coefficient-epoch semantics remain authoritative; nonzero rate changes cannot be silently hidden in stale RHS/residual. Record full-field selected 1/20/40 and necessary per-sweep source/rate summary only; no new generic evidence schema unless existing export cannot establish a required fact. Reuse prior tests and source-linked harness; no commit per patch. Each local implementation package includes patch, apply/tests/build/deploy/runtime harness and Downloads evidence archive. No automatic push.

## 0007 — zero-rate admission and existing bounded implicit block

Before live execution, replayed the three final frozen R12Zero row sets with the existing red/black SOR24, current omega map, and two screened independent atmospheric groups (163 and 297 cells). This is a frozen offline hypothesis, not an exact Native replay or new trajectory. Port-only max Q errors 11.692563 / 2.121020 / 0.657714; same existing block with the actual 35-cell roofed inlet enclosure plus the exterior port (36 total) gives 0.000010220 / 0.000000199 / 0.000000036 Q at cycles 1/20/40. Largest expanded RMS/max pressure error 5.126/74.677 Pa; RMS/max normalized residual .009731/.168228 Pa. Do not repeat the known inadequate port-only path live. See package `zero-screen.json` for exact metrics. Actual A eligibility remains independently checked at runtime, not inferred from the simplified replay.

Use explicit `B05_AFFINE=v2-zero`, `RhsOnly` carrier, exact C v1 R12Zero, SOR24 40 cycles 200/200 Pa. Both normal grilles active, no sky/fans, one zero-request/zero-rate unpinned pump with head 100, swept-per-Pa zero and actual 13-cell spread. No pressure source or old nozzle sweep is executed: it would have zero rate and this is not positive-nozzle support. Validate pump state and identity across the transaction; preserve all existing A exclusions. Additional block contains the 34 non-port cells of the actual 35-cell inlet enclosure, in addition to both ordinary active ports; cap 64 unchanged. Existing support checks and store-floor no-op retained; no core solver change. Record actual pump parameters/weights using the existing control serializer. Queue evidence remains duct Finish only; no manufactured jet transport claim.

Predeclared reference limits (RMS/max pressure, RMS/max normalized residual, max port Q error): **6.7 Pa / 165 Pa / .017 Pa / .65 Pa / .1 Q**. The first four are modest nonregression headroom above the old fixed-row baseline maxima (6.429/159.287/.015035/.589511), the final one requires elimination of the observed 11.469 Q defect. Offline expanded screen meets these gates. Trajectory screen: absolute gauge <=800 Pa, max wind <=8 m/s, temperature 17–25 C, grille max <=2 Q. These are scoped trial criteria: controls observed 299.37 Pa, 0.577 m/s, min 19.266 C and 1.503 Q (Legacy), 200 Pa, 6.936 m/s, min 19.690 C and 12.970 Q (CoupledCoarse); margin allows ordinary thermal drift and initial wind but rejects persistent over-flow. Existing 2000 Pa / 20 Q hard intermediate and 6 Q Record limits retained: zero-rate law has no additional pressure source, old observed lagged flow is below intermediate cap, final quality screen is stricter. Do not change gates after candidate without independent cause. Selected final rows 1/20/40, all 40 Record/Finish, exactly 24 sweeps and existing epoch/guard checks. If all structural checks pass, independent sparse reference and trajectory decide PASS/HOLD; completion alone is not approval. No added positive nozzle rate, no actual Jet compatibility, no changing affine coefficient gate closure.

## 0007 reviewed result (2026-12-09)

B05a/b closure commit recorded by the local run: `4a7f277c96857727b9393282d2f8feb6eff4f09d` (`feat: validate affine duct solves across sky and open boundaries`). 0007 archive `AO-phase35-b05c-0007-20261208T221156Z-c6087426.zip`, SHA256 `01d7c88eaddbeebd1e561636ccdf93311871f7f20da4538ea91aca7eb5976b0c`,  Outer files 74/74, inner 102/102, normalized post blobs 31/31 and reported pins 23/23 matched. Managed/Python/build/deploy PASS in submitted logs; checker independently rerun with sparse reference. DLL MVID `703a928f-2296-431e-9312-10ca8144eb50`, SHA256 `6A49B9782B07E50D17BEED7E5A1C9F3630D2FA1C2A34F156E77A6B8983A9B20D`. Actual DLL bytes not submitted. R12Zero 40/40 solves, 3/3 references PASS, maxima 5.125783/74.676659 Pa pressure error, .009730979/.168227859 Pa normalized residual, .000010220 Q error. Gauge max 466.056214 Pa, wind max 6.940188 m/s, temp 17.634453–21.056477 C, grille max 1.501235 Q. Exact zero rate and 13-cell spread, no duct coarse group, two independent A groups throughout. All 40 epochs 1. **Bounded zero-rate PASS**, not positive nozzle or transport approval. No new Zero tuning.

## 0008 — pressure-only positive source trial

**Numerical coupling decision:** use the existing signed nozzle rate convention of `DeflateRegionMeans` (subtract Rate at inlet, add at outlet) and `DiscountPumpEnd` (weighted inlet, outlet opposite sign), not the old split's face-only local diagonal scaling. For a spread inlet, source vector N has -w_i on inlet footprint and +1 at outlet. Current source is a solver-unit rate (not duct Q). On the fixed-point relation of the old clipped law, free difference = loaded difference - rate*(ra+rb); cancelling the local resistance denominator gives q = clamp(Qr - (Qr/H)*(loaded outlet - weighted loaded inlet),0,Qr). This preserves the clipped head/rate law, NOT the legacy finite-sweep split or an exact proof of its combined fixed point. Effective RHS = base RHS + N*q, stored in native float32 per row. Full stencil/implicit block/coarse/terminal residual see the same represented source. Do not call the original nozzle pressure-edge split as well. Scope explicitly excludes pinned ends, positive SweptPerPa, overlapping/multiple pumps and actual building Jet. Existing physical models remain unchanged. This is a numerical coupling correction within B05, not a physical conservation claim.

**Bounded schedule:** initial loaded rate on pressure seed, refresh at existing native choke update boundaries 4,8,12,16,20,23; no new sweeps, no omega change. Use existing 36-cell block (35-cell roofed room plus exterior grille); preserve footprint exclusion and independent A groups. Keep base RHS owned by choke; build effective RHS separately from base, never accumulate old source. Existing epoch tracks exact represented RHS and operator arrays; a rate change alone is not a face/beta change. Rate stays local until terminal; compare final loaded law to rate used by final window, hard reject defect >1e-6 solver-rate units; do not update the rate after final sweep. Commit rate alongside pressure/Record, checkpoint it for rollback. Existing old coupled diagnostics omit nozzle pressure source, explicitly mark them partial; selected new records retain both RHS arrays and all records retain seven rate values and terminal loaded pressures. Use existing candidate reader and sparse reference. Independent reference solves B p0 = base load, B p1 = N and q* = clamp((Qr - g*N^T*p0)/(1+g*N^T*p1),0,Qr), p* = p0 + q*p1. Compare actual represented full residual (including rounded effective RHS), pressure, both grille flows and rate. No independent full-map nonlinear solver or rate parameter search.

Offline screen on 0001's six actual final row sets using 0007 independent A group geometry; `screen-active.py` and `active-screen.json` in package. Frozen represented rows, approximate floating-point replay of existing SOR/block/coarse, no actual energy guard or evolving trajectory proof. Max candidate RMS/max pressure 5.126/74.677 Pa, RMS/max normalized residual .009731/.168228 Pa; max Q error .00001018, max rate-law defect 1.863e-9 solver units. Old control coupled-reference max flow errors 11.631289 Q (Inlet) and 11.293383 Q (Outlet). For new coupling reference, old controls' maxima RMS/max pressure 6.462/161.533 Pa, RMS/max residual .015124/.593524 Pa. Offline result supports one scheduled update strategy; no per-sweep source schedule search. Native guard or terminal rate failure remains HOLD. If source change alone occurs, record RHS epoch, not closure of actual nontrivial coefficient gate.

**Predeclared positive trial gates:** each R12Inlet/Outlet 40 cycles with exact C v1, 200/200 Pa, SOR24, no legacy MatrixTrace. Rate requested binary32 .02, head 100, unpinned, no swept availability, actual 13-cell inlet footprint or unspread reverse direction. Full represented numerical gates RMS/max error 6.7/165 Pa, RMS/max normalized residual .017/.65 Pa, max flow error .1 Q (above actual positive control maxima except targeted flow defect); coupled rate error <=2e-5, terminal rate law <=1e-6. Trajectory gauge <=800 Pa, wind <=8 m/s, temperature 17–25 C, grille max <=2.5 Q (above fixed-row expected ~1.676 Q and prior Legacy ~1.5 Q; rejects original ~13 Q). Hard envelopes unchanged 2000 Pa/20 Q intermediate, 6 Q Record. R12Inlet and R12Outlet only in this increment; reuse Zero evidence for comparison and run affected Zero/Sky/B04 sentinel at closure if shared behavior changed. No live active result yet. No actual jet transport or new rollback fault proof yet. Preserve no production dispatch, legacy default. No commit until positive pressure-only/real transport work reaches logical closure.


## 0008 — reviewed bounded positive pressure-only result

Evidence: `AO-phase35-b05c-0008-20261208T222456Z-ac4d486e.zip`, SHA256
`59eb736df66c7e1c3d088547ed0a889f7e01bc531076e44d988e41d5b6599a4e`.
Outer 79/79, inner 204/204, post blobs 32/32; submitted managed/Python
and RW17 build/deploy PASS. Actual DLL bytes not supplied. DLL SHA256
`1C79988E5D374F94B74CB35C3EB1368842BB0EC4794A1D3AFB3BC00393E30A86`,
MVID `55d8a152-ea6d-47e4-b4b6-2d83f001401d`.

Both R12Inlet/Outlet completed 40/40; independent references (1/20/40)
6/6 PASS after correcting a variable shadow in the reference implementation
(`p0` full-grid pressure must not be overwritten by the compact base solve;
no equation or gate changed). Maximum pressure RMS/max 5.125783/74.676659 Pa,
normalized residual RMS/max .009730979/.168227859 Pa, grille errors
1.015883e-5/1.01717e-5 Q, rate errors 8.3675e-10/4.0277e-9. Trajectory:
Inlet max gauge 474.118774 Pa, wind 6.940188 m/s, temp 17.546030–21.056477 C,
max grille 1.323860 Q; Outlet 473.772491 Pa, 6.940188 m/s, 17.533237–21.056477 C,
1.675997 Q. Both meet unchanged trial gates. 39/40 Inlet and 36/40 Outlet
solves reached epoch >1, both max 7 (123/94 increments). This validates
changing nozzle RHS in the bounded transaction, not a demonstrated live
face/beta change. Do not reopen the manufactured pressure-only trial.

## 0009 — actual registered Jet control (Native NOT RUN)

One new observation arm only, not a new algorithm. Exact C v1 replay,
R12Jet, Legacy SOR24, 40 measured cycles, no warmup, 200/200 Pa, Profile Off,
no MatrixTrace or B05 affine flags. West-facing shipped `AO_Turbojet` at
relative (1,5), body 3x3 replaces only the three existing west wall cells
(2,4..6) and occupies six adjacent exterior cells. Do not edit unrelated
obstructions, roof, duct or room geometry. Ordinary fuel and power API
(500 fuel, 0.001 power fraction), normal CompPairedJet registration; no
manufactured pump or Def mutation. Low output is a deliberate bounded
transport probe, not full-power support. Installed Def geometry is checked.
The outlet field is 3x13 (up to 39 locations); actual surviving source count
must be observed, not assumed. Fail closed on obstructed geometry or no
positive multi-source transport; do not retune automatically.

Source audit: `CompPairedJet`, `AtmosphereMapComponent.AirMovers`,
`LocalAtmosphereEngine.AirMovers`, `JetTransport`, `Buildings_Turbojet.xml`.
Ordinary compressible AirMoverHasReturnPath accepts two nonzero components,
so even a sealed room is normally represented by Solve, not Sealed pinning.
Actual pin flags are observations. Real pumps have swept-per-Pa availability
limits and potentially overlapping inlet footprints. Do not extend the
single-pump 0008 contract by just removing its guard. Next step: bind real
prepared sources, account for shared footprints and availability clipping
using existing rate law, same common affine/Record path, measure actual
accepted transport and verify new-state rollback. Scope and gates must be
based on the control, before candidate run. Non-compressible pin behavior,
full-power/general maps, full mass/heat/gas accounting not approved here.

Use existing fixture topology, dispatch and numerical-window checks. Small
synchronized CSVs record actual registration counts, prepared commands,
per-source elapsed ticks and nominal demand, requested/solved rates, head,
SweptPerPa, pin state, weights, scaled and accepted volumes/water, direction,
path and cleared main-thread transfer list. Require positive accepted volume
in a multi-source cycle, endpoint identity, finite valid rates, volume
scaling and path direction. Cleared list shows handoff, not complete gas
manager consumption. No full conservation verdict or independent full-row
pressure proof for Legacy. Reference shadow regression test retained.

### Cadence debt (owner question after 0007)

0008 both arms configured 6 ticks, start tick 6, end 1015 for 40 cycles.
Configured interval is not actual completed interval. Existing asynchronous
MapComponentTick scheduler skips launch opportunities while a worker owns
state. Profile Off does not isolate diagnostic/serialization/copy cost from
solver cost; no measured causal breakdown. Some forcing uses elapsed game
ticks; others use configured dt, and real Jet demand accumulates elapsed
registration ticks. Matched solve counts do not ensure matched elapsed time
or physical source histories. Record actual elapsed cadence and command ticks
in the real control; do not normalize away actual total transported volumes.
B06 comparison must disclose cadence differences. Phase 4 must profile and
separate diagnostic cost, evaluate actual update cadence/throughput alongside
MSPT, and recover viable runtime cadence before production promotion.

**0011a review / 0012 next:** 0011a real Jet candidate completed 40/40; independent references 3/3 PASS, terminal law PASS; local grille cooling and flow screens FAIL, no owner rejection; numerical coupling retained, physical HOLD. 0012 bounded first-solve real-pump rollback (AfterUpdate/AfterRecord) NOT RUN. Changing actual affine face/beta epoch and matched physical comparison remain OPEN. [Trial contract](65-b05c-real-jet-affine-trial.md). Cadence debt remains open.

**0012a review / 0013 next:** both real-pump first-solve rollback arms PASS. Numerical and thermal/flow dispositions of 0011a unchanged. Selected coefficient/RHS evidence and one nominal R12Inlet control are next, NOT RUN. Actual nontrivial atmospheric epoch still OPEN by B06; no closure or production approval. See [65](65-b05c-real-jet-affine-trial.md).
