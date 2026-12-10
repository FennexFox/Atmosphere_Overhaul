# B06-0001 — actual affine coefficient projection preflight

## 0013 reviewed evidence

Archive `AO-phase35-b05c-0013-20261208T235124Z-1adfd6d2.zip`, SHA256 `d02619328b6b934ee57934d777b60a03008c3a100e923814569d02a282c53c33`.
91/91 outer and 101/101 nested entries, 40/40 normalized source blobs.
Local managed/Python (670 passed, 2 skipped) and RW17 build/deploy PASS;
DLL identity `05652BB02D193D2F7EDF9D0DA1EC2EF1BFE6DCCD1F21BA77C9E6E7E817EF9F7A`, MVID `249fad78-a78c-41bd-9dc3-695752919bda`. DLL/save
bytes not independently rebuilt. 40/40 records, 114 no-op and 126 RHS-only
tracker masks; 18 selected receipts replay exactly (5 RHS-only, 13 no-op,
zero X/Z/beta/baseRhs changes). All three sparse references recomputed, maximum
absolute difference from submitted scalar report < 5.1e-12. Physical screens
PASS for R12Inlet (470.092 Pa, 6.940 m/s, 17.592–21.056 C, 1.324 Q). Native
62.529 s, total 94.537 s, end tick 1007. Not actual Jet trajectory approval.

## Scope and proposed next Native arm (NOT AUTHORIZED by this preflight)

Carry forward mandatory actual coefficient gate from [59](59-b04-closure-and-b05-handoff.md)
and [65](65-b05c-real-jet-affine-trial.md). Start with the historical B03b
0024 physical stimulus: C v1 exact prepared save, Default passive geometry,
2000 Pa ambient, 1 Pa duct seed, 1600 Pa lobe difference, SOR24, coarse on,
no warmup, one requested solve, projection stop before gradient/transport.
Use the current shared affine adapter, not the historical passive adapter.
No B03b/B05 flag combination or artificial coefficient override. The new
request must be separately versioned, owned by the isolated fixture, and
fail closed in production or when another experiment is armed. Passive F0=0
can demonstrate the shared affine transaction only, not nonzero-F0/sky/nozzle
coefficient interaction. If the physical setup cannot support the affine
path without changing its operator or guard assumptions, retain OPEN and
review the smallest explicit adjustment before launch.

Reuse actual 4/8/12/16/20/23 update boundaries, coarse 8/16/24, 24 sweeps.
Record actual pressure at update boundaries, before/after X/Z/beta/base and
effective RHS, factor/cache state, actual ambient/temperature/velocity and
choke inputs, raw affine response and current support, exact final Record
identity and a restored terminal diagnostic probe. No transport or queue.
Independent review must replay the choke law, compare represented row and
factor renewal and current correction support, and evaluate final direct
reference and residual (unscaled as in B03b as well as normalized). The
historical B03b SOR limits 0.30/5.5 Pa unscaled and .02 relative drift are
starting comparison screens, not silently substituted for new affine gates.
Freeze the new trial's exact numerical and hard-envelope limits before the
first launch, including the existing 2000 Pa hard cap. Do not expand pressure
limits or tune sweep budget in response to a rejection. Actual coefficient
change must be witnessed, not merely an epoch increment. Zero completed
cycles and no transport is required, not a generic aborted-run success.

## This increment

Add `audit_b06_projection.py`: reuse 0013 receipt hash reconstruction and
B04 sparse reference, add unscaled terminal residual and explicit actual
Record identity checks for two open ports. Proposed `b06-v1-projection`
record identifier is reserved in the offline reader only, not a live
protocol. `ROW_WITNESS_ONLY_NOT_B06_ACCEPTANCE` never establishes run identity,
choke-law replay, window pressure/support consistency, terminal probe or stop.
Synthetic tests plus actual 0013 row math are offline validation only.
Collect the exact current B03b regression partials and referenced source
from local Git for the separate implementation review; prior 0042 moved
seven partials under `Regression/B03b`. Inspect ownership/seed/refresh/
projection-stop/launcher/cleanup before introducing any new live request.
No C# change or new live run in 0001. No build/deploy needed for Python/docs
only; existing Native binary and historical evidence remain unchanged.
One future projection launch estimated ~45–60 s based on 0012a first-solve
fault runs plus evidence capture, script ~2–3 min; not an execution instruction.
Physical Jet HOLD, actual coefficient gate, B06 remaining integrated matrix,
A/D and Phase 4 remain OPEN. No commit or push.

## 0001 result / 0002 bounded live request

0001 archive `AO-phase35-b06-0001-20261209T000553Z-6c74e8be.zip`,
SHA256 `9146bf4a8c4408af587ac0d2acf59bc13bfb2a67075709d60514e56b69416cec`:
96/96 manifest entries, 43/43 cumulative and 20/20 source inventory blobs
verified. No missing inventory path. Local Python 678 passed, 2 skipped;
nominal three row/reference replays and negative control passed. 16.246 s;
no build or Native launch. B06 coefficient gate OPEN.

