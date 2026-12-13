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
