# Phase 3.5 — A/C consolidation and pre-merge cleanup

> Historical pre-merge snapshot. B04 has since been implemented within bounded SOR24 scope; use the [current handoff](01-progress-and-handoff.md) for next action. A integrated acceptance remains OPEN.

Date: 2026-12-08. Reviewed remote baseline
`a7d382eb3684911c60eeefe24aeeca0dce3cc62b` (B03b closure already present).
This increment is a documentation consolidation and source-layout cleanup,
not a new numerical algorithm or a new phase. A integrated acceptance stays
OPEN, C stays CLOSED within its frozen passive scope, B03b stays CLOSED
within its existing bounded scope. B04–B06/D remain NOT RUN. Legacy default.

## Current implementation inheritance

| Foundation | Kept behavior | Next responsibility |
| --- | --- | --- |
| [A](phase-a-atmospheric-correction/21-a-consolidated-disposition.md) | Disjoint closed atmospheric supports, complete optional aggregate partitions, represented residual and stored-energy checks; frozen schedule experiments separate. | Integrate with the changing combined operator and preserve A support gates; no assumption of general acceptance. |
| [C](phase-c-base-coupling/28-c-consolidated-disposition.md) | Frozen implicit unique-port-cell block, optional consistent coarse correction, actual final affine flow/Record and bounded rollback. | Base core reused by B; do not reopen C or broaden old fixture guards. |
| [B03b](phase-b-dynamic-topology/43-b03b-closure.md) | C core per coefficient epoch, weighted nonport Jacobi and extended transaction, terminal probe/Record, bounded passive one-cycle transport. | B04 true inter-step topology and preparation identity; B05 excluded boundaries; B06 integrated matrix. |
| [D](phase-d-physical-accounting/README.md) | No new integrated physical approval. | Separate stage-local ledgers, matched trajectories, physical proxies and conservation claims. |

Keep the distinction between the A old coupled LU/backtracking path and C/B
`GuardedPortBlock` represented Galerkin path. Equal algebraic intent does not
imply bitwise identical arithmetic or the same support/acceptance policy.
The B03b frozen component support is not A's arbitrary MultiAggregate or
isolated correction. The new solver remains experimental; no common-source
relocation, production default, pressure model, performance or cadence change.

## Source inventory and disposition

All paths here relative to `1.6/Source/AtmosphereOverhaul/`.
The four moved partials are identical Git blobs before and after relocation.
They keep their namespace, type, calls, guards, and wire schemas.

| Source or feature | Action and justification |
| --- | --- |
| `Simulation/LocalAtmosphereEngine.FrozenPressure.cs` | Move to `Regression/PhaseA/`; fixture session, frozen row/history capture, export. |
| `Simulation/LocalAtmosphereEngine.FrozenCoupled.cs` | Move to `Regression/PhaseA/`; conditional coupled capture, post-smoothing/terminal experiment path. |
| `Simulation/LocalAtmosphereEngine.RestrictedAtmosphericCorrection.cs` | Move to `Regression/PhaseA/`; frozen session correction and evidence only. |
| `Simulation/LocalAtmosphereEngine.GuardedPortBlock.cs` | Move to `Regression/PhaseC/`; fixed guarded Native replay, rollback and shared helpers. B uses `GuardedSame`, request/evidence helpers; retain exact file. |
| `Simulation/FrozenPressureRows.cs` | Keep: used by runtime atmospheric correction, detached proposal and source-linked tests. |
| `Simulation/RestrictedAtmosphericSupport.cs` and `LocalAtmosphereEngine.RestrictedAtmosphericSupport.cs` | Keep: real support classifier and live-array adaptation shared with runtime path. Frozen classification reporting is still used. |
| `Simulation/RestrictedAtmosphericCorrection.cs` and `LocalAtmosphereEngine.RuntimeAtmosphericCorrection.cs` | Keep: actual restricted proposal and measurement-owned runtime candidate; not merely temporary diagnostics. |
| `Simulation/LocalAtmosphereEngine.CoupledCoarse.cs` and `LocalAtmosphereEngine.CoupledCoarseSolve.cs` | Keep: existing coupled operator, optional native aggregate refinement, energy/storage guard, correction commit. |
| `Simulation/GuardedPortBlock.cs` | Keep: shared C/B numerical core, source-linked tests. |
| `Simulation/LocalAtmosphereEngine.CoupledDucts.cs`, `Compressible` and `MatrixTrace` partials | Keep: shared dispatch, actual solver, instrumentation boundaries including CBaseSweep. |
| `RimWorld/AtmosphereMapComponent.Regression*.cs` | Keep: common fixture and lifecycle, not phase-local disposable code. |
| E4 measurement and earlier phase harness | Keep: shared instrumentation/reproduction; no timing policy change. |
| `Tests/AtmosphericSupport`, `AtmosphericCorrection`, `FrozenPressure`, `CoupledPressure`, `GuardedPortBlock` and `RuntimeRegression` | Keep source links and validators; no removal of rejected-case tests. |
| `Tests/RuntimeRegression/audit_*`, `inspect_*`, `compare_atmospheric_roundoff.py`, `frozen_schedule.py`, `terminal_projection_reference.py` | Keep historical and reusable independent analyses. Counterfactuals remain offline and cannot enable a runtime candidate. |
| `Tests/RuntimeRegression/RunRegression.ps1`, `RunGuardedR14C.ps1` | Keep original fixture restrictions and replay flags. |
| `Tests/RuntimeRegression/run_b03b_baseline.py` | Update only C adapter path in the existing 50-source pin map, not expected content, tolerances or branch/fixture rules. |
| `test_phase35_ac_layout.py` | New 3 structural checks: one owner per moved partial, shared-core/project links, C adapter pin. Not numerical tests. |

