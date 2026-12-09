# B08 — bounded FanLong / R01 engineering checkpoint

Status: B08-0008a reviewed; bounded evidence complete for the isolated 600 Pa experiment. **Integrated A/B OPEN; generalized R01 OPEN; D NOT RUN; Phase 4 BLOCKED.** Legacy default, RW17 primary. Read [master](../00-master-plan.md), [matrix](../02-regression-matrix.md), [80](80-b06-preclosure-audit.md), [90](90-b08-paced-fanlong-admission.md), [91](91-b08-r01-admission-audit.md). This is not final B closure, an admission-policy change, or a scope waiver.

## B08-0008a reviewed

Archive `AO-phase35-b08-0008a-20261209T114100Z-89ce47e9.zip`, SHA256 `eb316d468d1a8675d4b566237cf545a5aafa9983099129957b5b61b98e49d295`; CRC and 317/317 manifest entries independently checked; submitted managed/Python (850 PASS, 2 skipped), RW17 build/deploy and full common CLI replay PASS; no Native launch, 45.067 s. Assembly MVID `ee83b110-e970-4114-8187-37eb891aa4c9`, SHA256 `B6123F47F2D78E04D47C1C60A4F52D43289E2F967DB073D889C21334F97283C9`, identical to 0008. Original 40/40 cycles, 960 sweeps, 40 Record/queue, three selected reference and regional screens PASS; cap receipts 64Q then 39 x 20Q; first maximum observed scratch 47.008479Q, terminal 4.589122Q; later max scratch 3.911358Q, terminal .782204Q. No actual changed epochs in 240 scheduled callbacks. Original physical screen HOLD: initial 600 Pa >500 Pa, first grille flow 4.589Q >2Q. Post-cycle max pressure 287.617 Pa, temperature 19.334..21.111 C, wind .574 m/s. These are bounded observed results, not physical approval or general live admission. Full source/accepted transport ledger still OPEN.

## Reconcile original obligations, not new prerequisites

| Obligation | Disposition |
| --- | --- |
| FanLong R03/R04 | Three paced arms x350 pass original screens and fan/recovery; Affine vs Legacy final bathroom mean pressure differs 54.008 Pa. Not full accounting, not exact equivalence. Ordinary storage-floor discard managed-tested; zero Native discards in 0002. |
| Generalized R01 | Mandatory per matrix and 80; exact original AO_Test / 31-cell replay alone excluded by owner. 600 Pa isolated v9 bounded numerical/transport PASS, physical HOLD; 1600/4000 Pa OPEN. No generalized admission. |
| 1600 Pa | Historical ordinary control terminal 12.31Q exceeds 6Q; actual candidate not measured. Scratch relaxation alone cannot establish safe transport. |
| 4000 Pa | Initial pressure outside existing 2000 Pa hard envelope. Do not launch by widening limits without explicit design review/owner approval. |
| R10 and actual Jet | B07 matched R10 strong descriptive support; original physical HOLD retained. Legacy terminal Jet law defect demonstrated; Affine physical HOLD retained. |
| Arbitrary map admission and rollback | Existing bounded group-cap/lifecycle evidence only; production selection/fallback and Native cell-cap coverage OPEN. |
| Selected accounting / D | Selected B07 ledger only, not full B source/flow accounting or D; no implicit transfer or entry. |

The original generalized R01 gate remains binding. The current documents do not establish that the exact 1600 and 4000 Pa samples are individually immutable acceptance thresholds; they are historical high-pressure coverage/admission cases, and dropping them or redefining generalized coverage requires explicit owner disposition. No live-cap increase or safety policy change is authorized. Recommend stop blind cap escalation: preserve the completed engineering increment, then decide whether to continue bounded high-pressure admission research or formally amend coverage/sequencing (with open HOLDs and no production promotion). B09 can audit remaining evidence, documents and temporary structures without claiming gate closure; final B acceptance and D entry remain blocked under current contract. No automatic transfer of obligations.

## Checkpoint procedure

Starting from verified `f7a32c094236d51e4b0d3598fd85d826726a2451`, commit only exact non-generated accumulated B08-0003 through 0008a changes plus this documentation update. Reuse the 0008a replay evidence with original run ID; full common CLI and dedicated R01 reader, managed/Python tests, stage exact blob IDs and check whitespace, one local checkpoint commit, build/deploy for new HEAD and require identical RW17 DLL identity. No Native runs, no push, no reset on failure, generated paths remain unstaged. Actual new commit ID is taken from the returned evidence. This checkpoint preserves FanLong matched controls and 600 Pa bounded experiments together; it is not final R01 closure.
