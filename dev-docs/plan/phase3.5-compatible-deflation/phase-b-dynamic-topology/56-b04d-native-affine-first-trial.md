# B04d Native affine first SOR trial (0010)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

2026-12-08. 0009 accepted: 91 outer evidence entries, 96 inner entries,
33/33 managed source identities; 4/4 control arms, 160 cycles, 24 selected
solves and 48 snapshots; prior 93 managed and 148 Python tests, RW17 build/deploy
PASS (developer run). HEAD `1b68cd63b3cc05604f18223beb977214dd61d4ca`,
DLL MVID `08ce6f16-809f-4183-9927-f392d656e509`.
Original archive `AO-phase35-b04d-0009-20261208T080538Z-36184084.zip`
SHA256 `c41bd80e37a2df789dd0e602507fa2d1e0a79844ca975c974a96804ec14b1744`. No candidate evidence yet.

## Pre-candidate reference and frozen screens

Reconstruct actual represented fixed-linearization `B=A+SYS^T` and
`b_eff=b-SF0`. Direct sparse solve preserves original binary64 Y, duplicate
ports and native left-associated float32 diagonal; all fixed pressures are
zero. `Tests/RuntimeRegression/audit_b04d_reference.py` (offline numpy/scipy;
not a dependency of local game runner) regenerates 24 reference rows from
0009. The report is `reference-0009.json` SHA256 `38b1bc5665965290c248eb7cfa3cc7692d0687fa0d9043d7f371347c248513c9`
(external package). All represented row margins positive; maximum diagonal-scaled
direct residual 9.2585658e-14 Pa. No inference
that fixed-linearization reference is a physical trajectory or that Legacy
is ground truth. Controls have frozen coefficients, candidate will update them;
judge candidate's selected terminal snapshots against **its own** final operator.

| Arm | RMS pressure error Pa | max error Pa | RMS residual Pa | max residual Pa | max flow error Q | max setup Q | max reference Q |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R05 | 2.340931 | 67.23468 | 0.01271021 | 0.7101367 | 1.033032 | 25.51959 | 1.670466 |
| R06 | 0.6462553 | 12.11473 | 0.0003525017 | 0.01863042 | 0.0002469805 | 25.51959 | 1.274838 |
| R07 | 0.6453342 | 12.11043 | 0.0003525017 | 0.01863042 | 0.0002332848 | 25.51959 | 1.274838 |
| R08 | 0.6468682 | 12.13485 | 0.0003523287 | 0.01862141 | 0.0001385737 | 25.04699 | 1.491949 |

Predeclared first-trial screens (not universal tuning, nor final physical PASS):
all active solves <=500 Pa and <=40 standard m3/s during guarded iterations;
<=4 standard m3/s terminal Record before any transport. Existing low-pressure
B03b 0.1 Q envelope is inapplicable; 0009 setup reaches 25.52 Q, reference <=1.671 Q,
0006 transported grille flow <=1.603 Q, regional pressure <=313 Pa. No changes
to general guard maxima or passive C/B03b paths. Finite fields, exact lease and
Record, preserved topology, signed queue flow and existing solver guards mandatory.
Physical post-cycle screens use 0006/0009 observed envelopes with modest margins:

| Arm | max regional abs gauge Pa | max wind m/s | temperature C | max abs transported Q |
|---|---:|---:|---:|---:|
| R05 | 500 | 8 | 0..30 | 4 |
| R06/R07/R08 | 500 | 0.25 | 17..24 | 4 |
| R09 | 500 | 2 | 15..25 | 0 |

The R05 screen includes the prior worst unit-Jacobi control (6.532 m/s,
5.80 C); crossing these screens is HOLD, not permission to adjust physics.
Physical acceptance still requires review of trajectories and recovery against
matched SOR controls. For each of six selected candidate Record snapshots per
active arm, freeze direct-reference quality screens: R05 RMS/max pressure
error <=3/85 Pa, RMS/max residual <=0.02/1 Pa, max flow error <=1.3 Q;
R06--R08 <=1/16 Pa, <=0.001/0.04 Pa, <=0.01 Q respectively. Limits are rounded
up from above observed fixed-control errors, with an absolute floor for small
flow errors. Candidate changes coefficients/trajectory; a failure requires
review of cause, not automatic limit widening. No all-cycle direct solve required.

