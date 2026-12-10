# B05b-0002 — shared affine Sky/Open first trial

Historical pretrial contract. Actual 0002 result and current work: [63](63-b05b-open-implicit-block.md). Status at preparation: controls collected; candidate prepared, NOT RUN. Read [59](59-b04-closure-and-b05-handoff.md), [60](60-b05a-boundary-controls.md), [61](61-b05-implementation-review.md), [matrix](../02-regression-matrix.md), and the existing model reference. No change to production defaults, physical equations, iteration budget or existing coarse eligibility. No nozzle candidate yet.

## 0001 actual evidence

Archive `AO-phase35-b05a-0001-20261208T125536Z-60297b90.zip`, SHA256 `f5f8a1c50042dfa610bd98df859cc1d6156c1ae480385f1a33643aac86ad8601`. Outer 100/100 and inner 230/230 manifest members, 9/9 source blobs, 10/10 independent control readers. Local managed/Python/build PASS; 400/400 cycles, MVID `567e9c99-3f63-4a90-b6f8-a1e7d9d3aea6`, SHA256 `3ea1eb5d28197eee9ff3a0cde28e5af83f7d9c3b0f4ea35966233edcea73ef2a`. Exact C v1 save, SOR24, 200/200 Pa, Profile Off. Reuse evidence, do not recollect unchanged arms.

| arm | Legacy peak grille Q | CoupledCoarse peak grille Q |
|---|---:|---:|
| R11Sky | 1.341 | 1.340 |
| R11Open | 0.880 | 4.535 |
| R12Inlet | 1.512 | 12.955 |
| R12Outlet | 1.494 | 12.969 |
| R12Zero | 1.503 | 12.970 |

Actual R11 final operator sparse reference, selected 1/20/40: Sky max RMS/max pressure error 5.141/81.399 Pa, RMS/max normalized residual .00973/.1711 Pa, flow error .000062 Q; Open 6.027/136.513 Pa, .03015/1.5780 Pa, 4.256 Q. Direct solve residual <3e-14 Pa. Open cycle 1 exact fixed-operator grille rate magnitude .279 Q vs recorded 4.535 Q. Legacy is not the reference. R12 nozzle-omitting residual is NOT full equation evidence.

Sky one active grille, one closed cowl room grille, one prepared sky terminal. First Sky response Y packed [.039291225861366616,0,0,0], F0 [.009450243862898318,0]. Atmospheric beta is independent. R11 controls signed grille+sky flow balance within 5e-16 Q. Sky 35-cell eligible duct group; Open no eligible duct group. Both have slow nonducted modes. Regional wind max CoupledCoarse 6.936 m/s, Legacy .577; min temp Sky L/C 19.246/19.643 C, Open 15.512/16.531 C. Elapsed ticks differ; no matched source-history or physical conservation claim.

## Shared implementation and first-trial scope

Explicit `-B05Affine`, exact C v1 R11Sky/Open, RhsOnly diagnostic carrier, no MatrixTrace (old lagged coarse trace does not describe this solver), 40 cycles. Existing generic run/advanced scenario/thermo checks plus shared B04 frame/row helpers. Reuse the one Native affine transaction, `AffineDynamicSolve`/`DynamicGuardedSolve`/`GuardedPortBlock` unchanged. Separate B05 admission, check prepared cowl ownership, snapshot existing sky identity inputs through the solve. Sky Q changes only at actual Finish; record exact grille response before receipt, export actual finished sky Q after queue and compare synchronized output. No new sky transport law or gas-consumption claim. Actual Sky prepared response remains immutable under the existing lease.

Use actual strict A supports independently of duct eligibility. R11Sky retains eligible duct group; R11Open has no duct group. Null total groups supported; no forced exclusion of unrelated eligible A support. Existing update/terminal membership guards reject stale groups. Preserve B04 admission, fixed165 behavior, fault paths and historical schemas. B04 affected Native sentinel and new rollback coverage remain pending before B05b acceptance. Existing shared bridge test extended for B05 receipt. No changes to passive or production path.

One offline replay on frozen control rows using existing default omega, approximate closed A supports (not exact native classifier), and no coefficient changes predicts Open cycle 1 error ~140.43 Pa max / 4.338 Q. This is not Native candidate evidence, not an attempt to choose omega; it suggests the implicit block alone may not resolve nearby open-region modes in 24 sweeps. Do not hide that risk. First Native trial checks the shared transaction and actual trajectory and localizes the remaining defect if quality HOLD; no repeated parameter search, no new coarse support merely to pass. Sky also retains slow relative A/B/corridor modes. Do not infer integrated A acceptance.

## Frozen trial limits (before candidate execution)

| screen | Sky | Open |
|---|---:|---:|
| RMS/max pressure error Pa | 6 / 90 | 6.7 / 150 |
| RMS/max normalized residual Pa | .011 / .2 | .034 / 1.75 |
| max grille flow error Q | .01 | .1 |
| regional max absolute gauge Pa | 1800 | 1800 |
| regional max wind m/s | 8 | 8 |
| regional temp C | 17–25 | 12–25 |
| peak actual grille and sky Q | 2 | 2 |

Full final represented operator sparse reference at 1/20/40, existing reader reused. Global pressure/residual screens slightly above measured CoupledCoarse reference errors: near-control nonregression, NOT a full A convergence gate. Sky flow reference error ceiling .01 preserves already small error; Open .1 explicitly requires eliminating most 4.256 Q error. Actual flow quality 2 Q based on matched control/ref scale, not assumption Legacy is truth. Wind 8 covers 6.936 prior peak; temperature and gauge screens are bounded first-trial review limits, not physical truth. Open ambient-connected cooling can be larger than Sky; use thermal/source scale (several K, order 100000 Pa / 294 K) rather than the control gauge maxima alone.

Hard guards separately: 2000 Pa existing core maximum (no increase), 20 Q intermediate (control setup ~6.56 Q, approximately 3x margin), 6 Q Record (above observed Open 4.535 Q to retain diagnosis if quality HOLD). These are bounded execution ceilings, not approval limits. Same numeric pressure cap as B04 by independent scope rationale, not automatic inheritance. No fixed omega override; use existing configured map. Raw-response admissibility unchanged. On hard rejection stop and retain original run evidence; do not enlarge caps blindly. On completed run report structural check separately from physical/reference HOLD; no claim of quality acceptance from script success.

## Execution and handoff

Run `Apply-B05b-SkyOpen.ps1` from repo root on exact 0001 postimage, archive 0001 in Downloads. Two Native arms only, standard managed/Python suite and build identity checks. No commit/push. `inspect_b05_candidate.py` runs inside existing validator; `--reference` uses the existing SciPy direct solve offline on an extracted run. Record epochs; nontrivial actual generalized affine epoch still mandatory by B06. R12 pressure and limited real Jet transport compatibility remain B05c, full physical ledgers D. On any failure use actual evidence before additional observation. Update current disposition and commit only after a logical validated unit.
