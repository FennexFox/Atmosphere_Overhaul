# B10-0033 — bounded detached no-coarse schedule sensitivity

Status: 0032 selected witness collection PASS; detached screen completed, no candidate Native or source-linked guarded qualification. Read [155](155-b10-independent-dispatch-checkpoint.md), [156](156-b10-no-coarse-window-witness.md), [matrix](../02-regression-matrix.md).

## 0032 accepted evidence

`AO-phase35-b10-0032-20261210T225130Z-083778e1.zip`, SHA256 `83b06f2f6a7068a6e36f5295eab4b8c2c9dd0272b2d51c32164cb5227f7d2ab5`: CRC, 64 manifest entries and 13 Git postimages (LF normalized) independently verified. 994 Python (992 PASS/2 SKIP), five managed suites and RW17 build/deploy reported PASS. DLL `C996E5B0D9E8C8547B8D6244C230C60C3ADD47186235C38B82EFDFF14E48CD22`, MVID `17c55418-a79b-4048-851d-178d941afbbe`. Native 56.324 s; total 119.277 s; 40 cycles, 960 sweeps, zero duct/joint groups throughout, reference HOLD unchanged. Seven window inputs and six no-op updates (epoch 1 throughout); actual omega 1.176571488 (3 cells), 1.427680016 (41), 1.460976362 (57953). Detached actual map reproduces all window Q within 7.48e-7 Q and pressure within 2.20e-5 Pa. First native error .917771234 Q; sparse reference +/- .055860925 Q. This does not certify the float32 guards or changed epoch behavior.

## Detached sensitivity (no new game run)

Replay the unchanged represented operator from the actual first window input with Float64 red-black SOR (nonport cells) and exact two-port block solve after each sweep; preserve 24 total sweeps and all five preexisting R11Open reference screens (6.7 Pa RMS pressure, 150 Pa max pressure, .034 Pa RMS normalized residual, 1.75 Pa max normalized residual, .1 Q flow error). Standalone `screen_b10_0033.py` in bundle verifies archive pin, reproduces original witness via the repository's existing inspector and emits 33 schedules. It is not a runtime dependency. No new acceptance thresholds. Post-sweep max Q/Pa descriptive, not guard checks.

| schedule | RMS pressure Pa | max pressure Pa | RMS residual Pa | max residual Pa | max flow error Q | screen |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| actual native | .8295 | 12.9376 | .003349 | .160749 | .917771 | FAIL |
| fixed 1.9 | .503641 | 7.840747 | .093330 | .372292 | .106546 | FAIL |
| fixed 1.91 | .512503 | 7.568287 | .118056 | .486476 | .064703 | FAIL |
| fixed 1.92 | .548102 | 7.261622 | .149260 | .633146 | .019268 | FAIL |
| 23 x 1.92, 1 x 1.0 | .450418 | 7.359815 | .018338 | .411873 | .045685 | PASS on this input only |
| 23 x 1.94, 1 x 1.0 | .472251 | 6.646574 | .032367 | .695818 | .054916 | PASS on this input only |

33 total (actual map, 12 constant and 20 two-stage schedules); only the two staged candidates satisfy all five. High omega alone trades improved flow for larger local residual. The last unit-weight sweep is a smoothing step, not a new coefficient update or a 25th sweep. Selection is exploratory, in-sample, not a general policy. Prefer 1.92 for larger observed residual margin; 1.94 is sensitivity evidence, not another Native arm. No global override of omega map, no change to 20/200 Pa history, thresholds, solver budget, physical model, coarse selection or transport.

## Next bounded implementation

Before another Native run, review source-linked `GuardedPortBlock`/`DynamicGuardedSolve` and actual `DynamicOperatorEpoch` identity rules. Test an explicitly isolated candidate schedule against unchanged default, including guarded Float32 window input, exact block and per-sweep envelope, epoch identity, immutable input and fault rollback, and unchanged 23+1 schedule. Do not mutate an epoch-owned omega array or relabel a changed operator as unchanged; make numerical policy identity explicit if schedule varies. Limit any prospective Native trial to existing authenticated passive no-coarse C v1 geometry and unchanged 20 Pa seed, with fixed pretrial criteria, 40-cycle reference at 1/20/40 and full guard/queue/ownership checks. Do not silently retry or broaden. If guarded candidate fails, stop and examine evidence rather than tune omega to pass individual cases. No assertion that this solves 200 Pa, general R01, other coefficient histories, coarse cases, powered Jacobi, physical HOLD or production admission.

## Local verification

Documentation-only patch atop 0032. Zero new Native launches, zero game cycles; 33 detached schedules and one original witness replay. Run existing 994 Python tests, five managed suites and one RW17 build/deploy to check the same DLL SHA256/MVID as 0032; no commit or push. Preserve existing 0032 uncommitted changes and generated drift. Estimated 35–65 seconds inclusive from 0032 tests/build timing and detached analysis; not measured on Windows. Archive evidence on failure. B selected accounting, generalized R01, integrated A/B, production OPEN; physical/numerical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default.

## Review and next step

0033 local reproduction and build completed; see [158](158-b10-guarded-no-coarse-schedule.md) for evidence and the bounded source-linked candidate.
