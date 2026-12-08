# B04b — detached preparation identity lifecycle (0002)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

Date: 2026-12-08. Implementation increment, managed execution / game compile
**NOT RUN in author environment**. Read [47](47-b04a-topology-lifecycle-audit.md),
[45](45-b04-handoff.md), [matrix](../02-regression-matrix.md). No new Native
acceptance. C closed; A integrated acceptance OPEN; Legacy default.

## 0001 acceptance and source baseline

User-submitted `AO-phase35-b04a-0001-20261208T061037Z-ba5f7bd9.zip`, SHA256
`b4a1d56c70e4c24a5ca23dd81124ad3183d9d2c9c661a9332523b7ed43e28385`:
12/12 manifest members independently checked; exact distributed patch and
normalized new document match. Actual reported branch
`feat/phase35-b04-dynamic-topology`, HEAD
`15cdc92b225829a8123835649a23ffe63a0e82df`; clean initial status; final two
modified docs and one new audit doc only. Source pins 18/18 and eight links
reported PASS; no managed/build/Native execution (docs-only). No commit.
The audit is accepted as a static increment, not proof of concurrency safety.

## Contract and scope

`Simulation/DuctPreparationIdentity.cs` is new, C# 7.3-compatible pure
owner-local code. `Tests/DuctPreparationIdentity` compiles it and the
unchanged actual DynamicOperatorEpoch/GuardedPortBlock source in a separate
net10.0 executable. No edit to existing Native callers, B03b proof pins,
solver schedule, F0 guard, dispatch, fixtures, save schema or transport.
The game project glob includes the helper; it has no Native caller yet.
This intentionally separates managed contract approval from live wiring.

| Stage | Operation | Result |
| --- | --- | --- |
| Empty/Preparing/Prepared | Begin(graph) | retire prior lease/attempt; new opaque attempt, or Empty for null |
| Preparing | Publish(attempt, graph, response) | exact detached response copy; checked next generation; Prepared |
| Preparing | Cancel(attempt) / failed Publish | Empty; no lease and no generation consumed |
| Prepared | AcquireSolve(lease, graph, response) | require exact current identity; Solving |
| Solving | RequireSolve | exact graph/lease and represented response; no stage change |
| Solving | MarkRecorded | verify again; Recorded with distinct receipt; solve lease unusable for writes |
| Recorded | RequireFinish / ConsumeFinish | same graph/receipt/response; consume before Finish mutations; Empty |
| Prepared/Solving/Recorded | Reject(lease) | retire current identity; caller separately restores owned Native state |

Attempt, lease and receipt reference identity is authoritative, not numeric
serial equality. Begin refuses Solving/Recorded (no replacement during a
transaction). Failed capture/overflow cannot resurrect previous identity.
Invalid foreign token checks do not invalidate the correct owner's state.
Exact finite numeric comparison treats signed zero as equal, as B02 does.
Response captures ordered building IDs/cells, component mapping, open flags,
component order/count/start/offset, raw Y/F0, scales and air stamp. It is an
identity snapshot, **not** a structure/SPD/flow certificate: shape and finite
checks here do not establish valid component ranges, active-row mapping,
physical passivity or symmetry. Those checks belong to B04c. Graph token is
an object reference; deeper graph membership/factor correctness and actual
ownership are not proven by this helper. No hashing of object identity across
processes. Caller must serialize all operations; no lock is added here.

DynamicOperatorEpoch remains solve-local. A new preparation means a new
solve tracker; coefficient changes advance that tracker, not preparation.
Support is selected at solve entry, separately certified/frozen, and exact
support changes are detected by epoch comparison; no mid-solve reselection.
The handoff receipt only controls the pressure-to-Finish boundary. The
actual network must remain owned through Finish/transport/gas consumption;
no general-purpose gas transaction or whole-step rollback is introduced.

## Managed gate (predeclared)

P01 same-graph repeated success/no-op epoch; P02 equal-size replacement and
ordered port change; P03 closed/reopened response; P04 cancel, invalid
response, null graph and superseded attempts; P05 cross-owner same numeric
serial with foreign attempt/lease/receipt; P06 captured field mutations,
active replacement, Record/Finish/rejection stages; P07 support/air stamp
and separate coefficient epochs; Overflow checked last generation and
failed publication. Require 8/8 groups and exact exit 0. Test doubles are
plain object graph tokens and manufactured response arrays; they do not
simulate actual network factorization. P08 Native dispatch remains NOT RUN.
The earlier GuardedPortBlock, DynamicOperatorEpoch, DynamicGuardedSolve and
DynamicNativeTransaction suites must also exit 0. No tolerances changed.
Run RW17 build/deploy with existing AO_DevTools and verify fresh manifest,
source commit/version and built/deployed DLL hashes. Historical B03b Native
collector is not authorized on the new branch. No live candidate is armed;
actual Native regression awaits caller wiring and new protocol.

## Next action, after managed/build evidence review

Record actual result and source identities before advancing. Then wire the
approved owner into the real preparation/solve/Record/Finish boundaries as
an explicit B04 protocol; inspect all call sites and gas scheduling before
changing a live path. The existing B03b adapter continues to use serial 1
for its historical one-shot contract until separately superseded, not
silently reinterpreted. P08 actual inactive/unsupported dispatch and native
failure/rollback/transport validation remain required. B04c certifies
nonzero F0 and multiple/duplicate/closed ports; B04d verifies original
R05–R09 schedules including powered controls. No new matrix disposition,
performance refactor, temporal expansion, source relocation or commit here.
