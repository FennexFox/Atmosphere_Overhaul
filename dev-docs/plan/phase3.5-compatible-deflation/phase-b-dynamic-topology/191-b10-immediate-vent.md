# B10-0060 — Immediate with a stopped fan and cycling vent

The isolated B v4 VentCycle completed 40/40. The six direct references, enclosure and aggregate residual gates, and original B06 trajectory screen passed. This closes the bounded vent check only. The operator and group membership changed **between** solves. All six Choke callbacks within each selected solve retained epoch 1. Preserve [184](184-b10-immediate.md) for actual within-solve coefficient changes in detached feedback. Live within-solve change remains open.

## Before, open and reclosed

One prepared 42-node duct network served the same four grilles. The exterior door stayed closed. The fan remained installed with zero command, speed, spin, head and power. A stopped fan permits passive flow. Each solve acquired fresh preparation. The ported room B and unported bathroom each contain 15 cells.

| Solve | Vent | Two X face coefficients | B duct group cells | Joint groups | Vent wind m/s | B / bathroom mean Pa |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | closed | 0 | 15 | 5 | 0 | 25.30 / -101.31 |
| 10 | closed | 0 | 15 | 5 | 0 | 0.55 / -246.27 |
| 11 | opened | 0.01 | 31 | 6 | 9.863 | -9.54 / -128.01 |
| 30 | open | 1 | 31 | 6 | 0.039 | 0.02 / 0.33 |
| 31 | reclosed | 0 | 15 | 5 | 0 | 0.72 / -7.52 |
| 40 | closed | 0 | 15 | 5 | 0 | -1.21 / -90.11 |

The two 35-cell groups stayed fixed. The open duct enclosure split into 15, 15 and one vent cell for coarse correction. The 163-cell independent atmospheric group stayed separate. The initial conductance and subsequent update match the existing VentCells law. Closing removes both faces and restores separate rooms. The first open vent speed was below the 10 m/s vent limit. The original 8 m/s regional wind screen covers room samples. Maximum room wind was 0.15127 m/s, absolute gauge 246.281 Pa, temperatures 19.1890 to 21.1448 C and peak grille flow 1.49195 Q.

The pinned [0025](150-b10-inactive-selection-and-accounting-gap.md) control at 20261210_204752_847_9ea4019ba2c54819b2698ce2f93387fb showed the same face sequence, 8.502 m/s at opening, and bathroom means -211.41, -111.27 and -85.72 Pa at 10/11/40. Its solve 10 occurred at tick 193 versus 261 here. The sealed bathroom drift and opening transient predate Immediate. Differing forcing clocks preclude matched physical equivalence. Keep wider source and physical accounting open.

## Numerical and execution checks

Reuse the B06 reference limits, refined aggregate projection gate and physical metrics. Maximum pressure error 0.00008588 Pa, scaled row residual 0.00007627 Pa, flow error below 8.3e-8 Q. Maximum absolute projected residual across duct and joint supports was below 3.34e-8 against 1e-4. The 40 Q working and 4 Q Record guards held without detached entry. Peak raw Q was 25.04699, peak first stored Q 1.49183. All 160 exact/Record/synchronized port flows agreed. Maximum absolute signed sum was 2.11e-15 Q. All 40 collections drained with no pending gas. This does not establish accepted nonzero species transfer.

Totals were 40 factor builds, 1440 GMRES steps, 2000 full products, 1720 grid solves, 3440 projections and 280 SOR sweeps. Five energy skips on 29–31 and 37–38. Measurement spanned 735 ticks in 12.50 s. Median / maximum prepared solve time 219.50 / 320.85 ms and solve-end to synchronized observation 13.55 / 157.99 ms. Process GC0 count rose by 10 during measured solve spans. No retained-memory or frame-stall claim. The cadence risk in [190](190-b10-immediate-r02-entry.md) remains.

## Reproduction and boundary

Base b3bb83c and this change. RW1.7 1.7.5028 rev893, SDK 10.0.404, default and Immediate Release builds passed. Python discovery ran 1012 tests with two skips, including negative controls for stale vent faces and invalid epoch transitions. Launcher controls rejected changed vent schedules, accounting and faults. Opt-in DLL SHA256 345BEF2327A89245507044D1518A90E269C2CBD43D4B6750A8EBA2055E64AAE4, MVID ee08f042-c1f1-4628-ae5d-7113c01f729a. Under %LOCALAPPDATA%/AO-DuctDiagnostics/isolated-regression use preparation 20261206_135427_937_3161561b84724537a39c0bdfc6bb32cc and result 20261213_123207_751_ec387d3fcd4b478b8a8d0d622e5943ff. One launch, 1–2 minute budget, 40 cycles with up to 36 GMRES steps and seven guarded sweeps each.

~~~powershell
./Tests/RuntimeRegression/RunRegression.ps1 -GameDir $game -BuildManifest $manifest -FixtureBase $base -Fixture B -Solver RhsOnly -B10ImmediateGmres -B10CycleFault OrdinaryDirectFan -Measure 40 -FanSchedule '0:0' -VentSchedule '0:0,10:1,30:0' -CloseOnCompletion
python Tests/RuntimeRegression/inspect_b10_immediate_vent.py $root --output "$root/summary.json"
~~~

**Historical proposal, authorized in [192](192-b10-immediate-r08.md).** Reuse the stopped fan and same save with the vent closed for R08 only. The historical B04 R08 receipt 20261208_195507_516_1ab26206f64743a7924b66b9992411af shows 42 nodes / one component becoming 41 / two at 11, then 42 / one at 31. Reconnection reached 2.826 Q at 31. This changes duct graph ownership, component order and response blocks. Before a new launch check detached component mapping and stale-state rejection. Retain 40/4 Q, existing R08 screens and separate pre-change, split and rejoined flow and temperature checks. No powered fan or graph change is authorized by the VentCycle decision.
