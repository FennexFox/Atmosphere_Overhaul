# Observation contract — ao.simulation-observation.v1

Status: implemented and runtime-validated for the controlled R13 probe.
See [R13 runtime results](../plan/phase3-runtime-regression/05-temporal-validation.md).
This is a versioned sidecar, not a replacement for MatrixTrace, run.json,
evidence.json or physical trajectories. Its semantic stages are completed
operations, not requests or predicted results.

## Envelope

| Field | Meaning |
| --- | --- |
| schema | Exact `ao.simulation-observation.v1` |
| assemblyMvid, mapId | Bind to run.json and launcher |
| width, height | Map dimensions in cells |
| targetCell | Row-major index `z*width+x` of declared observed port |
| capacity | Maximum retained events (4096) |
| dropped, errors | Overflow/capture failures; must be zero for consistency PASS |
| events | In append order, contiguous one-based sequence |

## Event fields

| Field | Meaning |
| --- | --- |
| sequence | Append order within a run; not wall-clock time |
| stage, path | Semantic stage and owner (`temporal` or `global`) |
| physicalTick | Simulation-time target/end tick for ordinary stages; for `fine_task_failed`, the last published snapshot tick, or -1 when none exists (not the failure time) |
| elapsedTicks | Actual fine interval or observed global interval, 0 for non-stepping stages |
| cycle | One-based synchronized global measured cycle; 0 otherwise |
| sweeps | Actual configured fine projection iteration budget; 0 if not observed |
| active, globalFallback | Native manager state, not requested enablement |
| domainTick | Actual domain clock, -1 when absent |
| activeCells | Number of domain cells |
| targetRegion | 0 outside, 1 halo, 2 coupling, 3 core |
| geometry | 16 hex digits: stable FNV-style fingerprint of ordered active indices and region values; empty for absent domain |
| nonfinite | Count of sampled cells with nonfinite pressure, temperature or velocity; v1 writes 0 as a sentinel on unsampled events |
| maxAbsPressureRaw | Maximum absolute **raw** published domain pressure; not Pa |
| maxWindMps | Maximum published domain speed (m/s) |
| minTempC, maxTempC | Published domain temperature extrema (Celsius) |

The pressure/wind/temperature snapshot metrics are null when no snapshot is
captured. The v1 `nonfinite: 0` sentinel on unsampled stages (including
`fine_step_completed`) is not evidence of finite sampled cells; require a
captured snapshot before interpreting the count. Geometry fingerprint is only a membership
fingerprint within map dimensions, not a proof of exact topology or weights.
The current producer's ActiveCells order is row-major; changes to canonical
ordering need documented schema/adapter handling. Never use a regenerated
component ID as cross-run identity.

## Implemented stages

| Stage | Path | Producer/meaning |
| --- | --- | --- |
| detection_completed | temporal | After native CommitDetection |
| fine_step_completed | temporal | After actual Domain.Advance and post-solver callback |
| fine_publish | temporal | After native publication at end of AdvanceTo |
| merge_completed | temporal | After MergeIntoGlobal before global projection |
| projection_completed | global | After actual primary ProjectAndFinalize on active-domain branch |
| rebase_completed | temporal | After Rebase and publication |
| synchronized | global | Completed successful measured primary cycle observed on main thread |
| fine_task_failed | temporal | Fine task failure observed at completion; invalidates probe |

A cycle may include fine steps before or after its detection event; do not
sort by physicalTick. Fine intervals must tile the simulated time between
successive synchronized primary boundaries for this continuous single-domain
probe. First cycle may start at patch creation; no assumed initial fine
interval. This contract does not yet cover topology retirement or fallback
continuity. Do not count fine events as primary solves. The global `sweeps=0`
is deliberate: use existing primary solver evidence for actual dispatch and
budget.

Snapshots are sampled only at publication, rebase and synchronization, not
every fine iteration. Absence of nonfinite published metrics does not prove
no intermediate nonfinite values. No full equation residual, flux integral,
mass/energy inventory or gas transfer completion is claimed.

## Evolution

Preserve v1 readers and semantics. Add optional fields only with explicit
missing-value handling. Incompatible stage/tick/unit changes require a new
schema version and independent validator. Add run-local operation/parent
IDs before concurrent domains or subcycled global solves are supported; do
not infer causal relations from sequence alone when operations overlap.
