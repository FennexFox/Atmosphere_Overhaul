# Phase 3.5 — progress and handoff

Status snapshot: 2026-12-07. Read this file, the [master plan](00-master-plan.md),
and the [regression matrix](02-regression-matrix.md) before changing solver code.

## Revision and evidence identities

- Origin `feat/phase35-a-atmospheric-correction` was last observed at
  `e70aad125435fd2f174712deca6de2d3def732fa` (cleaned counterpart of
  `4010e92d8f2f5767f4d6efcc3f80ee4a7998542c`). The latter native first-sweep
  experiment remains valid for the identical checked source/validator blobs.
- User local guarded implementation launch revision
  `9fd6663260ae36e6971c716a0af1de712c7646a2`; recorded dirty status comprised
  build-generated bin/obj. Last clean tested revision
  `36fe3cce189109c0834c823b0155692ad9607f96` (Record fault).
  DLL MVID `58b01d6d-9c23-4f77-9582-541799680d67`, SHA256
  `6F0A1E2EFDD9A52648A03BBC02472BB94CA7343EBAC0D1992A51E42DD0569835`
  identical for all four nominal/fault arms; prepared C save SHA256
  `66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
  `AO-phase35c-guarded-native-recovery.zip` and
  `AO-phase35c-guarded-record-fault.zip`: 80/80 hashes, nominal 94/94
  rounded port stores, 47/47 block descents, both injected rollback records accepted.
  No independent whole-map dump or Player.log in those archives.
- E4: `29cd98bbdefb6c214df98849f6f0f2a46b54a5d2`, 19/19 runs; see
  [results](evidence/E4/22-e4-performance-results.md). E4 is closed.

## Current patch / next action

This integrated increment records Record rollback, reorganizes the plans,
and implements the bounded R14-C B v4 adapter and four-port validator.
**This increment has not been built or tested in RimWorld.** The last verified
native identity above must not be relabelled as a build of the new code.
Run local Python and C# suites, commit, refresh build/deploy (launcher requires
HEAD == build manifest SourceCommit even after docs-only commits), then run
[bounded R14-C protocol](phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md).
Use only historical B v4 save, divisor 1 control, then 128 only if the complete
control gate passes; stop on rejection, nonfinite evidence, or final-envelope
failure. No higher divisor. Export all completed/aborted evidence and logs.
If original prepared save is missing, mark matched repeat BLOCKED, do not
silently substitute another map or edit its hash.

After R14-C, dispose of existing C nominal/reference, no-coarse and original
Phase 3 reproducer gaps against the predeclared gate. No new mandatory
full-map spectral-radius experiment. Then B, D, Phase 4. Do not repeat the four
nominal/fault arms just to refresh documentation; if a changed code path is
materially affected, run targeted regression and retain the old evidence.

## Update discipline

Each logical increment records source revision, build identity, exact request,
expected and observed disposition, artifact names and limits here or in the
linked detailed record. Update the matrix only on evidence. Preserve old
failures even when superseded; separate planned, implemented, locally tested,
Native tested, reviewed, and production-ready. Keep ZIPs/logs outside the repo.
