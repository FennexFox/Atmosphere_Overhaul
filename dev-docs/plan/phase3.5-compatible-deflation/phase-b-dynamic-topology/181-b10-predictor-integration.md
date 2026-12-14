# B10-0049 · Predictor integration and PCG break-even

Base 92a1774, RW1.7, 2026-12-12. The owner authorized one extra comparison after [180](180-b10-pcg-decision.md). Six seven-step PCG blocks retain the four initial SOR sweeps, six coefficient updates and six single guarded sweeps. No schedule search. The question was whether meeting the feedback limit would leave enough savings to justify symmetry certification.

## Decision evidence

| Managed replay | GMRES36 | PCG42 |
| --- | ---: | ---: |
| Fixed median ms [range] | 146.75 [144.63–151.13] | 141.17 [139.11–144.29] |
| Fixed allocated MiB | 56.29 | 54.38 |
| Six forced changes ms | 161.17 [154.90–164.19] | 157.60 [154.59–161.29] |
| Six changes allocated MiB | 74.41 | 72.51 |
| Own feedback final probe (limit .02) | .017217 | .015961 |
| Own final pressure error RMS / max Pa | 9.531 / 136.131 | 7.965 / 118.007 |
| Own max terminal flow error | 6.656e-8 | 5.417e-5 |
| No-coarse max pressure error Pa / flow error | 9.609 / .003125 | 1.584 / .007297 |

Both passed all six 0044 controls (20 and 200 Pa, solves 1/20/40). PCG36's .02276 FAIL stands. PCG42 clears the probe and improves pressure error while losing some flow accuracy. Each feedback path has its own coefficients. Forced replay isolates cost. Its 2.2% median saving has overlapping ranges and 1.90 MiB less gross allocation per replay, with no evidence of comparable game tick or retained-memory savings. SOR24 reference took 80.26 ms with changes. Keep GMRES as the sole integration candidate. Its cost still needs live qualification.

Reproduction uses the pinned inputs and reference definitions of [180](180-b10-pcg-decision.md) and [178](178-b10-branch-effects.md). Use Release B10NoCoarseSchedule --krylov-cost with the same changed fixture and output JSON, DOTNET_TieredCompilation=0, rotating arms, three warmups and nine samples. The extra controls use audit_b10_general_convergence.compare with managed=True and break_even=True for 0044 and audit_b10_changed_epoch.feedback with pcg42Sor10 on archived_windows from 0009. PCG stays test-only.

## Guarded boundary

DynamicGuardedSolve.RunPredictor is source-linked in Tests. RW1.7 can compile it with -p:B10PredictorIntegration=true linking GeneralizedGmres from Tests. The default excludes it. No new game dispatch. The original 24-slot cadence determines callback and coarse placement. Actual SOR update counts are 4/5/6/7/8/9, coarse counts 5/7/10 where eligible. Refresh invalidates factors on epoch change. Pressure and independent flow are checked on detached state.

Release --changed-epoch compared seven windows against the separate schedule including pressures, flows and coarse decisions. Faults after a window, after update and before return plus invalid independent flow failed without publishing the seed. Fixed no-coarse controls exercised the same entry. For feedback use predict36Sor10, effects=True and engine=[opt-in DLL, game root], AO_TEST_HARMONY pointing to Harmony 2.3.6 net9.0. RW1.7 DLL SHA256 c1ef0d810bd269614c2466966d2d94feb76eb67febbcfc7e0711cc3f3eb4f3e8. The harness drove compiled UpdateChoke six times plus a disposable probe. Original projection screens passed. Epoch 7, 6 factor builds, 36 Krylov steps, 48 full products, 42 grid solves, 84 projection products and 10 SOR sweeps.

Both RW1.7 builds succeeded with five warnings each. DynamicGuardedSolve passed 15/15. RuntimeRegression ran 1004 with two skipped. This covers a managed component boundary. Detached effects do not qualify game Record, rollback, accepted transport or live cost. Check those on a bounded opt-in route before expanding coverage. Legacy remains default. Production activation requires separate approval.
