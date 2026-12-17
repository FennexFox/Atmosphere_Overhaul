# B03b — WeightedJacobi23 Native transport verification (0036)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Evidence and provenance

Reviewed developer-run archive `AO-phase35-b03b-weighted-jacobi-transport-20261208T024805Z-9bh7vhtz.zip`.
SHA-256 `cd84b03098c43e4f083d4048f295898467ce2d9b37a828941bee65de36ac7af8`.
Base revision `29632fd7a93382f42420e8267a0ded770829ab80`, RW 1.7.5028 rev893.
AO MVID `cf07591f-f4a2-4461-a155-ac3a24ce7c04`; DLL SHA-256
`6014ae51a54477f24df7b6a246fd6bbe405ca5ef9558320f21526835736d4c0e`. Build manifest exit 0, errors 0, five existing
warnings. Outer manifest 18/18, inner manifest 31/31; expected source
identities 51/51, staged build-source identities 24/24 match 0035.
Before/after source JSON, status, staged/unstaged diffs and untracked
inventory are bytewise identical; snapshot digests checked. Independent
Python regression suite 136/136 PASS. Independent replay of the actual
Native transport export exactly reproduces the aggregate and individual
transport reports. The fixed 0035 patch supersedes the original patch
whose launcher context contained a reconstruction placeholder; no solver
implementation change was made by that correction.

## Actual one-cycle result

WeightedJacobi23, coarse ON, binary32 weight 0.6666666865348816, 23 sweeps,
normalized low-pressure C fixture, one completed cycle, target_reached.
The canonical projection digest matches the approved 0032 v3 reference:
`8f93f1273cba0201608cd85e19573d340d80b034f2d1af0d23f7e397f73d816c`.
All seven full-field replay boundaries match bitwise. Existing block/coarse
energy, coefficient representation, epoch 7, quality and Record checks
pass. The observed passive network has eight nodes, one mixing key, two
open grilles, zero chain edges and no sky/fan path.

| Measurement | Actual |
| --- | ---: |
| Maximum absolute gauge pressure (Pa) | 800.000061035 |
| Minimum absolute pressure (Pa) | 1199.999938965 |
| Maximum wind (m/s) | 83.874351604 |
| Configured wind cap (m/s) | 120.0 |
| Standard grille flows (m3/s) | +0.00722759373210606 / -0.00722759373210606 |
| Maximum model cell exchange fraction | 0.014647153396136 |
| Minimum independent mixing pivot | 0.00144651876796112 |
| Maximum raw Advect error | 3.5527136788005e-15 |
| Temperature range (C) | 3.989242792 to 21.121334076 |
| Oxygen range (%) | 6 to 21 |
| Maximum vapor / mist | 2.841635942 / 0.0 |
| Final active cells | 58946 |
| Pending gas step | consumed; zero remaining |
| Gas concentration fields | 0 |

Actual FinishStep grille flow, raw Advect node/outlet mixing, queued gas
step, main-thread consumption and final field checks PASS. All previously
frozen 0027/0028 physical envelopes pass; no criteria changed. The historical
50 m/s regional diagnostic is exceeded in A, B and corridor and retained.
Final A/B mean difference 1595.181397332 Pa from 1600 Pa initially (0.301%
reduction). For comparison, 0029 Legacy24/CoupledCoarse24/Dynamic SOR24
final differences were 1069.882773/1480.128098/1539.720638 Pa. Small
residuals do not establish physically accurate pressure relaxation or wind.
Do not infer superiority or long-term stability from this one-cycle test.

## Disposition

Accept bounded WeightedJacobi23 coarse-ON Native one-cycle transport
compatibility. SOR24 approval remains unchanged. Unit Jacobi23 remains
HOLD; weighted candidate passes the frozen quality gates, not production
approval. Both candidates have passed Native projection, coarse-ON scoped
rollback, and bounded coarse-ON transport. Next perform nominal no-op
Native controls for SOR24 and WeightedJacobi23 against fixed-operator
reference with matching relaxation and correction cadence. Require all six
updates and terminal probe to leave represented operator unchanged,
epoch 1, matching pressure/flow/Record and independent replay. Reuse
existing harness; no new transport design or broader regression matrix.
Then review B03b closure and logical commit boundaries. Keep C closed,
B04 not started, Legacy production default and separate source relocation.

Limits: passive single-key fixture, one cycle, no chain/sky/fan or tracer
mass-conservation proof (zero gas concentration fields), no full-step
rollback, no live RHS/Z/sky transition coverage established. Raw DLL/save
bytes and managed test stdout absent; no independent game/managed rerun.
No performance, general physical accuracy or production authorization.
