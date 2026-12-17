# B03b — WeightedJacobi23 Native rollback protocol (0033)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Scope

Reuse the 0025 transaction audit on the accepted 0032 WeightedJacobi23
coarse-ON candidate. Only the authenticated isolated C projection with
explicit JacobiSweeps 23, represented weight 2/3 and coarse ON may inject
Update, Scratch or Record faults. The unit Jacobi HOLD path is not authorized.
SOR24 coarse-ON fault dispatch and historical evidence remain supported.
No transport or completed simulation cycle is authorized by this increment.
The solver, sweep budget, cadence, quality gates, and transaction ownership
remain unchanged. No production default switch or C reopening.

## Frozen fault references

Reference: 0032 accepted coarse-ON v3 canonical SHA-256
`8f93f1273cba0201608cd85e19573d340d80b034f2d1af0d23f7e397f73d816c`.
The prefix digests below cover the bytes following the candidate header,
including the initial state, groups and all actual coefficient events through
the stated fault. Last-pressure hashes are the binary32 scratch array.
Scratch8 follows its coarse correction, before the second update; Record23
includes the terminal diagnostic probe and the restored final Record.

| Fault | Sweeps | Native evaluations | Prefix SHA-256 | Last pressure SHA-256 |
| --- | ---: | ---: | --- | --- |
| Update | 4 | 9 | `a242a70e1a4c32ffce53c8aa72292e666619c57050201efb33d1e9d3c20aef40` | `f43705a7eb851fa43a0f24366ca49e2b7722fc98c5290f073f472ea7a0337016` |
| Scratch | 8 | 19 | `a242a70e1a4c32ffce53c8aa72292e666619c57050201efb33d1e9d3c20aef40` | `ebf6ac3db36d09d4892eb4cbcfe7e4e6cec64c0835608f20fd15c2bd8cbc0847` |
| Record | 23 | 56 | `e57e06359bf11debcb2f31a8523d776969b6fa0963a1d435e0afbfa098949164` | `0af68ac7b60935df79367235904479da75456b0066221515adb616f847fe709c` |

## Verification

Reuse 37 array slots and 11 scalar fields. The Jacobi omega slot must be
exactly the Native null encoding (type 0, length -1); it must remain null
with identical reference-comparison flags throughout. Other slots retain
existing strict type/length and bytewise restoration requirements. Require
v3 weight identity in both binary prefix and rejection JSON, exact stage,
represented choke transition, restored entry bytes, last scratch pressure,
affine flow, real Record before Record fault, and zero-cycle quarantine.
No accepted candidate or transport proof is permitted. The archive must bind
all three distinct weighted faults to the same build and fixture.

Review: 133/133 Python tests PASS (five new rollback tests); historical
0026 SOR rollback export independently replayed 3/3 with identical report.
Three synthesized rollback records using the actual 0032 weighted success
prefixes pass the complete binary verifier. These are verifier tests only,
not Native rollback evidence. New RW17 compile, managed rerun and actual
weighted Native faults NOT RUN in review.

Run `python Tests/RuntimeRegression/run_b03b_baseline.py --fixture-base
<fixture C> --weighted-jacobi-rollback`. Successful collection status
`WEIGHTED_JACOBI_ROLLBACK_COLLECTED` is not production authorization.
Next independently review all three faults, then the bounded weighted
one-cycle transport and nominal no-op candidate control. B03b remains open.
