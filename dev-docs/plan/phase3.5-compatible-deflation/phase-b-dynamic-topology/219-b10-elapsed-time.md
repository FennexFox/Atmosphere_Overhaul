# B10-0090 — Elapsed-time feasibility on a detached sealed input

**Numerically useful over one bounded gap. No sustainable real-time case demonstrated.** The owner selected [218 option 1](218-b10-powered-dispatch-and-time.md#owner-alternatives) for offline evaluation. The short check stops here. No live schedule, admission or physics change. Keep the existing physical flags and Legacy default.

## Reproduction and limits

Base c216ed507854e881ded12746c93b2c8b5e0d1e41 with the test in this changeset. Run `dotnet run --project Tests/ElapsedTime -c Release` (.NET 10). Two Release executions produced identical numerical and work records excluding allocations. One expected CS0649 warning for the unused gas reference. No Unity or Native run. The [recorded inputs](218-b10-powered-dispatch-and-time.md) lack prior full fields, so use a controlled stress on a single fast pressure mode and a fan, without reconstructing unknown save state.

- Four isolated roofed single cells on an 11 × 5 grid share a straight seven-node duct. A central full-speed command starts from rest. Port temperatures 22/22/18/18 °C, initial gauge 200/0/0/0 Pa, ambient 100000 Pa. Unit heat conductance across the middle wall. No wall air exchange, sky, vent, external heat, moving obstacles, adiabatic feedback, gas, moisture or phase change. Fixed commands throughout. Unit relaxation, one coarse group per active row. These deliberately small supports do not qualify gameplay admission.
- Source-linked DuctNetwork preparation, Immediate GMRES, guarded port sweeps, Record, FinishStep, temperature advection and TemporalPatchSubstepSchedule. Each step prepares anew with its own dt, inertia, fan spin and grille resistance. The detached adapter reproduces the roofed pressure rows, wall heat and subsequent thermal source, and the single-cell DuctSpread temperature write at sub-capacity volume. Use 100000 Pa for the pressure source convention and 101325 Pa for standard duct amounts. A profiler stub and unused pilot dependency are test-only. No full-map velocity update, fixture dispatch, queue or synchronization claim.
- Cadence 0 models current mixed timing, one six-tick solve with wall exchange over the entire gap. Cadence 6 is the discrete full-step reference. Cadence 12 is the largest existing exact splitter cadence retaining 24 configured iterations under [204](204-b10-subcycling-scope.md). Cap the experiment at eight candidate solves. No arbitrary large dt, last-step extrapolation, command interpolation or partial-state retry.
- Re-evaluate exact flows before Record and compare with Finish. For each strictly row-dominant represented pressure system, bound terminal pressure error by the infinity norm of the independently reassembled residual times Pa/unit divided by the minimum diagonal dominance margin. The largest bound was 0.00615 Pa or less. This is per represented solve, independent of the time discretization error. Regression assertions freeze this example only.

## Single-gap results

Errors below use the same port at the end of the six-tick history. Gross port volume sums absolute signed transfers over all ports and steps, counting both sides. Accepted content is the sum of actual stored temperature changes weighted by cell amounts in model units. It excludes the separate wall writes and has no SI heat interpretation.

| Gap | Cadence | Solves / Krylov steps | Spin % | Max final ΔPa | Max final Δ°C | Gross volume | Accepted content | Gross managed KiB |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 60 | mixed | 1 / 36 | 9.52 | 58.961 | 0.002344 | 0.014876 | 0.020077 | 185 |
| 60 | 6 | 10 / 360 | 63.21 | 0 | 0 | 0.025265 | 0.040706 | 1757 |
| 60 | 12 | 5 / 180 | 63.21 | 0.00853 | 0.000095 | 0.025041 | 0.040981 | 887 |
| 96 | mixed | 1 / 36 | 9.52 | 94.570 | 0.003757 | 0.014876 | 0.020077 | 185 |
| 96 | 6 | 16 / 576 | 79.81 | 0 | 0 | 0.031495 | 0.052996 | 2813 |
| 96 | 12 | 8 / 288 | 79.81 | 0.01191 | 0.000118 | 0.031268 | 0.053271 | 1409 |

Allocations are calling-thread bytes including fixture setup after one warm-up. Counts are one factor and seven guarded sweeps per solve. No port discards. Peak working pressure below 146 Pa, working and recorded flow below 0.038 Q, maximum absolute per-step net signed standard volume below 4e−15. The 12-tick arms halved pressure solves and Krylov steps. Full matrix products were 252 vs 502 and 402 vs 802. Tiny detached costs cannot estimate full-map speed.

**Transient difference.** At common sample times the maximum pressure difference reached 0.67114 Pa or less. Port 2 first reported outward flow at tick 12 on the reference and 24 on the candidate. At 60 ticks its integrated signed volume was −0.00013064 vs −0.00006407. At 96 ticks it was +0.00122720 vs +0.00129246. Mixed timing stayed at −0.00241583. Neither endpoint nor matched spin establishes equivalent transfer timing.

**Source ordering.** Wall exchange follows projection. At 96 ticks the absolute thermal fractions consumed / pending were 0 / 0.00044561 mixed, 0.00041153 / 0.00002698 reference and 0.00038490 / 0.00005407 candidate. At 60 ticks the pending fractions were 0.00027851, 0.00002732 and 0.00005475. Every history reconciled generated fractions with consumed plus pending. Larger steps leave a larger final source pending. Keep this state across any future batching boundary.

## Sustained workload check

Reuse the four completed [204](204-b10-subcycling-scope.md) launch histories, authenticated by audit_b10_vent_clocks.audit. Start with zero debt. For each of the 40 recorded gaps, add the gap to debt, process at most 96 ticks using 12-tick steps and an exact short tail, and carry every remaining tick. This tests the scheduler arithmetic only. It optimistically holds launch times fixed despite extra work. No stale command is replayed against live state.

| History | Total ticks | Gaps over 96 | Steps used | Peak pending ticks | Final pending ticks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal C1 | 690 | 0 | 71 | 0 | 0 |
| Fast C1 | 2274 | 1 | 198 | 42 | 0 |
| Superfast C1 | 4002 | 19 | 313 | 456 | 252 |
| Superfast locked | 2340 | 0 | 196 | 0 | 0 |

At 360 TPS a full 12-tick step must average at most 33.3 ms including transport. The measured Superfast C1 median worker solve alone was 236 ms at six ticks. Using that historical cost as a proxy, five or eight solves would take 1.18 or 1.89 seconds, before other work. No full-map 12-tick cost was measured. At 60 TPS the corresponding step budget is 200 ms against a 218.8 ms Normal median. An unbounded catch-up loop risks amplifying the delay. A fixed cap alone cannot ensure bounded lag.

~~~python
# Run from the repository root with the historical local data present.
import csv, math, os, sys
from pathlib import Path
sys.path.insert(0, 'Tests/RuntimeRegression')
from audit_b10_vent_clocks import audit
base = Path(os.environ['LOCALAPPDATA']) / 'AO-DuctDiagnostics/isolated-regression'
for suffix in ('164703', '162849', '163115', '163208'):
    root = next(base.glob('20261213_' + suffix + '*'))
    receipt = audit(root)
    with (root/'result/b10-production-topology.csv').open(encoding='utf-8-sig') as f:
        starts = [int(r[0]) for r in csv.reader(f) if r[1] == 'registry']
    gaps = [b-a for a,b in zip([0]+starts, starts)]
    assert len(gaps) == 40 and sum(gaps) == receipt['sourceTicks']
    debt = peak = steps = 0
    for gap in gaps:
        done = min(debt+gap, 96)
        steps += math.ceil(done/12)
        debt += gap-done
        peak = max(peak, debt)
    print(suffix, sum(gaps), sum(g>96 for g in gaps), steps, peak, debt)
~~~

## Decision boundary

Keep game-time fidelity as the objective. The remaining question is how to handle overload before consuming any producer buffers. Existing [recovery constraints](126-production-admission-recovery-contract.md) preclude switching solvers mid-cycle.

- **Recommended for evaluation — restrict the candidate to sustainable workloads.** Keep unsupported maps on their existing selection before entry. Establish a hardware and workload budget with a representative detached full-map capture before activation. For already admitted maps design an explicit pause or backpressure boundary with source and command history intact. This protects normal play on other maps but limits where the new solver helps. No automatic change on a live map.
- **Prioritize coverage and time alignment.** Throttle game advancement when the worker cannot keep up. This maintains command order and time coupling, at a potentially severe TPS cost. A 236 ms solve for 12 ticks implies about 51 TPS before other work if sustained.
- **Prioritize game speed and coverage.** Slow the whole atmosphere consistently under overload. This revises the elapsed-time goal and needs an explicit policy for heat, gas and timed commands. Dropping source time or advancing only fan spin is insufficient.

None of these policies is enabled. Broad optimization remains Phase 4. Avoid a live catch-up trial before deciding overload behavior and establishing source ownership.