0002 authorizes exactly one isolated `-B06Projection` request, protocol
`b06-v1-projection`, on the exact C v1 prepared save (SHA256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`).
RhsOnly carrier, Default, Off, warmup 0, measure 1, 12/12/9/1 geometry,
2000 Pa ambient, 1/1600 Pa seeds, passive two open floor ports 2578/2585,
no sky/nozzle/active fan, F0=0. No B03b, B04 or B05 probe combination.
Reuse B03b-owned normalization, neutral nodes, expected-stop quarantine and
choke wire/replay helpers; dispatch to the actual shared affine adapter and
its existing joint duct/A basis (not the B03b passive solve). The raw witness
has a distinct outer B06 magic and protocol; no old evidence can pass it.
Require the existing identity lease, actual updates at 4/8/12/16/20/23,
coarse at 8/16/24, exact Record, then deliberate stop before gradient.
No completed cycle or gas queue, no normal synchronization; Finish forbidden.
No change to solver formulas, sweep budget, source physics, default settings,
or production dispatch. Diagnostic code is confined to this explicit trial
and must be reviewed/retired or consolidated at B closure.

Hard envelope: |gauge| <= 2000 Pa, active absolute pressure >=1000 Pa,
|standard flow| <=0.1 Q (including terminal); finite positive represented
rows and existing core guards. Freeze passive comparison screens: unscaled
RMS/max residual <=0.30/5.5 Pa and restored terminal relative choke update
<=0.02 (historical B03b SOR24); no skipped coarse correction for numerical
comparison PASS. A skipped correction remains visible, not an epoch success
substitute. Independently reconstruct current port/coarse rows and exact
symmetric corrections, replay actual choke updates and terminal restoration,
check full row receipts against binary states and final Record, report sparse
reference and normalized residual. Do not infer generalized pressure-error
limits from nominal B05 or approve on structure alone. Any incompatible
response, missing actual atmospheric change, failed guard, or quality HOLD
is retained without parameter tuning. This is a first passive stimulus, not
approval of nonzero F0/sky/nozzle interactions or physical trajectory.

Local validation scope before handoff: Python identity/negative controls,
prior row-math and receipt unit tests, source/patch verification. Full
RW17 build, C# tests, real binary replay and Native acceptance remain NOT RUN
in the preparation environment. Run one attempt, preserve all failure
prefixes and raw witnesses. Estimated game initialization/first solve ~45–60s
plus replay/export/build/tests; script ~2–4 min, not a hard timing gate.
Actual Jet physical HOLD and remaining B06 integrated matrix, A/D and Phase 4
remain OPEN. No automatic commit/push or repeated launch.

## 0002 reviewed result (2026-12-09)

Archive `AO-phase35-b06-0002-20261209T001840Z-85468010.zip` SHA256
`abc9179fc9f0f58405a4ab9e3db8493849c3db04d27e037a8f87ded925b37afe`. Outer 98/98, inner 27/27, normalized source
49/49. Local four managed projects, Python 686 PASS/2 skipped, RW17 build
and deploy PASS (zero errors, five existing warnings). DLL SHA256
`BBEA58AC5936EE8A7D043805D46B1CB78F9DC296AF9CD8E468E4A3906500D7FA`, MVID `af6cd2ef-690d-461e-97da-859c8ab92248`.
No independent DLL/save rebuild. Original local full replay completed with
comparisonPass=true. Independent review decoded binary separately, checked
actual changed face 5842 at all six updates and terminal (7/7 float32 choke
factor reproduction), continuity, selected receipt hashes and bitwise
terminal restoration and final Record. Independently recomputed sparse
reference and row witness; full historical exact-rational port/coarse window
replay was reported by local checker, not re-executed here. Original checker
is `Tests/RuntimeRegression/inspect_b06_projection.py` on extracted run root.

Final epoch 7, six X-only changes, zero Z/beta/RHS changes, coarse at
8/16/24 with no skip, joint supports 35 + 163 + 297 cells. Unscaled RMS/max
.0534734306/3.1598711342 Pa; normalized .0179405503/1.5796986671 Pa;
terminal relative drift .0011570336. Direct reference RMS/max pressure
error 14.8582055/212.2531734 Pa (not a newly gated direct-error claim),
flow error 1.654135e-6 Q. Observed raw boundary max gauge 801.288 Pa,
min active absolute 1198.712 Pa, max boundary flow .078421 Q. Local full
replay reports all guarded frames passed. Actual intended projection stop
and expected quarantine verified, end tick 83, zero completed cycles and
no transport. Native runner (including replay) 63.938 s; total 112.188 s.

Disposition: PASS the bounded passive actual atmospheric coefficient gate,
not general nonzero-F0/sky/nozzle simultaneous coverage, physical trajectory,
full B/A/D, or production authorization. Do not repeat the projection simply
to increase sample count. Next [67](67-b06-r10-control-plan.md); preserve
actual Jet physical HOLD. Legacy remains default; cleanup/commit later.
