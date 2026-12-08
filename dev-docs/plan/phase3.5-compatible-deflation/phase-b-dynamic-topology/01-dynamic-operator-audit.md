# B01 — dynamic operator and topology audit

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: static source audit, 2026-12-07. No solver change, build, deployment,
managed execution or Native execution in this increment. B remains NOT RUN
for integrated Native acceptance. C is closed in its frozen passive scope.

## Source and boundary

Remote branch `feat/phase35-a-atmospheric-correction` observed at
`25d426748a186b31340371a352b255503da33969` (C documentation closure), parent
`62379944e7fe47256dddb215a9cae0973972e43b` (C implementation and tests).
Local worktree/dirty diff could not be read; use actual accumulated local
worktree when applying this record. No new assembly/fixture identity exists.
Keep C proofs and validators unchanged; no original AO_Test/31-cell replay,
no higher live stiffness divisor, no Legacy default change. Existing B/D
and A support gates remain authoritative.

Source locations below are relative to `1.6/Source/AtmosphereOverhaul/` at
that remote revision. Line references identify the reviewed implementation,
not proposed changes.

## Actual update order and ownership

| Stage | Native source / observation | B implication |
| --- | --- | --- |
| Network preparation | `Simulation/LocalAtmosphereEngine.Ducts.cs:20–41`: ensure enclosures, derive grille room resistance, call `PrepareStep`. `DuctNetwork.cs:437–587` clears Prepared/Recorded and prepares response. | Y, F0, port order and topology are step-owned, not persistent across prepare. Even unchanged connectivity can have a new response. |
| Pressure setup | `Simulation/LocalAtmosphereEngine.Compressible.cs:197–224`: apply vent conductance, BeginChoke, setup alpha/beta/pn/rhs, ApplySkyChoke, copy pn into pressure, zero boundary, DuctsBeginSolve. | Snapshot actual represented coefficients after setup; initial exact flows must match that pressure. |
| Dispatch | `Compressible.cs:226–234`; `CoupledDucts.cs:208–233` (engine file prefix implicit): legacy if no active duct coupling, C guarded path only under measurement-owned flag; ordinary coupled path unchanged. | Separate B opt-in from C replay and ordinary paths; no default promotion. |
| Legacy nonlinear update | `Compressible.cs:273–326`: after completed sweep/nozzle/duct action, UpdateChoke at existing cadence or final sweep when enclosure deflation is enabled; packed rows repacked if changed; then deflation and recording. | Preserve schedule as comparison, not proof of correctness. Verify final version consistency, especially final update without subsequent smoothing. Adaptive/packed optimization is deferred. |
| Ordinary coupled path | `Simulation/LocalAtmosphereEngine.CoupledDucts.cs:231–297`: fixed unpacked sweep, legacy nozzle edge step, relaxed Fs, optional coarse, exact final flow; explicitly no iterative choke. | Do not merely add UpdateChoke to lagged path and call it C-derived. B starts from guarded implicit coupling. |
| C fixed operator | `Simulation/GuardedPortBlock.cs:259–385`: validates rows, ports, zero F0, symmetry/PSD, builds port factor and optional coarse once, clones pressure, runs fixed sweeps, certifies actual stored block energy and observes exact flows. | One factor and coarse assembly are valid only for that frozen represented operator. Do not mutate arrays behind the core. |
| C native transaction | `Simulation/LocalAtmosphereEngine.GuardedPortBlock.cs:142–174,202–265`: passive fixture only, no sky/nozzle/running fan, open floor ports, single network; restores pressure/flow/recorded port buffers on fault. | Existing rollback is only sufficient for its existing mutation set. B cannot just remove fixture guards. |
| Final pressure and transport | `Compressible.cs:235–242`: diagnostics, UpdateVentConductance, RecordChokedJets; `Simulation/LocalAtmosphereEngine.cs:1115–1188`: pressure gradient, StoreCompressiblePressure, EndChoke. `DuctNetwork.cs:777–844`: Record stores Fs and port pressure; FinishStep consumes them, updates throttle/history/flows for subsequent steps. | Distinguish solve-end equation, pressure storage, transport and next-step response. Record exactly once at final accepted pressure/operator; no transport of rejected scratch. |

