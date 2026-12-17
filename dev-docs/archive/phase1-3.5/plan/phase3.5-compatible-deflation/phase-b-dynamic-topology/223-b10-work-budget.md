# B10-0093 — Immediate work budget

**Keep 36 as the single integration reference.** Neither uniform reduction passed all existing screens. This does not prove 36 is minimal. No new schedule, retry, admission exception, live scheduler, safety waiver or gameplay change. No Native launch. The owner selected the work-budget option in [222](222-b10-kernel-feasibility.md) for a bounded offline review.

## Hypothesis and stop

Base 7954684 plus these disposable test builds, .NET 10 Release. Compare 6/6/6/6/6/3/3 against 4/4/4/4/4/2/2 (one-third less) and 3/3/3/3/3/2/2 (nearly half, retaining two late steps). Keep seven guarded sweeps, six coefficient updates, three eligible coarse actions and all existing guards. Detached R01 requires exactly six steps at entry, giving 26 and 22 total. Stop if the cheaper options lose qualification or cannot plausibly meet Normal. No search for an intermediate passing count.

## Full-map cost and reference

[220](220-b10-full-map-capacity.md) warm 250 × 250 FanRamp cycles 8, 24, 33. S is current arithmetic, V the [222](222-b10-kernel-feasibility.md) offline kernels. Each input used three warm-up rounds and six measured rotations of all six arms. The first batch measured cost, the second added nested RequireCurrent attribution. 108 timed solves per batch. Use the second batch below. Both produced identical reference metrics. 36 matched saved pressure and Record flow bits. For each budget S/V matched seven window pressure, flow, guard and energy results bitwise. One factor, unchanged epochs, 50/38/33 products, 43/31/26 grid solves and 86/62/52 projections respectively. No live transport.

| Budget | S median ms by cycle | V median ms by cycle | V gross MiB | V projected through sync ms |
| --- | --- | --- | --- | --- |
| 36 | 162.26 / 163.96 / 161.98 | 125.61 / 126.63 / 126.33 | 58.33–60.00 | 228.15 / 232.42 / 232.24 |
| 24 | 138.99 / 138.33 / 137.74 | 112.41 / 113.45 / 112.51 | 57.38–59.05 | 209.32 / 210.64 / 210.25 |
| 19 | 129.23 / 131.95 / 130.01 | 109.12 / 109.99 / 108.67 | 56.90–58.57 | 204.74 / 205.44 / 204.94 |

All nine terminal states passed independent direct references, the tighter B06/R05 limits and duct/coarse projections. Worst reduced max pressure error 0.000614 Pa, max row residual below 0.000090 Pa, flow error below 0.00000284 Q and absolute group residual below 2.88e−7. Frozen fan inputs alone would miss the failures below.

As in 222 use 39.906 ms plus 245.395 ms times the median paired ratio to S36. First batch V19 projected 202.98–207.16 ms. No credible sustained margin against 200 ms. These projections are sensitive to runtime and collection costs. They do not measure actual TPS or establish a performance limit.

The unchanged operator still incurs 37 RequireCurrent calls per solve across **all** budgets. Three per window in DynamicGuardedSolve, two per correction, one at factor creation and one at final publication. The nested check took 26.87–28.03 ms by group median. It includes finite scans and comparisons against the detached lease, excluding Observe. Halving that time in V36 projects 207.84–211.62 ms. Assigning it zero cost projects 187.68–190.99 ms, an optimistic counterfactual with little headroom. Never remove coverage around callbacks, state changes or publication. The fixed cost explains why a nearly halved iteration budget saves much less overall.

## Failure controls

[184](184-b10-immediate.md) 0009, same pinned compiled Choke law and independent replay. Original screen checks the final probe change, terminal residual and **no skipped coarse correction**. Both cold trials built one factor. Both post-Choke trials rebuilt to seven and rejected six stale leases. Compiled feedback, accepted flow and replay checks passed. Compare all 28 guarded outputs to direct solutions. Terminal pressure errors below are diagnostics on their represented operators. The screen residual uses the final probe state.

