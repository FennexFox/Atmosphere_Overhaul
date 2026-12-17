# B10 — Managed cost at the original update boundaries

The [cost runner](../../../../Tests/B10NoCoarseSchedule/CostReplay.cs) uses the authenticated B10-0009 fixture from the [changed-epoch audit](174-b10-changed-epoch-replay.md). The fixed replay holds the first operator through all seven windows. The changed replay installs all six archived coefficient changes at 4, 8, 12, 16, 20 and 23. Each arm crosses the same refresh boundaries and offers the existing coarse guard at 8, 16 and 24. The SOR24 control reproduces the source adapter's state at every boundary in both replays and matches the archived pressure and flow bitwise in the six-change replay.

The timings cover detached input and ownership copies, lease capture and validation, factor creation and retirement, Krylov correction, and the guarded sweep and coarse work. All arms call the source-linked affine guard and use the same window driver. The report separates factor, correction, guarded solve and remaining ownership and barrier time. Fixture loading, serialization, source-equivalence checks and stale-lease probes are outside the samples. The runner executes three warm-up rounds followed by nine timed rounds in rotating order on one thread. The allocation counter measures gross bytes allocated on that thread.

| Schedule | Fixed median ms (range) | Fixed median MiB allocated | Six changes median ms (range) | Six changes median MiB allocated |
| --- | ---: | ---: | ---: | ---: |
| SOR24 | 95.9 (82.0–119.3) | 45.24 | 83.8 (81.7–108.9) | 45.24 |
| Grid G36 + 7 SOR | 160.8 (150.4–167.7) | 78.44 | 181.9 (166.8–214.4) | 94.29 |
| Dense balanced G36 + 7 SOR | 196.1 (187.6–232.9) | 79.42 | 215.9 (206.1–259.4) | 101.17 |
| Sparse balanced G36 + 7 SOR | 162.5 (151.8–209.0) | 79.43 | 174.3 (167.4–199.3) | 101.18 |
| Sparse balanced G36 + 10 SOR | 163.9 (157.5–171.5) | 77.51 | 170.5 (161.3–210.8) | 95.64 |

The G36 + 7 arms use 6/6/6/6/6/3/3 Krylov iterations with one guarded sweep per window. The G36 + 10 arm preserves the first four guarded SOR sweeps and then uses six Krylov iterations and one guarded sweep per remaining window. The dense and sparse balanced G36 + 7 paths agree bitwise on every stored pressure and flow and take the same coarse decisions. Both skip one coarse correction in the six-change replay. The G36 + 10 arm applies all three scheduled corrections in both replays.

Sparse G36 + 7 reduces the balanced projection from 57,992 active rows to 496 rows per setup and runtime product. Across six changes this reduces projected row visits from 6,205,144 to 53,072. The dense and sparse algorithms retain full-grid scratch vectors. The sparse implementation reduces elapsed median time by 17% on the fixed replay and 19% over the six changes, with essentially the same allocation. Sparse G36 + 7 still takes 1.69× and 2.08× the local SOR24 median, respectively. In the six-change replay, its factor, GMRES, guarded solve and ownership/barrier medians were 17.7, 90.6, 45.0 and 20.2 ms. The corresponding SOR24 guarded solve and ownership/barrier medians were 64.4 and 19.1 ms.

## Scheduled work bounds

These are schedule bounds at the source caps of 262,144 grid cells, 16 coarse groups, 4,096 coarse members and 16 ports. A sparse projection traverses a union of coarse members, up to four face neighbours per member and the port rows. Each guarded window also validates inputs and independently computes entry and exit residuals. A SOR sweep has two color passes and one guarded port-block solve.

| Work | SOR24 | Grid G36 + 7 | Balanced G36 + 7 | Sparse balanced G36 + 10 |
| --- | ---: | ---: | ---: | ---: |
| Guarded windows / callbacks / coarse opportunities | 7 / 6 / 3 | 7 / 6 / 3 | 7 / 6 / 3 | 7 / 6 / 3 |
| SOR sweeps / color passes | 24 / 48 | 7 / 14 | 7 / 14 | 10 / 20 |
| Maximum factor builds | 0 | 7 | 7 | 6 |
| Full-grid Krylov products / IC solves | 0 / 0 | 50 / 43 | 50 / 43 | 48 / 42 |
| Projection products / projected solves | 0 / 0 | 0 / 0 | 86 / 86 | 84 / 84 |
| Maximum setup projection products | 0 | 0 | 112 | 96 |
| Krylov dot products / vector updates | 0 / 0 | 277 / 270 | 277 / 270 | 294 / 288 |
| Maximum sparse projected rows per product | 0 | 0 | 20,496 | 20,496 |
| Maximum sparse projected row visits including setup | 0 | 0 | 4,058,208 | 3,689,280 |

The 50 full-grid products for G36 + 7 include 14 for restart entry residuals and checks on rounded pressure. The largest basis is seven full-grid binary64 vectors, or 14 MiB of payload at the cap. Four factor vectors and the two correction work vectors account for another 12 MiB in both grid and balanced arms. Balance adds two full-grid projection vectors, bringing those named arrays to 30 MiB. Operator ownership copies, epoch snapshots, port and coarse scratch, indices, result retention and object overhead add to the live footprint. This run measures allocation volume and elapsed time on one host. Peak retained memory, Unity/Mono game cost, real pressure-dependent callbacks, live Record, transport and final scheduling remain outside its scope.

## Reproduce

The local measurements above used a Release build on .NET 10.0.15, Windows x64, with tiered compilation disabled. Generate the fixture from the pinned archive using [174](174-b10-changed-epoch-replay.md).

```powershell
$env:DOTNET_TieredCompilation = '0'
$fixture = "$env:TEMP/ao-b10-changed-fixture.json"
$result = "$env:TEMP/ao-b10-managed-cost.json"
dotnet run --project Tests/B10NoCoarseSchedule -c Release -- --cost-replay $fixture $result
```