## Dynamic coefficients and support

`LocalAtmosphereEngine.Choke.cs:23–50,70–168,290–295`:

- BeginChoke saves base face arrays and applies retained choke multipliers;
  ApplySkyChoke saves base beta and applies sky multipliers. EndChoke restores
  base faces; beta is solve workspace. This is not a topology version.
- UpdateChoke changes face X/Z and adjacent RHS with signed `df*ubar/h`;
  sky choke changes beta. A face update can alter the represented float32
  diagonal, off-diagonals and RHS simultaneously. Reassemble both port block
  and projected matrix on the new represented diagonal; recompute exact
  residual against new RHS and current pressure. F0/Y need not change merely
  because a face changed, but the prepared response identity must be checked.
- Audit finding to test, not yet a demonstrated Native defect:
  EnsureChokeCandidates resets choke factors and chokeAny when enclosure
  stamp changes. It does not itself restore already scaled face arrays or
  beta/RHS. If old multipliers were applied in BeginChoke before this reset,
  the subsequent UpdateChoke may assume a different old multiplier than the
  represented face/beta. In particular `next == old` can skip a write.
  Instrument this ordering and reproduce on a manufactured transition before
  changing it; do not attribute historical R05 transients to it yet.
- Track coefficient epoch by actual represented state, not merely returned
  maximum relative change or topology stamp. A reset with no reported change
  is a required negative test. The fixed-epoch energy inequality compares
  only states evaluated with the same A,Y,F0,b; do not assert monotone energy
  across coefficient/RHS changes.
- Existing coarse builder (`LocalAtmosphereEngine.CoupledCoarse.cs:98–205`)
  rebuilds per call, excludes map-edge-connected components and every nozzle
  touched component including inlet spread and zero-rate pumps. Sky beta is
  represented, not a blanket exclusion. Keep these support rules and A gates;
  revalidate membership on topology/footprint changes. No eligible coarse
  group must remain a valid base-coupled solve, not a legacy fallback.
- `LocalAtmosphereEngine.AirMovers.cs:360–456` tracks air connectivity stamp;
  `LocalAtmosphereEngine.Nozzles.cs:101–158` caches inlet footprints against
  that stamp. Air connectivity, duct component/port mapping and numeric row
  identity are separate lifetimes. R05, R06/R07, R08 exercise distinct changes.
  Start by rebuilding rather than adding a cross-step factor/support cache.

## Nozzles and affine response

`LocalAtmosphereEngine.Nozzles.cs:36–97` uses a separate edge update with
face-only diagonal, requested/head rate clamp, optional inlet mass cap,
weighted inlet pressure and sum(w^2/d) spread resistance. Pin endpoints have
zero resistance. The first pass uses omega for old-rate injection whereas
subsequent free-pressure reconstruction uses unrelaxed resistance; do not
assume this is an exact Newton/Schur step of the represented compressible
operator. Do not silently change inherited nozzle physics or the denominator.
At fixed active branch and unpinned endpoints, signed source footprint is
`-w` at inlet and `+1` at outlet; pressure rate derivative must include branch
(clamped/linear/mass-capped) and pinned-end treatment. At a branch switch,
record the branch, compare one-sided references; no global smooth derivative
claim. Zero requested or achieved rate is not permission to select support.
Avoid overlapping nozzle coarse updates until the response is accounted for.

`RimWorld/AtmosphereMapComponent.AirMovers.cs:387–455,467–498` prepares
requested volumes, density scaling, demand/path caps, pump Requested =
Volumes/(dt*acceleration), and adds momentum using requested volume before
pressure acceptance. Sealed-end source pattern uses previous accepted
fraction. Completion multiplies volume/water by Rate/Requested and speed by
sqrt(fraction), then JetTransport.Advance produces AcceptedVolumes; updates
sealed rooms and queues gas transfer. Thus compare all three volumes:
prepared requested, pressure-selected (= Rate*dt*acceleration subject to
represented rounding/clamp), and transport-accepted. Record momentum and
prior-step sealed-end approximations separately. R12 manufactured pressure
edge cases do not establish actual building jet transport.

