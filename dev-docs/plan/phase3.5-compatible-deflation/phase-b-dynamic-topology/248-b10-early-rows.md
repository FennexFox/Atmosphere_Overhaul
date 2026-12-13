# B10-0118 — startup row compilation

## Preflight and bounded decision

The [247](247-b10-frame-clock.md) late worker misses cannot be solved
by collecting earlier. First outer medians around 140 ms include scalar
diffusion near 50 ms, advection near 25 ms and thermodynamics near 20 ms
before each drops to a few ms. Pressure guard pruning would not address
the cold failures. Test first-use code generation on the actual managed
row callbacks, leaving clock, ThreadPool settings, game installation,
work, physical formulas and task ownership alone.

Disposable .NET 10 Release probe, ao118-provisional, two fresh processes
each in ABBA order. Source-linked DiffuseScalar and AtmosphereField,
250², Random(729) scalar fields and mask, .12f, three iterations on
each field, 12 steps with a 110 ms gap. The callback logged executing
thread IDs. Baseline first 6.72/7.22 ms, second 2.65/2.37. With
AggressiveOptimization on the row, first 3.92/3.70, second .56/.48.
Both fields together ended at SHA-256
1354C895C314FBC23FBEA295C3F03FEC3792358CCA435A9569B5E10302E6C3B5
in all four trials. This does not reproduce the game host's absolute
costs. C# 10 is selected only in the opt-in build for lambda attributes.
A PEReader comparison to 247 found equal method-body IL byte hashes on
the seven affected advection, diffusion and thermodynamics row functions.
The method implementation flags differ. No general game timing change
is assumed from this, including effects elsewhere of compiler lowering.

## Native budget under 0099

Use 247's same isolated RW1.7 1.7.5028 rev893 opt-in flags plus
B10EarlyRows=true. At most two launches, pinned B v4, Normal, zero
warmup, stopped fan VentCycle. Each 40 six-tick target cycles × 24
sweeps, 1–2 min based on 247, 180 s timeout. Both -B10FrameClock
-B10BoundedVent -B10MicTimingOnly. Run the gated prototype first for
identical commands at ticks 66/186 with the 247 held trace. Compare
actual field/flow trajectories, cold and recurring service, frame tails
and holds. Only if the startup cost improves with the same physical
and numerical path, run ordinary once to test remaining deadline misses.
Stop on any guard, evidence, identity or parity issue. Drop an ineffective
change. Timing-only trials earn no new independent reference credit.

## Outcome — retire the trial

Revision fb92cdb, MVID 2824ecae-300a-49b8-9695-c11ed0f531b0,
SHA256 64E28CB4C6F088E2B976C007FCB9C8D2ABD33319AD2EBE9AE52CA3BBD931F441.
Isolated root 20261214_011803_994_f78d87971b244fddab2bc3a7ed2c9ae8. One launch spent.
40/40 direct, 24 sweeps each, 240/240 ticks, zero skipped slots,
1,107 sampled frames. Original B06 screen passed. References
NOT_RUN_TIMING_ONLY. Same commands, graph and no floor.

| Median or total | 247 held | Early rows held |
| --- | ---: | ---: |
| First five worker / outside solve ms | 221.34 / 135.10 | 157.30 / 74.52 |
| Subsequent worker ms | 88.82 | 87.25 |
| First six holds / total hold ms | 725.40 / 892.01 | 657.47 / 819.95 |
| Overall TPS | 49.076 | 49.860 |

Steady allocation still around 33.31 MB. Both peaked at 200 Pa,
0.3316382 Q at insideB and 0.0756401 m/s. Minimum °C changed from
20.1329250 to 20.1329327. After excluding timestamps, stages and cost,
the first 12 solve samples agreed. Solve 13 differed despite equal sync
ticks through 13. Across 28 differing solves the maximum port deltas
were 0.001829 Pa and 0.00003070 Q. Prior held 238 versus 247 also
diverged at 13 (0.002592 Pa and 0.00003884 Q), 243 versus 247 at 19.
This does not isolate the cause or establish same-input accuracy.

Stop at the registered parity condition. Ordinary arm untriggered.
Restore the two source files to 247. Neither this startup improvement
nor removing a few pressure scans establishes recurring deadlines.
In 247 all eleven late gaps had a busy worker, the nearest miss was
6.25 ms. Keep the original checks and the time policy question open.
