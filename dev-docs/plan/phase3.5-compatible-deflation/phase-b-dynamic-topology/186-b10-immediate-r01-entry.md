# B10-0054 · Immediate entry on three frozen R01 operators

2026-12-13, base 0e3148b plus this test diff. Existing generated changes and the RuntimeRegression README edit excluded. [185](185-b10-immediate-transport.md) identified an entry rejection. The owner authorized offline comparison. No Native launch, production dispatch, Choke change or transport.

## Decision

Do not require preliminary coarse correction solely because of large raw flow. All three raw states reach the existing working envelope on the first stored six-step GMRES correction. WorkingOnly rejects two on flow and 4000 Pa on pressure first. Rejection does not predict divergence here. No universal raw bound follows.

Pending owner approval under the supported-domain rule in AGENTS.md, allow detached seed inspection only on the three isolated R01 regression cases (2000 Pa / 200 Q, or 4500 Pa / 400 Q for the high case). Preserve topology, resource, finite, operator and flow checks. Require the first stored correction to clear working limits before SOR or UpdateChoke. Reject failures without publication, retry or solver switch. Preserve Record limits. Verify live feedback, signed decay, rollback and accepted transport. Retaining WorkingOnly leaves all three starts unsupported.

## Method

The driver pins B09 archives 0010, 0012 and 0020 by SHA256. Each first R10 record has six unchanged operator masks. Start from pn with the archived affine response. SOR24 reproduces raw and initialized maxima and complete final pressure and flow arrays exactly. Retain the third independent evaluation after the initial coarse certificate, before any sweep. Neither arm inherits SOR4.

Only the test assembly defines AO_B10_SEED_REPLAY. Direct uses the detached seed inspection at entry to the first block. The other arm starts from the captured coarse result and matches RunImmediate on all seven pressure, flow and coarse skip decisions. Both keep balancing and scheduled coarse actions at sweeps 2/4/7. All stored corrections and guarded sweep intermediates retain working checks. Krylov basis vectors are not adopted pressure fields. Check final Q against historical Record limits without publishing.

| Pa | Raw Q | Initial coarse Q | First GMRES Q direct / initialized | Peak Q from first GMRES output direct / initialized | Final Q direct / initialized | Working / Record Q |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | 47.00848 | 4.62239 | 4.590330 / 4.589768 | 4.590330 / 4.590013 | 4.590012 / 4.590013 | 20 / 6 |
| 1600 | 125.35595 | 12.40033 | 12.308347 / 12.311554 | 12.311982 / 12.312710 | 12.311981 / 12.311981 | 20 / 20 |
| 4000 | 231.18185 | 30.00821 | 29.792843 / 29.800033 | 29.800439 / 29.800775 | 29.800436 / 29.800436 | 40 / 40 |

All six passed the five R10 screens against independent sparse direct solves. Worst pressure error 0.000192 Pa, scaled row residual 0.000108 Pa and flow error 0.00000114 Q. No consistent accuracy advantage. The energy guard discarded scheduled coarse proposals on direct sweep 7 at 600 and 1600 Pa and initialized sweep 4 at 1600 Pa (positive upper bounds 1.04e-13, 4.19e-14 and 7.95e-14). Accepted fine states passed. No waiver of guards or dynamic branch claim.

Per arm, one factor, 36 Krylov steps, 50 full products, 43 grid solves, 86 projection products and seven SOR sweeps. Initialization adds the certified coarse operation without reducing those counts. Single common-schedule samples took 130–149 ms with 26.22–27.90 MiB gross thread allocation, excluding seed preparation, historical replay and independent solve. No speedup or retained-memory claim.

## Reproduction

Release SDK 10.0.404. B10NoCoarseSchedule.Tests.dll SHA256 df8b71629b3944ca981f556c6b64d81d87ab27bb40be1a89e5cdf496847bac58. Changed-epoch replay and AffinePortLayout passed. RW1.7 default and Immediate builds succeeded with two and five warnings respectively.

~~~powershell
dotnet build Tests/B10NoCoarseSchedule -c Release
$env:OPENBLAS_NUM_THREADS=1
$env:DOTNET_TieredCompilation=0
python Tests/RuntimeRegression/audit_b10_r01_entry.py "$HOME/Downloads" "$env:TEMP/ao54.json"
~~~
