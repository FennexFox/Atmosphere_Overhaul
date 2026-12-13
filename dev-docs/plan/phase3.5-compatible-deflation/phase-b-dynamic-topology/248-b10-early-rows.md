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