The 1.6 SDK default compile glob and 1.7 explicit recursive shared C# glob
include the new paths. Source-linked managed tests still use the unmoved core.
This is a directory boundary, not independent regression assemblies. No
live experiment was retired: unlike B03b's manufactured override, the A/C
frozen and guarded modes are retained reproducible controls. No evidence ZIP,
log, DLL, obj/bin or unrelated file is part of this patch. Do not delete a
shared helper solely due to a historical name. Further evidence/core split
may be considered in B04/Phase 4 if justified; not required for this merge.

## Document-by-document review ledger

The existing A (20 Markdown files including README) and C (6 Markdown files
including README) records remain authoritative for their original evidence.
Their historical snapshot banners from B03b are retained. README entry points
are updated; superseded instructions are not silently rewritten into PASS.

| Existing record | Current treatment |
| --- | --- |
| A README | Update: bounded status, disposition/summary/handoff first. |
| A design 01 | Original support/correction contract and A00–A10; keep as plan, not blanket acceptance. |
| A design 04 | Retain classifier invariants and initial support test evidence. |
| A design 05 | Retain first frozen opt-in correction; runtime version described in current summary. |
| A design 07 | Retain first MultiAggregate design and eligibility; later 09 guard and 10 runtime evidence supersede old next-action language. |
| A experiment 06 | Retain projected residual/roundoff proof, not universal tolerance. |
| A experiment 06a | Retain rejection reasons and positive exact endpoint gap; final-store envelope is not a propagation proof. |
| A experiment 08 | Retain original 38-run protocol, not current launch requirement. |
| A experiment 09 | Retain pre-guard failure and uniform-storage intervention; 10 records results. |
| A experiment 11 | Retain frozen history evidence and strict-gate distinction. |
| A experiment 12 | Retain SOR arithmetic reproduction and observed discrepancies. |
| A experiment 13 | Retain coarse arithmetic certificate; not production claim. |
| A experiment 14 | Retain precision intervention counterfactuals and failed equal-budget endpoint. |
| A experiment 15 | Retain schedule screen; not selected default. |
| A experiment 16 | Retain holdouts/counterexamples; no general dominance. |
| A experiment 17 | Retain post-smooth protocol, not default. |
| A experiment 18 | Retain restricted result and conflicting norm trends; terminal follow-up is 19/20. |
| A experiment 19 | Retain terminal protocol and actual extra work. |
| A verification 10 | Retain 38-run evidence, SHA identities, paired CSV and limitations. |
| A verification 20 | Retain eight-arm terminal evidence, exact store certificate and conditional scope. |
| C README | Update: closed scope, current summary and handoff first. |
| C design 23 | Retain stationary comparison including limitations of adaptive relaxation. |
| C design 25 | Retain historical nominal/rollback design and evidence; current B weight and relocated path in new C summary. |
| C experiment 24 | Retain bounded first-sweep reconstruction, not implicit full-map result. |
| C experiment 26 | Retain original failures, diagnostic scope and bounded R14-C success. |
| C experiment 27 | Retain 29/29 managed closure and scope amendment, no reopen. |

New A disposition/technical summary/handoff, C disposition/technical
summary/handoff and this integration audit consolidate those records without
copying stale next-action instructions. The phase master and progress handoff,
B technical summary/B04 handoff, and RuntimeRegression README link the new
structure. Existing B03b closure and historical source-path records are
preserved; they refer to their original revisions.

## Verification boundary for this layout increment

Local static/independent Python validation: RuntimeRegression 585/585
(including 3 new layout tests), CoupledPressure 12/12. No C# method bodies
changed. Verify source relocation and staged build paths plus fresh RW17
DLL identity. On the developer system run all source-linked managed projects
and the following bounded existing smoke arms: A runtime MultiAggregate
(C Default 1 cycle; not evidence of genuinely refined support), A frozen
terminal (C Default 200 Pa), C no-coarse SOR24/Jacobi23, B03b nominal no-op
SOR24/Weighted23. Ordinary launcher validators and B03b collector must pass;
retain run exports and report exact revision/build identity. The four A/C
smokes are not the original full matched matrices. No renewed R14-C live
stiffness, fault/transport matrix, or numerical retuning is needed for
byte-identical relocation unless a concrete regression is found.

