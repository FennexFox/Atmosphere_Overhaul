# B07b-0005 — selected applied-input and transport receipts

Status: implementation prepared; local managed/Python/build and three Native arms NOT RUN. Read [82](82-b06-bounded-engineering-checkpoint.md), [85](85-b07b-scheduler-and-pacing-contract.md), [86](86-b07b-matched-observations-and-source-accounting.md). Physical HOLD remains; integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. No numerical/physical thresholds or production scheduling change.

## Accepted 0004 evidence

`AO-phase35-b07b-0004-20261209T072503Z-a57f086a.zip`, SHA256 `daf18868a83ad3a5d06f24a12860e3e39a4873d0c83ce4bc1b5e480baa855dd5`: CRC and 149 manifest entries checked; source snapshot blobs match next-plan. Four managed suites, Python 787 tests (785 pass, 2 skip), RW17 build/deploy, source audit pins and exact three-arm offline matched observation reproduction PASS. Same DLL SHA256 `5675835BDA860BAB1DD388E06EC2D5DBFA47EB064594AE0B973C314274B345D8`, MVID `5bda1b61-890a-4b55-a430-e7ff6b98ebae`. No Native runs, no commit; 29.079 seconds. No new physical evidence beyond 0003.

## SelectedV1 admission and read-only observation boundaries

Explicit `-B07bAccounting` requires `-B07bPacing` and the existing authenticated C v1/R10/40-cycle PreTickV1 contract. Launcher records `b07bAccounting=SelectedV1`; older pacing-only run unchanged. No setting, solve, cap, source application, transport arithmetic or scheduling policy is changed. No production new dependency, 1.7 is the primary platform. Hooks observe on the existing worker or main thread under existing ownership. No new wait, no additional task, no tick hold change. Missing queue identity or evidence fault fails this isolated experiment; do not retry automatically. Not a release path.

| File | Coverage and meaning |
| --- | --- |
| `b07b-sources.csv` | 3 full arrays (temperature, moisture, divergence) x prepared / after ground / after LocalForcing.BeforeStep / post exclusion immediately before Apply* calls. Length, finite scan, SHA256 over little-endian IEEE binary32 bits in map-index order, whole-array sum and four named-region sums (native delta units, not energy/mass). No arrays archived, digests are evidence of input identity, not independently recomputable from sums. |
| `b07b-use.csv` | Ground/source/projection use sites; elapsed ticks, settings dt, ambient absolute Pa/T/RH/wind, pressure acceleration, sunPower, counts of prepared beam/shaft/air mover commands. Counts are not complete command values or full exogenous history. |
| `b07b-state.csv` | Four named-region counts and sums of stored gauge Pa, Celsius, moisture field before/after source application, wall leakage, duct completion; same deterministic region index order. Differences are represented field changes, not accepted wall flux or conservation. |
| `b07b-thermal.csv` | Actual DuctSpread for temperature/moisture, per grille/field: source and Advect output, requested content, readback-derived accepted content from each actual DuctSetField write including fallback, weighted by the same DuctCellAmount definition. Eligible=0 rows explicitly mark skipped spread. AO internal standard-volume-weighted field units, not SI joules/kg. Includes rounding/clamping, not total network energy or mass balance. |
| `b07b-queue.csv` | Enqueue, drainBegin, drained for the identical in-process DuctGasStep reference, each grille Q, actual LastDt/substeps, port absolute Pa, sum of node Amount, drain species count. Receipt identity enforced at runtime; selected summary equality checked offline, not full array equality. |
| `b07b-gas.csv` | Every non-null gas definition visit, every take/give WriteGasDensity request and immediate readback (before/after, actual delta), port/index, base64 UTF8 species name. Explicit expected visit count on receipt, distinguish empty species list from omitted rows. Native density units, not SI mass; no inference from Q or empty queue. |

The validator requires exact per-cycle coverage, finite values, matching clocks, region shape, queue receipts and gas visits/writes; it reports digest match counts by stage and field, state changes, thermal content and per-species grid readback quantities. No new magnitude tolerance. `inspect_b07b_matched.describe` repeats raw same-tick trajectory differences on the new three arms. Existing pacing and R10 independent reference gates remain unchanged. Source differences are descriptive and may be endogenous; do not require bit identity across different state histories.

## Outstanding physical quantities and next decision

The raw wall leakage accepted mass/heat flux is not exposed by the snapshots; do not infer from regional sums. Full source command values, accepted divergence, pressure-dependent coupling, mist/oxygen, node/carry gas totals and whole-system accounting are not established. Same-tick callback visibility remains uncontrolled. If selected evidence is insufficient, identify missing quantity or fixed-input reference before authoring any additional experiment; do not import all Phase D work. No arbitrary all-state agreement criterion. Adapt to real Jet only after reviewing these three arms. Existing R01/FanLong and integrated gates remain open.

## Run plan

Three paced R10 arms (Legacy, CoupledCoarse, optimized Affine), 40 measured cycles each, 240 producer ticks per arm, zero warmup, Profile Off, SOR24, existing seed and game build pin. Stop on structural/pacing/reference failure; a bounded physical HOLD is evidence, not an automatic gate relaxation. New local wall estimate 3.5–5.5 minutes: previous paced arms 49.850/54.691/59.971 s, 37.789 s other overhead, plus unmeasured instrumentation. No commit. Preserve 0004 build provenance and archive all evidence on failure.


## 0005 reviewed / 0006 matched actual Jet pilot

`AO-phase35-b07b-0005-20261209T073750Z-75d29962.zip`, SHA256 `3d1bd0359a4d242184b4c6de15326c877e653f23aa8c923e3a488994828be8c1`, CRC and 350 manifest entries verified. Four managed suites, Python 797 tests (2 skip), RW17 build/deploy, 3 x 40 R10 paced cycles PASS for clocks, candidate independent reference and bounded physical screen. 194.542 s total, 48.132/51.386/58.631 s Native. All 120 use-site records match across arms; each pair matches 12/480 source digests (cycle 1 only), including 3/120 appliedInput; later differences cannot be assigned uniquely to endogenous sources from digests alone. Actual thermal readback affine sum absolute proposed 9.6356127635 temperature and 0.9971081431 moisture content; sum absolute proposed/accepted discrepancy 0.0000748312 and 0.0000112214 respectively, native units not SI. Two gas definitions visited, zero take/give writes in all arms; not nonzero gas validation. Mean gauge max differences A/B/corridor vs Legacy 1.371921/1.371365/1.370982 Pa; ductRoom vs CoupledCoarse 0.013518 Pa. R10 selected observations sufficient to stop further identical R10 runs, not full accounting closure or release of physical HOLD. Full exogenous history, wall accepted flux, same-tick visibility and nonzero gas ledger remain OPEN; whole conservation stays Phase D.

Next: [88 — paced actual Jet](88-b07b-paced-actual-jet.md).
