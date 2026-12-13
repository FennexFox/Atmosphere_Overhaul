# B10-0095 — Waiting at the tick boundary

Owner chose [224](224-b10-structural-trial.md) A for offline feasibility. **Conditional at Normal.** With sealed inputs, one outstanding interval and an independent collector, a late worker can delay wall progress while preserving represented game time. Real pre-tick ownership, live event ordering and frame responsiveness remain unverified. No Native launch, production change, startup schedule, support limit, speed cap or new acceptance criterion.

## What the replay measures

Base 6ebceb3 plus this test change. Reuse [220](220-b10-full-map-capacity.md) and 224's four pinned Normal histories. Validate identities, launch clocks, prior synchronization and work coverage with audit_capacity.arm. Reproduce the [224](224-b10-structural-trial.md) no-banking calculation for all four arms before adding sensitivities. The primary history is 224's timing-only run. It recorded 59.35 TPS and 4.29 Hz while covering only 474 of 570 source ticks. The estimates below force full coverage.

For a 12-tick period at requested speed T, charge 12000/T ms plus any service above the overlap allowance. No saved credit. A prefix called when tick 12 is due can allow 12 tick-periods on the wall while only 11 game ticks advanced. An earlier hold after 11 ticks gives one period less overlap. Round only positive excess up to the next modeled frame opportunity. Actual service already includes collection polling. Fully serialized work overlaps no ticks. No main-thread blocking wait is proposed.

| Normal model | Repeated TPS | Finite TPS, 474 ticks |
| --- | ---: | ---: |
| Due, instantaneous resumption | 58.08 | 54.13 |
| Due, 60 Hz opportunities | 57.90 | 53.97 |
| Due, 30 Hz opportunities | 57.54 | 53.66 |
| After 11, 60 Hz | 55.60 | 51.99 |
| After 11, 30 Hz | 53.79 | 50.43 |
| Serialized, instantaneous | 31.11 | 30.11 |

Repeated uses the 39 twelve-tick costs. Finite includes six initial ticks, 39 gaps with the preceding service, then a full terminal drain. At due/60 Hz the recurring rate is 4.82 updates/s. Six holds totaled 283 ms, P95 across all periods 33 ms and max 167 ms. The first 599 ms service separately imposes 400 ms of hold and the last drain 200 ms. These are delays in game progress, not measured frame stalls. At 60 Hz the other Normal histories yield 60.00 repeated TPS for Legacy, 39.89 for old Immediate and 53.28 for full diagnostics. The timing result is 3.5% under 60 for recurring work and 10.1% under 60 with entry and drain. Keep [199](199-b10-speed-goals.md) provisional. No sustained TPS or P95 frame acceptance.

With the same costs at 180 or 360 requested TPS all 39 periods require waiting, about 63.10 repeated TPS with due/60 Hz. This extrapolates Normal clocks without frame batching, contention or altered player inputs. No higher-speed policy follows.

## Detached execution and failure controls

Tests/ElapsedTime/Deadline.cs reuses the [219](219-b10-elapsed-time.md) four-cell network, Immediate, Record, Finish, temperature advection, delayed wall expansion and the real AffineCycleFence. Task completion is deterministic. The adapter copies the DuctGasStep fields for this sky-free fixture into the source-linked network queue. It checks dt, flow, amount and signed volume at drain. Gas task status, topology generation, save permission and tick requests are modeled. No real species write, multithreaded race, save/load, graph rebuild or live producer synchronization was exercised.

