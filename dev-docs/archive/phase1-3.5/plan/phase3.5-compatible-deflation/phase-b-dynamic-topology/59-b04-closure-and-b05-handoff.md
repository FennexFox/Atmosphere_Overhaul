# B04 scoped closure and B05 entry contract (0018/0019)

Date: 2026-12-08. Owner approved deferral of powered/dynamic WeightedJacobi23
qualification and proceeding along the SOR critical path. B04 inter-step
implementation and bounded SOR24 verification are accepted in the amended
scope. The 0018 documentation/structure audit was reviewed in 0019; commit
the reviewed document changes and refresh build identity before B05a. This is not full B acceptance,
A integrated acceptance, D physical acceptance or production promotion.

## 1. Current checkpoint and exact evidence

Branch `feat/phase35-b04-dynamic-topology`, accepted SOR implementation commit
`e246a39556c9e65e5a386f563c183d36d6962c79` (0017), parent
`1b68cd63b3cc05604f18223beb977214dd61d4ca`, following preparation lifecycle
commit `a6e7ff16d1df6747a6893b5d67f6fa0fe6efc46b`. Original post-PR3 base
`15cdc92b225829a8123835649a23ffe63a0e82df`. Read actual local HEAD/status;
0019 closure commit hash is not predeclared. No push/PR implied.

Read [master](../00-master-plan.md), [progress](../01-progress-and-handoff.md),
[matrix](../02-regression-matrix.md), [decisions](../03-decisions-and-backlog.md),
[0017 accepted evidence/replay](58-b04d-sor-acceptance-and-handoff.md),
[chronological B04 trial record](57-b04d-native-sor-review-and-joint-basis.md),
[A technical summary](../phase-a-atmospheric-correction/22-a-technical-summary.md)
and [C technical summary](../phase-c-base-coupling/29-c-technical-summary.md).
No prior conversation is necessary. [45](45-b04-handoff.md) is a historical
entry contract and original build/harness provenance, not current instructions.

0017 result archive (external):
`AO-phase35-b04d-0017-20261208T111346Z-1f17a392.zip`, SHA256
`904f25a9030b496768e8a5211993854a22e8632a014a1c85fe35bdcb8aaf3165`.
Outer manifest 82/82, submitted blobs 43/43, dependency records 35/35,
staged build source 28/28, 28 committed paths, no staged changes afterwards.
Managed 94 cases plus A support 40/correction 22 assertions, Python 178;
RW17 build/deploy (0 errors, 5 warnings), historical normal 4/4 and rollback
2/2 independently replayed. Remaining reported dirty paths were generated
bin/obj/1.7 Assemblies only. See [58](58-b04d-sor-acceptance-and-handoff.md)
for exact 0015 and 0016 archive hashes, DLL MVIDs and independent commands.
0017 rebuilt DLL matches the reviewed 0016 by recorded SHA256/MVID; the
actual DLL and Git object were not included in the archive. No fresh Native
run was performed by 0017. Do not relabel historical launches with the new HEAD.

| Gate | Disposition |
| --- | --- |
| Preparation generation, lease, receipt, port reconstruction, managed changing windows | PASS within tested scope; actual inter-step ownership demonstrated |
| R05 door, R06 internal grille, R07 exterior grille | 0015 SOR24 powered, 40 each; matched reference/trajectory PASS |
| R08 split/reconnect | 0015 SOR24 40, fan stopped (not running-fan graph rebuild) |
| R09 inactive dispatch | 0010a v1 40 Legacy, zero grille flow; historical only, repeat in integrated matrix |
| Fixed165 SOR24 quality | 24/24 independent selected full-row samples; 160 cycles, 3840 frames, 480 coarse attempts, no energy skips |
| Native rollback | 0016 R06 first solve AfterUpdate/AfterRecord 2/2, post-setup owned state only; no full game-step/gas rollback claim |
| Powered/dynamic WeightedJacobi23 | HOLD/NOT RUN, owner-deferred; 0014 frozen 9/24 screen not actual runtime; keep managed/passive support |
| Actual changing affine coefficient epoch within a solve | OPEN: 0015 epoch 1 (six updates, no nontrivial represented change). Mandatory B05/B06 gate, not waived |
| B05, B06, D | NOT RUN; full B/A integrated/D acceptance still OPEN; Phase 4/5 blocked |

