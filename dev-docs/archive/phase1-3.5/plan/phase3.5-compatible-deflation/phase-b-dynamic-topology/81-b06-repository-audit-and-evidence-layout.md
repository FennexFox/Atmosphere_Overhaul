# B06-0019 — repository review and affine evidence layout

Status: 0018 reviewed; layout smoke NOT RUN; integrated Phase B OPEN.
Read [80](80-b06-preclosure-audit.md), [master](../00-master-plan.md),
[matrix](../02-regression-matrix.md). No change to the owner amendments.

## 0018 evidence

Archive `AO-phase35-b06-0018-20261209T042426Z-ce9c6e2c.zip`, SHA256 `2e0cf26a17e26e2eefd69201bd7085f633c5cd3ff19ff2da8957310cb95f3daf`. Independently checked ZIP CRC,
1220/1220 manifest entries, 1096/1096 repository inventory bytes/hashes,
74/74 normalized postimage blobs and 45/45 actual dependency pin blobs.
184 documents, 912 source/config entries, 1809 repository paths; reported
omitted text candidates zero. 28 tracked and 38 untracked changed
non-generated paths, 400 generated changes excluded. Submitted four managed
suites PASS, 746 Python tests (744 passed, 2 skipped), RW17 build/deploy PASS;
identical 0017 MVID `fd5d40b2-15f3-4f45-8035-55e3f1e10137` and DLL SHA256
`48B8E8F0736A7BB4553762F7E57F22A6D27B64CFB8EE8E575B815A550F756B33`.
Submitted historical 0017 rollback/common/numerical replay PASS; physical HOLD.
Zero new Native launches; 43.696 s script. This is evidence review, not a new
independent runtime execution or a complete semantic audit of every line.

## Repository audit and disposition

Reviewed inventory and phase-marker index across all collected documents;
checked current roadmap, handoffs, status tables, root and validation READMEs,
Phase 4/5 dependency, A/D handoff and harness current entry. Scanned relative
Markdown path links against full path inventory (895 candidates; sole apparent
miss is inline mathematical `(Tg-Ta)` expression, not a file link). External
links/fragment anchors not independently validated. Historical measured results
and pinned model derivations stay historical. Update stale current pointers
rather than rewriting results. Current-facing docs now lead to this report.

| Area | Classification / disposition |
| --- | --- |
| AffineDynamicSolve, AffinePortLayout, GuardedPortBlock, DynamicOperatorEpoch, DynamicStateCheckpoint, DuctPreparationIdentity | Reusable numerical/operator/transaction core; retain Simulation and source-linked paths. |
| B04Affine | Bounded transaction, fixture-specific policy and evidence mixed in 966 lines. Extract 14 receipt/serialization methods verbatim into Regression/PhaseB/AffineEvidence; leave solve, pending state and catch/rollback ordering unchanged. Remaining inline failure evidence stays next to recovery owner. |
| B05Affine / B05RealJet | Bounded admission and actual coupling/source law, with pump identity/rollback. Retain while B/D obligations open; no generic eligibility, no deletion. Later separate reusable law from fixture policy only with matched regression. |
| B04ControlRows / MatrixTrace | Historical control and shared diagnostic infrastructure. Retain because existing readers and bounded replay still depend on it. No trace performance claims. |
| Regression/B06 projection, Regression/B03b | B06 actual coefficient qualification uses B03b live ownership/proof helpers (B03bCandidateWriteInitial/Final, B03bLiveCheckPressure/Sample). Not disposable; retain existing exact pin contracts. |
| Regression bootstrap, fixture, temporal, RunRegression.ps1 | Explicit protocol admission and identity guards are test infrastructure, not production dispatch; retain compatible historical requests. Consolidation beyond the layout change requires a separately scoped review. |
| RuntimeRegression Python readers | Preserve schema compatibility and immutable archived data. Source-linked managed tests do not compile the full adapter; retain RW17 build gate. |
| Generated obj/bin, local evidence, saves | Exclude from staging; no cleanup of user files or unrelated generated changes in this package. |

Extracted exact method ranges: B04Path, B04Header, B04Vector, B04FieldArray,
B04DoubleArray, B04IntArray, B04Number, B04Selected, B04WriteEnvelopeSnapshot,
B05EpochDigest, B05EpochField, B05EpochAudit, B04WriteRecord,
B04CaptureQueuedTransport. Original source reconstruction by reinserting both
ranges is byte-identical after LF normalization. Main adapter 966 -> 681 lines;
new partial 297 lines (including unchanged header/namespace).
No changed method bodies, wire formats, numerical guards, schedules, ownership,
source laws or production dispatch. Both game projects compile the shared tree
by glob; no source-linked project explicitly names the moved methods' file.
No standalone shared-tree relocation. Add an ownership/layout test and retain
all previous managed/Python tests; actual RW17 compile still required.

## Layout smoke plan (0019)

Apply on exact 0018 postimage with empty index; verify existing paths/blob pins,
new source snapshot, build/deploy and loaded DLL identity. Run two previously
approved R10 arms sequentially using the same prepared C v1 and unchanged
protocol: manufactured 17-group cap rejection (zero completed cycles, actual
owned rollback, no Record/queue) and normal R10 40/40, 13 groups/495 cells, 40
ordered partitions identical to 0016/0017, 3 independent direct references and
regional checks. The earlier 0017 historical replay remains separate; no
full long fan or other trial repetition. 2 launches, 40 expected completed
cycles, 900–1500 normal game ticks, Native ~1.6–2.6 min, total ~2.5–4 min.
Same receipt schemas, physical R10 HOLD retained irrespective of this smoke.
Layout pass is not a B closure or complete replay of every historical schema.

## Remaining gate decisions

Original B requires R01–R04 and selected source/flow accounting. 600 Pa
control scratch observation is not an actual affine rejection; no admission
or limit relaxation by assumption. 1600 Pa terminal >6 Q, original 4000 Pa
exceeds current cap. Full FanLong incomplete; represented direct solution
exceeds 2000 Pa, 0013 exact energy sign unclassified. No blind repeats.
R10/Jet physical HOLD and cadence confound remain; D full inventory NOT RUN.
Natural arbitrary-map admission and 4096-cell Native overflow untested;
manufactured 17-group rollback and managed caps accepted only as such.
R09 affine temporal sentinel remains untested (ordinary R13 controls passed).
Before formal B acceptance, owner must resolve any proposal to change gate
sequencing (especially Phase 4 cadence attribution before physical acceptance).
No automatic transfer of B duties to D, no new scenario prerequisites, no
production/default switch. Next review 0019 and resolve the mandatory gate
strategy; logical commit only after review of the complete intended change set.

## Reviewed follow-up

0019 layout smoke was independently reviewed PASS; see [82](82-b06-bounded-engineering-checkpoint.md) for actual run identities, numerical/rollback result, physical HOLD and current checkpoint instructions. The pending text above describes the historical 0019 preparation.
