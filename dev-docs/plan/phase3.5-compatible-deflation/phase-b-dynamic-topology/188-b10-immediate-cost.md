# B10-0056 — Immediate cost before production admission

Treat cost as an open integration risk. The per-seed median for guarded Immediate was 1.82–1.88 times the corresponding SOR24 median on the three pinned R01 starts. Gross thread allocation increased by about 8–12 MiB per solve. This warrants runtime measurement before production selection. Keep Phase 4 optimization deferred.

| First solve Pa | SOR24 median ms [range] | Immediate median ms [range] | SOR24 / Immediate gross MiB (approx.) |
| ---: | ---: | ---: | ---: |
| 600 | 82.47 [79.00–85.07] | 154.29 [149.31–158.40] | 46.8 / 58.5 |
| 1600 | 81.16 [80.53–85.56] | 152.47 [149.22–153.75] | 46.8 / 58.5 |
| 4000 | 83.39 [78.39–86.27] | 151.69 [147.72–154.65] | 52.5 / 60.2 |

[186](186-b10-immediate-r01-entry.md) supplies the pinned inputs and numerical references. Measure RunAffine with initial coarse SOR24 and RunImmediate with direct entry on identical frozen inputs. Alternate order for three warmup pairs and nine measured pairs per seed. Each repeat matched its own terminal pressure and flow exactly at epoch 1 and preserved both input arrays. All six numerical comparisons passed. This includes guarding, detachment and solver setup. It excludes live Choke work, preparation, Record, transport and file I/O. Thread allocation does not measure retained memory. SOR24 is a numerical control, not a gameplay baseline.

The three [187](187-b10-immediate-r01-native.md) progress.tsv windows took 12.946, 13.436 and 12.909 seconds from measurement to export over 40 cycles each. These include game pacing and diagnostic work. AtmosphereMapComponent runs simulationTask asynchronously. Neither elapsed window time nor managed solve latency measures main-thread stalls.

## Integration decision

Collect worker solve duration, completed-cycle spacing, synchronization waits and allocation or GC evidence alongside the next eligible Native comparison. Include a matched gameplay baseline before judging practical cost. Reuse existing profiler scopes and separate diagnostic overhead. If throughput cannot sustain the required update cadence or waits disrupt play, resolve feasibility before extending rollout. No new acceptance threshold or algorithm study.

RW1.7 currently links GeneralizedGmres.cs from Tests under B10ImmediateIntegration. LocalAtmosphereEngine.PassiveAffine selects Immediate through a regression trace and reads its completed count for first-entry authority. Before production activation, place the shared solver under Simulation, isolate PCG test code, and give the execution policy explicit ownership of schedule and first-entry state independent of tracing. Preserve fail-closed selection, restoration and Legacy default.

## Reproduction

Base bf43736 plus this test change, .NET 10 Release. Test DLL SHA256 1C68405956CA9D2102F40A141635EA80F04058928096C270D59A02623E79B1B6.

~~~powershell
dotnet build Tests/B10NoCoarseSchedule -c Release
$env:AO_R01_COST=1
$env:DOTNET_TieredCompilation=0
$env:OPENBLAS_NUM_THREADS=1
python Tests/RuntimeRegression/audit_b10_r01_entry.py "$HOME/Downloads" "$env:TEMP/ao56cost.json"
~~~