- Immediate completion, delayed overlap and serialized controls covered 96 ticks with spans 6/12/6/12/12/12/12/12/12. Full fan through tick 24, stopped through 48, then half speed. All three matched the sequential control at each commit for pressure, spin, flow, temperature, accepted transport, gross/signed volume and pending sources. Nine observations, 324 Krylov steps and 63 guarded sweeps per trajectory. Delayed controls held seven times with no duplicate producer tick.
- Two owners with different completion order, changing tick request rates, repeated paused polling, gas-first completion, attempted reentry, save while pending and a one-tick save tail all passed. A game tick is permitted only if all owners agree. Never use the save callback to resolve a pending interval. A partial span cannot be saved just because the previous worker completed.
- Worker failure before and after queue publication, gas failure, partial drain and a changed topology generation before drain all blocked commit, notification, save and retry. A visible local failure holds while gas settles. A live handle remains owned across repeated polls. A production stuck-worker exit still requires visible containment and reload.
- The fixed 6/12 control cannot admit a command after one partial tick. Repeated waiting alone cannot complete that span. Separately tested all 11 interior offsets using the existing exact-tail splitter with a stop command between the two parts. Every pair covered 12 ticks, matched the split reference and independent spin law, and stayed below 0.00554 Pa in the represented pressure error bound. This uses the detached 24-slot adapter. Stock exact-tail settings support this iteration count per [204](204-b10-subcycling-scope.md). No full-map short-tail admission claim.
- After six warm ticks and a stop halfway through the next 12, spin at tick 18 was 16.40%. Deferring the change to the next boundary gave 25.92%. Applying the latest command retroactively gave 7.79%. A single 12-tick solve cannot represent both inputs. For a cost sensitivity only, move four commands halfway into periods after launches 8, 16, 24 and 32. Wait for the old owner and settle each extra split before applying the command. Pricing each extra projection at the median ordinary service rounded to a frame adds 733 ms and earlier holds add 333 ms, giving 48.12 finite TPS. This is a hypothetical workload, not a measured cost for short steps.

## Integration boundary

RW1.7.5028 rev893 isolated Assembly-CSharp.dll SHA-256 2C7329071431F108378CC1D2C2B0D2A3DCEBD5D3053D7BD4F60684FD00966919. Inspected TickManager and Game with ilspycmd and checked the shared component path.

1. DoSingleTick precedes MapPreTick and tick advancement. A veto there can preserve the game cursor. TickManagerUpdate still consumes wall allowance and counts attempts. Game.UpdatePlay still runs world and map updates. Pausing ticks cannot seal power, rooms, UI or other mod actions. Exclude fast ecology and unverified competing hooks. RegressionReplayTickPatch and B07bHoldGameplayTick are isolated six-tick controls.
2. Split successful collection from producers. AtmosphereMapComponent.CollectFinishedTasks also calls gasManager.TickWorkers, which runs TickRareEffects. Never loop that method while held. Use a single main-thread pump independent of tick advancement. Settle scheduled gas without duct drain, preserve local snapshot, air mover and duct ordering, verify consumed handles and empty queue, then commit once. Preserve [221](221-b10-overload-design.md) failure rules. The current MapComponentUpdate does not pump ordinary success.
3. The live gas drain clears its FIFO before writes and reads current density. Wall-leak refresh, source accumulation, grille/door changes, graph replacement and removal require explicit ownership. SimulationRunning can become false before collection. Stop before an unrepresentable change. Require a sealed generation across the interval and guard save before GameDataSaveLoader enters serialization. Do not hide a failure by retrying, switching owners or silently deferring an irreversible event.
4. Preserve the 220 cold rejection. A live test would need isolated six-tick entry, one B v4 map, verified stable producer ownership and a regression-only gate. First verify on-time/late progress and pausing, including attempted saves, no mutation on held frames and no retained time debt. Stop before broad activation if producer isolation or adverse-event handling cannot be proven.

## Decision

Recommend exact splits for admitted changes in an isolated test, with conservative pre-mutation exclusion where ownership is unavailable. This preserves command timing but may slow busy maps. Alternatively explicitly defer only user-controlled settings to the next clean boundary, reducing projections at the cost of response latency. Mandatory world changes still require safe ownership. Deferring live integration keeps Legacy behavior and avoids the global hook while throughput work is pending. No variant implicitly changes support at high speeds.

## Replay

.NET SDK 10.0.404 Release. One expected CS0649 warning for the detached network gas field. Default and structural builds passed the new checks and the original six 219 outputs matched excluding allocation. The structural test DLL SHA-256 was 7A63D424E692E358C547B09F7F5360943E3ED051C7A9E4DF121AA5EBF1F38874. Local wait report SHA-256 F287D7E6DA0C7E7D1E19F41F019E26301B89EB152BF393F708E94CE3A4FED47E. One outstanding handle pair and at most one queued payload per test owner. No live memory estimate.

~~~powershell
dotnet run -c Release --project Tests/ElapsedTime -- --deadline
dotnet run -c Release --project Tests/ElapsedTime -p:DefineConstants=AO_B10_GMRES%3BAO_B10_STRUCTURE -- --deadline
dotnet run -c Release --project Tests/ElapsedTime
python -B Tests/ElapsedTime/wait_cost.py "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
~~~
