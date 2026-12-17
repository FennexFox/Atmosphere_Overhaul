# Phase 3.5-C — bounded historical R14-C repeat

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Status: initial divisor 1 control FAIL; divisor 128 NOT RUN. See observed
result and diagnostic follow-up below. Nominal C and injected rollback records are retained in
[25](../design/25-guarded-implicit-port-candidate.md). This is the existing C
gate, not a new optimization stage. The [historical R14-C record](../../../phase3-runtime-regression/04-stiff-port.md)
remains FAIL at divisor 128 until new evidence is accepted.

## Fixed protocol and limits (before candidate observations)

- Historical B v4 prepared save SHA256
  `989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD` only.
  Four open floor grilles, one connected passive duct component, stopped fan,
  no sky duct ports/nozzles, default stationary topology, 1 Pa duct and lobe
  seeds, Jacobi23, one measured cycle, zero warmup, Profile Off. Use RhsOnly
  + GuardedPortBlock, no coarse corrections or conflicting probes. No faults
  injected in these two arms. Control divisor 1 first; only after validator
  success permit divisor 128. No live trial above 128, no retry with relaxed
  limits. If the old save is missing, matched repeat is BLOCKED.
- Actual stiffness `max(Y_gg / d_cell)` must match historical 0.0445005
  (divisor 1) / 5.696066 (128), within 1% relative to the sampled historical
  values. The historical port diagonal rounds alpha+beta together; the
  guarded solver uses the native sweep's ordered float32 sum. The margin
  is for these coefficient/rounding conventions, not a convergence tolerance.
- Initial/intermediate maximum absolute gauge pressure **16 Pa**; exact affine
  standard-volume flow magnitude **32 m3/s** at initialization, after each
  nonport Jacobi pass and after each port block. These are conservative stop
  ceilings chosen before testing: the prior 128 Legacy sampled peak was
  4.58137 m3/s, and the 1-control peak 0.15135 m3/s (128-fold linear scaling
  would be about 19.37, not a guaranteed actual peak). Prior CoupledCoarse
  had 5476.72624 m3/s sampled peak and 381.13440 Pa final regional pressure.
  The cap is not a physical or gameplay safety limit. Any actual exceedance
  rejects the solve; no rejected scratch state may be committed to transport.
- Before recording: full field absolute gauge pressure <= 5 Pa, maximum
  exact port flow <= 0.05 m3/s, finite diagonal-scaled full interior row
  residual RMS nonincrease from the initial value. The RMS is computed from
  `abs((b - Ap - SF(p))/d)*paPerUnit`, not a physical pressure-error or mass
  metric. Max and row count are reported. Final regional pressure <= 5 Pa,
  measured final regional wind <= 0.2 m/s, final port flow <= 0.05 m3/s in
  trajectory evidence. These margins are deliberately above the historical
  128 Legacy observations 1.79222 Pa, 0.03160 m/s and 0.00266 m3/s, but far
  below the historical failed run. The wind check is post-cycle and is not
  an intra-solve wind safety guarantee. A post-cycle failure is FAIL, not a
  rollback success. All existing ordinary fixture/flow gates still apply.

## Numerical and transaction scope

Extend the same guarded detached port block to four grilles, grouped by
unique atmospheric cell. Preserve original C exact passive response guard.
For B only, require exactly symmetric Y, nonnegative diagonal and nonpositive
cross terms, zero affine forcing, and certify strict positive combined
represented row storage using an outward interval for `d - sum(faces) +
sum(Y rows at cell)`; with symmetric nonpositive cross-cell terms this proves
positive definiteness for the represented active operator. This permits a
negative rounding-sized row sum of Y only when the **actual combined**
operator is certified. No averaging of Y or tolerance admitting negative
combined storage. Existing Cholesky pivot/conditioning and actual float32
energy guard remain mandatory. Reject unsupported coefficient asymmetry or
forcing rather than silently change the original operator.

The independent validator uses exact rational elimination for the four-port
principal block, actual rounded energy, affine consistency, final recording,
measured stiffness and configured limits; all four port rows and each of 23
frames are required. The full-grid envelope and residual maxima are native
observations, not an independently replayed full-map pressure solve. The
existing ordinary inspector validates region/port membership, time, topology,
fan and vent state. No exact full-map reference or physical conservation claim.
An abort is not a converged result. Preserve its reason and Player.log where
available. Graceful cleanup only for the owned, handshake-verified terminal
window; do not force-kill on failed evidence validation.

## Run

After committing and refreshing the 1.7 build/deploy manifest to the new HEAD,
run `Tests/RuntimeRegression/RunGuardedR14C.ps1`. The wrapper finds the exact
historical prepared fixture (or accepts `-FixtureBase`), gates 128 on successful
control validation, retains both run IDs, and exports the available records to
Downloads. It stops on the original error rather than masking it with export
failure. If a client remains open, close it manually before exporting the
listed run IDs. Inspect both records; passing this repeat still does not close
all C gates (original reproducer and reference/integration dispositions remain).

## First control result and rejection-evidence follow-up (2026-12-07)

