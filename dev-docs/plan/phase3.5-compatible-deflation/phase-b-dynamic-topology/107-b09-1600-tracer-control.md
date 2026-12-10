# B09-0018 — owner-approved 1600 Pa nonzero tracer control

Read [106](106-b09-high-flow-transport-audit.md), [101](101-b09-r01-1600-record-trial.md) and [95](95-b09-high-pressure-feasibility.md). 0017 archive `AO-phase35-b09-0017-20261209T222650Z-75b6ed26.zip` SHA256 `341ecbeb9e888c83f6176a25b2ecec4df8fc20591796e4f0bab1eeb4f6b40257`, 10 manifest entries, PASS. Owner explicitly approved one measured 1600 Pa nonzero tracer cycle, not 4000 Pa transport. No new cap, solver, model, or timing change. Reuse v11 with explicit `B09_TRACER=1` only, exact isolated C/R10/RhsOnly, PreTickV1/SelectedV1, zero warmup, one measured cycle, original 20Q Scratch/Record and 2000 Pa pressure; one initial coarse, 24 sweeps. Historical v11 remains 40 cycles. All other protocols unchanged.

Seed existing `AO_BlindSmoke` bridge species to 100 density units at donor cell 2578, after pressure Record and immediately before gas consumption, while the authenticated queue is being drained. This is a deliberately isolated transport control, not a test of gas evolution during the preceding pressure step. Require the two known ports, positive donor flow and negative receiver flow, clean zero donor/receiver density, zero node concentrations and carry, and cap >=100. No new species or pressure/source injection; fail closed rather than substitute species or change seed. The ordinary bridge law remains intact. Record original SelectedV1 rows plus b09-tracer.csv; amounts are grid-density units, not SI mass. `index` is node/chain/key/port index by stage; `cell=-1` for non-port rows; a..h schema:

| Stage | a..h (unused values zero) |
|---|---|
| amount | old ref present, old ref, current amount |
| seed | previous density, seed request, actual readback, cap, bridge flag |
| nodeBefore/nodeAfter | concentration, amount ref, node key, node chain |
| port | key, Q, dt, PortAbs, density at consume, take carry, give carry, cap |
| chain | start key, end key, Q |
| key | key node |
| take | density, unconstrained demand, prior carry, integer take, new carry, actual grid density, volume, inlet concentration |
| give | receiver, offered, prior carry, room, integer give, new carry, actual grid density, total |
| finalPort | actual density, take carry, give carry, inlet concentration, offered |

Offline check: exact one-cycle numerical/clock/queue/SelectedV1 coverage, one direct reference and regional gates, 0 < Q*dt/A < 1, bridge floor/cap/carry and grid readbacks, independent junction mixing equation with hold=1e-6 using actual key/chain/port operands and node before/after. Compare both write rows against SelectedV1. This validates the represented bridge transfer law only, not full species conservation, atmospheric mass or global source ledger. No physical acceptance, coverage amendment or production permission; A/B and generalized R01 OPEN, Phase D NOT RUN, Phase 4 BLOCKED, Legacy default. Remove or consolidate temporary instrumentation at B09 closure, preserving historical evidence. No automatic 4000 Pa live run or retry.

## 0018a — launcher recovery (not a solver failure)

0018 archive `AO-phase35-b09-0018-20261209T223626Z-d99fffe2.zip`, SHA256 `992773f49a4c24850c749717bbb8821be65cfc80c362e34ce9c57679c85c13aa`; 38 manifest entries verified. Patch, Python (870 PASS / 2 SKIP), four managed suites and RW17 build/deploy passed. One launch failed at `TryAutoRegression`: `Unsupported isolated B05 affine boundary trial.` No completed measurement or tracer receipt. The launcher populated `$vals['B09_TRACER']` but omitted `B09_TRACER` from `$keys`, so it did not export or restore the request. The one-cycle request was therefore rejected by the historical 40-cycle guard. Add the key to the existing set/restore list; add a regression check for this wiring. No C# change, cap change, admission relaxation or new transport algorithm. Close the failed isolated client without saving before one explicit retry of the same owner-approved 1600 Pa control. Preserve the failure and all prior evidence; no 4000 Pa transport, no physical approval or gate waiver.

## 0018a result (historical control)

Archive `AO-phase35-b09-0018a-20261209T224032Z-10abca65.zip`, SHA256 `f5364a8607acc070124f4dd80c2343ca57bbe6a9ef96925f784e29c23c5416fb`, 60 manifest entries verified. PASS: one cycle, six producer ticks, 24 sweeps, reference/regional gates, SelectedV1 and independent mixing. 871 Python PASS / 2 SKIP, four managed suites and RW17 deployment PASS. 100 donor, 54.807783555 requested, 54 taken, 46 remaining, take carry 0.807783555; offered 53.999978070, 53 written, give carry 0.999978070; eight node concentrations 21.929759907. Elapsed 76.858s. Not full conservation or physical approval. See [108](108-b09-4000-tracer-trial.md) for the separately owner-approved 4000 Pa single-cycle trial.