**Post-relocation smoke: PASS (0046, 2026-12-08).** The initial 0044 managed
invocation passed AtmosphericSupport (40 assertions), AtmosphericCorrection
(22 assertions) and FrozenPressure, but CoupledPressure failed to compile:
its source-linked CoupledDucts caller references B03bObserveSample, which
was missing from the synthetic harness. 0045 added the matching no-op
stand-in in `Tests/CoupledPressure/Harness.cs` (blob
`711aede4df1f3a0630a266f7999fe80c37dd7321`); no game code changed. The
subsequent developer execution reached all six Native smoke arms after the
remaining managed/Python commands and the build; their full console outputs
are not included in these archives. The build manifest records zero errors
and five warnings. No independent managed compile was performed here.

Launch HEAD `a7d382eb3684911c60eeefe24aeeca0dce3cc62b` plus 0044/0045
worktree, not a clean revision or final commit identity. RW 1.7.5028 rev893,
SDK 10.0.404, ref pack 10.0.15. Common DLL MVID
`a8d2687e-02b2-48e7-971b-d8c0d05a0ce2`, SHA256
`c4959a99ebfe9c0da07e5502a1b8ae8909e3d7ec34b1b90f0b4e96dd53f9a038`.
Common C Default prepared save SHA256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.

- `AO-phase35-ac-cleanup-20261208-133902.zip`, SHA256
  `9e8396c02049afca5653c595607e75ebd95fadec55192409c63f5a20202ad2d3`:
  86/86 listed file sizes/hashes, four completed one-cycle runs, ordinary
  and relevant matrix/frozen/guarded inspectors independently PASS.
- `AO-phase35-b03b-nominal-no-op-20261208T043908Z-jaogmyz6.zip`, SHA256
  `2ab4e3a5f7030a09a7f2c49a5821a3d1c51fad168fc39b49354d73b597cd4a71`:
  20/20 outer, 54/54 inner files, 50/50 pinned source and 23/23 build
  source blobs, identical before/after source snapshots. Independent raw
  replay exactly matches the submitted metrics and the 0042 accepted
  nominal reports except run IDs. The three additional moved A partials
  are checked by the local 0044 build gate; the B03b archive itself only
  serializes its 23 build-source pins. Actual accumulated tracked diff
  (13 paths) matches the reviewed postimages in an isolated index; 14
  untracked source/document SHA256 values match the reviewed files (allowing
  Windows CRLF). All 26 0044 postimage paths plus 0045 harness agree.

| Arm | Run ID | Independent result |
| --- | --- | --- |
| A runtime MultiAggregate | `20261208_133610_811_650e94d2b3844d0483e8ccef645953fb` | 3/3 coarse, 6/6 atmospheric operations accepted; zero refined corrections, zero final recorded-flow gap. |
| A frozen terminal | `20261208_133656_758_183348dc9064442dbdbe9b4a98f52ad6` | 8316 isolated cell-stage outputs replayed; both terminal shifts applied; isolated energy error 0.0005506179427039384, conditional duct energy error 5.9834171635269924e-9, duct RMS pressure error 0.0005378369118703975 Pa, identical to historical 200 Pa values. |
| C no-coarse SOR24 | `20261208_133740_242_d3667797f53e4fac932baa852f19444e` | 48/48 exact port stores, 24/24 descents, Record accepted. |
| C no-coarse Jacobi23 | `20261208_133821_666_bc3291d35365439e8e32f33db25b2143` | 46/46 exact port stores, 23/23 descents, Record accepted. |
| B03b nominal SOR24 | `20261208_133909_651_c98b9a54e8f54f2e8ba71bcc736e73eb` | Six no-op updates, epoch 1, bitwise fixed reference, zero completed transport cycles. |
| B03b nominal Weighted23 | `20261208_134010_583_23fb0621cc4e4b149fa033a83d719e3d` | Same no-op/epoch/fixed-reference verdict, zero completed transport cycles. |

The ordinary A/C export reports validatorStatus=not_recorded and four
missing isolated Player.log warnings; the independent revalidation supplies
validator results, not missing log content. No original DLL/save bytes,
RW16 build or full new matched-matrix/long-run/physical gate is supplied.
Accept the source-layout and test-harness increment only. A integrated
acceptance remains OPEN, C and B03b remain CLOSED within their existing
scopes. B04/B05/B06/D remain NOT RUN; Legacy default. No further repetition
required absent a concrete defect. Commit code/test and documentation by
explicit paths, preserving the closed B03b checkpoint; no automatic push.
