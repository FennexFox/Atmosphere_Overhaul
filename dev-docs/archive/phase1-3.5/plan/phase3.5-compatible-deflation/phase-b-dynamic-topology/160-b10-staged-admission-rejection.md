# B10-0036 — staged no-coarse admission rejection witness

Status: diagnostic-only implementation prepared; local tests/build/Native NOT RUN. Read [159](159-b10-staged-no-coarse-native.md), [158](158-b10-guarded-no-coarse-schedule.md), [matrix](../02-regression-matrix.md).

## 0035 disposition

`AO-phase35-b10-0035-20261210T232204Z-8896d933.zip`, SHA256 `c9f392338d11bbb80faa31c0de0e798030610c7cac9fc4f80c595fb56cfd8fa9`; CRC, 76 manifest payloads, 22 LF-normalized Git postimages independently checked. Python 1002 PASS/2 SKIP, nine managed suites, build/deploy PASS; DLL `49714E14F7DCD524B53D0EFC1D0B24EDF3C254704CD904D017A463F8E00B5C79`, MVID `ff266eec-48b3-4240-b478-e6b90ac42cab`. Native attempted, FAIL, 1/40 completed, 45.505 s Native and 107.217 s inclusive. First actual terminal represented arrays match the archived witness; all 62500 float32 pressure values and both exact flows match the managed candidate. Independent sparse calculation on this actual receipt: RMS/max pressure error 0.4504193741/7.359847118 Pa; RMS/max normalized residual 0.01833753332/0.4118720959 Pa; flow error 0.04568553037 Q. All five existing screens pass for solve 1 only. Record has no duct/joint groups and transitions 0/0/0/0/0/32, epoch 1 to 2. First measured cycle synchronized. Whole-run validator did not execute. At tick 55 after second launch tick 48, worker fault `DynamicGuardedSolve: bounded no-coarse schedule scope`; no second Record. Quarantine settled, paused, save/reentry rejected, no pending gas, completed/observed steps 1. Both registry/graph witnesses report PassiveCandidate at ticks 6 and 48. Exact failing conjunct unknown, do not infer F0 or port ordering from first receipt.

## Diagnostic-only increment

Keep every 0035 entry predicate, schedule, guard, eligibility, pressure/flow envelope, update cadence, transport and rollback. Split composite scope rejection into named clauses and emit all failing clauses with bounded values (round-trip F0 and envelope, port order, support shape, topology, flags/method). No admission relaxation, fallback, automatic retry or new numerical search. Tests exercise unsupported port order, balanced nonzero F0, empty rather than null support, envelope, open flags, component membership, simultaneous failures; require no callbacks or mutation. These tests diagnose rejection, not support for those cases.

One exact existing 20/20 Pa C v1 R10OpenPassive staged Native launch, up to 40 cycles / 960 sweeps. Preserve earlier 200 Pa FAIL and 0030/0032 numerical HOLD. Reuse pinned witness/managed tests and 1004 Python suite; one RW17 build/deploy. On incomplete Native execution still run first-receipt reference (if available), archive failure and stop. On complete run use unchanged 1/20/40 qualification. Expect 105–170 s based on 0035 and earlier successful ordinary runs; new failure diagnostic overhead not measured. No commit/push. Do not repeat a failing run with identical scope once exact reasons are known; decide whether any narrow contract correction is supported or close as HOLD. Selected accounting, generalized R01, integrated A/B and production OPEN; D NOT RUN; Phase 4 BLOCKED; Legacy default.

## Result

0036 reviewed: exact rejecting clause was the balanced nonzero F0 pair. See [161](161-b10-staged-balanced-intercept.md) for verified evidence and the narrow next increment. No whole-run qualification.
