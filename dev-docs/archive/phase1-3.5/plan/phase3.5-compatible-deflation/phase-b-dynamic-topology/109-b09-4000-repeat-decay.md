# B09-0020 — owner-approved 4000 Pa repeated decay trial

Read [94](94-b09-r01-decay-contract.md), [95](95-b09-high-pressure-feasibility.md), [106](106-b09-high-flow-transport-audit.md), [108](108-b09-4000-tracer-trial.md). 0019 actual single-cycle PASS. Owner explicitly approved 4000 Pa 40-cycle actual decay and isolated Scratch/Record 40Q. Retain prior limits and failure evidence; no general adoption, no new physics.

## Exact protocol

Reuse v13-r01-high-seed-tracer with B09_TRACER=1 AND B09_TRACER_REPEAT=1, explicitly emitted in launcher/run as b09TracerRepeat=true. Exact C v1 R10 RhsOnly, PreTickV1/SelectedV1, warmup zero, measure 40, no other probes. Nonrepeat v13 and v11 still require one measured cycle if tracer flag is set; v12 remains detached. Existing fixture/save pin, MVID, rollback and numerical gates unchanged. First Solve only: detached seed observation 4500 Pa/400Q and one initial coarse certificate. Subsequent Solve starts at ordinary accepted pressure/flow envelope 2000 Pa/40Q, without initial coarse and without enlarged seed observation. All 40 accepted iterate/Record envelopes 2000 Pa/40Q/40Q. Existing 24 sweeps, six coefficient callbacks and three scheduled coarse corrections per Solve; full direct/regional reference at 1,20,40. No pressure resets, clipping, RHS edits, retuning, retries or new physics. Existing raw residual or energy guards by actual operator. This is isolated authorization, not a physical limit or production admission.

## Transport witness

Inject 100 AO_BlindSmoke units once, at first authenticated queue drain, donor 2578 / receiver 2585, with same initial cleanliness, bridge identity and exact first-cycle independent validator as 108. No further injection. Continue receipts for both ports and all eight nodes, both flow directions, actual per-cycle amount reference, node-before (after existing rescale), node-after, take/give carry and final grid readback. Zero-unit take receipts and idle snapshots are observation-only, not new transport. Independent followup checker uses actual grid/port operands and existing bridge floor/cap/carry law, algebraic junction mixing including hold, and actual positive grid write crosschecks. Other gas transport or diffusion can change grid densities between queues; do not assert global species conservation. Carry/node state and intercycle grid changes are observations. No new gas species, physical model or substeps.

## Decay and thermal review

Require exact cycle/queue coverage, 240 producer ticks, 960 sweeps, old direct/regional gate and all recorded guard/transport laws. Preserve historical R10 physical screen. Report terminal delta=(p2578-p2585)*paPerUnit, terminal endpoints/flows/ticks, first/last/min/max, absolute rebound and final-five ratio. Existing diagnostic: first terminal positive, no terminal absolute delta above first, final-five max abs <=1% of first. It is a diagnostic, not formal R01 acceptance; report separate result even if failed. Nominal 4000 Pa is not measured same-stage delta0. Record thermal content proposed-minus-accepted, signed and absolute totals and maximum by port and field, not Joules/kg or proved lost heat. No new thermal cutoff. Retain source/thermal/trajectory histories; no inference of matched exogenous sources or full mass conservation. Do not authorize a cap increase or further run on failure.

## Exit

One Native attempt only, 40 cycles (240 producer ticks), max 960 sweeps, three pressure references and 40 tracer law checks (including independent mixing when active); four managed suites and RW17 build/deploy; estimated 90–150 s based on paced 0010/0012 and 0019, diagnostic I/O may add time. No commit. If verified, review conditional A conclusion and consolidate experimental admission/receipts before any general admission; physical HOLD, generalized R01 OPEN, A/B OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. Do not claim full conservation or generalized acceptance from this fixture.

## 0020 actual result

PASS bounded 40/40, 240 producer ticks, 960 sweeps, 240 unchanged-epoch callbacks, three direct/regional references PASS. See [110](110-b09-high-pressure-checkpoint.md) for evidence identity, quantitative review and outstanding gates. No physical approval or coverage amendment.