0015 maxima by R05/R06/R07/R08 RMS error (Pa): 2.4023/.00182/.00153/.00131;
max cell errors 71.4345/.05097/.04273/.03663; max reference flow errors
1.12783/.00000725/.00000725/.00001406 Q (see exact values in 57/58).
R05 normalized residual .983794 Pa near 1 Pa gate. No universal omega claim.
2000 Pa B04 explicit source-consistent trial ceiling superseded the first
500 Pa screen after 0013 direct reference analysis; retain historical 500 Pa
exceedances. B04 intermediate Q<=40, terminal Q<=4 and unchanged numerical/
trajectory gates are fixture-specific. Do not silently reuse those limits on C
v1 open/sky/nozzle scenarios; predeclare matched B05 limits before candidate.
No additional parameter search, pressure limit change or proof expansion now.

## 2. Retained structure and cleanup boundary

All paths below relative to `1.6/Source/AtmosphereOverhaul/`; RW17 consumes
shared C# recursively. Preserve existing default and upstream settings.

- `Simulation/DuctPreparationIdentity.cs` and `LocalAtmosphereEngine.DuctPreparation.cs`:
  generation and lease/receipt lifecycle; no stale Record or Finish ownership.
  `Simulation/AffinePortLayout.cs`, `AffineDynamicSolve.cs`, `DynamicGuardedSolve.cs`,
  `GuardedPortBlock.cs`: reusable core; active unique port cells, ordered full
  flow reconstruction, actual raw Y/F0, symmetric correction preconditioner
  only on bounded affine skew, separate raw-residual checks. Strict passive
  C/B03b behavior unchanged. Coarse energy trial discard is optional affine
  only; nonfinite/ownership/unsupported state still rejects whole solve.
- `Simulation/LocalAtmosphereEngine.B04Affine.cs`: actual fixture-bound
  Native adapter plus scoped evidence; `LocalAtmosphereEngine.B04ControlRows.cs`:
  read-only historical observation, gated by active trace. `B04Validate` admits
  exact B-v4 active arms or v1 inactive C-v1 R09, SOR24, no nozzle, fixed
  fixture geometry/schedules/owner and no conflicting probes. v2 physical
  faces captured before vent/choke; current A classification and existing
  coarse groups must remain consistent. 24 sweeps, six coefficient updates,
  coarse 8/16/24; exact terminal raw flow and Record receipt consumed at Finish.
  `B04_SOURCE_ENVELOPE`, `B04_FIXED_OMEGA`, `B04_FAULT`, `B04_ENVELOPE_DIAG`,
  `B04_CONTROL_ROWS` remain explicit historical fixture-only requests, not
  game settings. Do not delete guards or enable via settings or arbitrary env.
- `Simulation/LocalAtmosphereEngine.Compressible.cs`, `...CoupledDucts.cs`,
  `...MatrixTrace.cs`, `...Ducts.cs`, `...DynamicGuarded.cs`,
  `RimWorld/AtmosphereMapComponent.Ducts.cs`: shared dispatch/lifecycle hooks;
  leave non-B04 paths unchanged. Tests in `Tests/AffinePortLayout`,
  `Tests/DuctPreparationIdentity`, `Tests/NativeDuctPreparation`,
  `Tests/RuntimeRegression/{audit_b04d_controls,audit_b04d_reference,inspect_b04_candidate,check_b04_rollback}.py`
  and associated tests are retained independent evidence readers. The
  original B03b and A/C numerical paths and historical artifact identities
  are unchanged; 0019 repairs a CoupledPressure test seam below.

Decision: do not relocate the two B04 partials now or delete historical
observation flags. They are bounded opt-in code needed for B05 extension
and repeatable failure evidence; moving code before that extension changes
source identity and risks unnecessary repeated Native checks. At final
integration review isolate/reduce fixture-only adapters and retire obsolete
one-shot requests once equivalent evidence readers are retained. Do not leave
uncontrolled probes, debug output, duplicate corrections, local scripts, ZIPs,
saves or build products in the production change. No common C#/WebGPU source
relocation in this phase. Core numerical and lifecycle code is not disposable.

