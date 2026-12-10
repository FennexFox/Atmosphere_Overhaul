# B10-0027 — ordinary selected source/flow accounting

Read [150](150-b10-inactive-selection-and-accounting-gap.md), [149](149-b10-direct-reference-and-gate-audit.md), [87](87-b07b-selected-accounting.md), [88](88-b07b-paced-actual-jet.md), [110](110-b09-high-pressure-checkpoint.md), and original B/D gates. Legacy default; generalized R01, active-port no-coarse Native, integrated A/B and physical HOLDs remain OPEN; D NOT RUN, Phase 4 BLOCKED. No new production authority, physics, caps or sweep schedule.

## 0026 review

`AO-phase35-b10-0026-20261210T122438Z-f67e433b.zip`: CRC and 189 manifest entries, 40/40 normalized changed blobs independently verified; 77 pins reported PASS. Python 956 PASS/2 skip, 5 managed suites, RW17 build/deploy PASS. DLL SHA256 `5209913E853952BD31BBDF8113B2649D0725C00ECEC79C4EEC128D905A962E0C`, MVID `2233b922-14b3-4eed-a70e-c873623ee3ae`. 40/40 R09, 80 NoCoupling registry/graph decisions, PackedSor, zero grille flow, 260 measured ticks, 960 sweeps, 50.564 s Native / 122.579 s overall. This is inactive dispatch, not active-port no-coarse qualification.

## Reuse Jet evidence rather than replay

From 0025 direct Jet raw terminal rows (1/20/40) and all 40 jet-window/jet-control receipts: 1440 rate-to-scaled-volume observations meet the prior 3e-6 relative/1e-8 absolute conversion check (max abs difference 6.0e-10). Accepted volume is within historical bound on every row, total scaled and accepted each 4.0838541343 cell-volumes. All 108 selected endpoint/rate joins agree within CSV precision (max rate difference 4.515e-10). Not full source history or mass/heat conservation; 6.02545 C min remains HOLD. No repeat Jet, FanLong or 0025 reference arms.

## 0027 implementation (NOT RUN)

Explicit `-B10SelectedAccounting` on authenticated C v1 R10, OrdinaryDirect, RhsOnly, 200/200 Pa, 40 cycles, SOR24, Profile Off, no warmup/pacing/MatrixTrace/B05. Separate `SelectedOrdinaryV1` metadata; historical `SelectedV1` remains paced with six ticks per cycle. Reuse six existing selected receipt files and read-only hooks. Ordinary clock records actual elapsed producer ticks and actual sync; no fence or tick hold. Verify every source/state/use/queue/thermal/gas receipt with existing accounting inspector using explicitly validated actual elapsed vector; historical default remains six. Add 80 pretransport Record rows at the actual projection boundary, compare exact solver-unit conversion FRecorded/FPerQ to the same queued Q and drain summaries. Report signed standard volume Q*dt per port, signed/absolute unapplied thermal content, selected source input vs stored temperature/moisture field change. Do not equate field deltas or native content to physical joules/mass. Gas visit coverage is not nonzero gas transfer qualification. Actual cadence instrumentation may alter tick counts; no direct matched Legacy comparison or physical gate release. Existing selected source/flow gate is narrowed but not closed: full accepted wall flux, complete exogenous command history, divergence accounting, node/carry and source-law validity remain explicitly missing. No arbitrary threshold tuning; no automatic transfer of B obligations to D.

One Native run x40, 960 sweeps, 480 source / 960 state / 120 use / 240 queue / 160 thermal / 80 Record-port rows, variable gas visits. Python 962 tests expected, 5 managed suites, RW17 build/deploy once. Estimate 100–150 s total based on direct R10 and historical selected accounting; actual instrumentation cost unmeasured. No commit or push. Full whole-repo phase closure audit remains pending.

## 0027 reviewed

`AO-phase35-b10-0027-20261210T123650Z-16f53871.zip`, SHA256
`2bee18f1d8b8904332ad3ccbc947fc0cddb810982019300ab2ef9bfedc4a8a37`.
CRC, 207 manifest payloads and 44/44 normalized Git postimages independently
verified; 78 pin checks reported. Python 960 PASS / 2 SKIP, five managed
suites, RW17 build/deploy reported PASS. DLL SHA256
`8C602BB8AEC53A43CF48B9D3BC2D8103541F7EB0345FBCF1DDE4A01AF73FD1C9`,
MVID `d33970ef-61cf-4764-8d98-7fe77009a7b7`. 40/40 direct R10 cycles,
960 sweeps, 589 start-to-end game ticks; 582 producer ticks summed over
40 actual elapsed intervals (6/12/18/42 ticks; 1/25/13/1 occurrences).
Native 53.189 s, overall 114.478 s. Independent re-execution of the submitted
accounting inspector exactly reproduces the submitted report. 480 source,
960 state, 120 use, 240 queue, 160 thermal and 80 Record-port receipts;
queued signed standard volumes -0.5622408347708853/+0.5622408347708852.
Absolute unapplied temperature content by port 8.41673486e-5 / 3.62047451e-6;
moisture 1.19163301e-5 / 4.82289683e-7, AO native units. Two species visited,
zero gas writes; beam/shaft/air-mover counts zero at all use sites. No full
exogenous-history match, accepted wall flux, nonzero gas transport or
whole-system conservation established. Do not multiply Q by elapsed producer
ticks; the actual transport dt is logged separately. Physical HOLD retained.

Next: [152](152-b10-selected-wall-ledger.md).