`AO-phase35c-guarded-r14c.zip`: 23/23 listed files match sizes and SHA256.
Run `20261207_165501_564_d53beb5140bc45f2917cf62ec48c8622`, clean revision
`78ebc91f9da84d997006ca5f74ebbb59d6287fb7`, MVID
`807d4e1e-6327-4fb2-98e4-cabfa58bc3a1`, DLL SHA256
`DAB8C09A74C66BE6754FAE7AE52B1E8977F4293C5123CCCFDD5B5CA96C601207`.
Historical save hash and fixed request match; divisor 1 only. The original
normal completion validator failed (as intended for an unexpected abort).
Native reason: `InvalidOperationException: GuardedPortBlock: R14-C final pressure/flow envelope`.
The source reaches this condition only after all detached sweeps and the
stiffness match succeed. The terminal residual check had not yet executed.
The evidence reports `commitStarted=false`, `restored=true`, `recorded=false`,
`recordedBeforeRollback=false`, `injected=false`, zero completed/recorded
solves, one failed solve and zero completed cycles. CSVs have cycle zero only.
This is a **failed normal control**, not a successful fault test or a proof
of full-map stability. The reported restore is native self-verification, not
an independent full-field snapshot comparison. Player.log was unavailable.
The wrapper stopped before divisor 128 and exported the evidence.

The original rejection summary omitted the measured final pressure and flow,
so the failing conjunct(s) cannot be determined from this archive. The
follow-up preserves the original gates and adds a bounded `rejectedScratch`
object only when a complete detached solve reaches a failing final gate.
It contains the signed maximum-pressure location, actual pressure/flow maxima,
individual gate flags, initial/final residual, response/port rows and all
scratch frames. `finalScratchFlow` and `finalScratchPorts` are NOT native
recorded/transported values. No rejected data are allowed into transport.
The normal validator continues to fail on this rejection. Earlier failure
paths are not extended by this follow-up. Repeat divisor 1 alone and retain
its separate archive; no higher trial or threshold change pending review.

## Diagnostic control disposition (2026-12-07)

`AO-phase35c-r14c-control-diagnostic.zip`, 23/23 manifest sizes/hashes match.
Run `20261207_170330_613_0d309b7bb32d40b1abe0f8baf5c70786`, clean revision
`e9eadd04279d04c13722a7187ed1bb5aad79d78b`, MVID
`08dd0a1f-60e5-472f-97b3-391ae0dd3ce8`, assembly SHA256
`76B30BC74190F59C9FBCBA6B34C98F28D5C0EE2B256C186F72ECD0871940CC90`.
Same historical save, Jacobi23, divisor 1, RhsOnly, no fault or coarse.
`aborted/simulation_failed`, native terminal envelope rejection, 23 scratch
sweeps, commitStarted=false, restored=true, recorded=false. Zero completed
solves/cycles, one failed solve; no Player.log. No claim of independent
full-field rollback/transport proof. Offline `verify_frames(..., r14=True,
rejected_scratch=True)` verifies only the rejected scratch port proof, never
normal completion. 92/92 rounded rational-reference stores, 23/23 strict
block descents, actual stiffness 0.04450051382889678.

| Metric | Initial | Final |
| --- | ---: | ---: |
| Full field absolute max gauge Pa | 13.9062495232 | 13.9057230949 |
| Exact maximum port flow m3/s | 0.1252349450 | 0.1186502652 |
| Scaled full-row residual RMS Pa | 0.2835964981 | 0.0703259709 |
| Scaled full-row residual max Pa | 4.6180727716 | 0.0826939831 |

58047 active interior rows. Peak intermediate flow 0.19029266499 m3/s
(sweeps 2–3); peak pressure 13.90624952316 Pa (initial). Final signed
maximum-pressure cell 2770 (x=20,z=11), -13.90572309494 Pa; it is not a port.
Both final envelope gates false; residual gate true. The initial full-map
maximum already exceeds 5 Pa, while the recorded initial fixture regions
are within 1 Pa. The historical 5 Pa comparison was derived from regional,
not whole-map maxima. Thus this terminal pressure requirement is a scope
mismatch, not evidence of newly generated extreme pressure. Final flow
remains above the predeclared 0.05 target even if pressure scope is corrected.
This is insufficient finite-budget flow convergence relative to the target,
not evidence of an incorrect port direct solve; full-map equilibrium and
low-mode error are not independently known from these limited rows.

Preserve both FAIL records and 128 NOT RUN. No threshold relaxation or
solver change in this offline audit. The next candidate should combine the
implicit base with the already implemented consistent coarse correction,
under the same detached transaction and fresh affine flow/energy guards.
Use fixed 23 sweeps, 8/16/23 correction cadence; retain no-coarse reference.
The full-map 16 Pa intermediate/final ceiling and fixture-specific 5 Pa
precommit comparison must be distinct; retain the 32 intermediate and 0.05
final flow ceilings and 0.2 final regional wind limit. A scope correction
is a protocol revision, not a retroactive PASS. Confirm the revised protocol
before any 128 trial. Do not repeat the unchanged divisor 1 experiment.
Apply/test/build without committing until a reviewed logical boundary.

