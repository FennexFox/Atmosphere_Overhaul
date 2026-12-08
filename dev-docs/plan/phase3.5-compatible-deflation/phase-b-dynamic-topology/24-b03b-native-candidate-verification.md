# B03b — Native candidate projection verification (2026-12-08)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: four structural projection proofs accepted; SOR24 quality PASS,
Jacobi23 quality HOLD. Native rollback and full transport NOT RUN.
B03b remains open. No change to 0022 criteria, B03a cadence or production dispatch.

## Evidence and provenance

Developer archive `AO-phase35-b03b-candidate-projection-20261208T004526Z-2ibh_g52.zip`,
SHA-256 `f7d8747626901d702f7cfca22ea264c8beb9193ada879e5b15330ef6434e1cd2`.
Result `CANDIDATE_PROJECTIONS_COLLECTED`, `PROJECTIONS_ONLY`,
`qualityPassed=false`, `nonunitCoverage=true`, `sourceUnchanged=true`.
Base HEAD `29632fd7a93382f42420e8267a0ded770829ab80`, branch
`feat/phase35-a-atmospheric-correction`; RW 1.7.5028 rev893; SDK 10.0.404;
net10 reference pack 10.0.15, Release; exit 0, five prior warnings, zero errors.
AO assembly MVID `a40e8705-d9fd-47ec-b540-2c34c928ef3e`, SHA-256
`bb6b6e2304898a123811cff4ca1fde6adf999006f34baa64151ed7fdbef6dc27`.
Prepared C save SHA-256 `66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.
Outer manifest 24/24 entries verified; inner manifest 108/108 entries
verified. Expected source blob map 40/40, staged build-source map 21/21;
before/after source.json, staged/unstaged diff, status and untracked path
list byte-identical. Independent 0023 `inspect_candidate_export` replay
returned a dictionary exactly equal to the submitted candidate-metrics.json.
Re-ran all seven Python suites: 86/86 PASS. The bundle does not contain the
original DLL or save bytes or managed-test stdout: their declared identities
are checked, not an independent rebuild or re-execution of managed C# tests.

## Frozen gate disposition

All runs use normalized C, ambient 2000 Pa, duct seed 1 Pa, lobe difference
1600 Pa, divisor 1, no nozzle/active fan/sky port, 57992 interior active
rows; deliberate stop after Dynamic Record before gradient, no completed
cycle or transport authorization. Each arm has seven windows, six actual
X changes, epoch 1 -> 7, zero representation mismatches; no Z/beta/RHS
changes. Terminal hypothetical update restored. Independent exact port
block, coarse (where requested), epoch continuity, affine/Record and
window residual checks passed. Coarse ON: actual 8/16/final, one group of
35 duct-room cells. Coarse OFF: none. No claim of full nonport bitwise replay.

| Arm | RMS Pa | Max abs Pa | Terminal relative change | Quality |
| --- | ---: | ---: | ---: | --- |
| SOR24 off | 0.0534761088 | 3.1493809630 | 0.0009384011 | PASS |
| SOR24 on | 0.0534757799 | 3.1493809630 | 0.0009384011 | PASS |
| Jacobi23 off | 0.7379791775 | 68.1272947930 | 0.2191842049 | HOLD |
| Jacobi23 on | 0.7379791790 | 68.1272947930 | 0.2191842049 | HOLD |

0022 limits (RMS, max, relative): SOR24 (0.30 Pa, 5.5 Pa, 0.02), Jacobi23
(0.95 Pa, 38 Pa, 0.10). No change. Terminal drift is a diagnostic additional
update, not the final committed epoch. Same-epoch terminal consistency
passes for Jacobi too; its nonlinear quality gate fails.

## Localized diagnosis from original final fields

Recomputed represented diagonal (sequential float32 addition) and
unscaled Pa-equivalent residual from the binary, using binary64 arithmetic.
Both Jacobi arms peak at cell 5843=(93,23), +68.127294793 Pa residual;
cell 5844=(94,23), -64.319091577 Pa; cell 5841=(91,23), +42.222069182 Pa;
cell 5840=(90,23), -35.018265822 Pa; cell 5839=(89,23), +34.960846975 Pa.
The alternating signs indicate remaining short-wavelength corridor error.
Final X multipliers at cells 5835,5842,5844 respectively approximately
0.021190360, 0.033936255, 0.018556781; terminal probe changes them to
0.021778584, 0.026497964, 0.016877057. The largest relative change is
at X5842. Both SOR arms peak at (91,23), +3.149380963 Pa; only X5842
nonunit, final 0.009483918 -> hypothetical 0.009475018.
Coarse ON support is the separate 35-cell duct room, not the corridor.
Its correction improves the final port standard flow (SOR off/on
0.0730968752/0.0075851667 m3/s; Jacobi off/on
0.0780848610/0.0073952064 m3/s), but does not remove the identical
corridor residuals. This supports a localized smoothing/nonlinear
convergence concern, not evidence of a stale port or coarse factor.
Do not claim the exact cause of the Jacobi error is established by location
alone, or use this comparison as an independent physical reference.

## Next work and scope

Proceed with focused Native fault trials (Update, Scratch, Record) using the
accepted SOR24 projection path, preferably coarse on so scratch includes an
actual correction. Verify the owned mutation set against independently
captured before/after values and native reference/record flags, distinguish
fault-stage reachability from a generic early rejection, retain quarantine,
no cycle completion. Extend to Jacobi if needed to certify method-specific
mutation paths; its quality HOLD does not invalidate rollback testing.
Investigate the Jacobi corridor error from existing arrays/schedule before
proposing a separate bounded candidate; do not silently add sweeps, change
coarse support, alter thresholds, or drop Jacobi from the closure contract.
A limited actual SOR transport compatibility trial remains required after
rollback; Jacobi transport stays on HOLD until its quality gate is resolved
or an explicit scope decision is made. No general low-pressure transport
redesign, no Phase C reopening, no B04 entry, no source relocation or commit.
