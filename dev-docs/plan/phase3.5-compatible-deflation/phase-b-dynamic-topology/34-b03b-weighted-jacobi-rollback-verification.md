# B03b — WeightedJacobi23 Native rollback verification (0034)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Evidence and provenance

Reviewed developer-run archive `AO-phase35-b03b-weighted-jacobi-rollback-20261208T023303Z-m3r_1hqs.zip`.
SHA-256 `162d1fef23dc48b0427bc83e699459d9997547a881681dc461d2488f5734e742`.
Base revision `29632fd7a93382f42420e8267a0ded770829ab80`, RW 1.7.5028 rev893.
AO MVID `0c934728-f9da-4ac7-a85b-b5b1660c254a`; DLL SHA-256
`95d2207249f59e811d9ae070333ba2a439e6f31f69f6d920bc894ed87010af6b`. Build manifest exit 0, errors 0, five existing
warnings. Outer manifest 22/22, inner manifest 81/81 files; declared
source identities 51/51 and staged build-source identities 24/24 match
0033 expectations. Before/after source JSON, status, tracked/staged diffs
and untracked inventories are bytewise identical. Independent Python suite
133/133 PASS. Independent replay of all three Native rollback binaries
using the 0033 inspector exactly reproduces `rollback-metrics.json`.

## Results

All three arms: WeightedJacobi23 (binary32 weight 0.6666666865348816),
coarse ON, normalized low-pressure C fixture, zero completed cycles.

| Fault | Scratch sweeps | Evaluations | Changed slots | Changed references | Record executed | Restored |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Update | 4 | 9 | 3 | 2 | no | PASS |
| Scratch | 8 | 19 | 3 | 2 | no | PASS |
| Record | 23 | 56 | 8 | 2 | yes | PASS |

Each entry snapshot has identical SHA-256
`21315d53e1784891c3f3201ad7cf970220b7f44b66ce48c4fc32e5e6195284f6`. All 37 array slots and 11 scalar
slots restore bitwise, including exact null omega representation and
Native reference equality flags. Update/Scratch change X, mx and faces;
Record also changes pressureRead, Fs, FRecorded, PortEvalUnits and ductPort.
The faces and holes references are replaced during the fault and restored.
Record flag and sweep count are restored. No unexpected fixed input changes.
The failed states contain genuine nonunit X coefficient transitions, not
merely injected exceptions before mutation. Each prefix and scratch
pressure matches the frozen 0032 reference in the 0033 inspector:

| Fault | Prefix SHA-256 (header omitted) | Last scratch pressure SHA-256 |
| --- | --- | --- |
| Update | `a242a70e1a4c32ffce53c8aa72292e666619c57050201efb33d1e9d3c20aef40` | `f43705a7eb851fa43a0f24366ca49e2b7722fc98c5290f073f472ea7a0337016` |
| Scratch | `a242a70e1a4c32ffce53c8aa72292e666619c57050201efb33d1e9d3c20aef40` | `ebf6ac3db36d09d4892eb4cbcfe7e4e6cec64c0835608f20fd15c2bd8cbc0847` |
| Record | `e57e06359bf11debcb2f31a8523d776969b6fa0963a1d435e0afbfa098949164` | `0af68ac7b60935df79367235904479da75456b0066221515adb616f847fe709c` |

Independent replay also checks coefficient representation, update sequence,
final affine flow and actual post-Record state, zero-cycle quarantine,
absence of successful/partial proof and no pending gas. All three runs
have the expected injected-fault abort (simulation_failed), not a completed
simulation cycle. Transport remains unauthorized in these runs.

## Disposition

Accept WeightedJacobi23 coarse-ON Native adapter transaction atomicity for
Update4, Scratch8 and Record23 in the matched fixture. SOR24 rollback and
one-cycle transport approvals remain unchanged. Next reuse the existing
0027/0028 one-cycle transport harness for weighted coarse ON only, bound to
the approved 0032 v3 canonical projection digest. Keep physical gates and
historical 50 m/s exceedance reporting unchanged. No transport redesign.
The nominal no-op Native control remains outstanding; it must check epoch
1 and frozen-operator equivalence with the same relaxation and coarse
cadence, not equivalence to Legacy. B03b remains open until these checks and
closure review; do not enter B04, reopen C, change Legacy production default
or relocate common C# sources here.

Limits: scoped Native transaction, not full simulation step rollback;
coarse OFF weighted fault paths not separately tested. .NET reference
identity relies on Native flags. No live RHS/Z/sky transition is established
by this evidence. Raw DLL/save bytes and managed test stdout absent; no
independent managed/game rerun. No performance or production approval.
