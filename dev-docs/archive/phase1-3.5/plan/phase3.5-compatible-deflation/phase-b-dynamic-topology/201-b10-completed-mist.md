# B10-0071 — Last-completed mist view (C1)

**Throughput recovered on the fast arms. Game-time response remains inconsistent. Normal stopped at a genuine stored-energy ascent.** Keep the implementation opt-in only. No change to numerical guards, time step, work budget, physical screens, save schema, production selection or speed policy.

## Scope and ownership

The owner selected the bounded C1 trial in [200](200-b10-integrated-cost.md). Only the Immediate B v4 VentCycle speed probe may request -CompletedMist. A regression-run-owned map-thread view seeds before first launch, then publishes after each successful synchronized collection including duct drain. No publication on the rejected worker. One 250×250 float copy (250,000 payload bytes) is reused, paired with the detached patch snapshot, thresholds and collection tick. Workers cannot see or overwrite that copy. No new lock on the reader. The locked controls and the trial share the pawn eligibility, temporal lookup, hysteresis and SoakingWet memory path. The controls still acquire engineLock. Active temporal domains remain outside the trial.

An inherited detail matters. TemporalPatchManager.TryGetMist assigns zero on a miss. The pawn call passes the same variable as input and out parameter, so the effective value on a miss is zero even for nonzero coarse mist. Preserve this behavior here. A possible coarse fallback would change gameplay and requires separate review. The DLL check covers a nonzero coarse value with and without an override, 50% blend, patch retirement, repeated publication with buffer reuse, worker-array mutation, rejected resize and activation/release boundaries. Native observations had three eligible pawns per check and zero coarse and effective maxima, overrides and active decisions. They cannot verify an actual wet mood transition or bound the delay for dense mist on a live patch.

## Native results

Seven serial fresh loads, budget 1–2 minutes each. Same build, [199](199-b10-speed-goals.md) save, fan stopped, cycle-driven vent, 40 requested cycles per load. Six paired probes plus a locked Immediate Superfast control to isolate the wait without the retired B prototype. Run IDs are unique 20261213_ prefixes. Gap is median ticks between synchronizations. Age is ticks since the last successful synchronization (initially measurement start) at pawn checks. It excludes the age of inputs at launch.

| Mode / root | Cycles | TPS | Hz | Gap | Mist checks | View age median / max | Wait share | Min °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Normal Legacy 162643_081 | 40 | 60.24 | 9.06 | 6 | 4 | — | <0.01% | 13.60 |
| Normal C1 162730_135 | 34 only | 60.09 | 3.06 | 18 | 11 | 7 / 14 | 0 | aborted |
| Fast Legacy 162946_301 | 40 | 179.33 | 17.93 | 6 | 6 | — | 1.69% | 13.72 |
| Fast C1 162849_808 | 40 | 180.24 | 3.13 | 57 | 38 | 17 / 108 | 0 | 16.61 |
| Superfast Legacy 163031_208 | 40 | 329.97 | 15.73 | 12 | 14 | — | 10.70% | 13.47 |
| Superfast locked Immediate 163208_273 | 40 | 233.19 | 3.90 | 60 | 40 | — | 45.63% | 16.39 |
| Superfast C1 163115_738 | 40 | 358.12 | 3.53 | 96 | 67 | 49 / 168 | 0 | 14.57 |

Normal C1 is a quarantined prefix through game tick 674. Rates exclude the failed cycle and are diagnostic only. All other arms completed but failed the original physical screen. Both completed C1 arms exceeded the tentative 3 Hz floor and missed 5 Hz. One brief run per arm, unequal durations and speed caps preclude sustained TPS, frame-tail, backlog or memory conclusions. Legacy Superfast was 350.68 TPS between first and last sync. C1's higher whole-window rate does not establish a general speed advantage over Legacy.

