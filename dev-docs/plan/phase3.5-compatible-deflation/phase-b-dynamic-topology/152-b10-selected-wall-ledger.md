# B10-0028 — selected wall production and delayed divergence ledger

Read [151](151-b10-ordinary-selected-accounting.md), [149](149-b10-direct-reference-and-gate-audit.md), [150](150-b10-inactive-selection-and-accounting-gap.md), [87](87-b07b-selected-accounting.md), [110](110-b09-high-pressure-checkpoint.md), and the original B/D matrix. 0027 verified; new local managed, full Python, build/deploy and Native execution NOT RUN. Legacy default; integrated A/B, generalized R01, active-port no-coarse Native and B selected accounting OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED. No new production authority or recovery.

## Specific missing quantity

`LocalAtmosphereEngine.WallLeak.cs` at base `f30614e37c3df0944af78eeadef85bdc3894bb34` (blob `30388bd47e4578feacb316cceccb8caad2afe239`) applies paired heat directly to stored temperature, moves moisture by the existing share, and changes receiving oxygen one-sidedly. Air flow is not immediately added to stored pressure: it accumulates as float32 standard-volume proxy in `wallLeakVolume`; in the next `ProjectAndFinalize`, `AddWallLeakSources` converts pending v to `externalDivergence += v / (TimeStep * PressureAccelerationScale) / ObstacleMask` or discards it if the denominator/mask rejects. It clears pending volume. Therefore snapshots or a net volume sum alone cannot establish consumption or quantify float32 loss.

## Implementation boundary

Only the already authenticated SelectedOrdinaryV1 C-v1/R10 ordinary direct observer gets an additive `b10-wall-ledger.csv`; all existing receipt schemas and historical inspector contracts remain intact. Two buffered append operations per cycle (consume and produce), including explicit zero-row end markers. No per-pair IO. Record signed requested change and actual before/after for every effective heat, pending-volume and moisture endpoint write, receiving oxygen write, and each nonzero consumed pending cell including rejection. Use actual producer elapsed ticks; consume denominator checked against projection use receipt. No changes to wall arithmetic, masks, coefficients, source scheduling, thermal expansion, caps, solver, tick hold or physical thresholds. Audit is isolated; no new public option.

Offline verifier requires ordered exact cycle coverage, marker row counts, unique paired endpoints, cancelling proposed paired increments, represented binary32 readback for additive writes, delayed per-cell volume continuity across all measured cycles, and denominator/mask conversion. Initial inherited pending and final outstanding pending are explicit, not assumed zero. Report signed and absolute readback, unapplied quantities, discarded volume and represented divergence-volume discrepancy separately; oxygen is descriptive, not an additive conservation check. The ledger does not prove the physical wall source law, the full pressure-side accepted flux or total heat/mass conservation. Full exogenous command history, accepted divergence outside this wall contribution, thermal-expansion and node/carry/source-law accounting remain open. A zero-event actual run would establish coverage only, not nonzero wall qualification. No automatic gate transfer to D.

## Run plan and next decision

One authenticated C-v1 R10 200/200 Pa, RhsOnly, OrdinaryDirect, SOR24, 40 cycles, Profile Off, zero warmup, no pacing/B05/MatrixTrace, `-B10SelectedAccounting`. 960 sweeps. Python 972 total expected (970 PASS/2 SKIP), 5 managed suites, RW17 build/deploy once, exact fixture/assembly/source pin checks; replay both existing selected and new wall ledger. Estimate 115–165 s total based on 0027's 114.478 s; extra wall instrumentation overhead unknown. No commit/push or repeat on failure. Reuse existing 0025/0026/0027 evidence for other arms. If the wall data are adequate, stop identical R10 replays; prioritize active-port no-coarse actual qualification and explicitly reconcile remaining B-vs-D accounting obligations against the original matrix before a logical checkpoint. Full phase/PR audit still pending.

## 0028 reviewed

`AO-phase35-b10-0028-20261210T125553Z-981884bc.zip`, SHA256
`2f7a05bfe81e4ec45ea5538adc4e1ca879ad24e00af3f053d2d130d6c01e6bcf`.
CRC, 126 manifest payloads and 48/48 normalized Git postimages independently
verified. Python 970 PASS / 2 SKIP, five managed suites, RW17 build/deploy
reported PASS. Assembly SHA256 `83F0BB7981DE77B9180D1B7C9181BF3D0EE84D0DA2B3FD01ABD464770BF593C4`,
MVID `9d85a39b-b908-4b26-922c-924ab7479bb3`. 40/40 ordinary R10 cycles,
960 sweeps, 55.366 s Native, 118.095 s overall. Independent replay of the
wall/selected inspector exactly reproduces submitted JSON (140617 wall rows,
80 Record-port pairs). Absolute endpoint proposal/readback for heat
380.72785816/380.72782707, volume .020418025775/.020418025776, vapor
.09119955758/.09030270576; oxygen absolute proposal .01298331832 and zero
represented readback. Absolute consumed pending .019559808293, represented
volume .019559777690; sum absolute per-cell conversion discrepancy
1.08719335344e-6, discarded volume zero. Final pending absolute sum
.00084823150235 over 779 entries. These are AO native quantities, not joules
or physical mass. Readback shows nonzero delayed wall volume; no missing
cycle or unaccounted disappearance in the measured representation. Pending
is not inherently a loss. Oxygen quantization/one-sided exchange, pressure-side
realized wall mass, thermal expansion, full exogenous history and accepted
transport remain open. No extra identical R10 replay; no gate relaxation.

Next: [153](153-b10-active-port-no-coarse.md).
