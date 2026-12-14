# B10-0102 — Linear storage for the coupled interior

**Detached only.** Under 0099, keep the modified incomplete factor as a
separate numerical comparison. The owner also requested matched full
Immediate, direct interior and localized Immediate measurements. This PCG
arm is separate from all three. No Native or production change.

## What changed

Base `ac3e073` with [231](231-b10-rounded-interior.md)'s exclusions.
Keep its partition, pre-store choice, original flow and rejection guards.
Replace the exact sparse factor and Schur lifts by at most 64 preconditioned
conjugate-gradient steps per local correction. Use the symmetric part in
the correction and the raw response for the initial residual and every
flow. Check both margins, pivots, curvature, finiteness and true residual.
Expose capped steps separately and reject if the verified residual has
not decreased at the cap. No change to external limits.

Plain atmospheric IC(0) passed the 47 starts but reproduced only 77/86
rounded R14-C divisor-one slice cells. A synthetic connected roof also
rejected a constant input after 64 iterations. For each eliminated grid
row the two later neighbors can lose one off-diagonal term. Subtracting
the dropped coupling from both diagonals preserves the atmospheric Schur
row sums in the preconditioner. Also scale the verified inner accuracy to
the correction itself, since a large seed could mask a rounding boundary.

## Reproduction and limits

Use [230](230-b10-interior.md)'s commands with Release
`-p:B10StructureTrial=true` and the [slice audit](231-b10-rounded-interior.md).
Before cache reuse, managed SHA256
`AD589DA3D74C4BB5FD6603919F9AE032D84C7F98CB1CE7885C22C7AA3D9C6D41`.
23/23 and 24/24 passed, worst cell error .002505 Pa, scaled residual
.000483 Pa and flow error .00001159 Q. Both slices agreed on 86/86 stores.
Single-factor medians were 27.76 and 20.69 ms, about 1.56 MB each. The
first batch overlapped changing-epoch replay. These figures have different
work from full Immediate. Do not rank methods with them.

A detached 250² roof with posts every five cells and a three-port response
retained 59,004 active rows. A manufactured constant and quantized long
wave matched the represented RHS and rounded solution after four guarded
sweeps. A four-sweep window alone took roughly 115 and 188 ms respectively
in an isolated Release copy. A larger stiff synthetic probe retained
post-store flow error even after pressure reached float precision. These
are synthetic solver units. Cadence on connected roofs remains open.

Reuse a setup only with a current matching lease and checked entry state.
Cache a converged direction only for bit-identical residuals on the same
factor. Recompute store choice, actual flow and all guards. Keep stale and
unobserved change rejections and the forced-history probe failure.
[233](233-b10-local-comparison.md) corrects the compiled oracle path and
rechecks both feedback arms with the actual engine. The
remaining question is whether actual GMRES reuse can preserve the same
coverage at a lower whole-solve cost.
