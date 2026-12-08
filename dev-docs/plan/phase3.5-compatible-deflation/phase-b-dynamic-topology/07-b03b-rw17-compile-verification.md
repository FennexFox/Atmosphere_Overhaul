# B03b — managed and RimWorld 1.7 compile gate verification

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: PASS for the 19 managed cases and the actual 1.7 game project compile,
2026-12-07. Native runtime, actual UpdateChoke/Record fault injection, transport
and nonlinear terminal consistency remain NOT RUN. B03 is not closed; C remains
closed, Legacy remains default. No deployment or production promotion.

## Evidence and source identity

- Archive `AO-phase35-b03b-rw17-compile-20261207T100738Z-hsb8f68i.zip`; SHA256
  `3eee0bd979e7bb2835ab57db43d8cb6c8cf485c08b6ec2da18060a0f4e228bc5`.
  All 17 manifest file lengths/hashes and exact membership independently
  checked; before/after source snapshots and all three diff/path-list digests
  agree. All 18 recorded source identities match expected values. Five new
  files' Git blobs recomputed from patch 0006; all four tracked delta payloads
  agree with that patch. Eleven unchanged file identities match the pinned
  remote tree; the two changed tracked source identities are runner-reported
  (delta payload checked, not full-file bytes independently recomputed).
  All 33 newly listed status entries are generated bin/obj files.
- Local branch `feat/phase35-a-atmospheric-correction`, HEAD
  `29632fd7a93382f42420e8267a0ded770829ab80`, patch 0006 accumulated uncommitted.
  Staged source diff empty; unstaged source diff SHA256
  `852ced3eab5db510e306bc3a0bac96888aaaf5c867dfc547dfca92888021c1c7`.
  Source snapshots cover the runner scope, not a complete filesystem image.
- Unchanged C core `8462225585afb250657e25b3af0a8594dc3e7e01` and B02 epoch
  core `41b2962f0b5c3233712216f825a48068f1cc4b09`.
  DynamicGuardedSolve `231fcf1b82f737b34b5df7a175548f62eef4a7ee`;
  Native adapter `5dd2eeed10dbb2a9a5d33ea1f4cd8144cafa0bce`;
  checkpoint `4f8f6d86accc6ad5792ac2d5daeeec738dc426ad`.
- Windows x64, SDK 10.0.404, reference pack 10.0.15, UTC run
  `2026-12-07T10:07:38.689538+00:00` to `2026-12-07T10:07:50.534406+00:00`.

## Corrected build target and preserved attempt history

The initial compile instruction in 06 incorrectly selected the 1.6 csproj.
The runtime target is 1.7. Its csproj includes the shared 1.6 source tree and
sets RW17; no algorithm or acceptance tolerance changed in this correction.
Earlier archives `AO-phase35-b03b-compile-20261207T100129Z-k0xsd8pw.zip`
(1.6 reference path unavailable) and
`AO-phase35-b03b-rw17-compile-20261207T100557Z-_t4piig5.zip`
(default .NET reference directory unavailable) retain compile NOT RUN, not
compiler failures. The revised runner `verify-phase35-b03b-rw17.py` uses the
actual 1.7 project and the installed SDK reference pack via `--net10-ref-dir`.
Four game reference DLLs and 167 .NET reference DLL SHA256 values are recorded
in result.json. No game installation or deployed mod files were updated.

```powershell
# Paths below are the successful local reference inputs.
$ref = "$env:ProgramFiles\dotnet\packs\Microsoft.NETCore.App.Ref\10.0.15\ref\net10.0"
python "$env:USERPROFILE\Downloads\verify-phase35-b03b-rw17.py" --net10-ref-dir "$ref"
```

## Observed execution

- `dotnet run --project Tests/DynamicGuardedSolve/DynamicGuardedSolve.Tests.csproj -c Release`: exit 0, 12/12.
- `dotnet run --project Tests/DynamicNativeTransaction/DynamicNativeTransaction.Tests.csproj -c Release`: exit 0, 7/7.
  Update and Record rollback, terminal restore, evaluator Jacobi23 (56 calls),
  SOR24 (82 calls), affine rejection and reset rejection all pass.
- `dotnet build 1.7/Source/AtmosphereOverhaul.csproj -c Release --output <temporary directory>`
  with explicit `RimWorld17Dir` and `Net10RefDir` properties: exit 0, 6.66 s,
  both AtmosphereOverhaul and GlobalEngine (Perf81) output reported. Five
  warnings, zero errors: CS0219 x3 in AutodriveForcing, CS0162 in BurstBackend,
  CS0618 in WindTransport. No warnings in the B03b changed files.
- Runner-reported managed B03a DLL SHA256
  `eb3a30b7e13c6fcf9ea09cf86f3b3015183b87998cd49cf0b5cc0e658358fc8a`;
  B03b DLL SHA256
  `40dfd91cfcd1114efac26354a3868a22a57fedaa9250b1faef7093be4561f997`;
  game DLL SHA256
  `0fd38a1d7b238887a08ab23c2f0527d7dbc25ed3f5fc2e42f03215ba59feb98e`.
  DLL bytes, MVID and Perf81 output hash are not included, so those output
  identities are not independently verified. The archive is compile evidence,
  not a deployment/launch manifest; no fixture or executable runtime identity.

## Next gate

Prepare the measurement-owned Native launcher and independent inspector,
then collect matched pre-change baseline before freezing numeric bounds and
arming the candidate. Preserve B03a schedule and passive scope, and verify
actual coefficient transition, post-Record rollback and terminal probe drift.
Use the existing 1.7 AO_DevTools build/deploy manifest for the runtime gate;
no bypass or reuse of the temporary compile DLL as launch evidence. Native B
remains NOT RUN. Do not advance to B04 yet. Keep generated files and ZIPs out
of eventual commits; no automatic commit in this record increment.

Repository layout follow-up: shared managed source relocation to root Source/
is recommended after B03b runtime closure, before B04, as a separate
non-numerical change. Keep both version project configurations and update
source links, resource paths and external AO_DevTools/provenance tooling;
verify source blob identity and fresh build provenance. No move or removal
of 1.6 has been performed here.
