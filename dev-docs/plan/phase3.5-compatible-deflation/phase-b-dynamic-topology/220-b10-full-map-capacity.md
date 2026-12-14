# B10-0091 — Full-map capacity and bounded overload design

**No domain decision.** The owner chose [219](219-b10-elapsed-time.md) option A for evaluation only. On this machine the present candidate cannot sustain 12-tick updates at 60 TPS on the controlled full map. The late-game modded workload, other map sizes and future optimized cost remain unknown. No live catch-up, new fallback, admission limit, production or physical change.

## Native evidence

Base c747a6a, RW1.7.5028 rev893, isolated B v4 250 × 250 FanRamp, four ports, one connected 42-node duct, 200/200 Pa, Normal speed, old [217](217-b10-immediate-fan-ramp.md) fan and topology commands. Three fresh processes at most 40 cycles each, approximately 1–2 minutes per load. No in-place retry. The isolated diagnostic builds had five warnings and zero errors. The rollback of the test instrumentation was checked with git and the sandbox was redeployed with an unmodified integration build, MVID 9ae592b2-f8c9-49b8-a264-bbf55008df41. Production stays Legacy.

| Case | Isolated run | Outcome |
| --- | --- | --- |
| Cold Immediate 12 | 20261213_192124_497_1c2266793dc84aafbe538a92b663c959 | FAIL at first working seed before Record |
| Warm Immediate | 20261213_192445_366_0d461e25cb5b4249aaf5bef57fe9f292 | 40/40, 280 sweeps and 1440 Krylov steps |
| Warm Legacy | 20261213_192555_185_2024a165db7544d894b48eeb8d8fec19 | 40/40, 960 Packed SOR sweeps |

- Cold DLL 8570717b-f367-426d-a65c-f19b516d7e04, SHA-256 25D9EFA00ED0E3E1F5E283A0A5F1BA01964EC20D98813A369CFA877E4864443D. Request interval 12 and dt 0.4 from startup. Port 0 reached **41.612695 Q** against 40 Q at initial evaluation. This is neither a terminal 4 Q violation nor a usable timing sample. Quarantine settled, no pending gas, no synchronization, reentry and save blocked. The isolated client was closed. Preserve this rejection.
- Warm DLL 46d47456-29f1-4e3a-92a6-7e6998ece8fb, SHA-256 F57B64B537E813C9A0A5BEFDD9F1D6F9D825E4AE1366A8EEDC387057F0D99AE7. Same original fresh six-tick entry as 217. Change the isolated in-memory setting to 12 only after one successful synchronization, cleared handles, gas drain and first observation. Refresh scaled settings and check 24 iterations and dt 0.4 at launch. The start-context interval in run.json remains six. The prior 217 run measured 25.047 Q then 2.353 Q at six ticks. The warm experiment tests running cost without modifying the seed or safety limits. It does not authorize an automatic startup schedule.
- Test-only changes are preserved in the local run tracked-diff.txt files. Use the 217 command for the candidate and replace RhsOnly and Immediate flags with -Solver Legacy for the baseline. Both clocks use Stopwatch. Record cycle, launch after fixture commands, worker entry, snapshot completion, synchronization observation before sample export, frequency, dt, interval, launch tick, sync tick and source interval in elapsed-probe.csv. Use the [196](196-b10-matched-vent-cost.md) SolveCompressible meter on both paths. The full span includes preparation, worker transport, polling and collection up to observation. It excludes subsequent evidence file export and is not a main-thread stall measurement.
- Initial trajectories, fan, topology, vent and flow observations matched. The two warm histories covered 474 nominal ticks each but 486 Legacy and 966 Immediate source ticks. No equal-time physical comparison. The Immediate run supplied the first live [218](218-b10-powered-dispatch-and-time.md) binding check. Ten selected independent references and projected supports, spin, head, power, all 160 exact/Record/queue/sync joins and the B06 regional screens passed. No retention windows. Only the unported bathroom crossed 500 Pa, at 27–40, peak absolute 646.396 Pa. The mean changed −546.390 Pa, thermal −590.919, wall +32.920, estimated diagonal +11.608, residual under 0.001 Pa. Use each interval's stencil separately. Preserve physical HOLD.

## What fits

Exclude cycle 1 and the nine remaining terminal-export cycles in both arms. All 30 other cycles count, including slow startup and collections. Milliseconds, nearest-rank P95. Solve, worker and through-sync spans are nested.

