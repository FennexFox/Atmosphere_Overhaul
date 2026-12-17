# B10-0037 — staged no-coarse balanced intercept

Status: prepared, managed/build/Native NOT RUN. Read [160](160-b10-staged-admission-rejection.md), [159](159-b10-staged-no-coarse-native.md), [matrix](../02-regression-matrix.md).

## 0036 reviewed

`AO-phase35-b10-0036-20261210T232855Z-5a2e1b41.zip`, SHA256 `9fc571df56a0b02b9c8993c9b907d711cc721f55d9b416692d2cfcfa07c21735`; CRC, 82 manifest entries, 23 LF-normalized postimages verified. Reported Python 1002 PASS/2 SKIP, nine managed suites and RW17 build/deploy PASS; DLL `51972B007A09977CDBE40987723179A78FBEFA96446765B56EBDD8D80D93E6CA`, MVID `e6381875-4569-40be-a112-46d9c8355ca2`. Native 1/40 completed, 51.243 s Native, 123.358 s inclusive. First receipt partial reference PASS (all five historical limits; flow error 0.04568553037 Q), exact represented operator/pressure/flow bits vs managed. Second launch tick 48, fault at tick 55: only rejected clause `F0=[0.009706787297107599,-0.009706787297107599]`. Quarantine settled, paused, save/reentry blocked, no pending gas. Whole run remains FAIL. No second operator or Record captured.

## Narrow contract correction

`DuctNetwork` uses previous chain/grille flow in inertial source terms, hence a fan-free closed component need not have zero affine intercept. `AffineDynamicSolve.RequirePassiveLayout` already requires component balance `abs(sum)<=1e-10*max(1,max(abs(F0)))`. The staged two-port kernel incorrectly required both values zero even after native passive layout authorization. Replace only that entry clause with finite two-element balance using the identical existing tolerance; do not alter F0, pressure/flow limits, passive layout or topology authority, support, schedule, guard flags, epoch, evaluation, transport or rollback. The exact observed pair is balanced. Nonfinite and unbalanced inputs reject before solver callbacks. No sky/fan/jet scope expansion. Initial coarse zero-intercept policy and historical detached/passive paths remain unchanged. Numerical schedule identity remains unchanged.

Source-linked tests inject the observed pair and a roundoff-balanced pair into the archived first operator (manufactured, not a second-solve replay); recompute initial exact flow, require guarded 24 sweeps, terminal exact flow/6Q and caller immutability. Preserve original witness reference, fault and epoch tests; reject out-of-balance and nonfinite pairs. Native once: C v1 R10OpenPassive 20/20 Pa, 40 cycles, SOR24, same staged option, 960 maximum sweeps, 1/20/40 reference screens, first receipt partial reference on failure. One build/deploy, nine managed suites, 1004 Python tests. Estimate 120–180 s based on 0036 and prior ordinary runs; extra managed cases unmeasured. No retry, commit or push. If further failure, retain evidence, do not keep widening scope; review B gate boundary. Existing 200 Pa FAIL, historical numerical/physical HOLD, selected accounting, generalized R01, integrated A/B and production OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default.

## 0037 reviewed

Native 40/40 structural completion; historical report FAIL due to missing run export identity. Independent later pressure/residual screens HOLD. See [162](162-b10-staged-native-checkpoint.md). Do not replay unchanged.