| Budget / branch | Screen RMS / max Pa | Final change | Direct pressure RMS / max error Pa | Coarse skip slots | Screen |
| --- | --- | ---: | --- | --- | --- |
| 24 cold | .09597 / 2.618 | 0 | 25.77 / 375.77 | none | PASS |
| 24 post-Choke | .01684 / .524 | .000497 | 14.40 / 205.41 | 16, 24 | FAIL |
| 19 cold | .12094 / 3.417 | 0 | 34.76 / 506.29 | none | PASS |
| 19 post-Choke | .01787 / .502 | .000298 | 14.98 / 213.47 | 16 | FAIL |

Slots 16 and 24 correspond to windows 4 and 7. The guard withheld corrections as designed. Passing residuals do not override the screen. Historical 36 passed both branches without skips. No physical branch preference.

[186](186-b10-immediate-r01-entry.md) 600, 1600 and 4000 Pa. Direct 26 and initialized 24 passed all six frozen checks. Direct 22 failed at 1600 Pa, window 7, stored block energy upper +9.136902143552465e−16. The paired initialized 19 was not reached for that seed. Both shorter arms passed at 600 and 4000. Keep strict R01 rejection under [209](209-b10-passive-store.md). No in-place continuation or fallback.

## Integration decision

No retuning, reduced path or conditional budget selection. The failing changing branch cannot be identified safely from a successful frozen fan solve. Retain the 220 cold 12 rejection, 221 overload design and existing bounded B credits. Full-speed service remains open even at Normal. Fixed-work structural engineering would have to improve multiple costs together. A wider pre-acceptance effort needs a sequencing decision.

- A bounded structural prototype could combine 222 with exact vectorized finite/equality scans and reuse of proven immutable rows inside an owned interval, plus guarded row work. Preserve signed-zero equality, rejection of nonfinite values, invalidation on every mutation and all externally visible guards. Verify unobserved changes and stale leases, exact seven-window parity and cold/changing branches before any isolated game trial. Stop if the whole update still has no credible margin. No gameplay throttle or admission decision follows automatically.
- Retaining phase order keeps Legacy gameplay and Immediate as a numerical reference. Defer structural work until acceptance and leave integration open. Avoid building a live scheduler around an unsustainable path.
- Choosing game-time fidelity through explicit throttling would change gameplay speed under load and still require safe pre-tick ownership, cold admission, fault containment and separate player-facing policy. It is a product trade-off, not a performance result.

## Reproduction

Use the original local pins from 178, 186 and 220. The dynamic and seed scripts write results before signaling failed screens. Reproduction needs the pinned 178 assembly, never overwrite a current installation. The two pre-existing cost modes also passed a cycle 8 smoke replay.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:AO_TEST_HARMONY = "$HOME/.nuget/packages/lib.harmony/2.3.6/lib/net9.0/0Harmony.dll"
$game = 'C:/Program Files (x86)/Steam/steamapps/common/RimWorld'
$root = (Get-Item "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression/20261213_192445*").FullName
$p = 'Tests/ElapsedTime/CostProbe'
python -B "$p/budget.py" $root "$env:TEMP/ao93-repeat.jsonl"
python -B "$p/dynamic_budget.py" (Get-Item ~/Downloads/AO-phase35-b10-0009-*.zip).FullName $game "$env:TEMP/ao93-repeat-dynamic.json"
python -B "$p/seed_budget.py" "$HOME/Downloads" "$env:TEMP/ao93-repeat-seeds.json"
~~~

Local SHA-256 receipts, with times and temporary paths specific to these builds.

- ao93.jsonl BC7ABB58A9BCD21C4E6D07F011BF88C521AC83621278061BEC3893CF223F640C
- ao93-final.jsonl 6BFF3942B8E497AD6F590B98EE43867E3A6A8A56C175487F62BDE7C0559BD234
- ao93-dynamic.json AB83B65D15F9AA7A32B48A8ED3254A66172658AFFE1929C20EA5FC7F6B0C6CEE
- ao93seeds.json 5E4CB5462B091DC9B4F74AF91134764530DF6FC2C940C350869FC06469888D7C
