# B10-0008 — Common affine Record boundary (prepared)

## B10-0007a verified

Archive `AO-phase35-b10-0007a-20261210T054515Z-b188c29f.zip`, SHA256
`ec668116d9972d962581395a61d544ff2490e19bbb316a4d44d580a4de0f81ab`.
CRC and 205 manifest entries independently verified; 39 pins, 37 postimages reported matching.
939 Python PASS / 2 SKIP, five Managed suites and RW17 Release build/deploy PASS.
DLL SHA256 `D1C14C7C31B21D87E778DA382C50430DF2C8895FC976D50E93729CC846A905FA`,
MVID `5a1d02cb-0f81-4dc1-a282-31805ae5a825`. Both paced R10 arms 40/40, 480 total
producer ticks and 1920 sweeps. Legacy PackedSor; candidate original direct/regional/physical
screens PASS. Native elapsed 49.765 + 62.363 s, batch 172.857 s. No generalized approval.

## Scope

Read [126](126-production-admission-recovery-contract.md), [132](132-b10-affine-dispatch-scope.md),
[116](116-b09-pr-readiness-and-handoff.md), [125](125-pr4-consolidated-review-closure.md).
The existing mathematical adapter `AffineDynamicSolve.Run` already operates on represented
inputs and returns detached terminal pressure/full-flow/port-units, not an authority. The B04
transaction also owns regression-specific validation, witnesses, diagnostics, callbacks, checkpoints,
and post-Record evidence. First extract the actual common publication boundary, not a second solver.
`AffineDynamicSolve.RecordPolicy` is an immutable limit and explicit publication permission from the
validated caller. Default denied; finite positive cap <= existing MaxQ; no new envelope. Keep the
old witness order: v12 stops before Record-only screen, v8 after it. The common
`PublishAffineRecord` uses actual existing lease, generation, full port operands and accepted result,
checks the Record-only policy and port pressure, marks mutation before invoking the boundary-rate
callback, writes the same pressure/flow/sweep state, calls DuctsEndSolve, verifies actual Record and
marks the same receipt. No file, environment, diagnostic session, ordinal or witness logic in this
publication method. The caller still checks exact terminal native flow, represented coefficients,
current operator and terminal source law, and the selected dispatch; the method does not create
admission from a result or a boolean. Result arrays remain owned by the serialized caller. The
outer existing transaction retains all checkpoints, failure classification and evidence publication;
no transport/Finish changes. Failures after mutation are not automatically recovered by the helper.
This is a first extraction, not full separation of the live assembly/choke adapter or production
opt-in. B04 diagnostic path remains authenticated. No cap, default, solver, source relocation or
physics change. Error prefix may differ for a Record operand/limit failure; existing specific
AfterRecord injected exception remains in the regression adapter.

## Verification plan

Full Python regression and five Managed suites. Add explicit Record policy boundary tests and
source-linked NativeDuctPreparation publication tests: stale generation, unauthorized/limit/mismatch,
stale response, exact receipt, corrupt post-write Record with no receipt. The network and actual
DuctsEndSolve are test doubles; no assertion of whole-cycle restoration from them. Update actual
PR4 source guard to enforce ordered authority -> shared publication -> fault/evidence and common
publication internal ordering; add witness-order check. Search default-branch code for changed tokens
returned no hits; complete local Python regression remains mandatory. One RW17 build/deploy.
Two existing C-v1 200 Pa arms: paced R10 affine 40 cycles and nonpaced R12Jet B05JetFault AfterRecord
(first attempted solve, 24 sweeps, 0 measured cycles, previous rollback validator checks actual 36
nozzle rates and receipt restoration). Same MVID/DLL; exact pinned C-v1 save; no new fixture or
failure protocol. R10 240 fixed producer ticks/960 sweeps; R12Jet attempted 24 sweeps, report actual
arm/start/end ticks separately, not a fixed producer tick count. Total 40 completed + 1 attempted
failure, 984 planned sweeps. Estimate 2.5–3 min from 0007a nominal and earlier first-solve launches.
Stop on any failure; no automatic retry or commit. Preserve physical HOLDs, generalized R01 and A/B
OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default.

## Next

After this boundary is verified, consolidate actual prepared-operator construction and dynamic update
callbacks into a common non-diagnostic adapter with explicit policy, preserving special regression
source/witness hooks. Avoid endlessly growing detached helpers. Then wire a production authority only
with an approved support domain and safe unsupported/partial-state handling. No new pressure studies.

## 0008 execution / 0008a correction

Archive `AO-phase35-b10-0008-20261210T055447Z-4766450a.zip`, SHA256
`e30000c39d32ab5212e9afe4feda8280abca7566812468af139946d27fb8ac4a`: CRC, 59 manifest entries,
prior revalidation, 40 pins reported and 38 cumulative postimages PASS.
Python 939 PASS / 1 ERROR / 2 SKIP; Managed, build and both Native arms NOT RUN.
The existing `test_phase35_b_layout.py::test_b05_policy_precedes_publication`
searched for the original inline `recordStarted=true;`, now in the common bridge.
Correct the structural guard across the caller and callee: validated policy construction,
explicit publication permission, same policy passed to the bridge, lease check, authorization
before mutation and receipt, and fail-closed policy check. No C# or numerical changes.
Run the original full verification plan. No additional fixtures, attempts or commit.
To avoid repeating missing source-text dependencies, the package runner now preserves the
Python `test_*.py` source snapshot in evidence (manifest covered, no game data). Inspect this
inventory before subsequent source refactors; remote code search alone did not find these
callers. The snapshot is not a substitute for the complete local regression suite.

## 0008a actual result

Archive `AO-phase35-b10-0008a-20261210T055844Z-6e62464d.zip`, SHA256 `5ba803d7cfa3d2618a39a1911b097c85382692262d414ea1d490a3bdc6ea5169`; CRC and 298 manifest entries independently checked, 39 cumulative postimages verified against Git blob hashes. Python 940 PASS / 2 SKIP; five Managed suites, RW17 Release build/deploy PASS. DLL SHA256 `F46C47FA7AF6E2C86A2784981D62081519F131D267BAA29D291A2BA09DD9D05F`, MVID `35f8d553-8bb6-4f8a-a7c9-93cae4d6d911`. Paced R10 40/40, 240 producer ticks and 960 sweeps; direct/regional and bounded physical screens PASS. Nonpaced R12Jet AfterRecord: first generation Recorded, six updates, actual 36 pumps, max proposed/live rate 0.0036355135962367058, restored rate 0, owned state restored, lease retired, no published Record/queue and zero completed cycles. Existing solve-local rollback only. Native elapsed 60.855 + 43.513 s, total 163.649 s. No general approval. Next [134](134-b10-common-live-affine-operator.md).
