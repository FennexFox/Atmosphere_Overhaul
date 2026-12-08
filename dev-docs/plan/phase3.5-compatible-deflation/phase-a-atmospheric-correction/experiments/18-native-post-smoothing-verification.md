# 08h: native frozen post-smoothing verification

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

## Evidence and scope

Export `AO-0008g-native-post-smoothing.zip`, SHA256
`b8899741437267aab08d7c33a4b8a6da58e8a41cbceaaa14135a12a7f5cc9caf`.
All 12 runs completed, 248 listed files verified. Clean revision
`2c3a13b511d684aeb5a8cc57001a943d83c78a6b`, MVID
`678f1238-6688-4eb8-aba9-3361243d6e2b`. One common prepared base and
one build. Export validator status was not recorded; independently reran
`audit_post_smooth.py`, isolated and coupled/atmospheric inspectors. All passed.
The 12 distinct isolated histories replayed 96,228 cell updates (24 sweeps
and 3 corrections, 297 cells each). All 48 atmospheric region outcomes and
24 duct correction outcomes in the eight Candidate runs were Accepted;
final recorded flow identities passed. The pairwise audit counts Legacy
histories twice, so do not sum those counts as distinct evidence.

| Pressure (Pa) | Original Legacy energy | Baseline Candidate gap | PostSmooth energy | Exact gap, decimal | Reduction |
|---:|---:|---:|---:|---:|---:|
|50|0.0001476534562672844|+3.0508530341894673e-10|0.00003510526731200984|-0.00011254818895528907|76.22455%|
|200|0.002319582171180054|+1.0918891106469207e-7|0.0005506179542558834|-0.0017689642169243078|76.26219%|
|400|0.009250220545113588|+2.5563742191716113e-7|0.0021952075638273093|-0.007055012981286863|76.26859%|
|800|0.03694626372941983|+8.185083342961828e-7|0.00876635087048085|-0.02817991285894127|76.27270%|

Strict isolated energy comparison passes **only** for the opt-in 4/12/20
SOR24 experiment against original Legacy 8/16/24 on these four C inputs.
Default Candidate still fails in all four. This is not a universal or
production gate, a comparison with improved-schedule Legacy, a runtime
MultiAggregate result, or a physical conservation verdict. No tolerance was
relaxed. Isolated residual RMS drops 55.44–55.46%, pressure error RMS drops
9.38–9.45%, but final normalized signed residual rises to 3.14e-10–3.95e-10
(from 6.38e-14–1.59e-12 for Legacy). Correction-stage checks remain passed.

## Conditional duct endpoint: trade-off

All four pressure conditions use the same duct initial condition. Conditional
reference solves hold each endpoint's own exterior port pressure fixed, so
these are not errors against one common coupled full-map reference.

| Metric | Baseline | PostSmooth |
|---|---:|---:|
|Conditional energy error|9.51827894e-7|5.40135195e-8|
|Residual RMS|4.16335024e-4|2.93048009e-5|
|Pressure error RMS (Pa)|0.00855943135|0.01190864436|
|Signed residual|-6.16361560e-9|-1.00794770e-4|
|Recorded flow, port 0 (solver units)|0.152091220997|0.152198301422|

Energy decreases 94.33% and residual RMS 92.96%; pressure RMS error increases
39.13%. Last smoothing reintroduces a constant-mode residual, as expected
when the sweep does not preserve the unweighted signed sum. This is a
numerical proxy, not itself measured physical mass loss. Final exact flow
recording is correct for the final pressures, not proof of physical accuracy.

## Additional offline endpoint projection (not equal budget)

Run `audit_terminal_projection.py <extracted export>` after the native audit.
Apply a single exact constant-line minimizer to each observed isolated or
conditional duct endpoint, then compare direct binary32 rounding with the
existing uniform-storage lattice. The conditional duct calculation freezes
its exterior port. All energy signs use exact rational arithmetic on the
stored values. Reference residuals and pressure errors use float64 solves.
This experiment does not mutate a map, rebuild a duct RHS, refresh flows,
or measure cost. It does not model the other 163-cell atmospheric region.

Direct isolated rounding yields positive energy change +9.88782665e-10 at
200 Pa, despite improvement in signed residual. Do not implement it without
a stored-energy guard. Uniform lattice projection preserves all relative
pressures and is nonascending in all four isolated cases, with signed
residual magnitude <= 9.74e-9. The duct direct and uniform results coincide:
conditional signed residual +5.35136782e-9, RMS pressure error 0.000537836912 Pa,
energy error 5.98341716e-9, exact stored energy change -4.80301023e-8.
Duct residual RMS rises relative to unprojected PostSmooth but remains below
Baseline. A uniform projection can quantize to zero or fail representability;
this exploratory script is not a runtime acceptance/rollback algorithm.

## Disposition

Keep production cadence unchanged. Record the restricted strict energy result
as PASS; retain the broader gate pending runtime coverage. Investigate a
terminal constant-mode-only pass after post-smoothing, with actual stored
energy guard, exact flow refresh, region isolation and explicit extra-work
accounting; compare separately against schedule separation (atmospheric
4/12/20 and duct 8/16/24). Neither is a selected production policy yet.
Reconcile final signed residual, reference pressure accuracy, conditional
flow and performance before promotion. MultiAggregate, Jacobi and dynamic
operator cases require their own tests. No further frozen repetitions of
these same four initial states are necessary absent a code change.
