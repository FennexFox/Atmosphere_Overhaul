# B10-0048 — PCG decision evidence

**Recommendation for review.** Keep the SOR4 predictor with sparse balanced grid IC(0)-GMRES as the single integration candidate. Keep PCG as a comparison in Tests only. The owner authorized the [limited comparison](../03-decisions-and-backlog.md#owner-decisions) because uninterrupted PCG can materially reduce cost. No production selection, activation, physical-law change or new acceptance requirement is implied. The stopping condition was a guarded equal-accuracy comparison plus a pressure-driven update witness. Avoid further per-fixture tuning.

## What may be symmetric

[DuctNetwork.PrepareStep](../../../../1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs) factorizes the frozen duct system and solves separately for every input grille. Multiplying the resulting columns by the output conductances and scaling to solver units rounds reciprocal terms differently. [53](53-b04d-control-review-and-response-skew.md) found 243 of 640 preparations with differences up to three binary64 steps. [54](54-b04d-bounded-response-roundoff.md) preserved the raw response and allowed a mirrored small correction within four steps in the guarded affine path. [104](104-b09-4000-roundoff-recovery.md) records another roundoff case. [171](171-b10-general-convergence.md) only tested direct PCG on symmetric matrices and did not test PCG with balancing.

[GridPcg](../../../../Tests/B10NoCoarseSchedule/GridPcg.cs) leaves B = A + S Y Sᵀ and F0 untouched. It starts from the actual residual b − Bp and solves a correction with H = A + S sym(Y) Sᵀ. Only the private port matrix is averaged. The raw residual after an exact correction δ would be (H − B)δ. At every stored checkpoint recompute Bp and the original affine flow. Never use the mirrored response for Record, conservation, transport, raw guards or the subsequent epoch. Averaging the physical table could alter row sums. No diagonal repair or model adjustment is needed.

- Check structure, signs and the existing four-step bound before averaging. Require a strictly positive lower bound on every represented row sum using downward rounding, shared active faces, and all port contributions including coincident cells. With nonpositive off-diagonals, symmetry and this bound suffice for SPD. Failure to certify does not prove indefiniteness. A small 5×5 two-port check accepted four steps and rejected five, zero versus nonzero, positive off-diagonals and zero margin.
- Positive grid IC pivots certify an invertible L. Use the same sparse support as GMRES. For coarse groups Z, factor a mirrored ZᵀHZ by checked Cholesky. With Q = Z(ZᵀHZ)⁻¹Zᵀ, balance as (I − QH)(LLᵀ)⁻¹(I − HQ) + Q. This is SPD since a zero Q quadratic implies Qr = 0 for the test vector r, leaving the positive grid quadratic. Reject nonpositive PCG products, curvature or pivots. Check provisional pressure and raw flow each iteration. Revalidate leases before work and publication. New epochs discard the recurrence and rebuild the factors. No fallback.
- [Detached audit](../../../../Tests/RuntimeRegression/audit_b10_pcg.py) checked the 33 authenticated starts from 171, 24 symmetric and nine with skew. Largest skew 2.776e−17, minimum strict margin .000299921. On the nine, solving H directly changed pressure by at most 5.0e−16 Pa and raw flow by 2.78e−17 Q against the B reference. Maximum raw group residual at that solution was 3.10e−13. These are observations on this domain. High 4000 Pa starts retain the original guard exclusions.

## Accuracy and work on frozen rows

Of 14 source-linked starts (11 exact, three near-skew), four already passed at step zero in the independent analysis. On the other ten, the first passing integer prefixes required 65 GMRES, 105 restarted PCG and 91 uninterrupted PCG iterations in total. IC applications were 75 / 105 / 91. GMRES used 610 orthogonalization dots plus 75 norms versus 210 / 182 PCG dots. These direct-reference stops are diagnostic. In particular GMRES on 0044/200/1 passed at iteration 9, missed at 12 and passed at 36. No production early-stop rule follows.

[Managed comparisons](../../../../Tests/B10NoCoarseSchedule/GridReplay.cs) use the same inputs, original accuracy, terminal flow and projected residual screens. Each point starts fresh. Times include certification, factorization and correction. Each row below sums per-input medians, two warmups and five measured rounds per method, rotating order. Allocation is gross managed bytes converted to MiB. These are neither game ticks nor peak live memory.

| Policy over 14 starts | Passed | Steps | Full products | IC applications | Total ms | Setup ms | MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Historical G12 coarse / G36 open | 14 | 312 | 364 | 338 | 679.61 | 33.22 | 151.63 |
| Same PCG budgets, restart 12 | 12 | 312 | 364 | 312 | 494.93 | 42.63 | 84.85 |
| First sampled passing GMRES | 14 | 138 | 170 | 154 | 333.27 | 33.96 | 125.86 |
| First sampled passing PCG, restart 12 | 14 | 210 | 250 | 210 | 361.25 | 43.15 | 84.85 |
| First sampled passing PCG, uninterrupted | 14 | 186 | 214 | 186 | 321.28 | 43.06 | 84.85 |
| Common 24 coarse / 36 open GMRES | 14 | 408 | 476 | 442 | 864.23 | 32.21 | 151.65 |
| Common 24 coarse / 36 open uninterrupted PCG | 14 | 408 | 436 | 408 | 586.06 | 43.45 | 84.86 |

First sampled means 6, 12, 24 or 36 steps including cases already accurate. Continuous PCG shares the first two points. The roughly 4% sampled time advantage depends on this sampling and host. The storage saving is more robust. GMRES holds solution, work and up to 13 basis vectors. PCG holds solution, work and three recurrence vectors. At 262,144 cells that saves 20 MiB in double arrays for a 12-step block, or 8 MiB for a six-step block, excluding shared factor and operator storage.

Both PCG variants missed R10 and R11Sky at step 12 with projected residuals .00012613 and .00013747 against .0001. Both first passed at step 13. On the 200 Pa first open solve, the 36-step uninterrupted PCG maximum pressure / flow errors were .04025 Pa / 5.39e−6 Q against 2.571 Pa / .01100 Q for restarted GMRES and 2.491 Pa / .09875 Q for restarted PCG. This confirms the appeal of PCG on stable rows. Its advantage does not justify carrying a direction across a changed equation.

## Nonlinear feedback is a different test

Run each candidate from the same 0009 input through its own pressure-dependent updates as in [176](176-b10-feedback-branches.md) and [178](178-b10-branch-effects.md). The deployed engine matched all 35 update/probe calls. Each immediate arm produced zero changes and the cold plateau. Each SOR4 predictor produced six changes, built six factors and rejected five stale leases. The predictor plateaus matched the choked reference. The initial crossing of the .9 ratio, not PCG versus GMRES, separated the branches.

| Schedule | Unscaled row RMS / max Pa | Terminal flow error Q | Final change, limit .02 | Peak corridor m/s | B06 projection screens |
| --- | --- | ---: | ---: | ---: | --- |
| SOR24 | .05347 / 3.160 | 1.65e−6 | .00116 | 82.58 | PASS |
| Immediate GMRES36 + 7 | .00173 / .0485 | 3.24e−6 | 0 | 4.76 | PASS |
| Immediate PCG36 + 7 | .09532 / 4.615 | 7.76e−4 | 0 | 8.34 | PASS |
| Predictor GMRES36 + 10 | .01128 / .4631 | 6.66e−8 | .01722 | 81.09 | PASS |
| Predictor PCG36 + 10 | .07711 / 3.160 | 7.62e−5 | **.02276** | 80.65 | **FAIL probe** |

All feedback arms applied the three scheduled coarse corrections. PCG's predictor missed the terminal coefficient test despite passing the row limits. This is a schedule result, not proof of a model defect. The immediate PCG grille volume was .0013621 m³ versus .0015170 for SOR24. Immediate scheduling changes the wind effect even when projection screens pass.

Separately, [controlled costs](../../../../Tests/B10NoCoarseSchedule/CostReplay.cs) hold updates identical and rotate SOR24 and both shared-scratch predictors (three warmups, nine timed rounds). Fixed rows took 80.27 / 145.95 / 134.93 ms respectively. PCG skipped one coarse correction on that forced fixed history. On six forced changes all three applied every correction and took 79.16 / 159.32 / 149.81 ms with 45.24 / 74.41 / 72.51 MiB allocated. Both predictors used 48 full products. IC solves fell from 42 to 36 and dot/norm reductions from 294 to 72. PCG saved about 6% time and 1.91 MiB on the latter comparison, with setup rising from 14.44 to 18.73 ms. Actual callback and game costs are excluded.

**Disposition.** Reuse the raw GMRES predictor as the compatibility reference for a bounded integration decision. It clears the tested dynamic screen, avoids another eligibility policy and preserves the observed wind behavior. The PCG benefit on long fixed blocks does not carry over reliably to short changing windows. Do not ship two solvers, relax the probe, or retry on a partially changed state. Do not apply the roughly 2× managed cost indiscriminately. Production adoption, supported domain, live work receipts and performance feasibility remain separate. Retain PCG in the research harness only until the decision is reviewed. Revisit only if an intended workload has long stable equations or a material memory constraint.

## Reproduce

Windows x64 .NET 10 Release, base 9c74f4f. Use the 0009 fixture from [176](176-b10-feedback-branches.md) and the deployed assembly, Harmony and historical directory variables from [178](178-b10-branch-effects.md). All scripts run from the repository root. Omit the optional transport control only if the local historical directory is unavailable.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
dotnet build Tests/B10NoCoarseSchedule -c Release
python Tests/RuntimeRegression/audit_b10_pcg.py "$HOME/Downloads" "$env:TEMP/ao48-detached.json"
python Tests/RuntimeRegression/audit_b10_changed_epoch.py (Get-Item ~/Downloads/AO-phase35-b10-0009-*.zip).FullName "$env:TEMP/ao48-ref.json" --compare-feedback "$env:TEMP/ao48-feedback.json" --engine "$game/Mods/Atmosphere_Overhaul_Dev/1.7/Assemblies/AtmosphereOverhaul.dll" $game --effects --transport-control $old --pcg
$env:DOTNET_TieredCompilation = '0'
python Tests/RuntimeRegression/audit_b10_general_convergence.py "$HOME/Downloads" "$env:TEMP/ao48-all.json" --compare-krylov
dotnet Tests/B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll --krylov-cost "$env:TEMP/ao-b10-changed-fixture.json" "$env:TEMP/ao48-cost.json"
```
