# B10-0128 — nominal R10 on the bounded candidate

## Delegated gate and budget under 0099

[209](209-b10-passive-store.md) used Immediate's eligible singleton
discard in cycle 3. [249](249-b10-bounded-open.md) lacks the closed
duct and unrelated regions. Neither supplies a strict bounded trajectory.
The 0025 nominal frozen start in ao113r-bounded23 (243) entered at
15.66949 Q with 494 interior cells. Worst pressure error .00038127 Pa,
flow error 2.60e−7 Q. No conclusion about later live sources.

One isolated RW1.7 1.7.5028 rev893 launch on C v1, SHA-256
66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D,
same [208](208-b10-matched-r10.md) matched Normal command, 200/200 Pa,
`-B10BoundedR10` replacing `-B10ImmediateGmres`. Selected ordinary
accounting. No added tracer. No entry exception or floor. Zero warmup,
40 six-tick intervals, 24 exterior pairs in seven windows per solve.
Expected 1–2 min based on 209/249, timeout 180 s. Retain 208 pre-tick
settlement, next-tick synchronization, 2,000 Pa / 20 Q working and
6 Q Record limits, sparse and projected checks on 1/20/40, original
screens, individual regions, recorded and synchronized flow, sources
and acceptances. Stop at first mismatch or quarantine. No retry on
partial state. No high seed, general dispatch, timing or physics change.
Both default and isolated builds passed. Launcher checked five valid
and seventeen invalid cases before any game launch.

## Result

96011ee, MVID ab37ad2e-c2a0-47eb-906c-36612e316f52, SHA-256
CFD2888AC13B59E3497FA4E70C8E129DC29DC85D54B7D19BCB09529A57A84711.
Run 20261214_022311_644_7d3ce0a8d3d74c87a0f55b734d561bd4,
`inspect_b10_matched_r10.py ROOT --bounded`. Independent review
confirmed the strict nominal result. Discovery ran 1,126 tests, two
skipped. The earlier strict rejection still fails inspection.

All 40 solves completed (40 direct builds of 496 rows, 7,880 stored
nonzeros each, 960 pairs, 280 windows, 240 callbacks, no floor or MIC).
Cycle 3 inside −0.1726696443 Q. All 80 port joins agreed. Worst sampled
pressure / flow errors .00250409 Pa / .000016287 Q, residual .00048262 Pa.
Max A/B/corridor RMS 2.42602e−6 in solver units. Post-start peaks
287.6552 Pa, 1.50124 Q, .575383 m/s and range 19.42896–21.11057 C.
Original nominal screen passes. Physical HOLD remains.

Launch 6..240, sync 7..241 with pre-tick settlement (5.223 s held).
240 source and represented ticks. The first source and applied settings
match the original paced baseline, only 12/480 source and 3/120 applied
digests across the window. Retain 209's humidity header difference.
Against 209's completed Immediate arm all 120 use rows agree, maximum
absolute differences across keyed rows .002572 Pa regional mean,
.00003148 Q flow and .00009410 AO-weighted accepted thermal content.
160 thermal proposals checked within 1.07e−15, 240 queue rows, no
actual gas writes. No claim of matched full exogenous history, complete
mass ledger, normal unheld cadence or general acceptance.
