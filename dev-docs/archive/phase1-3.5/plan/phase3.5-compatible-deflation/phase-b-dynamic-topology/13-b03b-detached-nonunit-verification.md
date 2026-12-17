# B03b — Detached native nonunit verification (2026-12-08)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Disposition

All four detached manufactured arms completed; independent raw binary replay
PASS. **Forced stale multiplier reset defect reproduced** in every arm.
This is a successful negative control, not a successful fix or physical
candidate verdict. Native dynamic candidate, live low-ambient solve,
natural topology-triggered reproduction and candidate rollback remain
NOT RUN. C stays closed; Legacy stays default. No matrix change or B04 entry.

## Evidence and identity

- `AO-phase35-b03b-manufactured-20261207T230113Z-c4d4ecad.zip`, SHA256
  `ba854302bbfc2933cbee06350d17a9a615c1e71c54fd68062d3283fbcab82f99`.
  Outer manifest 30/30 and nested runtime manifest 92/92, exact file
  membership, sizes and hashes independently verified. Four completed
  one-cycle arms and eight raw binaries (observation/manufactured pairs).
- Launch HEAD `29632fd7a93382f42420e8267a0ded770829ab80`, accumulated
  dirty B03b source/docs plus generated files. All five before/after
  snapshot files byte-identical; 14/14 build-copy blob records agree
  with the expected 29-source snapshot. Not all compiler inputs or
  actual DLL bytes are supplied. Staging area recorded empty.
- RW `1.7.5028 rev893`, .NET SDK `10.0.404`, reference pack `10.0.15`,
  Release. Build manifest exit 0, 5 existing warnings, 0 errors;
  `2026-12-07T23:01:03.5462311Z`. AO MVID
  `d2acf648-e739-44b4-8f5e-57543b64837a`, SHA256
  `2FEB4720006411FF26DC1B43B199B88EEC97A61F71C0D1D8465FF4BC02D21AA3`.
  Prepared C SHA256
  `66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
- Initial manufactured preflight failed due to incorrect expected launcher
  blob in patch 0012. Patch 0012a corrects it to
  `e1d55dccb95dc5c842d8c434d2c435db6989bfee`, independently derived from
  full remote launcher and cumulative hooks. A subsequent preflight
  reported missing manufactured source in the build copy. Both NOT RUN
  failures are preserved as such; their ZIPs were not supplied for review.
- Six reconstructed Python inspector/test blobs agree with the snapshot.
  Baseline 7/7, observer 11/11, manufactured 10/10 rerun PASS.
  `inspect_b03b_manufactured.py` independently rerun on the complete archive:
  DETACHED_MANUFACTURED_ONLY, all raw state replays and combined/per-arm
  summaries agree. Existing run/matrix validators PASS in launcher logs,
  not independently rerun here. No isolated Player.log in the archive.

## Frozen request and measured result

Same nominal C, 200 Pa seeds, no warmup, Profile Off, one measured cycle,
Legacy/CoupledCoarse SOR24 and Jacobi23. Same detached input as record 12:
ambient 2000 Pa, gauge depression -1000 Pa, temperature 20 C, velocity
1 m/s at target endpoints; target Z code 3037, cell 1518 -> 1768, base 1.
All four arms independently reproduce the predeclared numbers:

| Step | Multiplier | Actual face | RHS at 1518 | RHS at 1768 | Reported change | Mismatches |
|---|---:|---:|---:|---:|---:|---:|
| Nonunit | 0.009797164239 | 0.009797164239 | 0.990210235119 | -0.495182752609 | 0.990202844143 | 0 |
| Recovery | 0.019594328478 | 0.019594328478 | 0.980413079262 | -0.490372896194 | 1 | 0 |
| Forced reset | 1 | 0.019594328478 | 0.980413079262 | -0.490372896194 | 0 | 4 |

Each first/recovery update changes 2 X faces, 2 Z faces, 3 RHS cells,
2 X and 2 Z multipliers, no sky beta or sky multiplier. Recovery exactly
doubles the represented target factor. Forced reset changes the four
multipliers, no represented X/Z/beta/RHS stores, and reports zero.
Legacy already has a valid candidate stamp; CoupledCoarse performs a
harmless unit reset at the first detached call. The final forced reset
explicitly sets stamp to int.MinValue; no actual topology event occurs.

All four detached checkpoints restore the original serialized state exactly
and report successful native bitwise/reference checks on named live inputs,
pressure/velocity/temperature and duct buffers. These are not candidate
transaction fault tests or complete map/tick restoration tests. All common
baseline metrics and complete observation summaries match record 11 after
excluding run IDs. No evidence of a changed nominal numerical result at
those measured boundaries; not a bitwise comparison against an unobserved
whole game state.

## Confirmed defect mechanism and next bounded increment

`BeginChoke` can install retained nonunit conductances before setup of RHS.
`EnsureChokeCandidates` resets multiplier/cache state on stamp mismatch
without restoring the represented face/beta arrays or corresponding RHS.
With neutral pressure the following update sees unit multipliers and can
skip every change, returning zero. The forced test reproduces precisely
this internal representation inconsistency; frequency and consequences in
ordinary live topology events remain unmeasured. Do not attribute earlier
R05 instability or physical errors to it without matched reproduction.

Existing dynamic adapter has a fail-closed pre-update guard against nonunit
reset plus an exact representation check. Preserve that guard until a
separate reviewed reset contract is implemented and validated. Do not
relax it or silently treat the zero return as an unchanged valid operator.
Before live low-ambient candidate trials, design a bounded reset reconciliation
increment: choose semantics for retaining vs resetting factors at a genuine
candidate rebuild, maintain represented conductances and signed RHS changes
consistently (including float32 stores and overlapping face updates), and
verify reset/recovery and rollback with the frozen manufactured control.
Preserve this failed-representation evidence; a fixed-path test needs its
own explicit expected result, not a rewritten historical negative control.
Topology membership changes, sky holes, packed cache invalidation and the
ordinary Legacy path need explicit review before broad production changes.
Do not raise live safety limits or change the choke cap formula. The live
fixture, independent full solver proof and predeclared physical bounds are
still required. Source relocation remains after B03b closure. No auto commit.