## Native integration and isolated first trial

New `B04_AFFINE=v1` and `B04_ARM` wrapper protocol requires the actual
measurement-owned session, isolated marker, exact B v4/C v1 save hashes,
200/200 Pa seeds, original topology schedules, SOR24, no other probes, no
sky/nozzle, no subcycle/stiffness override. No production setting or promotion.
Reuse `PrepareDynamicDucts` lease across native preparation; acquire at solve,
`AffineDynamicSolve.Run` with actual response, support built once from existing
coarse selector, actual `UpdateChoke` via existing checkpoint/representation
helpers, six updates (4/8/12/16/20/23), 24 sweeps, coarse 8/16/24. No extra
terminal update; compare final exact flow and Record, mark receipt, existing
Finish consumes receipt before physical writes. After the actual gas batch
is queued, record queue metadata (not evidence of main-thread consumption or
full gas conservation). Restore owned pressure/Record/choke state on solve
rejection and abandon lease; no fallback to unstable solver. Transaction
scope is post-setup, not whole-step rollback; later transport failures retain
failure evidence and stop. No fault injections in this first success trial;
B04 rollback injection remains to be validated before closure.

R05--R08 use existing `RhsOnly` carrier for ordinary launcher/diagnostic
validation, like B03b; this is **not** the old RhsOnly algorithm. Actual block,
coarse, coefficient epochs and guards are recorded independently in versioned
`b04-record-####.json` (40 per run), with selected terminal full arrays, and
`b04-queued-####.json` (40 per run). Do not fabricate old CoupledCoarse outcomes
or weaken its diagnostic checks (its diagonal convention differs). R09 uses
CoupledCoarse requested switch with B04 authorization, explicit Legacy dispatch
and 40 inactive records; no affine lease or candidate Record/queue. Existing
`RunRegression.ps1` and legacy inspectors unchanged. `inspect_b04_candidate.py`
checks full run coverage, generation, response/Record and queue equality,
actual fixture topology/port mapping/support, 24 sweeps and guard evidence,
predeclared physical screens. Independent direct reference review is offline
on returned selected final arrays; wrapper PASS is not B04 closure.

Run R09 first, then R05/R06/R07/R08, all 40 cycles; stop at first failure,
export exact run ID including partial evidence. Native compile/runtime untested
in authoring environment. Five synthetic inspector tests exercise valid coverage
and rejection of wrong generation, queue flow, inactive response and energy. No commits until a coherent validated integration;
0007--0010 remain uncommitted. WeightedJacobi23 Native, fault injection,
physical final review, B04 closure and B05/B06/D remain open. Do not repeat
controls or expand the mathematical certification; investigate actual blockers.

## 0010a source-linked compile recovery

0010 developer result `AO-phase35-b04d-0010-20261208T083018Z-df9bea82.zip`:
62/62 manifest entries and 39/39 submitted source blobs verified; original
patch, plan, reference and checker byte-identical. HEAD unchanged; no staged
changes or commit. Affine tests 22/22 (9 reconstruction, 9 dynamic, 4 skew)
and B04 Python 9/9 passed. `NativeDuctPreparation.Tests` did not compile:
CS0103 at `LocalAtmosphereEngine.DuctPreparation.cs:93` because the source-linked
bridge now references `B04ActiveRequested` but the test double did not declare
it. Full managed/Python suite, RW17 build and all five candidate arms NOT RUN
in 0010. No numerical rejection was observed.

0010a adds the missing bool test double and extends W06 to check the B04-only
missing-receipt rejection, valid receipt consumption and ordinary inactive
path. Test group count remains six; this does not exercise the runtime request
policy or real transport. No production C# source, frozen screens, reference,
launcher, candidate inspector or trial ordering changed. Apply only the
recovery patch against the verified 0010 post-image and rerun the original
93 managed / 153 Python, RW17 build/deploy and five SOR24 arms. No commit.
Author checks patch application and source identities; actual .NET/PowerShell
and game execution remain developer-run. Stop at first failure and retain
original evidence; B04 closure and WeightedJacobi23/faults remain pending.