0018 changes documentation only; 0019 completes the documentation review and
repairs one existing source-linked test seam. The 0018 repository review is accepted
within the scoped B04 closure boundary. External archive:
`AO-phase35-b04d-0018-20261208T113137Z-11991af2.zip`, SHA256
`edec5577e8d334b9ce9f3e4f91235d59b713b91a339dc262e8be499b40ca2263`; nested repository-review.zip SHA256
`f6d8cafa2e5d4ed8feee02d2a5177949d8b9ed6552bbf30de4f50d0eeb43f4f4`.
Independent review: outer 69/69 and inner 194/194 manifest entries, actual
158/158 document/metadata and 29/29 changed source Git blobs, 31/31 0018
postimages and 93/93 identity records agree with inventory. 1441 tracked
and proposed paths (one new document), 890 source-file marker scan, 1272
status lines and 175 marker lines were collected. The single apparent missing
relative link in model chapter 04 is the indented thermal formula `(Tg-Ta)`;
not a broken link. No new missing file links or changed artifact candidates.
Semantic review found stale implementation-delta notes in simulation-model;
0019 updates these without rewriting the pinned equations and clarifies the
B03b source-layout and historical Phase 2 test references. Historical
B03b/B04 trial text and failures remain intact. Review of changed source and
marker triage finds no new unowned runtime probe or generated artifact to
remove for this closure; keep explicitly isolated B04 observation/fault
paths for B05 and review their final layout at Phase 5. This is not a full
line-by-line audit of unchanged source or binary assets; unchanged source
was inventoried and scanned, not fully exported. Link anchors and external
links are not exhaustively validated. No production numerical changes or new acceptance.

The reviewed CoupledDucts source calls `B04CaptureControlRows` at setup and
Record, but `Tests/CoupledPressure/Harness.cs` at the exact e246 HEAD lacks
the corresponding optional observer stub. 0019 restores the disabled
observer seam in that test double only (same convention as MatrixTrace).
Actual compilation of this repair must pass locally; the earlier 0018
suites did not include CoupledPressure, FrozenPressure or RuntimeRegression.
Run all 12 source-linked managed projects before closure commit. The
production B04 observer and solver are unchanged.

0018 reported managed 94 cases plus 62 A assertions, Python 178, RW17
build/deploy zero errors/five warnings, same 0016 DLL SHA/MVID. The six
historical Native checker reports were independently replayed in 0019 and
match the 0018 report exactly. 0019 closure commit must stage only the
reviewed Markdown files and one test harness, verify current source and all staged blobs, then
refresh build/deploy identity on the new HEAD; do not repeat live trials
for a documentation/test-seam-only change. Preserve original run identities. B05a is
next; no B05 candidate launch until its protocol and limits are reviewed.

## 3. B05 — entry scope and implementation order

Objective: demonstrate that the SOR critical path is stable with no eligible
coarse duct basis, active sky terminal and actual nozzle pressure/transport
boundaries, without altering inherited physics. Existing C/B03b acceptance
and B04 scope remain fixed. **Do not broaden the v1/v2 B04 request guard.**
Design a small explicit versioned B05 fixture-owned protocol; keep old replay
contracts. `RhsOnly` carrier does not by itself prove which numerical path ran.

1. B05a source audit and matched controls. Use the existing C v1 prepared
   fixture (`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`),
   12/12/9/1 geometry, default 200 Pa seeds, RW17 1.7.5028 rev893, zero warmup,
   40 cycles, SOR24, Profile Off. Reconfirm actual prepared identity, mod set,
   current source/DLL and elapsed ticks. Inspect [advanced C procedures](../../phase3-runtime-regression/03-advanced-scenarios.md),
   [RuntimeRegression README](../../../../Tests/RuntimeRegression/README.md),
   [original R01–R14 matrix](../../phase2-native-duct-pressure/02-regression.md)
   and [pressure/duct/jet model](../../../simulation-model/README.md).
   Run matched Legacy and CoupledCoarse controls for R11Sky/R11Open, then
   R12Inlet/Outlet/Zero, capturing only needed actual operator/flow/ownership
   data. Use historical controls for context; do not repeat the entire 0006
   matrix. Freeze scenario-specific numerical/physical limits before arming
   a candidate; no arbitrary B04 omega or cap transplant.
2. B05b R11Sky then R11Open. R11Sky replaces exterior floor grille by active
   constructed-roof sky cowl, room grille closed but sky terminal active;
   interior grille remains eligible. R11Open removes an exterior wall segment,
   map-edge connected room, no eligible closed duct group. Audit `DuctNetwork`
   affine reconstruction including sky boundary, exact original full flow,
   atmospheric beta/face rows, actual eligible/no-eligible support (no-coarse
   branch must still solve port block). Keep nozzle/sky exclusions intact.
   Verify exact terminal Record/Finish and synchronized sky Q; distinguish
   prepared sky activity from post-Finish sky transport.
