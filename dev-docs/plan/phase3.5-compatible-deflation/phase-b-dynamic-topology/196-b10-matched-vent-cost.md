# B10-0066 — Ordinary VentCycle cost comparison

**Current Immediate throughput is inadequate for a six-tick cadence on this fixture at 60 ticks/s.** This is a feasibility finding on a development machine. No new acceptance threshold, optimization, production selection or game-wide frame-time claim.

## Matched workload

Two isolated RW1.7 launches budgeted 1–2 minutes each. Reload the same [191](191-b10-immediate-vent.md) B v4 save. Legacy first (40 × 24 Packed SOR), Immediate second (40 × 36 Krylov and seven guarded sweeps). Same DLL, zero warmup, interval 6, start tick 6, 200/200 Pa seeds, stopped fan and vent open for solves 11–30. Initial room, flow and topology observations matched. Immediate passed all six selected sparse references, projected groups and original B06 physical screen. Legacy supplies timing and trajectory only. Later game clocks and numerical trajectories differ.

Time SolveCompressible on the worker. Time the full main-thread CollectFinishedTasks calls including polls and drain work, excluding evidence export. Concurrent Gen0 counts are process-wide. Exclude 1/10/11/30/31/40 from both timing samples due to large Immediate terminal exports. Use adjacent retained observations for median synchronized spacing. Full-window ticks include all cycles and diagnostic overhead.

| Metric | Legacy | Immediate |
| --- | ---: | ---: |
| Worker ms, min / median / max (34 each) | 2.72 / 4.09 / 16.88 | 171.57 / 232.42 / 315.00 |
| Above 100 ms | 0 | 34 |
| Gen0 increments during retained solves | 1 | 8 |
| Median after solve 10 excluding observed Gen0, ms (n) | 3.58 (25) | 213.50 (22) |
| Collection calls / peak ms | 220 / 0.071 | 586 / 0.174 |
| Median synchronized spacing, ticks | 6 | 17 |
| Arm to end ticks, 40 cycles | 276 | 730 |

The worker median ratio is 56.81 on these runs. The nested prepared Immediate solve alone took 228.82 ms median. Median time outside that scope was 3.37 ms. All retained solves built one factor each. Preparation reuse within a solve, removing snapshot cycles and excluding observed collections have not eliminated the problem. The timer does not separate all internal diagnostic copying from safety checks or Krylov work. Collection is a broad main-thread span, not a direct wait counter or a frame profile. One pair cannot determine a universal ratio. [188](188-b10-immediate-cost.md) and [190](190-b10-immediate-r02-entry.md) independently support the direction of the risk.

At 60 ticks/s six ticks allow about 100 ms for the entire cycle. The observed worker median alone would need to fall by about 57% just to reach that duration. The historical Phase 4 Packed SOR priority predates Immediate and needs remeasurement before investment. Slower completion also changes elapsed simulation time, so a late cost fix could invalidate ordinary-clock physical comparisons.

## Historical proposal approved in 0067

Keep Phase 4 optimization gated. Recommend an explicit narrow exception to prototype cost reduction on frozen, already validated inputs before expanding integrated B/D runs. First attribute prepared work and allocation. Test one dominant removable cost only if the measured upper bound could change feasibility. Preserve schedule, checks, physical law, output and rejection semantics. Stop after one comparison or if no plausible path emerges. Reuse the matched pair for any justified subsequent live check. Alternative: finish B and D in the current order and accept the risk of repeating clock-sensitive evidence. No cadence or supported-domain change is implied.

## Receipts

Base 3449ef5 plus opt-in counters. RW1.7 1.7.5028 rev893, Release default and Immediate builds passed. Opt-in SHA256 8098A8652F257BE5A0340F6DE6CCCC9F6A76F2A8B0D71787FE2606E3D6656173, MVID 259f73cf-78aa-4659-98a7-f7a932003a7b. RuntimeRegression discovery ran 1013 tests with two skips and no failures. Use the command in 191 with this manifest. For Legacy replace -Solver RhsOnly -B10ImmediateGmres -B10CycleFault OrdinaryDirectFan with -Solver Legacy.

- Legacy 20261213_153228_088_a979554209724b73923124ab55c9060a completed 40/40. Initial post-run inspect_run failed on missing launcher pressure keys. Preserved original launcher. Verified the two 200 Pa defaults against fixture.json and cycle zero. A separate reconstructed-request.json adding those keys passed inspect_run. Fixed launcher metadata for measurement requests before Immediate. The cost comparison reads original launchers and actual fixture receipts.
- Immediate 20261213_153337_324_0a14e92258dc4aa58e43617cc5d4c010 completed 40/40. Same deployment. No change to simulation settings.

~~~powershell
python Tests/RuntimeRegression/inspect_b10_vent_cost.py $legacy $immediate
python Tests/RuntimeRegression/inspect_b10_immediate_vent.py $immediate --output "$immediate/summary.json"
~~~
