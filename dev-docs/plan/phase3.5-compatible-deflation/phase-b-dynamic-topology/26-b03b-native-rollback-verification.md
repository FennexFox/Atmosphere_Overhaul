# B03b — Native rollback verification (2026-12-08)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: accepted bounded Native rollback, SOR24/coarse ON, all three
expected faults. Not a full-step transaction, accepted simulation cycle,
Jacobi quality acceptance, or transport authorization. B03b remains open.

## Evidence and provenance

Developer archive `AO-phase35-b03b-candidate-rollback-20261208T011055Z-53liu1n4.zip`,
SHA-256 `20d218084b3b7dc5feac52524d4bfae356d09388a3734cc8823026301f1ca93f`.
Result `NATIVE_ROLLBACK_COLLECTED`, `ROLLBACK_ONLY`, three exit codes 0,
`sourceUnchanged=true`. HEAD `29632fd7a93382f42420e8267a0ded770829ab80`,
branch `feat/phase35-a-atmospheric-correction`. RW 1.7.5028 rev893,
SDK 10.0.404, reference pack 10.0.15, Release build exit 0, five warnings,
zero errors. AO MVID `37373b57-094b-4fb4-81aa-06ab14313f2a`, DLL SHA-256
`86ea12b92744882711cf97eec152cf6056b606f4a9c18f13fa62980daa4d107a`.
Build timestamp 2026-12-08T01:10:51.6675657Z. Same prepared C save SHA-256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.
Outer manifest 22/22, inner manifest 81/81, expected source identity map
43/43 and staged build-source identity map 22/22 verified. Before/after
source.json, status, staged/unstaged diffs, untracked path lists identical;
source snapshot diff/list SHA-256 fields also verified. Re-ran all eight
Python suites 99/99 PASS. Independently ran 0025 `inspect_rollback_export`
on actual exported raw binaries, result exactly equals rollback-metrics.json.
No original DLL/save bytes, managed-test stdout or isolated Player.log in
bundle: identity declarations verified, not an independent native rebuild
or managed re-execution.

## Fault-specific disposition

| Fault | Scratch sweeps | Native evaluations | Changed slots | Replaced references | Actual Record | Restoration |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Update | 4 | 13 | 3 | 2 | false | PASS |
| Scratch | 8 | 27 | 3 | 2 | false | PASS |
| Record | 24 | 82 | 8 | 2 | true | PASS |

Run IDs, in order:
`20261208_101056_320_1540da01424a4de19b42fa18f1720506`,
`20261208_101142_083_e51d767d11a74a02bd948e19af7c4beb`,
`20261208_101228_710_85c6ca437cc94c65a1d135fc6747ac5d`.
All three entry snapshots share SHA-256
`81a0ef212f5237119be4e3a8757864e8a359a881312271fbd7a6eab6755d59da`.
For each, entry/restored snapshots are byte-identical over 37 array slots
and 11 scalar observations, including raw float bits and reference-equality
flags. Actual nonunit X/mx mutation and candidate face cache mutation in
all faults; changed face and hole cache references restored. Update and
Scratch keep live pressure/working flow/record unchanged; Scratch reaches
second window including its coarse correction. Record additionally mutates
pressureRead, Fs, FRecorded, PortEvalUnits and ductPort; recorded flag true
before rollback, false after. Actual committed pressure/flows/ports match
last scratch epoch. All fixed-input sentinels unchanged.

Actual coefficient prefixes and final scratch pressure hashes match the
predeclared 0025 digests from the accepted 0024 SOR24/coarse-ON successful
arm, not merely a generic early exception. Independently replayed actual
choke changes and affine flow. Expected injected exception identities,
zero-cycle abort, quarantine (hadPrepared=true, hadRecorded=false,
noPendingDuctGas=true, clearedDucts=true, normalSynchronizationSkipped=true)
and no success proof/stop marker all verified. No transport authorized.
Reference identity is the Native ReferenceEquals observation; offline raw
bytes cannot independently dereference managed objects. Earlier setup and
provisional state remain outside the owned transaction; disposable map
quarantine is not a full-step rollback.

## Next boundary

Accept the bounded SOR24/coarse-ON Native transaction fault gate. Proceed
with limited actual full-cycle compatibility on the already quality-passing
SOR candidate, with matched Legacy/CoupledCoarse controls, frozen input and
predeclared transport checks. Reuse 0021 only as a diagnostic reference;
no standalone generic pretransport infrastructure or transport redesign.
Keep 0022 pressure/residual/drift bounds unchanged, Jacobi23 quality HOLD
and investigate its local smoothing issue separately using existing arrays.
Live RHS transition remains unobserved; detached RHS test remains distinct.
Do not infer Jacobi Native rollback or full physical acceptance from these
SOR fault trials. No Phase B matrix promotion, B04 entry, C reopening,
production-default change, common source relocation or automatic commit.
