# Phase 3.5-C — bounded historical R14-C repeat

Status: adapter and validator prepared; local managed compilation and Native
runs NOT RUN. Nominal C and injected rollback records are retained in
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