| Path | Median solve | Median worker | Through sync median / mean / P95 |
| --- | ---: | ---: | ---: |
| Legacy | 3.94 | 18.75 | 32.64 / 43.02 / 166.59 |
| Immediate | 240.57 | 256.03 | 266.14 / 285.30 / 459.84 |

All 39 twelve-tick samples including terminal exports had mean through-sync costs of 40.07 and 294.76 ms. Immediate's median inner solve was 232.46 ms on the 30 retained cycles. Median paired outer solve minus inner solve was 4.59 ms there and 74.79 ms on the nine export cycles. The extra work is observable but the 30-cycle result already excludes those cycles. The through-sync mean implies about 42 ticks/s of service capacity in this short window. It does not estimate actual game TPS.

| Requested TPS | 12-tick budget ms | Mean spare ms, Legacy / Immediate | Immediate within budget | Immediate end lag after 30 updates |
| ---: | ---: | ---: | ---: | ---: |
| 60 | 200.00 | +156.98 / −85.30 | 1 | 2.56 s |
| 180 | 66.67 | +23.64 / −218.63 | 0 | 6.56 s |
| 360 | 33.33 | −9.69 / −251.97 | 0 | 7.56 s |

Lag is a serial service replay of the same 30 costs at periodic arrivals. Update debt by max(0, old + cost − budget). It is not a speed-specific Native measurement. The actual Normal trial advanced 492 more source ticks than nominal integration. Idle launch gaps, elapsed wall effects and diagnostics prevent interpreting that as a backlog cleared by the current game. Use [199](199-b10-speed-goals.md) provisional goals separately.

## Frozen work comparison

The same three warm Immediate inputs at cycles 8, 24 and 33 cover rest, ramp and first stop. Recompile disposable source copies under .NET 10, rotating three warmup and nine measured triples per input. 81 measured solves, excluding parsing and validation of outputs. SHA-256 of local ao91-frozen.jsonl 4E8A6D3610B3DB659E14DB84642CD9C1ECC20F477D49E86AAAAC9EA6FB8F97CD. Median ms and paired median differences.

| Cycle | B current | C no optional capture | D less copying | B−C | C−D |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 | 160.43 | 162.81 | 160.18 | −0.99 | +2.35 |
| 24 | 162.66 | 159.82 | 161.75 | +2.83 | −1.95 |
| 33 | 161.39 | 161.53 | 159.31 | −2.30 | +4.22 |

B and C are a null control because optional window capture was already disabled and record serialization occurs outside this kernel. D reuses detached update destinations, avoids duplicate result clones and only detaches a fresh epoch on change. About 18.84 MiB less gross allocation per solve (B 58.3–60.0 MiB). No consistent speedup beyond control noise, so do not integrate or launch D. This agrees with [200](200-b10-integrated-cost.md). All variants matched Native pressure and recorded flow bits, seven intermediate pressure/flow arrays, guard flags and energy values across variants. No live transport in this comparison. Legacy is a separate Native baseline. The [196](196-b10-matched-vent-cost.md) 4.09 vs 232.42 ms and [188](188-b10-immediate-cost.md) 1.82–1.88 ratios use different controls. Neither isolates algorithm cost.

D exclusive median ranges in ms using [197](197-b10-frozen-cost-attribution.md) instrumentation. Setup 2.45–2.56, IC 25.57–25.81, projections 0.269–0.274, matrix 19.20–19.50, vector 19.33–20.21, other window work 31.54–32.55, guarded sweeps 41.12–42.04, refresh 5.51–5.60 and outer 13.06–13.33. The window remainder includes orthogonalization overhead and checks. Each solve used one factor, 36 Krylov steps, 50 full products, 43 grid solves, 86 projections, seven sweeps and six unchanged epoch observations. Frozen refresh does not time live Choke changes. No removal of mandatory guards or pure algorithm speed claim.

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$root = (Get-Item "$d/20261213_192445*").FullName
python -B Tests/ElapsedTime/audit_capacity.py $d
python -B Tests/RuntimeRegression/audit_b10_powered_bathroom.py $root
python -B Tests/ElapsedTime/CostProbe/run.py $root "$env:TEMP/ao91-repeat.jsonl"
~~~

The historical 217 inspector and five bathroom histories replayed successfully. RuntimeRegression Python discovery ran 1056 tests with two skips. This closes the cost investigation only. See [221](221-b10-overload-design.md) for design and remaining decisions.
