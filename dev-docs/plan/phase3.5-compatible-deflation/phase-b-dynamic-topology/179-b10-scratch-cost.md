# B10 — bounded managed scratch reuse

This test-only trial reuses generalized GMRES work arrays across the seven
guarded windows. In the changed replay, the same caller-owned scratch object
survives all seven factor rebuilds. It holds the current solution/work vectors,
stored pressure, and restart basis/Hessenberg vectors. Operator factors and
coarse projection setup remain epoch-owned and are rebuilt as before.

Lease validation still precedes scratch access. The changed-epoch replay rejects
all six stale factors, and the paired generalized arms produce bitwise-identical
pressure, flow, and coarse decisions in every window. Results are copied out of
the reusable buffers before returning to the caller.

## Paired cost

The final comparison rotated order through three warmups and nine measured samples per policy. A fresh buffer transfers its stored array, whereas shared scratch copies it before reuse. Removing a redundant fresh-arm copy corrected an earlier 24.32 MiB estimate. Both schedules agree on every paired window. See [177](177-b10-managed-cost.md) for operation counts and [178](178-b10-branch-effects.md) for feedback.

| Replay | Schedule | Fresh → shared median ms | Fresh → shared MiB allocated |
| --- | --- | ---: | ---: |
| Fixed | Immediate G36 + 7 | 149.11 → 147.91 | 79.43 → 56.77 |
| Fixed | Predictor G36 + 10 | 148.36 → 148.30 | 77.51 → 56.29 |
| Six archived changes | Immediate G36 + 7 | 160.09 → 161.00 | 101.18 → 78.52 |
| Six archived changes | Predictor G36 + 10 | 156.11 → 156.01 | 95.64 → 74.42 |

SOR24 took 83.25 / 79.49 ms and allocated 45.24 MiB. Shared scratch saves 22.66 MiB for seven corrections and 21.22 MiB for six. Paired time ranges overlap. The fixed and six-change cases force identical work between policies. Source base 0563494, Windows x64 .NET 10 Release, authenticated [0009 fixture](174-b10-changed-epoch-replay.md).

## Limits and reproduction

This is a synchronous, single-lane test harness with a fixed grid shape. It does
not qualify concurrent use, Unity/Mono allocation or GC behavior, peak retained
memory, live callbacks, or frame-time cost. It does not change the production
solver, selection, acceptance gates, or physical model.

```powershell
$env:DOTNET_TieredCompilation = '0'
$fixture = "$env:TEMP/ao-b10-changed-fixture.json"
$result = "$env:TEMP/ao-b10-scratch-cost.json"
dotnet run --project Tests/B10NoCoarseSchedule -c Release -- --cost-replay $fixture $result

$result = "$env:TEMP/ao-b10-scratch-changed.json"
dotnet run --project Tests/B10NoCoarseSchedule -c Release -- --changed-epoch $fixture $result
```