Superfast Immediate recovered 53.57% TPS relative to its locked control. The latter spent 4.674 s acquiring the mist lock. Median worker solve rose from 219.1 to 236.0 ms. The gain comes with fewer updates per game tick. At elapsed tick 600, before either vent opening, the locked and C1 arms had completed 10 and 4 updates. Their respective latest samples were just 6 and 5 ticks old, yet duct-room mean gauge was −3.17 and −38.02 Pa. This difference survives matching sample freshness. The first open / reclosed / last elapsed ticks were 654/1854/2394 and 1325/3352/4068. Over 1,200 common open ticks aligned to first open synchronization, peak absolute differences were 28.78 Pa duct-room mean, 1.66 °C bathroom minimum and 1.41 outside standard flow. Different histories and cycle-triggered inputs prevent attribution to one physical mechanism. Do not treat equal-cycle temperature minima as matched-time error.

## Normal quarantine

The worker rejected generation 35, window 4, epoch 1, sweep 1. The ordinary boundary paused at tick 686 with 34 successful cycles, no pending gas, workers settled, save and reentry blocked. Closed that isolated client. No retry, solver switch, relaxation or replacement Normal sample. This first captured ordinary witness does not retrospectively diagnose the earlier [R08 rejection](192-b10-immediate-r08.md).

The four ports are separated. Only cell 7346 changed, by +7.450580596923828e−9 (one binary32 ULP). Using exact rationals for the exported binary operands, the stored energy change is delta × ((diagonal + Yᵢᵢ) × delta / 2 − residual) = +1.0660676327962439e−19, within the positive exported interval. The guard correctly rejected the proposal. No evidence ties the ascent uniquely to mist publication.

Counterfactual [FanLong floor check](90-b08-paced-fanlong-admission.md) only. For each row, divide the larger old/trial absolute residual by its own 8/16777216 times larger term magnitude sum. Ratios are 0.02522, 0.00217, 0.03281 and 0.03762. All are below one. This checks only the row condition. The full unchanged-store policy, envelope checks and subsequent windows have no Immediate credit. Immediate explicitly excludes the flag today.

**Decision needed.** Recommend testing rejection of the entire proposed port update while retaining the exact pre-proposal store only when every existing row and envelope check passes, limited to this four-port Immediate fixture. This keeps stored energy change exactly zero. Require source-linked controls for material residuals, rejection and unchanged publication before any bounded Native follow-up. The alternative is continued quarantine and withholding this layout, preserving strict rejection at the cost of an unresolved ordinary-use failure. Never accept a positive-energy update or retry a mutated cycle.

Keep C1 experimental. A blanket 60-tick pace would constrain throughput to about 212 TPS at 3.53 Hz and the locked 60-tick control already missed the temperature screen. Defer a hard age policy until the execution boundary is settled. No automatic C2, model adjustment or support restriction.

## Reproduction

Base d1af919 plus this change. RW1.7.5028 rev893, Release B10ImmediateIntegration=true, MVID c6d8df22-bdfd-4a00-bd9a-7fde62b2a133, DLL SHA-256 750EF658C693418D0443AAD3EF2B47BACACBE4F1CAE3DDE68A79249537AA1FA9. Normal rejection CSV SHA-256 0B7E74886DBCC3F9C50BE7A8D02DEBABF8A954A4FD94842A77479DEA7D3D0F01. Use 199 launch arguments with -CompletedMist only on the three C1 arms.

~~~powershell
dotnet run --file Tests/RuntimeRegression/CheckCompletedMist.cs -- $dll $game
python Tests/RuntimeRegression/inspect_b10_speed.py @roots --diagnose-mist --locked-superfast $locked --output $report
python Tests/RuntimeRegression/audit_b10_mist_store.py "$normal/result/b10-port-block-rejected-0035.csv"
~~~

The six roots exclude the extra locked control. The default inspector rejects the aborted window. The explicit diagnostic flag labels the prefix and suppresses its physical verdict. Both 199 and 200 sets still passed the ordinary inspector. Default and opt-in builds passed. RuntimeRegression ran 1,023 tests with two skips and no failures.
