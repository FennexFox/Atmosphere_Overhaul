# B03b — Reset reconciliation verification (2026-12-08)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Disposition

PASS for the frozen detached manufactured v2 reset control in all four
Native arms. The historical v1 forced-reset defect in record 13 remains
confirmed. The corrected control has zero represented coefficient
mismatches after forced invalidation. This is not a live topology or
candidate solver acceptance. Keep the existing candidate fail-closed
nonunit reset guard. C remains closed, Legacy remains default, and the
regression matrix dispositions are unchanged.

## Evidence and provenance

- `AO-phase35-b03b-manufactured-20261207T231413Z-yf5siwh3.zip`, SHA256
  `08ef255b2356cc705a47d62cafc57f3b94d955efdc64e8d9e431d37160ce9013`.
  Outer manifest 30/30 and nested runtime manifest 92/92, exact membership,
  sizes and hashes checked independently. All four one-cycle arms completed.
- Launch HEAD `29632fd7a93382f42420e8267a0ded770829ab80`, accumulated dirty
  B03b source/docs plus generated files; empty staging area in snapshot.
  All five before/after snapshot files byte-identical; 14/14 build-copy
  blob records match the expected snapshot of 29 source identities.
  Choke blob `b2cc4a725639e30492ae88e4cca9c8aa5e2cddf7`.
  Not all compiler inputs or actual DLL bytes are included.
- RW `1.7.5028 rev893`, SDK `10.0.404`, reference pack `10.0.15`, Release.
  Build manifest exit 0, five warnings, zero errors, built
  `2026-12-07T23:14:07.4107856Z`. AO MVID
  `df6c10f5-d483-401b-b32e-318007834240`, SHA256
  `AA65CB87642A2C6F3DED6E1B404310F629362857864B0590D4D1E07220C4F06D`.
  Fixture SHA256 `66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
- Six reconstructed Python inspector/test files match the recorded Git
  blobs. Rerun: baseline 7/7, observation 15/15, manufactured 12/12 PASS.
  Independent `inspect_b03b_manufactured.py` on the full new archive
  completed successfully, including the nested observation replay, exact
  reset-state replay and agreement with all combined and per-arm summaries.
  The old archive replay was not completed in this review (time limit);
  record 13 remains unchanged. Ordinary run/matrix validators PASS in
  launcher logs; not independently rerun. No isolated Player.log or DLL
  bytes supplied.

## Results

Frozen nominal C, 200 Pa seeds, one cycle, zero warmup, Profile Off,
Legacy/CoupledCoarse SOR24 and Jacobi23. Detached manufactured input
unchanged from records 12–14. All four arms:

| Step | Factor | Actual face | RHS 1518 | RHS 1768 | Reported change | Mismatches |
|---|---:|---:|---:|---:|---:|---:|
| Nonunit | 0.009797164239 | 0.009797164239 | 0.990210235119 | -0.495182752609 | 0.990202844143 | 0 |
| Recovery | 0.019594328478 | 0.019594328478 | 0.980413079262 | -0.490372896194 | 1 | 0 |
| Forced reset | 1 | 1 | 7.390975952e-6 | 7.361173630e-6 | 50.035175323486 | 0 |

Reset updates two X and two Z coefficients and three RHS cells, no sky
coefficient. The independent replay accepts RHS recovery within the frozen
float32 roundoff bound; an exact inverse of rounded stores is not required.
`resetReconciled=true`, `restored=true`, `forcedResetDefectReproduced=false`,
`candidateAuthorized=false` for every arm. Positive change meets the existing
packed repack trigger condition, but the manufactured probe does not execute
that repack or a live nonunit solve. All four nominal observation summaries
match record 13 exactly after removing run IDs. This does not establish
whole-game bitwise equivalence or natural topology-triggered correctness.

## Next work and scope decision

Continue B03b with bounded live coefficient transition design, matched
baseline measurements, predeclared limits and independent candidate proof;
then candidate/fault rollback execution. Do not raise live limits solely to
obtain a passing trial. Actual topology membership changes, native sky
transitions and nonunit packed repacking are not certified by this archive.
Do not infer causation for earlier R05 instability. Preserve the historical
negative control and retain the candidate guard pending separately reviewed
evidence. No automatic commit or production promotion.

User decision (2026-12-08): common C# source relocation is deferred to a
separate future refactoring task outside Phase 3.5. This supersedes earlier
suggestions in B03b records to relocate immediately after B03b closure or
before B04. Leave existing versioned source/project paths unchanged; B04
entry depends on B03b gates, not source relocation. Do not bundle a source
move with solver/test/evidence changes.