3. B05c R12Inlet/Outlet/Zero. Existing R12 injects manufactured native
   pressure-only nozzle after ordinary jet preparation, so it does NOT test
   real building registration/transport. Inlet spread, outlet and zero-rate
   footprint all exclude touched components (zero request never permits
   eligibility). Inspect actual nozzle preparation/`SolveNozzlePressureEdges`
   and accepted jet/transport ordering, represented RHS/pressure response,
   complete footprint and ownership. Implement minimal compatible nozzle
   handling in the common operator/schedule; do not add independent correction
   that ignores nozzle coupling. Nozzle-omitting regional residual is partial,
   not full direct-reference proof. Record requested/pressure-side achieved
   rate, transport accepted volume, time/units and actual jet/flow direction.
   Add one bounded real building/jet transport control if needed to establish
   actual acceptance, not a manufactured pressure-only substitute. If actual
   flow accounting unavailable, retain HOLD and report missing evidence.
4. Carry actual nontrivial in-solve affine epoch coverage through B05/B06.
   Capture exact before/after current faces/beta/RHS, response/support,
   update boundary, rebuild/no-rebuild and exact terminal flow on final epoch.
   Observe actual native choke/sky changes; if nominal cases remain epoch 1,
   use a separately documented bounded real-source/physical setup that triggers
   nontrivial changes. No fabricated native override called live evidence.
   Verify independent reference, no stale factor/residual, rollback on new
   owned mutations, exact Record and accepted queue. No B/D integrated PASS
   until this is satisfied or separately owner-reviewed as a genuine blocker.
5. B05 closure: evaluate scenario-specific reference and trajectory gates,
   excluded/no-coarse dispatch, native Record and accepted transport,
   recovery and unchanged no-duct behavior. Do not tune weighted parity.
   B06 still owns generalized R01–R04/B-v3 defect replay, R09/R10/R13/R14
   dispositions, larger/mixed/longer controlled trajectories, A integrated
   acceptance, actual coefficient gate. D owns actual stage-local proxy and
   ledger accounting, main-thread gas consumption/quantization and conservation
   only where defined by AO. No original AO_Test save requirement; no universal
   conservative CFD claims; no performance refactor before numerical acceptance.

### Windows launch provenance (before any new live B05 arm)

Run from the repository root, clean source/staging (generated outputs excluded).
Use SDK 10, separate AO_DevTools checkout; no workshop mutation, no duplicate AO.

```powershell
$repoRoot = (Get-Location).Path
$head = (git rev-parse HEAD).Trim()
& ..\AO_DevTools\BuildAndDeploy.ps1 -RepoRoot $repoRoot
$m = Get-Content ..\AO_DevTools\artifacts\build\1.7\build-success.json -Raw | ConvertFrom-Json
if ($m.SourceCommit -ne $head -or $m.BuildExitCode -ne 0 -or $m.ErrorCount -ne 0 -or $m.RimWorldVersion -ne '1.7.5028 rev893') { throw 'Build identity mismatch' }
$ao = @($m.Assemblies | Where-Object Name -eq 'AtmosphereOverhaul.dll')
if ($ao.Count -ne 1 -or -not $ao[0].MVID) { throw 'Missing AO assembly' }
$dll = 'C:\Program Files (x86)\Steam\steamapps\common\RimWorld\Mods\Atmosphere_Overhaul_Dev\1.7\Assemblies\AtmosphereOverhaul.dll'
if ((Get-FileHash $ao[0].Path -Algorithm SHA256).Hash -ne $ao[0].SHA256 -or (Get-FileHash $dll -Algorithm SHA256).Hash -ne $ao[0].SHA256) { throw 'Build/deploy DLL mismatch' }
# Historical ordinary control only; no B04/B05 flags. Verify exact C-v1 fixture first.
# .\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -Scenario R11Sky -MatrixTrace -Measure 40 -CloseOnCompletion
```

Use existing `export_regression.py --root <isolated-regression-root> --output
<archive> --run-ids <exact run ids>` and `--include-incomplete` for failures;
independent readers and result manifests are authoritative for coverage. Keep
all raw evidence outside Git. Capture actual diff/commit, assembly hash/MVID,
base save hash, game version, scenario command and completion count. No
candidate launch is authorized by this document alone: B05a must freeze its
protocol and predeclared gates in the next patch. No automatic push or PR.