## Integrated candidate (implementation, not runtime acceptance)

Use `native-component-rounded-galerkin-v1` in the guarded B v4 replay. The
existing native coarse builder supplies complete closed duct-component groups;
its matrix/pressure correction is not used directly because its analytic
`alpha+beta` row cancellation differs from the float32 diagonal in the guarded
port block. Assemble `Z^T B Z` from the represented diagonal and exact shared
faces plus all projected Y entries, solve the fresh projected residual after
8, 16, and 23 complete sweeps. No legacy shift, multi-aggregate refinement or
additional smoothing. Guard every actual float store by an outward interval
energy bound on the full supported change, then refresh/guard exact flow. All
corrections use scratch pressure; no commit/transport before terminal gates.

The proof includes the correction rows, native group IDs (local indices),
pre/post stored values, neighbouring pressures, shift, affine flow and energy
upper bound. The independent rational validator reconstructs the projected
operator and actual stored energy; it does not replay every nonport smoother
row or independently dump the whole map. The fixture region gate uses actual
region lists from the existing trajectory sampler; the validator checks
regional stores, overlapping coarse/port cells, and post-cycle region counts
and pressure/wind limits. Full-map maximum remains bounded by 16 Pa.

The old no-coarse B trial remains FAIL, and the core no-coarse path remains
available in nominal C and manufactured checks. The integrated B replay is
explicitly tagged in its proof, not treated as the old control. C# compilation
and runtime verification are pending. Apply without commit, build, then run
`RunGuardedR14C.ps1 -Output "$env:USERPROFILE\Downloads\AO-phase35c-guarded-r14c-integrated.zip"`.
No threshold increase and no divisor above 128. Stop on either validator failure.

## Integrated Native results — 2026-12-07

`AO-phase35c-guarded-r14c-integrated.zip`, manifest 46/46 file sizes and
SHA256 hashes verified. Both original launcher-based `inspect_run.py` and
`inspect_guarded_port.py` passed on the extracted records. Run IDs:

- divisor 1: `20261207_172232_465_d3462d51bc554baa8098bf13f0cdae63`
- divisor 128: `20261207_172316_338_aad74dd297ba4e0abe57dc7267d3b22c`

Same recorded HEAD `78ebc91f9da84d997006ca5f74ebbb59d6287fb7` with dirty
source/docs and generated bin/obj; MVID `cb084483-ff5c-4654-8872-383197e5af1d`,
DLL SHA256 `C80F4742F842FE5FF603C492630256FE483AF6C35D4CC45A5261EB5755BD9B0E`,
B v4 save SHA256 `989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD`.
RimWorld 1.7.5028 rev893. Both completed/target_reached, one measured cycle,
23 Jacobi sweeps, 8/16/23 coarse cadence, final recording and native
precommit flags true. Export records validatorStatus not_recorded; the
independent offline rerun supplies the validator verdict.

| Metric | Divisor 1 | Divisor 128 |
| --- | ---: | ---: |
| max Y_ii / represented diagonal | 0.0445005138 | 5.6960657701 |
| exact rounded port stores | 92/92 | 92/92 |
| strictly descending port / coarse corrections | 23/23; 3/3 | 23/23; 3/3 |
| max full-field absolute gauge Pa | 13.9062495232 | 13.9062495232 |
| final full-field max Pa | 13.9057230949 | 13.9057230949 |
| final regional max Pa (100 cells) | 1.2183551788 | 1.2384920418 |
| max intermediate evaluated flow m3/s | 0.1902926650 | 16.0300729571 |
| final recorded max flow m3/s | 0.0085814914 | 0.0026326747 |
| final regional wind m/s | 0.0007415050 | 0.0362454727 |
| initial full-row RMS Pa | 0.2835964981 | 0.2853257811 |
| final full-row RMS Pa | 0.0703257864 | 0.0703363634 |
| initial / final maximum normalized row residual Pa | 4.618073 / 0.082648 | 6.496210 / 0.221002 |

Both bounded trials PASS. Historical divisor 128 CoupledCoarse peak sampled
exact flow 5476.72624 m3/s and regional wind 32.95665 m/s versus new peak
16.030073 and final wind 0.0362455. Historical peak was sampled at coarse
boundaries only; new peak includes initial and per-sweep observations, so
this is not an identical-sampling comparison. Historical Legacy final flow
0.00266 m3/s and wind 0.03160 m/s are close, not exact reference equivalence.
Historical pressure includes cycle zero; new final regional maxima exclude it.
Both earlier no-coarse control failures remain FAIL, not retroactive PASS.

Scope: fixed passive B v4, one cycle per divisor; no proof of full-map
convergence, dynamic coefficients, general coarse-excluded support or
production performance. 58047-row RMS is a native-reported metric, not an
independent whole-grid direct solve. Exact rational checks cover captured
port and coarse rows. No isolated Player.log or complete source dirty diff
in the archives. Do not escalate above 128 or repeat passed arms absent a
material path change. C remains open for original reference/reproducer and
coarse-excluded dispositions.
