# Restricted GeneralDuct gameplay trial readiness

**2026-12-15 — TR-0001a proposed implementation; verification pending.**
Baseline `26de0052ef0eb0ba5b0023fe138b023d263827c0`, branch
`phase35-trial`. The owner asked to implement the limited trial
preparation following the review. G-0023 stays closed. D01–D03 remain next;
this is a small side check, not a phase or a new acceptance gate for D.

## Trial work index

The goal is ordinary play on real saves. That is too broad for one item, so
each trial goal gets its own TR number. A letter marks a separate owner-approved
decision or change inside that goal. Decisions are recorded in
[03](03-decisions-and-backlog.md#owner-decisions).

| TR | Goal | Status (2026-12-16) | Commits |
| --- | --- | --- | --- |
| TR-0001 | Tiia enters the trial: a–e cover the diagnostics, coarse cap 96, source channels, warm-up with the fan-rated screen, and the entry envelope wait | Done | `67b28b7` |
| TR-0002 | Tiia within the Normal per-cut budget. a: exact-count interior direct admission. Worker ~75 ms, queue drained | Done; multicore SOR kept as low-priority backlog | `7d21cfe` |
| TR-0003 | Recovery trial build requests Recovery at home map init | Done; auto request and activation seen on Tiia | `cd87961` |
| TR-0004 | Save, autosave, quit and cold-reload lifecycle on Tiia. a: signed-zero source rates refused reloads, plus restore refusal reasons and a stop letter | Done (MVID `ab7488d4`). Manual: save, exit, fresh launch, load; 2,330 cuts, no quarantine, worker ~64 ms. Autosave: fresh launch, load; queue peak 13/24 then 0, lag 4–6, worker ~71 ms after 550 cuts. In-game switch to the manual save loaded without error (closed within a minute, no cut timing). One earlier in-game switch crashed in Map Mode Framework's map-clear hook, not AO; not reproduced | `6debdd2` |
| TR-0005 | Original symptom: reversals, cooling and wind near the ducts | Done. Legacy: grille Q -338 to +501, 128–366 strong reversals per grille per minute, ±6,000–14,000 Pa and down to -136 °C near the ducts. Recovery `a446eb43`: \|Q\| ≤ 0.58, no strong reversal, worker ~65 ms. The one Recovery quarantine was a sealed freezer with no grille, swinging 800–1,300 Pa in both arms (thermostat cycle); see TR-0007a | this commit |
| TR-0006 | Rooms not connected to ducts behave as under Legacy | Done (owner rule: rooms not touching a duct whose Legacy \|p\| stays below 1,000 Pa). Legacy and Recovery three minutes each from AO_Trial_Tiia with the room sampler: the nine far rooms match (mean T within 1 °C, pressure range within 200 Pa or 25 %; (78,218) is borderline on pressure only). One-cell door rooms next to the Legacy-cooled symptom rooms differ by 2.7–20 °C and are recorded separately. The freezer anteroom (85,194) followed its door's timing, not Recovery physics | `d555f23` (sampler) |
| TR-0007 | Saves that load above the 2,000 Pa entry envelope. b: pressure warm-up until the duct-coupled peak is below 2,000 Pa (owner decision), at activation and restore | b, c, d done. On AO_Trial_Tiia_Legacy (duct-coupled 11,037 Pa) b alone stopped at once on the 20 Q seed-flow limit (22.85 Q); with c the warm-up settles at cut 4 (1,053 Pa) and hands off to TR-0001d (settled at cut 1). Right after the warm-up the worker takes 90–120 ms per cut against the 100 ms budget at 1x for about 1,000 ticks; with 24 the queue filled in one of two runs, see TR-0016. With TR-0015 and TR-0016 the save runs three minutes (1,790 cuts) without quarantine | `08e99f7`, `f4e0a66`, `19a923e` |
| TR-0007c | Seed and Record flow limits at the 200 Q cap while the pressure warm-up is active, then hand off to the TR-0001d flow warm-up (owner decision) | Done; see TR-0007 | `f4e0a66` |
| TR-0007d | The vector pressure peak skips unguarded cells above the envelope instead of falling back to the scalar loop (observe stage 38 → 3 ms per cut once a sealed room passes 2,000 Pa) | Done | `19a923e` |
| TR-0007a | Pressure envelope only on the duct-coupled domain (owner decision); other cells logged | Done. In game: the sealed freezer and its neighbour are outside the domain, duct rooms and outdoor air inside (domain ~96 % of cells; only sealed rooms without a port are unscreened); no quarantine in about 8 minutes. Above 2,000 Pa outside the domain: unit tests only | this commit |
| TR-0008 | Upstream stage 1: Recovery maps refuse placing unsupported AO devices, with a reason (owner decision A, 2026-12-16) | Planned | — |
| TR-0009 | Upstream stage 2: standalone fans (industrial blower, household and wind-up fans; target-wind sources) | Planned; admission expected to pass, unverified | — |
| TR-0010 | Upstream stage 2: wall fan (air vent opened while the fan runs, plus its fan source); check the G-0021b wall-fan configuration error | Planned | — |
| TR-0011 | Upstream stage 2: humidifier (mist release) and dehumidifier (heat and moisture) | Planned; admission expected to pass, unverified | — |
| TR-0012 | Upstream stage 2: air compressor, PSA unit, gas release spot and tank release (signed point volumes) | Planned; mass accounting questions go to D | — |
| TR-0013 | Upstream stage 3: wall grilles (port cell differs from duct cell); verify on the original Tiia save with seven wall grilles | Planned; save format change | — |
| TR-0014 | Upstream stage 3: hidden ducts and hidden grilles/fans (hidden layers in graph, migration, history and saves) | Planned; save format change | — |

| TR-0015 | Additive point inputs on a cell a door closes follow Legacy (owner decision): temperature, moisture and additive oxygen are added there, velocity is dropped, and the door may close; mixing oxygen, releases, rates, wind targets, points and sources still need an open cell | Done. Found on AO_Trial_Tiia_Legacy at (98,207), a door closing on a colonist; refused three times (oxygen, temperature/moisture, mask change) before the fix | `a456d66` |
| TR-0016 | Recovery queue limit 48 cuts (owner decision), trial warnings at the same fractions (24, 36, rearm 16) | Done. Autorun 1x, 10,800 ticks, MVID `8078658b`: AO_Trial_Tiia_Legacy peak queue 12/48, lag 77 ticks; AO_Trial_Tiia peak 14/48, lag 89; worker average 70–74 ms; no quarantine | `4909a8a` |

TR-0005 onward are provisional numbers and may be reordered or merged.
TR-0008 to TR-0014 follow the [upstream scope decision](03-decisions-and-backlog.md#upstream-contribution-scope--stages-13--2026-12-16).

## Evidence and decision

The baseline includes the [PR #6 review follow-up](general-duct-integration/pr6-review.md)
and its managed verification. Preserve its combined mask/registry edit,
oxygen, support and fractional delivery corrections. No new Native credit
for changed paths is implied by the merge. TR-0001a supersedes the
unapplied TR-0001 package prepared before the PR #6 merge.

Use [G-0019 and G-0021b](general-duct-integration/README.md#g-0019-result-and-g-0020-exit-gap-review)
and [351](phase-b-dynamic-topology/351-b10-normal-candidate.md). G-0019
observed 6 to 0 adjacent open flow reversals, minimum Room B 13.975 to
20.619 C, 150 candidate cuts, peak queue 11/24, drained. G-0021b observed
198 cuts (197 qualified), two fans and independent components, split/rejoin,
replacement grille and stock cold continuation, peak 12/24, zero saved
whole-cut queue/debt. Both are pinned to the measured smoke DLLs. They do
not certify a real grid, pawn jobs, ordinary clean exit, autosave, general
nonzero-debt Native save, long physical trajectories or arbitrary mods.
Player.log was unavailable; the wall-fan configuration error was recorded.

Source audit at baseline:

- `NormalRecovery.ObserveRecovery` refuses a new cut when the 24-entry queue
  is already full. The queue includes the active claimed cut until settlement.
  24 * 6 = 144 represented ticks; peak 12 leaves 72 ticks to capacity with
  no service. Real-time headroom depends on actual TPS, not requested speed.
- `LatchOrdinaryCycleFailure`, `MapComponentTick/Update`, and
  `RequireOrdinarySaveEntry` stop play and refuse saving after quarantine.
  No automatic resume, discard, fallback or live Legacy exit. One failed
  map can block the whole game's save. Prior save protection is distinct
  from recovering unsaved progress. Preserve [0266](03-decisions-and-backlog.md#b10-0266-owner-decision--2026-12-14).
- `ConsumeMapRecoveryRequest` handles normal fresh preflight refusal before
  activation. `Ducts`, `RecoveryVent`, `GeneralActiveHardware`, `BoundedMap`
  and `RecoveryInputsReady` guard active owners; a subsequent out-of-domain
  build, grid/layer change, special source or resource refusal may quarantine.
  The Tick guard explicitly refuses `explosionSimulationRequested` if set
  at that boundary. Ordinary combat trigger frequency is not established.
- `RecoverySave`, `RecoveryCallers`, `RecoveryLoad`, `PendingCheckpoint`
  and `BoundedSaveAttempt` preserve stock save ownership; linked tests cover
  mixed-map save receipts, failed writes and original-cell payments. Native
  debt-bearing GeneralDuct saves and actual stock auto/exit paths remain open.
  Recovery checkpoint data require a matching build; no safe downgrade or
  mod-removal path has been established for a post-opt-in save.
- Phase 4 records historical accelerated throughput deficits (310). Do not
  use Fast/Superfast for this trial or impose a programmatic speed cap.
  Owner decision 2026-12-16: Recovery is 1x only (accelerated speeds out of
  scope); see [decisions](03-decisions-and-backlog.md#recovery-runs-at-1x-only--2026-12-16).

Decision: disposable Normal gameplay is useful after focused readiness
verification and explicit tester acceptance of rollback risk. No default
activation or production support expansion. Before extended play, confirm
normal save, autosave, clean exit and cold continuation on an actual save
copy. If that copy cannot be admitted, record why and select a supported
copy; do not tune the candidate or remove user data to pass the gate.

## TR-0001a — implementation scope

Add only session-local queue high-water mark and hysteretic warning levels
(12 and 18 cuts; rearm at 8 or below to avoid chatter, no new caps), a read-only log Debug Action,
last fresh request refusal, last selected launch backend, and one-time
quarantine guidance using existing pause and save refusal. Report restored
queue occupancy after successful cold installation. The status reports
current map and tick, MVID, registry and graph counts, source/exclusion
flags, known save blockers and explicitly unverified saveability. Backend
is the last selected launch, not a claim of completed physical delivery.
Counters reset on cold reload; no serialization changes. Do not run a
checkpoint preview or join a worker just for diagnostics. No per-cut trace,
new scheduler, power policy, physics, wider hardware or forced pause/wait.

The warning is advisory, not proof that the queue can drain while paused.
The terminal message says current saving is blocked, previous progress may
be lost, reload a known-good save with its matching build, and never force
save/resume/switch solvers. Retain the original exception log. The debug
status gives context, not a certificate of valid future admission or save.

## Verification and stopping rule

1. Pin HEAD, dirty changes, patch, RW version, .NET refs, Harmony and DLL
   identity. Run MapAdmission (new source-linked queue threshold/peak/rearm
   checks), Sources with installed Scribe, Transfer with Scribe/Harmony,
   Python RuntimeRegression discovery. Build Legacy and ordinary Recovery
   Release without smoke/amount flags. No credit until receipt review.
2. At most two initial ordinary Native client sessions on the actual
   supported disposable save. First: activate via existing Debug Action,
   record path/queue, operate a door, floor grille and fan, exercise real
   power and one ordinary construction/removal if practical, make separate
   manual and stock autosaves, exit normally. Second: cold-load the manual
   Recovery save, check restored owner and service, save to a new name.
   Use Normal, no tick holds, no forced overflow. Observe roughly 150 cuts
   per session (900 represented ticks each), extending only as necessary
   for stock autosave and job completion; record actual clocks and budget.
   This is a manual gameplay witness, not the compile-gated fixture harness.
   The historical 45–62 s/client is fixture-only; actual time depends on
   the save, mod list and autosave interval. Do not infer a sweep count or
   time for an unknown save. Reuse G-0019/0021b; no new fixture campaign.
3. Capture complete Player.log for each session, debug status snapshots,
   build/hash/MVID, ModsConfig/settings, save names/hashes (include actual
   save copies only with consent), observed tick range and edits, successful
   manual/autosave and clean exit receipts. Stop on persistent backlog,
   terminal quarantine, unexplained nonfinite values, destructive wind or
   temperature change, failed save/restore, or repeated severe frame stalls.
   Keep failures; do not silently retry on the same mutated state.
4. Review the receipt and actual rollback conditions. If the diagnostic
   patch works and the bounded check passes, permit only the agreed trial;
   otherwise isolate the smallest proven blocker. Do not require every
   physical HOLD or Phase 4 optimization for trial use. Keep D's own gates.

## Trial operating instructions

- Use a non-permadeath copy, one active map, unchanged mod list and settings.
  Keep the original pre-opt-in save and matching original AO DLLs outside
  the live save/mod folders. Keep rotating separately named trial saves;
  an autosave is not a substitute for an external backup.
- Recovery Release uses the six flags in the [handoff](01-progress-and-handoff.md#fork-review-builds);
  no `GeneralDuctNativeSmoke` or `B10RecoveryAmounts`. No runtime default
  change. On the supported map, use `Isolated recovery (disposable save) - general ducts`.
  Query `Recovery trial: status (log)` before and after activation, edits,
  save and cold load. Record both refusal and actual success. Do not start
  coupled detailed diagnostics on an active trial owner.
- Ordinary common-grid floor ducts, floor grilles and duct fans only. No
  hidden grid, wall grille/fan, roof cowl/sky, ventilation shaft, jet,
  standalone air mover, beam/vortex or active temporal patch/listener.
  Keep full grille count <=16, nodes <=1024, graph history <=1 MiB; the
  actual receiver/geometry/coarse/grid/numerical gates still apply. Stay
  well below ceilings initially. Unsupported devices on a Legacy map are
  not automatically supported on a Recovery map. No combat/stress trial
  until ordinary save/reload witness; unexpected combat may force rollback.
- Normal only, watch queue and latency. Rising backlog is a signal to avoid
  further work and assess the last good save; do not assume pausing drains
  unlaunched cuts. If quarantine occurs, preserve the log and reload a
  previous healthy trial save with the exact matching Recovery build.
  To return to Legacy restore the original pre-opt-in save and prior DLLs;
  do not open a Recovery save on a build that cannot read its checkpoint.
- Observe abnormal temperatures, pressure, wind, damage, unrelated rooms,
  actual power, pawn construction and source interactions. Report actual
  event and affected map, settings, log and build. Existing HOLD/FAIL remain
  unchanged; trial observations do not constitute physical acceptance.

## Disposition and boundaries

Before extended play: diagnostics/guidance and actual-save stock lifecycle
witness. Managed with restrictions/backups: unsupported device edits,
exceptional saturation rollback (tester acceptance required), single-map
Normal, no downgrade/removal. Investigate during trial: actual grid/jobs,
other mods, control delay and occasional hazards. Phase D owns physical
accounting including native nonzero-debt evidence as needed; Phase 4 owns
sustained speed/capacity and exceptional overload recovery before activation;
Phase 5 owns general installation, compatibility and release/rollback.

TR-0001a receipt pending. No build, test or Native result claimed here.