`DuctNetwork.cs:752–781,787–844`: EvaluateFlows is observational into supplied
output; exact per-prepared-network F=F0+Ys*p_port in native order, inactive
component flow zero; FinishStep uses FRecorded/FPerQ for open grilles and
computes separate sky/chain flow. A finite nonzero F0 does not alter the
linear Hessian, but does alter affine residual, energy gradient and exact
recording. C explicitly rejects F0 != 0. A B extension must certify the actual
represented combined operator (including duplicates and nonpassive/asymmetric
response rejection), test affine offset independently and respect closed
port behavior, not delete the F0 guard globally. Network preparation and
transport remain distinct ownership boundaries.

## Next bounded increment (proposal; not executed)

1. Add a B-specific observation/epoch contract and source-linked manufactured
   tests before live candidate changes. Capture pressure, face X/Z, alpha,
   beta, pn, rhs, omega, port identity/open state, Y/F0, nozzle footprint/rate
   branch and support identity; record before/after represented coefficients
   at scheduled updates. Independently rebuild B_PP, Z^T B Z, b-Ap-SF(p)
   (plus scoped nozzle terms where justified) from captured data. No changed
   operator may use an old factor, stale projected matrix or stale residual.
2. First isolate a single coefficient transition with passive ports and no
   nozzle: unchanged epoch control, face+RHS, sky-beta, reset-on-stamp, final
   update. Test rejection/rollback at update, solve and record boundaries;
   restore any additional state owned by the B transaction (faces, beta,
   rhs, choke factors/base/flags/candidate stamps if touched, pump rates if
   touched, pressure buffers and exact working/recorded flows). Do not assume
   C's snapshot covers these. If an update is observational only, verify it
   makes no native writes. Preserve global lifecycle cleanup and abort on
   unsupported state; never fall back to unstable legacy duct coupling.
3. Then test inter-step topology transitions and nonzero affine response:
   R05 door, R06/R07 grille, R08 disconnect/reconnect (fan stopped baseline),
   separate open edge and sky (R11Open/R11Sky), then inlet/outlet/zero nozzle
   and real jet acceptance. Include duplicate ports and multiple independent
   networks in reference coverage, preserve A support checks. Do not batch
   unreviewed high-load runs. R08 running fan/longer controls are not a PASS.
4. Repeat generalized R01–R04 and B v3 defect control at matched settings.
   Retain R09 no-active-duct unchanged dispatch, R10 nonselected convergence,
   R13/R14 historical dispositions for full B/D review; no new C requirement.

Before candidate runtime runs, freeze scenario-specific numerical tolerances
from matched pre-change archives and an independent reference; the first B
increment is instrumentation/reference construction, not a tolerance change.
Existing evidence to anchor that work:

- Phase 3 `02-basic-duct-controls.md`: R01-style 200/4000 Pa, 100 cycles;
  B v4 R05–R08 40 cycles/120 corrections. R05 peak wind L/C about 0.398/2.663
  m/s, minimum temperature 16.76/11.83 C; physical transient unresolved.
- Phase 3 `03-advanced-scenarios.md`: 40-cycle, 24-sweep, C v1 controls;
  peak recorded flow L/C (std m3/s) R11Sky 1.341/1.340, R11Open 0.885/4.535,
  R12Inlet 1.512/12.955, R12Outlet 1.494/12.969, R12Zero 1.503/12.970.
  R12Zero final 0.0745/0.740. Exclusion success is not physical convergence.
  R10 nonselected residual/proxy drift remains historical evidence.
- Use matching binary, fixture SHA, solver path/sweeps, dt, acceleration, events,
  elapsed ticks and instrumentation. Record pre/open/after and reconvergence;
  compare intermediate vs recorded/accepted transport flow separately.
  Historical Legacy measurements are comparisons, not truth or acceptance
  ceilings. C's R14 bounds are case-specific, not transferable to B.
- Preserve historical failures and NOT RUN, use existing manifest checks,
  retain ZIP/log outside repository; no automatic commit. At a logical
  validation boundary propose separate code/test and evidence/doc commits,
  exclude generated bin/obj, and record actual HEAD/diff/DLL/fixture identity.
