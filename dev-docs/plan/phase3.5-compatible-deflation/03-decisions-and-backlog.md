# Phase 3.5 — decisions and deferred work

## Owner decisions

Use [01](01-progress-and-handoff.md) for status and [02](02-regression-matrix.md) for acceptance. A bounded approval applies only to the recorded fixture, clock, inputs and purpose. An experiment's older “next” actions expire with that checkpoint.

### Stage-1 setting off and PR shape — 2026-12-17

Owner decisions (decision cards, 2026-12-17):

- **Setting off hands the map to Legacy and keeps it there.** Turning the
  stage-1 setting "Duct Recovery solver (experimental)" off hands any map
  running Recovery, including one restored from a Recovery save, to Legacy
  through the TR-0008c handoff; it does not re-enter until the setting is on
  again. Verified on Tiia (`setting-off-tiia.log`, `setting-off-checkpoint.log`,
  `final-setting-off-2.log`).
- **Stage 1 goes upstream as the three existing commits** (`d4337be`,
  `09753cf`, `ea61dec`) instead of a rebuilt finer series; the PR description
  gives a file-by-file review order (foundation → Recovery → safety guards →
  setting → README). Push and PR still wait for the owner's go.

### Recovery runs at 1x only — 2026-12-16

Owner decision: full support for accelerated speeds is out of scope. Legacy
also falls behind game time at 2x and above, so players are assumed to run
Recovery at 1x. State this as a limitation in the upstream README; do not use
Fast/Superfast as a comparison or acceptance condition. Measured on Tiia
(`db05c60`): at 2x and 3x the Recovery queue fills (48/48, lag 288) within
about 380 ticks and the map quarantines.

### TR-0017 — above 1x or behind: hand the map to Legacy — 2026-12-16

Owner decision: a game speed above 1x or a full Recovery queue starts the
TR-0008c handoff instead of quarantining. Re-entry waits for 1x and a calm
hour; repeated "fell behind" handoffs double the wait; the re-entry cause
stays until Recovery runs, so a refused request restarts the wait. The hold
fails only when the drain makes no progress for 600 ticks. Commit `dc3b3f4`
(autorun `normalat` key `6986f66`). Tiia 3x→1x: handoff at once, re-entry
after the calm hour. The queue-full branch has no in-game witness yet.

### TR-0018 — entry flow warm-up — 2026-12-16

A TR-0017 re-entry on Tiia quarantined on its first cut: inherited seed
flow 64.7 Q against the 40 Q working limit (the TR-0001e gap: flow was not
pre-checked). Owner decision: like TR-0007c, cuts whose seed flow is above
the working limit run with seed and Record flow limits at `MaxQ` until it is
within, then hand over to the TR-0001d flow warm-up; NaN, 600-cut and
100-cut stall guards stay. Commit `1a169b7`. Tiia 2x→1x and 1x explosion
re-entries ran to the end without quarantine; in both the entry flow was
already within the limit after the pressure warm-up, so the relaxed path is
covered only by tests so far.

### TR-0008c — external events hand the map to Legacy — 2026-12-16

Owner decisions: explosions, tornadoes, orbital beams, other mods' air movers
or step listeners and gravship hull air on a GeneralDuct Recovery map hand the
map to Legacy at the next settled boundary instead of quarantining (no save
block); Recovery re-enters after an in-game hour (2,500 ticks) without such an
event, with the TR-0007 warm-up. Duct gas the map still owes to cells is
deposited into those cells at the handoff, like a point input. Commits
`d702a97`, `1bc851a`, `db05c60`; Tiia runs: handoff within 1 tick at no lag
and 73 ticks with a 7-cut backlog, re-entry after the calm hour. Limits: held
explosion inputs are lost on a reload during the hold; another mod's
persistent step listeners keep the map on Legacy.

### Upstream contribution scope — stages 1–3 — 2026-12-16

The owner asked whether reproducing every AO buildable under Recovery could be
the goal of the upstream contribution. Review at `956a7a4` (source reading, no
build or run): not as one change. The owner chose to include stages 1–3 and
leave stage 4 for later. Each stage is its own PR or at least its own commit
group, stacked 1 → 2 → 3 so upstream can take an earlier stage alone.
Trial numbers are in the [trial work index](trial-readiness.md#trial-work-index).

| Stage | Scope | Trial items |
| --- | --- | --- |
| 1 | Current GeneralDuct scope plus a clean refusal for unsupported devices. **Owner decision: block placement (option A).** On a Recovery map, placing, designating or installing an unsupported AO device is refused with a reason instead of quarantining. Non-player sources (explosions, events, other mods) are not covered by A and still need a decision | TR-0008 |
| 2 | Devices whose inputs the Recovery gates already accept but that have no witness: standalone fans, wall fan, humidifier, dehumidifier, compressor/PSA, gas release | TR-0009 – TR-0012 |
| 3 | Wall grilles first (original Tiia save as witness), then hidden ducts | TR-0013, TR-0014 |
| 4 (later) | Roof cowl (sky boundary), ventilation shaft, turbojet, heated floor mat (ground channel), pressure or direct-wind sources | Phase D / 4 |

Already supported: floor ducts, floor grilles (≤ 16, not on the map edge),
non-hidden duct fans, vanilla vents, coolers and heaters, DBH radiators and
fuelled generators (TR-0001c). Radar, rain collector, water fetch spot and
irrigator have no atmosphere input. Remove a device from the TR-0008 block list
when its stage passes.

Stop rule for every item: stop and report if a Tiia cut exceeds the 100 ms
worker budget or the queue does not drain (current ~64–75 ms, peak 13/24).
Items that change the save format bump the checkpoint version and keep
negative and positive load tests for older Recovery and Legacy saves.

Not decided: reusing the stock save path (349 decision 3). The review
suggests keeping pre-rotation verification, the deferred manual success
notice and a light autosave retry if adopted. A cleanup estimate (file names,
flags and regression markers, not a trial deletion) puts a stage-1 PR at
roughly 17–24k lines: runtime 14–18k plus 3–6k tests, against ~54.6k lines in
the upstream main assembly.

### Trial readiness implementation — 2026-12-15

The owner requested implementation and planning after the limited-play review.
Prepare the [restricted Normal trial](trial-readiness.md) on the reviewed
GeneralDuct source after the PR #6 merge into `phase35-trial`:
minimal diagnostics, quarantine guidance and focused stock save/exit/reload
verification. This does not reopen GeneralDuct technical exit or create a new
phase. Legacy remains default; no solver, queue, save schema, timing policy,
physical criterion, supported domain or production activation change.
Review the verification receipt before extended opt-in gameplay. Record the
trial user's acceptance of disposable-save rollback risk before that trial;
0266 remains a pre-activation obligation. D01–D03 remain the critical path.

### TR-0001b owner decision — coarse group cap 96 — 2026-12-15

On the real trial save (Tiia, 325×325, 33 rooms) Recovery was refused by
`Affine resource cap: CoarseGroups 54 > 16`; the cap check stops at the first
excess. The read-only trial diagnostic measured 81 groups / 1973 cells: grille
enclosures 7/63, grille-less sealed enclosures 74/1910, one sealed enclosure
of 861 cells holding 52 groups. The owner chose to raise
`GuardedPortBlock.MaxCoarseGroups` from 16 to 96. `MaxCoarseCells` stays 4096;
the enclosure/aggregate selection rule, solver, schedule, tolerances and
physics are unchanged. Cost bound (177 formula, sparse projection, 20,496 rows):
setup projection row visits rise from 3.69–4.06 M (cap 16) to 13.5–15.5 M
(cap 96); at Tiia scale (81 groups, ≤9,881 rows) 5.6–6.5 M, comparable to
the ~5.1–5.3 M full-grid Krylov row visits on its 105,625-cell grid. Coarse
LU (k ≤ 96) is negligible. These are schedule bounds, not timings; the trial
session measures actual cut cost and queue. Existing convergence evidence
covers at most 16 groups. The regression-only B06 R10 overflow probe can no
longer reach the cap from its 13-group fixture and now refuses that protocol.

### TR-0001e owner decision — wait for the solver entry envelope — 2026-12-15

A later Tiia activation quarantined before its first solve. The inherited
Legacy pressure at cell 66041 was 2387.5 Pa, above the `GuardedPortBlock.MaxPa`
2000 Pa seed envelope. The owner approved a read-only pre-activation check. At
each paid Normal boundary inside the existing 600-tick request wait,
`RecoverySeedRefusal` applies the solver's scale and limit to the inherited
pressure: |p| x PaPerUnit <= MaxPa, with the same PaPerUnit as
`PrepareDuctsCore`. If the check fails, the request stays pending and nothing
is claimed or mutated. The first boundary inside the envelope activates. On
timeout the request is declined with the worst cell and value. MaxPa, the solver
and the physics are unchanged. The seed flow screen (working limit) is not
pre-checked; it still quarantines inside the solve.

### TR-0004a — signed-zero source rates refused Recovery reloads — 2026-12-16

Cold-loading any Tiia Recovery save (manual or autosave) quarantined in
`InstallRecovery` with no visible message. Labelled refusals traced it to
`RestorePartialWindow`, at the continuous-source rate check, for the vanilla
cooler (thing 260145). The cut window stores raw rate bits, but the source
registry is saved as XML values, which drop the sign of zero. An idle cooler
slot held -0.0, so the window held `0x80000000` and the reloaded registry +0.0.
This was a wiring defect, not a physics or policy change. The fix:
`RegisterContinuousSource` and `UpdateContinuousSource` store -0 as +0
(`CanonicalZeroRates`), and the restore check treats the two zeros as equal so
saves written before the fix still load. Any other bit difference is still
refused. Diagnostics added: every refusal in `RestorePendingInputs`,
`RestorePartialWindow`, `ReadPartialCells` and the oxygen residual restore now
names its check in the quarantine message, and a trial failure also posts an
"AO trial stopped" letter. Test: Sources `CheckSignedZeroRates` covers a -0
update stored as +0, a pre-fix save shape (window -0, XML +0) restoring, and a
different rate bit refused; it fails without the fix. In game (MVID
`ab7488d4`): manual save, a few minutes of play, save, client exit, fresh launch
and load succeeded; 2,330 cuts without quarantine, worker average about 64 ms.
Autosave load on a fresh launch is still to be checked. A crash when switching
saves from inside the game came from Map Mode Framework's map-clear hook
(`MapModeComponent.Reset`), with no AO frame in the stack.

### TR-0005 — original symptom compared on Tiia, Legacy and Recovery — 2026-12-16

Same save (AO_Trial_Tiia), fresh launch, nothing touched, 1x for three minutes
per arm, with read-only flow samples every 10 cuts or Legacy syncs (about 60
ticks). Legacy (diagnostic MVID `3b93885f`, then `d948ae44` with a fixed
freezer watch): grille Q between -338 and +501, 128 to 366 strong reversals
(|Q| > 1) per grille per minute, map pressure of ±6,000 to 14,000 Pa in the
duct area (66–78, 198–213) and temperatures down to -136 °C. Recovery (MVID
`a446eb43`): |Q| ≤ 0.58, no strong reversal, other map pressure decaying,
worker about 65 ms, queue peak 11. Recovery removes the original symptom.

The remaining Recovery quarantine (2,003 Pa at (90,194)) was in a sealed
48-cell freezer with no grille. The freezer swings the same way under both
arms: 20-second peaks 795–1,326 Pa in Legacy and 593–1,252 Pa in Recovery,
room mean -19 to -24 °C, cooler cell down to -42 °C. The whole room moves
together. Its pressure follows the cooler's thermostat (about 1,000 ticks per
cycle): +110 Pa per 60 ticks while it is off, -200 Pa per 60 ticks while it
runs. That matches the ideal gas law for fixed mass (Δp ≈ p·ΔT/T, about 75–80 %
of the estimate). This is an existing model property, not a Recovery defect.
The quarantine came from the whole-map pressure envelope screening a room the
duct solver does not couple to. See TR-0007a.

### TR-0007a — pressure envelope only on the duct-coupled domain — 2026-12-16

Owner decision: only cells connected to the duct block quarantine above the
2,000 Pa envelope; other cells are only logged. For GeneralDuct the envelope
(the seed check, every observed frame, the interior coordinate check and the
TR-0001e entry pre-check) now screens the duct-coupled domain: every native
enclosure that holds an unblocked grille port (the same duct enclosures the
bounded support budget counts), plus the unenclosed air when a port sits there
or a duct enclosure opens onto it. `LocalAtmosphereEngine.PressureGuardDomain`
builds it from the current enclosure cache; without current geometry the
whole map is screened as before. Cells outside the domain are still solved and
still finite-checked. The transport (Q) screen, MaxPa, the solver, the physics
and every other map owner are unchanged. Diagnostics: each Recovery flow sample
reports the largest |p| outside the domain with its cell and room, and a
warning is logged once per excursion above 2,000 Pa. The Tiia-specific freezer
watch was removed. Tests: AffinePortLayout `PressureGuardDomain` (an isolated
sealed cell above the envelope is admitted at entry and during a solve and is
still solved, a domain cell above it still stops the solve, non-finite pressure
stops it anywhere, a malformed domain is refused); MapAdmission checks that the
GeneralDuct entry screen receives the duct network.

Trial on Tiia (2026-12-16, MVIDs `81c72dc6` and `89a826d1`, about 5 and 3
minutes, no quarantine). A temporary probe showed that the freezer is
enclosure 21 (48 cells, no open boundary, no port) and its neighbour enclosure
20 (24 cells) are both outside the domain, while the duct rooms and the outdoor
air are inside. Because a duct room opens onto outdoor air, the domain covers
about 101,800 of 105,625 cells; only sealed rooms without a port (about 3.6 %)
are unscreened. The freezer peaked at about 1,290 Pa in these runs, so the
case above 2,000 Pa is covered by the unit tests only. Ducts stayed quiet
(|Q| ≤ 2.3, one strong reversal in the first minute) with the worker at about
65 ms and the queue at 0–1 of 24. The first unguarded-peak diagnostic read the
solver work buffer, which is not current between Recovery cuts; it now reads
the stored pressure that seeds each cut (pn = stored × toSolver). Owner
accepted TR-0007a as passed on this evidence.

### TR-0007b — pressure warm-up instead of the entry refusal — 2026-12-16

Owner decision: a save whose duct-coupled pressure is above the 2,000 Pa
envelope keeps a warm-up period until it falls below. At a fresh GeneralDuct
activation and at a checkpoint restore, `ArmRecoveryPressureWarmup` reads the
largest stored |p| on the TR-0007a domain (the stored field seeds each cut's
solver pressure). Above `MaxPa` it arms `RecoveryPressureWarmup`; Recovery then
runs with the envelope suspended on the domain. Finite checks, the transport
(Q) screen and the TR-0001d flow warm-up are unchanged. At each cut entry,
before anything is written, the warm-up ends once the peak is below `MaxPa`
(the envelope returns from that cut on). It fails the cut, so the ordinary
trial stop and letter follow, after `MaxCuts` = 600 cuts (about one game hour
at 6 ticks per cut) or when no new minimum appears in `StallCuts` = 100 cuts;
a temporary rise is allowed. Entry, every 60th cut, exit and failure are
logged; the trial status line shows the state. The TR-0001e pre-check now
refuses only non-finite inherited pressure. Tests: AffinePortLayout
`RecoveryPressureWarmupBounds` (settle, stall, timeout, temporary rise,
non-finite, reset); MapAdmission checks that every fresh activation evaluates
the warm-up. In-game trial pending.

### TR-0007c — flow limits at the 200 Q cap during the pressure warm-up — 2026-12-16

The first TR-0007b trial on AO_Trial_Tiia_Legacy (owner-made Legacy save,
duct-coupled 11,037 Pa) stopped at the first cut: the warm-up suspended only the
pressure screen, and the 11 kPa field seeded 22.85 Q against the 20 Q working
limit. Owner decision: while the pressure warm-up is active, the seed and Record
flow limits use `GuardedPortBlock.MaxQ` (200 Q); finite checks stay. When it
settles below 2,000 Pa it hands off once to the TR-0001d flow warm-up, which arms
from that cut. Tests: AffinePortLayout (23 Q seed refused at 20 Q, admitted at
MaxQ, non-finite refused; one handoff after settle, none while active or after
reset or failure). In game (four autorun trials): pressure warm-up settled at
cut 4 (1,053 Pa), flow warm-up at cut 1 (5.3 ≤ 6 Q).

### TR-0007d — vector pressure peak with unguarded cells above the envelope — 2026-12-16

After TR-0007a a sealed room outside the duct-coupled domain may exceed 2,000 Pa.
The vector peak then failed on every observation and each cut fell back to the
scalar loop over all cells: on AO_Trial_Tiia_Legacy the observe stage rose from
about 3 to 38 ms per cut when one room passed -2,000 Pa and the queue filled at
tick 5,228,562. A vector that holds a value above the limit is now checked cell
by cell; unguarded cells above it are left out of the peak as in the scalar loop,
and a guarded cell above it still goes to the scalar loop and its refusal.
Results are unchanged. Performance fix inside the approved TR-0007a scope.

### TR-0015 — additive inputs on a cell a door closes follow Legacy — 2026-12-16

On AO_Trial_Tiia_Legacy at tick 5,224,566 a door at (98,207) closed on a
colonist whose breath, heat and moisture were already queued for that cell.
Recovery refused the queued oxygen operation, then the temperature/moisture
input, then the door's mask change, each as a quarantine. Legacy adds such inputs
to the cell regardless of the mask and scales velocity by it. Owner decision
(two cards): follow Legacy. Additive temperature, moisture and oxygen (fraction 0)
are valid on any map cell when finite; velocity impulses stay valid and are
scaled by the live mask, so they are dropped; a door or vent may change the mask
of a cell whose only pending inputs are of that kind. Mixing oxygen, releases,
rates, wind targets, point volumes, continuous sources, pressure, ground
temperature and explosion inputs still need an open cell. Channels audited: cut
cells, velocity, oxygen operations, pending-offer restore, partial-window restore,
interval refusal and both mask-change checks.

### TR-0016 — Recovery queue limit 48 — 2026-12-16

After the TR-0007b/c warm-up on a save switched from Legacy, cuts take 90–120 ms
against the 100 ms budget at 1x for about 1,000 ticks (solve about 80 ms instead
of 50). With 24 cuts the queue filled after 708 ticks in one run and peaked at
20 in another. Owner decision: hold 48 cuts (288 ticks, about 5 s of lag);
the trial warnings keep their fractions (24, 36, rearm 16). Saves with up to 24
pending cuts still load. Autorun results: AO_Trial_Tiia_Legacy and AO_Trial_Tiia
each ran 10,800 ticks without quarantine, peak queue 12 and 14, lag 77 and 89
ticks. Throughput itself stays a Phase 4 topic.

### TR-0006 — rooms away from the ducts compared on Tiia — 2026-12-16

Legacy (LegacyDiag) and Recovery each ran AO_Trial_Tiia for three minutes at 1x
with the room sampler (roofed rooms of at most 400 cells, not touching the map
edge, without a port). Owner rule for the comparison set: rooms that do not touch
a duct and whose Legacy |p| stays below 1,000 Pa. Pass criteria (owner): mean
temperature within 1 °C and pressure range within 200 Pa or 25 %. The nine rooms
away from the duct area match: (118,50), (85,201), (86,200), (91,218), (99,218),
(99,228), (143,305) and (144,306), with (78,218) borderline on pressure only.
The literal rule also selects one-cell door rooms; seven of them differ by
2.7–20 °C because they border the rooms Legacy cools (the original symptom),
so they are recorded here and not counted. The freezer anteroom (85,194) differs
because its door (89,195) opened at different times in the two runs (Recovery
794 → 1,250 Pa and 1 → 4.7 °C as cold air warmed; Legacy relaxed from -245 to
-10 Pa after the door closed), not because of Recovery physics.

### TR-0003 owner decision — Recovery trial build requests Recovery on load — 2026-12-16

Activating Recovery after Legacy had run for 30 s inherited 3,288 Pa and was
refused at the solver entry envelope. The goal is to remove Legacy after
development, and testers know the caveats. The owner therefore approved making
the Recovery trial build (`AO_B10_RECOVERY`) request GeneralDuct Recovery by
itself. The Legacy build is unchanged. At `FinalizeInit` of a player home map
(load or new map), the build issues the same request as the debug action. The
existing 600-tick wait for a paid Normal boundary, the TR-0001e entry envelope
and the TR-0001d warm-up all apply. Nothing is claimed before that boundary. A
save that carries a Recovery checkpoint restores it instead. Maps with a
bounded or regression owner, a waiting request, or that are not player homes
are skipped; the debug action stays for manual requests. A refusal leaves Legacy
running and shows the existing one-time message, without quarantine. Status
reports `autoRequest=` as issued, waiting, activated or refused, or as n.a. with
the reason. Solver, limits and physics are unchanged. Failures after activation
still quarantine as before. Tests: MapAdmission covers a home request waiting
and then activating at the first paid boundary, skips for a non-home map, a
saved checkpoint and a regression map, and an expired request refused with
Legacy left running.

### TR-0002a owner decision — exact count for the interior direct backend — 2026-12-16

TR-0002 timing on Tiia put 140 of ~270 ms per cut in the interior correction.
It ran the MIC fallback (4,440 rows, 1,536 steps per cut). A one-shot capture
of the first interior system showed that the direct factor fits easily. The
exact natural-order count is F 76,761 and W 1,117,718 including port terms,
against limits of 1,048,576 and 16,000,000. The admission check instead used
`InteriorFactor.Fits`, a row-window bandwidth bound (b = 76). That bound gives
W 17.5 M, or 19.2 M on the Choke envelope, because it assumes fill across the
gaps between 39 scattered rooms. Offline, the unchanged factor took 0.89 ms to
build and 0.12 ms per solve, with a relative residual of 5e-13. Rebuilds were
measured at 1 per cut. The owner approved using the exact count, the same
count the factor constructor enforces, for backend choice. `FitsExact` counts
the actual rows and faces. The Choke envelope is counted with every face
between envelope cells open. Natural-order fill of any subset of those rows
and faces is contained in that count, so a later Choke update cannot outgrow
the chosen backend. Limits, solvers, ordering and physics are unchanged.
`Fits` remains a loose bound used only by older tests. RCM reordering was
measured (F 56 k, W 0.54 M) and is not needed. Expected interior cost is
~5–10 ms per cut, for a worker total of ~135 ms; the remaining gap to 100 ms
is open TR-0002 work. Tests: AffinePortLayout bounded variant (scattered
325-wide fixture rejected by the old bound, admitted exactly, factor count
equal, residual < 1e-9; connected roof still iterative; 40 random
row and face subsets within the envelope count).

Tiia trial (MVID 861024d2, 2026-12-16) used the direct path from the first cut:
4,438–4,439 rows, ~50.1 k nonzeros, 1 build per cut, 0 MIC steps. The run
covered 430+ cuts over ~47 s at 1x with no quarantine. The queue peaked at
13/24 in the first ~9 s, then drained to 0–1 from ~16 s. Cumulative averages
at the end: worker 74.4 ms (solve 59.4, of which interior ~6.7 and coarse factor
~8.6; workerRest 10.9) and launch-to-collect 83.8 ms. Both are under the
~100 ms budget.

### TR-0001d owner decision — warm-up and fan-rated Record screen — 2026-12-15

Tiia then quarantined at its first Recovery cut: terminal flow exceeded the
4 Q GeneralDuct Record screen. The diagnostic showed the fan stopped, Legacy
grille flows up to 30.4 Q (initialMaxQ 34.2 Q, 1653 Pa) and the first Recovery
terminal flows at most 7.6 Q, so the inherited Legacy oscillation, not the
Recovery result, was out of range. The owner approved both of these, for
GeneralDuct only (`RecoveryWarmup`):

- Warm-up. A fresh activation arms it; a cold load never does. For at most
  10 cuts the Record screen is the working-set limit (40 Q) while max|Q|
  strictly falls below the previous recorded flow. The first cut within the
  normal screen ends it for the session. An increase, a value above 40 Q, or
  no settling within 10 cuts quarantines as before. Each cut is logged.
  Session-local, never saved.
- Fan-rated screen. Normal screen = max(4 Q, min(40 Q, MaxQ, 1.5 x
  `DuctNetwork.FanMaxFlow` 1.5 Q x fans)). The 1.5 factor allows the fans'
  free delivery plus pressure relaxation. One fan (Tiia, B10-0060, G-0017d,
  G-0019, G-0021b) stays at 4 Q. The screen is wider only for two or more fans
  (4.5 Q, ..., capped at 40 Q), and no Native evidence covers that yet.

No solver, physics, tolerance or scheduler change. The one-fan witnesses keep
their screen. Their first cuts were already within 4 Q, so warm-up ends at cut
1 with only an added log line. Re-running G-0019 and G-0021b once on this build
would confirm that. A multi-fan GeneralDuct map needs its own Native witness
before the wider screen counts as verified.

### TR-0001c owner decision — source oxygen and target wind in Recovery — 2026-12-15

Tiia was next refused at the first cut because all 12 continuous sources used
channels the cut did not carry: a chemfuel generator burns oxygen, and the
cooler and Dubs Bad Hygiene radiators carry a target-wind blend that becomes
an outlet command while they run. The owner chose to carry both channels.
Each Recovery cut now also records source oxygen (registry order, applied
after queued oxygen as `ApplyContinuousSourcesUnsafe` does after the drain),
queued velocity impulses (cell order, mask-scaled before the solve as in the
drain; rate edits flush the elapsed target-wind command there) and the bounded
target-wind command list (`SourceWindCommands`, applied after the solve by the
same `BoundedWindInputs`). Mist, pressure, ground and direct wind rates and
explosion, mist and pressure impulses stay refused. The pending-cut section
(`0x33514f41`) and open tail (`0x37534F41`) use new magics only when this
data is present; older layouts read unchanged and older builds reject the new
ones. Solver, schedule, limits, tolerances and physics are unchanged.

### G-0001 general duct integration — 2026-12-15

The owner authorized starting general duct integration after the verified
ordered-oxygen entry fix and before further D accounting. Preserve the B/C
technical exit and all measured-build evidence. Use a separate stacked work
branch/PR; the existing Recovery profiles remain the only admitted ones until
new gates pass. See [general duct integration](general-duct-integration/README.md)
for scope, stages and acceptance. No default activation, new physical model,
performance optimization, or unrestricted resource budget is approved.

**Technical disposition (G-0023, not a new owner approval).** The root reviewed
the bounded GeneralDuct increment for entry to D under the existing scope.
See [exit audit](general-duct-integration/README.md#g-0023--integration-exit-audit).
The prior fixed profiles remain historical controls; the general opt-in route
is qualified only for the reviewed geometry, budgets and evidence. Preserve
all physical flags and 0266 before activation. No support or policy waiver.

### B10-0268 fork review scope — 2026-12-14

For PR #5, permit plain pipe construction, removal, connection and
separation within stopped-fan Recovery. Retain detached nodes and their
state in the existing graph and checkpoint. Keep the supported active
layouts and device limits. General multi-network support remains outside
this approval. Make [queued oxygen mixing](phase-d-physical-accounting/README.md#required-early-fix-for-queued-oxygen-mixing)
a mandatory early D fix. Neither change grants production activation.

### B10-0267 delegated technical exit — 2026-12-14

Under 0099, applying 0263 and 0266, accept the bounded RW1.7
candidate at `b61e996` for D. See the [gate ledger](01-progress-and-handoff.md#gate-snapshot),
[registered edits and payments](phase-b-dynamic-topology/350-b10-stock-connection.md)
and [Normal comparison](phase-b-dynamic-topology/351-b10-normal-candidate.md).
Independent reviews covered numerical applicability, transfer ownership,
edit and save safety and the post-run door change. No remaining mandatory
B change was identified within the approved target. This is the root's
technical decision. Keep the approved support and current Legacy default.

Apply the fan-absent R02 evidence to the passive two- and three-room
requirement only. The separate fan-installed two-room extension remains
unqualified. Special boundaries retain 0085 exclusions and pre-source
regression checks. Retain physical FAIL/HOLD and historical NOT RUN
records. D handles the model questions identified in the handoff.
No production activation or authority to run D follows.

### B10-0266 owner decision — 2026-12-14

Amends 0244 for exceptional overload. First consider an economical,
limited time approximation or omission that preserves meaningful
accepted inputs and actual payments. Do not add a general overload
system or a broad verification campaign. If ordinary Normal play does
not saturate and prior game data are protected, fuller recovery at
exceptional saturation may wait until before activation or Phase 4.
A safety stop is a last resort against corruption. No pacing wait,
speed limit or routine stop.

**Delegated application.** Keep the existing observer and bounded
queue. [351](phase-b-dynamic-topology/351-b10-normal-candidate.md)
measured peaks of 10 and 8 out of 24. The cheap omissions examined
cannot protect all accepted inputs and a consistent save. No new
omission, batching or wait. Keep pre-mutation refusal and the last
known good save. Progress since that save remains at risk on terminal
quarantine. Address this before activation, including a usable recovery
path for ordinary players.

### B10-0263 owner decision — 2026-12-14

The owner approves simplifying Recovery after [349](phase-b-dynamic-topology/349-b10-play-scope-review.md).
This amends 0237, the fixed-step requirement of 0242 and the save
guidance in 0191. It resolves the three policy choices in 0262.

- Normal must recover ordinary update cadence and responsive controls
  after temporary delays. No sustained accumulation of lag. Full replay
  of every tick and six-tick cut is no longer an absolute gate. Retain
  existing recovery where economical. Consider limited time approximation
  or omission if exact recovery would require significant added complexity.
  Report actual coverage. No material input loss, duplicated delivery,
  instability, forced waits or speed cap.
- Preserve meaningful applied and accepted inputs, actual transfers and
  original recipients. Reuse the existing balance mechanism. Regenerable
  environment, caches and every transient event missed by Legacy need
  no exact replay. Keep 0097/0098. Full physical conservation remains in D.
- Prefer Vanilla saving and SafeSaver, including stock backup limitations
  and autosave failure behavior. Keep only the protection required for
  consistent AO and vanilla grid state and to prevent material user data
  loss on AO failures.
- Prioritize ordinary connections, construction, removal, doors and
  controls. Verify the defect, material regressions and safety in proportion
  to risk. No exhaustive exception campaign or early D or Phase 4.

**Delegated application.** Retain the working six-tick path. No new time
omission selected. Reuse paid graph migration and original-cell ownership.
Move file rotation and caller policy back to stock with AO failure checks.
Keep earlier evidence and failed trials at their original settings.

### B10-0262 owner review request — 2026-12-14

Review B against ordinary RW1.7 play and the original duct defect.
Justify requirements above Legacy by their effect on play, regression
risk or data integrity. Prefer stock SafeSaver and map ExposeData.
The owner recognizes the pre-grid worker join. Review file verification
and replacement, manual UI, timer and exit handling individually. Use
existing evidence and compare lifetime cost including likely D and 4
rework. Continue independent necessary work. Preserve numerical and
state safety. No general Vanilla repair, gate change or immediate removal
is authorized by this request.

[349](phase-b-dynamic-topology/349-b10-play-scope-review.md) records
the delegated analysis and options. They remain proposals. Keep 0097,
0098, 0191, 0231, 0237, 0242 and 0244 in force.

### B10-0244 owner decision — 2026-12-14

Keep 0231, 0237 and 0242. Deliver the simplest reliable Normal
six-tick recovery that meets all applicable B gates. Before substantial
changes or further trials, name the blocked gate, observation, cheaper
alternatives, likely replacement in 4-B and whole-project cost. Defer
work that cannot change B acceptance. Unless B demonstrably depends
on it, defer sustained overload queues, deep queue storage or compression,
fixed-cadence tuning, exhaustive rare edit combinations and general
scheduling infrastructure. Protect data under overload. An experimental
stop gives no ordinary play safety credit.

Where cheap, separate elapsed history and ordered events from interval
selection, physics, delivery, synchronization and saving. Use start/end
ticks, actual completion, residual time, original cells, recipient identity
and receipts for recovery. Avoid embedding six in storage or adding
fields or abstractions solely for future reuse.

Before major fixed-step persistence work, quantify minimal options
against the cost and benefit of bringing forward part of the 4-B
variable-step feasibility comparison. Recommend any necessary stage
change to the owner and continue independent B work. No early Phase 4,
adoption, gate or support change, forced waiting or speed limit.

### B10-0242 owner planning instruction — 2026-12-14

The B replay requirement below is amended by [0263](03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14). The 4-B comparison remains planned.

Continue B under 0231 and 0237 with fixed six-tick (.2 s) input
boundaries and ordered recovery after the preceding worker and delivery
complete. Preserve the ordinary clock, exactly-once processing, and
the remaining B obligations. No forced waiting or speed limit.

For accelerated play include [bounded variable TimeStep in 4-B](../phase4-performance-optimization/00-master-plan.md#bounded-variable-timestep-for-accelerated-play).
Use the fixed path as control. Split at changes and at a validated
stability bound. Twelve ticks is illustrative. Preserve 220 and 322.
This plans comparison only. No variable step in B, adoption, relaxation
of accuracy, time policy or support change.

### B10-0237 owner decision — 2026-12-14

Historical wording below. Apply [0263](03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14) to current acceptance.

The owner supplements 0231. Temporary delays at **Normal** are acceptable
when ordinary cadence returns, outstanding simulation time does not keep
growing and **all elapsed simulation time and accepted inputs are processed
exactly once**, including during the delay. A missed deadline alone cannot
fail B. A return to regular intervals with an earlier omission is not
recovery. Preserve 0197 for one-time latency only, 0191 for no forced wait
or speed cap, and all numerical, gas, ownership, safety and save obligations.

Once this is demonstrated, send further delay reduction and performance
headroom to [Phase 4](../phase4-performance-optimization/00-master-plan.md#accelerated-play-handoff).
Concentrate B on the remaining required evidence and closure.

**Delegated application.** Trace due, launched, represented and synchronized
time from a known boundary through recovery. Separate time still in flight
from an omitted interval. Join actual input and delivery receipts to their
owners across the delay. Report peak backlog, the residual through recovery
and later cadence. Never reset the accounting at warmup, edit or reload.
No automatic change to scheduling, step size or persistence policy.

### B10-0233 owner planning instruction — 2026-12-14

The owner requests a [Phase 4](../phase4-performance-optimization/00-master-plan.md)
review of the whole simulation's computational structure. Analyze limits,
compare justified isolated architectures, then select, integrate and
verify within approved scope. Keep B at Normal and review D before 4-A.
This is planning authority only. No architecture, physics or accuracy
change, compulsory waiting, speed limit, support change or deployment
is approved by this instruction.

### B10-0231 owner decision — 2026-12-14

The owner sets **Normal** as the playability speed for Phase 3.5-B.
Verify ordinary unheld play at Normal on the same identified candidate.
Fast and Superfast throughput deficits and missed updates alone do
not block B closure. Preserve the measured shortfalls and transfer
whole-simulation optimization for accelerated play to [Phase 4](../phase4-performance-optimization/00-master-plan.md#accelerated-play-handoff).

Keep all applicable numerical, safety, compatibility, save, delivery,
physical-screen and regression obligations, including defects exposed
at higher speeds. Keep the startup interpretation in 0197 and the
no-wait and no-speed-cap decision in 0191. No change to official
speed support, clock policy, or release defaults.

### B10-0197 owner clarification — 2026-12-14

For RW1.7 the owner accepts one-time warmup just after load, including
compilation. Exclude that latency from playability decisions. Continue
to measure recurring stalls, including those after edits and changes in
forcing. This does not waive numerical, thermal, save, delivery, elapsed
input or safety requirements. Do not hide repeated delays as startup.

**Delegated application.** Keep untrimmed receipts and the actual
launch clock. For the current B v4 Normal comparisons report workers
7 onward separately, based on [300](phase-b-dynamic-topology/300-b10-cold-rows.md).
This is a local analysis convention. It specifies neither a production
warmup count nor a universal cutoff. Preserve the incoming source gap
and all later misses. Stop detached startup optimization. No new holds.

### B10-0191 owner clarification — 2026-12-14

The owner considers waiting for the atmosphere worker unsuitable for play
because it slows game progression. Keep the deadline hold as a comparison
control. Seek timely updates on the ordinary clock. No approval for a tick
veto, speed limit, batching or other scheduling change in play.

The owner approves the **minimum necessary save change** if its necessity
is demonstrated. This narrows the reservation in 0099. Preserve 0097/0098,
existing saves and recovery rules. Broader compatibility policy, activation
and defaults remain reserved. The owner asked about mid-game removal.
Neither safe removal nor downgrade has been demonstrated.

**Delegated application.** For each proposed field show what is lost on
reload, whether existing state can reconstruct it and why a smaller encoding
is insufficient. Prefer optional versioned fields on the existing map
component with tested absent-field loading. [286](phase-b-dynamic-topology/286-b10-restored-owners.md)
shows pending inputs and original-cell debt that must survive. [294](phase-b-dynamic-topology/294-b10-branch-checkpoint-delivery.md)
shows a timing gap across load. Neither proves a need for the full arrays
in [272](phase-b-dynamic-topology/272-b10-partial-checkpoint.md). Preserve
ordinary pressure precision. Test old-save loading, new round trips and
failed publication separately. [228](phase-b-dynamic-topology/228-b10-delivery-save.md)
tested missing delivery data on a component with AO present. Removing AO
also removes the reader. A resave can lose state that reinstalling AO
cannot reconstruct. No ordinary save path has changed here.

### B10-0099 owner delegation — 2026-12-13

The owner authorizes autonomous completion of B through independent review
and preparation of the D handoff. This supersedes individual approval waits
within the following limits. Label subsequent technical choices as delegated
decisions. Preserve the historical evidence, failures and scope of each credit.

- Start with the [twelve frozen starts](05-playability-review.md#work-order-after-challenge)
  and zero launches. Then investigate, implement and compare alternatives,
  including replacing 0052's sole B candidate on evidence. Preserve the model,
  supported domain, admission, numerical limits, safety and acceptance criteria.
  Prioritize data integrity and recovery, accuracy, symptom and regional
  regression, timely updates, maintainability and finally development cost.
- Choose work order and bounded experiments. Use archived and managed checks
  first. Authorize isolated opt-in RW1.7 builds, deployment and Native checks.
  Before each batch record scenarios, clock, launches, cycles, sweeps, expected
  runtime from comparable work and stop conditions. Repeat a previously closed
  trial only when B requires new evidence and prior credit cannot transfer.
- Address measured feasibility blockers. Prototype time control, holds,
  batching or partial saves only in isolation after demonstrating the need.
  Keep 0097/0098. Adoption of timing, gameplay or save changes remains reserved.
- Stop failed experiments, preserve controls and pursue viable alternatives.
  Update the handoff and commit verified boundaries locally. Independently
  review consequential choices and all B completion gates on the candidate.
  Stop at D handoff. No D campaign, general Phase 4 work or production change.

The owner retains decisions on requirements, waivers, supported domain,
physics, game rules, speed policy, save format and compatibility, destructive
user operations, activation, push, submission and release. Legacy stays default.
Continue independent work while any reserved decision is pending.

**Delegated technical decision.** [229](phase-b-dynamic-topology/229-b10-vent-repair.md)
rejects the first packed repair on stored-row accuracy. Keep 0052 as reference.
[230](phase-b-dynamic-topology/230-b10-interior.md) rejects unconditional
nearest rounding on powered starts and retains the local solve for investigation.

[231](phase-b-dynamic-topology/231-b10-rounded-interior.md) retains a pre-store
choice between a block and a complete scalar sweep in detached tests.
Direct factor resource limits still prevent integration.

[232](phase-b-dynamic-topology/232-b10-interior-krylov.md) tests linear
storage using PCG. The owner separately requests a matched comparison of
full Immediate, direct interior plus exterior SOR and localized Immediate
plus exterior SOR including large interiors and strong boundary coupling.
The technical selection remains delegated.

[233](phase-b-dynamic-topology/233-b10-local-comparison.md) records the
delegated decision to decline both replacements as tested. Preserve the
full Immediate reference, failed controls and independent runtime gates.

[234](phase-b-dynamic-topology/234-b10-interior-runtime.md) selects a one-layer MIC experiment for the isolated stopped-fan replay only.

[235](phase-b-dynamic-topology/235-b10-interior-cost.md) retains all 24 corrections and compares optimized service with and without terminal exports.

[236](phase-b-dynamic-topology/236-b10-interval-trial.md) uses the measured source mismatch to test a deadline veto in isolation. Adoption remains reserved.

[237](phase-b-dynamic-topology/237-b10-bounded-interior.md) preselects a bounded direct factor on small interior systems. Test live changes only through Record before wider integration.

[238](phase-b-dynamic-topology/238-b10-bounded-cadence.md) compares the changed backend on the ordinary clock first. The conditional deadline trial remains isolated.

[239](phase-b-dynamic-topology/239-b10-dispatch.md) binds bounded solver selection to the graph before source use. Keep the development issuer isolated.

[240](phase-b-dynamic-topology/240-b10-bounded-powered.md) challenges the new selection with strict powered R06 before conditional R05/R07. No port-floor exception.

[241](phase-b-dynamic-topology/241-b10-bounded-service.md) records the delegated choice of capped interior with preselected MIC as B development lead, retaining Immediate as control. No admission or policy change.

[242](phase-b-dynamic-topology/242-b10-independent-layout.md) authorizes no additional domain. The delegated fixture comparison retains the four-port and one-fan envelope.

[243](phase-b-dynamic-topology/243-b10-bounded-stores.md) records the limited worker change and isolated deadline comparison. Retain raw seed rejections and the historical shift witness status.

[244](phase-b-dynamic-topology/244-b10-bounded-transport.md) records two bounded evidence gaps. Four-port gas uptake and R14-C full input capture do not authorize production activation.

[245](phase-b-dynamic-topology/245-b10-bounded-split.md) limits the split trial to retained, settled hardware. Existing reset and original-cell obligations remain.

[246](phase-b-dynamic-topology/246-b10-original-cell-payment.md) tests settled payment under 0098. The independent receiver withdrawal is isolated to a completed replay.

[247](phase-b-dynamic-topology/247-b10-frame-clock.md) isolates due-tick and frame measurements. Keep backpressure experimental.

[248](phase-b-dynamic-topology/248-b10-early-rows.md) checks startup code generation in seven row loops on the isolated host only.

[249](phase-b-dynamic-topology/249-b10-bounded-open.md) checks the selected bounded passive route on the two open C v1 histories.

[250](phase-b-dynamic-topology/250-b10-inactive-branch.md) rechecks the changed inactive branch without requesting an active solver.

[251](phase-b-dynamic-topology/251-b10-elapsed-vent.md) compares equal elapsed vent requests with actual service delays on ordinary clocks.

[252](phase-b-dynamic-topology/252-b10-support-scratch.md) reuses two solve-local support maps without reducing validation.

[253](phase-b-dynamic-topology/253-b10-powered-recovery.md) checks a typed endpoint command and post-shutdown recovery on the independent layout.

[254](phase-b-dynamic-topology/254-b10-current-vent.md) checks the changed worker on the same DLL as the independent layout.

[255](phase-b-dynamic-topology/255-b10-paused-delivery.md) authorizes a delegated two-client disposable checkpoint test of original-cell debt only. No save-format or gameplay adoption.

[256](phase-b-dynamic-topology/256-b10-accelerated-vent.md) measures speed sensitivity on the three isolated frame-clock arms. No timing policy or speed support decision.

[257](phase-b-dynamic-topology/257-b10-paused-collection.md) tests producer-free collection of one already launched step while paused. No clock or save adoption.

[258](phase-b-dynamic-topology/258-b10-bounded-r10.md) checks the bounded solver on matched nominal R10. No floor or new high-pressure admission.

[259](phase-b-dynamic-topology/259-b10-bounded-r02.md) checks the changed worker on pinned passive R02 under 0099. Retain the failed three-room WorkingOnly control and confine first-entry permission to a separately qualified detached regression.

[260](phase-b-dynamic-topology/260-b10-bounded-map.md) separates map selection and transport ownership from regression observers under 0099. Isolated opt-in only, no default or save change.

[261](phase-b-dynamic-topology/261-b10-settled-history.md) tests exact settled duct history in the disposable 255 protocol. No ordinary storage change.

[262](phase-b-dynamic-topology/262-b10-first-restored-step.md) tests one trace-free ordinary step on an unchanged restored graph. No activation or format adoption.

[263](phase-b-dynamic-topology/263-b10-bounded-r01.md) tests the changed bounded continuation under the isolated 187 limits and 0082 disposition.

[264](phase-b-dynamic-topology/264-b10-bounded-fanlong.md) tests the changed ordinary bounded map at sustained intermediate targets under 0099. Prior FanLong dispositions remain.

[265](phase-b-dynamic-topology/265-b10-split-delivery.md) requires exclusive transfer of outstanding gas for the original surviving grilles in the isolated stopped-fan edit. No change to 0097 or 0098.

[266](phase-b-dynamic-topology/266-b10-branch-checkpoint.md) extends the settled isolated checkpoint to an independent stopped branch under 0099. No change to adoption authority.

[267](phase-b-dynamic-topology/267-b10-endpoint-owner.md) tests map-issued endpoint dispatch under 0099. The original all-open checkpoint policy remains separate.

[268](phase-b-dynamic-topology/268-b10-bounded-r14.md) checks the bounded 24-sweep candidate through R14-C transport under 0099, separate from the historical 23-sweep control.

[269](phase-b-dynamic-topology/269-b10-map-containment.md) tests actual first-cycle containment on the bounded FullFan receiver under 0099. No recovery or retry authority.

[270](phase-b-dynamic-topology/270-b10-special-preflight.md) closes a dormant nozzle admission gap under 0085. Keep ordinary inactive dispatch, unsupported boundaries and the historical special controls distinct.

[271](phase-b-dynamic-topology/271-b10-partial-inputs.md) tests pending heat, moisture and continuous cursors in the isolated prototype only. No save policy adoption.

[272](phase-b-dynamic-topology/272-b10-partial-checkpoint.md) combines a live pause, a pending input and the settled R07 ledger in two isolated clients. Timing and save adoption remain reserved.

[273](phase-b-dynamic-topology/273-b10-held-edits.md) tests the existing isolated Normal deadline prototype across two map-owned edit schedules. No policy adoption.

[274](phase-b-dynamic-topology/274-b10-epoch-transport.md) checks the exact 237 changing projection through the existing frozen C receiver. This delegated trial confers no gameplay credit.

[275](phase-b-dynamic-topology/275-b10-support-preflight.md) records the delegated pre-drain support bound. Actual worker eligibility and recovery remain separate.

[276](phase-b-dynamic-topology/276-b10-electrical.md) records supply loss and a spinning restart under the isolated deadline veto. The game controlled the consumer. No power or timing policy change.

[277](phase-b-dynamic-topology/277-b10-save-publication.md) guards publication of an isolated checkpoint. Detached negative and live single-map positive evidence remain distinct. No adoption.

[278](phase-b-dynamic-topology/278-b10-scoped-rows.md) tests a scoped row refresh on the isolated lead under 0099. No change to criteria or policy.

[279](phase-b-dynamic-topology/279-b10-queued-save.md) checks caller ordering with synthetic effects and an isolated queued checkpoint. No ordinary save or exit adoption.

[280](phase-b-dynamic-topology/280-b10-map-door.md) checks ordinary door invalidation on the FullFan owner. No new command or speed support.

[281](phase-b-dynamic-topology/281-b10-shared-entry.md) moves shared entry arithmetic into Simulation, retaining test-only PCG. No changed acceptance.

[282](phase-b-dynamic-topology/282-b10-inflight-delivery.md) pins the active map and gas grid through collection. No physical transfer rule change.

[283](phase-b-dynamic-topology/283-b10-settled-issuer.md) derives fixed map profiles before isolated opt-in. Multi-target and detached replay contracts stay separate.

[284](phase-b-dynamic-topology/284-b10-inflight-grille.md) checks command sampling on an active isolated FullFan task under 0099. Keep the original-cell obligation.

[285](phase-b-dynamic-topology/285-b10-settled-inputs.md) protects queued air inputs and repays graph-owned idle balances on settled isolated maps. Retain 0097/0098 and the separate map ledger.

[286](phase-b-dynamic-topology/286-b10-restored-owners.md) protects elapsed rate ownership and checks a paused graph handoff under 0099. Preserve original save and scheduling restrictions.

[287](phase-b-dynamic-topology/287-b10-wind-owner.md) binds elapsed target wind to the original bounded launch under 0097.

[288](phase-b-dynamic-topology/288-b10-retired-grille.md) bounds one terminal R07Release after a settled removal. Detached map payment is isolated. No successor, save or timing policy is adopted.

[289](phase-b-dynamic-topology/289-b10-inside-command.md) bounds the actual FullFan insideA in-flight edit. Preserve 214's historical strict rejection.

[290](phase-b-dynamic-topology/290-b10-drain-journal.md) protects the isolated map gas drain between writes. Preserve containment on all errors and keep the existing no-retry rule.

[291](phase-b-dynamic-topology/291-b10-map-mic.md) retains preselected MIC on factor-bound geometry under the unchanged support budget.

[292](phase-b-dynamic-topology/292-b10-independent-forcing.md) bounds two isolated held Normal clients to check disjoint forcing and integration of the map drain journal. No scheduling or save change adopted.

[293](phase-b-dynamic-topology/293-b10-branch-delivery.md) checks actual accepted gas on the independent powered branch with the original isolated tracer intervention. No checkpoint or release.

[294](phase-b-dynamic-topology/294-b10-branch-checkpoint-delivery.md) combines the isolated nonempty independent branch with one paused checkpoint and first ordinary drain. No policy adoption.

[295](phase-b-dynamic-topology/295-b10-receiver-preflight.md) moves existing receiver checks ahead of source consumption. Inactive dispatch unchanged.

[296](phase-b-dynamic-topology/296-b10-choke-factor-budget.md) includes the potential Choke boundary in the initial direct work bound. Preserve the failed late direct control, limits and refusal to switch.

[297](phase-b-dynamic-topology/297-b10-replacement-owner.md) isolates a settled replacement beside outstanding map-owned deliveries, with the old removal control retained. No subsequent solve or policy change.

### Prior owner decisions

- **Platform and scope.** Prioritize RW1.7. Keep shared C# relocation, generated-file cleanup and powered/dynamic WeightedJacobi23 expansion separate. The exact historical save is excluded. Generalized R01 remains mandatory. [Full amendments](#scope-amendment-user-decision-2026-12-07).
- **Research authorization.** Review selected accounting and original R01–R04 coverage. Compare general finite-budget methods on real inputs, then source-linked managed and only justified limited Native checks. Preserve the operator, flow law, tolerances, safety limits and physical model. [164](phase-b-dynamic-topology/164-b10-owner-approved-convergence-and-gate-plan.md)
- **B10-0098 owner decision, 2026-12-13.** Select 227 A. Keep [undelivered gives at the original map cell by species](phase-b-dynamic-topology/228-b10-delivery-save.md), independent of removal or replacement. Verify transfer, save compatibility, reload and exit safety. No redistribution or write-off. Mid-interval save semantics and live interception remain open.
- **B10-0097 owner decision, 2026-12-13.** Select 226 A. Retain Legacy initialization for genuinely changed space with [explicit reset accounting and execution checks](phase-b-dynamic-topology/227-b10-reset-accounting.md). Preserve surviving identities, accepted inputs and pending deliveries separately. Keep physical redistribution and wider validity in D. No authorization for orphan write-off, save schema or live scheduling.
- **B10-0096 owner decision, 2026-12-13.** Extend 225 B to [offline boundary batching](phase-b-dynamic-topology/226-b10-boundary-batching.md) including Legacy topology, sources, conservation and execution safety. This authorizes investigation. Changed-volume accounting, live deferral, activation and speed policy remain open.
- **B10-0095 owner decision, 2026-12-13.** Select 224 A for [offline deadline and game-time feasibility](phase-b-dynamic-topology/225-b10-deadline-feasibility.md). Keep higher-speed support undecided. No approval for a live hold, deferred commands, new step admission or game-speed policy.
- **B10-0094 owner decision, 2026-12-13.** Choose 223 A for the [structural and equivalence trial](phase-b-dynamic-topology/224-b10-structural-trial.md). Retain the fixed-work trial under an explicit build flag only. Legacy remains default. No new support policy, startup exception or game-time behavior.
- **B10-0093 owner decision, 2026-12-13.** Select option B from 222 to [review the Immediate work budget](phase-b-dynamic-topology/223-b10-work-budget.md) offline. The reduced schedules failed unchanged screens. Retain the 36-step reference, seven sweeps and all admission and safety boundaries.
- **B10-0092 owner decision, 2026-12-13.** Choose 221 option A for one [fixed-work offline kernel comparison](phase-b-dynamic-topology/222-b10-kernel-feasibility.md). The projected Normal budget was missed. No general Phase 4 entry, numerical budget change, live scheduler or rollout.
- **B10-0091 owner decision, 2026-12-13.** Choose 219 option A for [full-map capacity measurements](phase-b-dynamic-topology/220-b10-full-map-capacity.md) and [overload design](phase-b-dynamic-topology/221-b10-overload-design.md) only. Leave support open. Preserve Legacy default, admission, time and acceptance rules.
- **B10-0090 owner decision, 2026-12-13.** Select the game-time objective in [218](phase-b-dynamic-topology/218-b10-powered-dispatch-and-time.md#owner-alternatives) for a bounded [offline 60/96-tick evaluation](phase-b-dynamic-topology/219-b10-elapsed-time.md). No live catch-up, overload policy, support restriction or change to acceptance.
- **B10-0088 owner decision, 2026-12-13.** Approve option B in [216](phase-b-dynamic-topology/216-b10-powered-preflight.md#next-scope-decision) for one isolated [FanRamp](phase-b-dynamic-topology/217-b10-immediate-fan-ramp.md) history including coast-down onset. No simultaneous topology changes, arbitrary slider, grid, long-run, timing or production expansion.
- **B10-0087 owner decision, 2026-12-13.** Accept option A in [215](phase-b-dynamic-topology/215-b10-powered-store.md#decision-boundary) only for the verified B v4 R05–R07 numerical, transition and flow results. Retain the original 500 Pa bathroom HOLD for D and the strict R06 failure. No variable-speed, shutdown, general admission, timing or production approval.
- **B10-0086 delegated decision, 2026-12-13.** Choose [B](phase-b-dynamic-topology/215-b10-powered-store.md) on incremental cost. Supersede only the 0085 unchanged-store exclusion for the bounded connected 100% fan cases with three or four active ports. Preserve strict material rejection, the historical R06 failure and physical screens. No production change.
- **B10-0085 owner decision, 2026-12-13.** Adopt [option B](phase-b-dynamic-topology/213-b10-integrated-scope.md#owner-alternatives) for the initial integration target. Include conventional powered fan, door and grille changes. Verify the three B v4 R05–07 arms within the stated budget and explicitly exclude special boundaries. No new unchanged-store permission, R08 replay, production activation, physics change or weakening of acceptance.
- **B10-0082 owner decision, 2026-12-13.** Accept option A in [211](phase-b-dynamic-topology/211-b10-open-passive.md) for generalized R01 decay and selected execution only. Retain all post-start physical flags for Phase D. High-pressure gameplay remains excluded. No change to nominal limits, time policy, production or integrated A/B acceptance.
- **B10-0079 owner decision, 2026-12-13.** Generalize the existing per-row unchanged-store rule to [verified ordinary passive Immediate paths](phase-b-dynamic-topology/209-b10-passive-store.md) and recheck matched 200 Pa. Keep high-pressure, detached and special-boundary exclusions, all working and Record limits, strict material rejection and Legacy default. The stopped-fan exception remains separate.
- **B10-0078 owner decision, 2026-12-13.** Option B adds matched C-v1 200 and 4000 Pa Immediate comparisons including the high-arm tracer. [208](phase-b-dynamic-topology/208-b10-matched-r10.md) records the high completion and nominal rejection. No extension of the 0072 discard rule or gameplay timing change.
- **B10-0074 owner direction, 2026-12-13.** Ask upstream about timing intent and [assess existing subcycling and optimization scope](phase-b-dynamic-topology/204-b10-subcycling-scope.md). Scheduling, admission and acceptance remain unchanged.
- **B10-0072 owner decision, 2026-12-13.** Approve the existing row-local unchanged-store rule for the [Normal C1 B v4 trial](phase-b-dynamic-topology/202-b10-immediate-port-floor.md) only, with material rejection controls and one fresh Native verification. No general Immediate or production authorization.
- **B10-0071 owner decision, 2026-12-13.** Approved the bounded [C1 trial](phase-b-dynamic-topology/201-b10-completed-mist.md) with last-completed mist reads, existing gameplay semantics and matched speed verification. No rollout, pacing, solver guard or physical model change. Preserve the temporal-miss zero behavior pending separate gameplay review.
- **B10-0070 owner decision, 2026-12-13.** Approve one integrated B cost trial preserving numerical work, model, scheduler and guards, then repeat the six matched arms and reassess C. [200](phase-b-dynamic-topology/200-b10-integrated-cost.md) exhausts this exception. Scheduling or eligibility changes remain undecided.
- **B10-0069 owner direction, 2026-12-13.** Use [provisional gameplay goals](phase-b-dynamic-topology/199-b10-speed-goals.md) for TPS, frame time, wall cadence and game-time response. The 100 ms comparison remains a six-tick example at 60 TPS. Authorize saved-fixture measurement and reassessment of sequencing. No acceptance change or early optimization follows from this measurement.
- **B10-0067 owner decision, 2026-12-13.** Alternative B allows bounded frozen cost attribution and one prototype if a single measured opportunity could change feasibility. [197](phase-b-dynamic-topology/197-b10-frozen-cost-attribution.md) reached the stopping condition before a prototype. No broader Phase 4 authorization.
- **B10-0063 owner decision, 2026-12-13.** Accept [R08](phase-b-dynamic-topology/193-b10-immediate-r08-energy.md) only for B v4 split, rejoin and synchronized port flows. Preserve the 500 Pa FAIL for thermal/source accounting and the earlier energy rejection as an execution HOLD. Retain failure capture for the next independently justified launch. No repeat or change to acceptance limits.
- **B10-0062 owner authorization, 2026-12-13.** One isolated diagnostic replay of 0061 with failure-only operands and unchanged guards. [193](phase-b-dynamic-topology/193-b10-immediate-r08-energy.md) exhausted this scope. No screen change approved.
- **B10-0061 owner authorization, 2026-12-13.** One 40-cycle B v4 R08 Immediate run with stopped fan, closed vent, split after 10 and rejoin after 30. Preserve existing guards. [192](phase-b-dynamic-topology/192-b10-immediate-r08.md) records the early stop.
- **B10-0060 owner authorization, 2026-12-13.** One B v4 Immediate VentCycle, 40 cycles, fan stopped, 200/200 Pa, vent open on solves 11 through 30. Keep the connected duct graph, door closed, grilles open, WorkingOnly 40 Q and Record 4 Q. [191](phase-b-dynamic-topology/191-b10-immediate-vent.md)
- **B10-0059 owner authorization, 2026-12-13.** Extend detached inspection only to the first solve of the pinned fan-absent B v1 four-port replay. Permit 2000 Pa / 200 Q on the raw seed, preserve 2000 Pa / 20 Q from the first stored correction and 6 Q at Record. Retain the failed WorkingOnly control. [190](phase-b-dynamic-topology/190-b10-immediate-r02-entry.md)
- **B10-0055 owner authorization, 2026-12-13.** Apply direct detached seed correction only to the first cycle of the three isolated R01 cases in [187](phase-b-dynamic-topology/187-b10-immediate-r01-native.md). Preserve working and Record limits. No preliminary coarse correction, production expansion or physical screen change.
- **B10-0054 owner authorization, 2026-12-13.** Compare Immediate with and without initial coarse correction offline at 600/1600/4000 Pa. Separate seed inspection, working checks, Record and transport. [186](phase-b-dynamic-topology/186-b10-immediate-r01-entry.md) supersedes the preliminary recommendation in 185. No live change.
- **B10-0052 owner decision, 2026-12-13.** Immediate grid IC(0)-GMRES36 with eligible balancing is the sole integration candidate. Use seven corrections (6/6/6/6/6/3/3 steps), each followed by one guarded SOR sweep. This supersedes only the Predictor schedule in 0049. Reproducing a Choke branch selected by an unfinished SOR iterate has no established physical priority. [176](phase-b-dynamic-topology/176-b10-feedback-branches.md) and [178](phase-b-dynamic-topology/178-b10-branch-effects.md) motivate the change. Keep the Choke law, model, acceptance limits and Legacy default. Phase D owns physical validity of branch selection and local jet effects. No PCG reopening or production permission. [184](phase-b-dynamic-topology/184-b10-immediate.md)
- **B10-0049 historical approval.** The SOR4 Predictor schedule was withdrawn in 0052. The one authorized PCG42 comparison is closed. Defer structure-preserving assembly. Production activation remains unapproved. [181](phase-b-dynamic-topology/181-b10-predictor-integration.md)
- **B10-0048 research authorization.** The owner reopened the cost/benefit of symmetry restoration for a bounded PCG comparison against GMRES. Earlier direct PCG restrictions still apply to the raw nonsymmetric operator. Investigate a symmetric correction only, preserve physical response and conservation, and measure equal-accuracy costs and pressure feedback separately. No authorization for a production solver, dual production paths or changed eligibility.
- **Admission boundary.** Legacy remains default. Production selection and activation require separate approval. Never retry or switch to Legacy after partial mutation. The [recovery design](phase-b-dynamic-topology/126-production-admission-recovery-contract.md) records proposals and evidence boundaries.

### Physical screen dispositions

**Owner approved all five limited dispositions on 2026-12-12**, following the audit in [175](phase-b-dynamic-topology/175-b10-physical-screen-audit.md). The original B gate still requires explanation of large transients and complete selected source/flow accounting. Historical FAIL/HOLD, numerical reference accuracy, energy guards and hard safety caps retain their original meanings.

| Approved use | Boundary |
| --- | --- |
| Actual Jet 17 °C | Diagnostic warning inherited from R12Zero. Keep real-Jet thermal HOLD for unresolved exterior history and local mixing. |
| Actual Jet 2.5 Q | Diagnostic flag. Release as a standalone blocker only for the passing paced window and B05c-0011a samples 20/40 where the independent reference exceeds it. Retain the 4.96427 Q historical failure and unsampled excursions for attribution. |
| R10 | Accept the paced nominal comparison only on its documented layout, six-tick clock, window and observations. Preserve other nominal, temporal and open-passive issues. |
| FanLong | Accept paced B-v4 R03/R04 stage and off-recovery coverage only. Preserve ordinary-clock thermal HOLD, cap and energy failures, bathroom drift and distinct R02 obligations. |
| R01 | Treat the deliberately imposed, witnessed cycle-zero pressure exceedance as explained input in the recorded trials. 0082 also credits bounded signed decay and selected execution at 600/1600/4000 Pa, including observed reversals. The retrospective 1% diagnostic remains descriptive. Post-start pressure, flow and temperature flags remain open for D. |

### Research proposals and rejected approaches

- **Earlier evidence for the approved integration candidate.** Grid IC(0)-GMRES with balancing on eligible groups and an independently costed schedule. [171](phase-b-dynamic-topology/171-b10-general-convergence.md) [173](phase-b-dynamic-topology/173-b10-managed-convergence.md) [174](phase-b-dynamic-topology/174-b10-changed-epoch-replay.md)
- **Superseded for general use.** The staged omega trial deteriorated on later solves. The 0044 starter depends on a specific port graph. Diagonal scaling missed flow accuracy, and dropping eligible coarse support missed enclosure modes. Preserve the failed arms and the narrower successes. [162](phase-b-dynamic-topology/162-b10-staged-native-checkpoint.md) [168](phase-b-dynamic-topology/168-b10-fixed-operator-convergence.md) [171](phase-b-dynamic-topology/171-b10-general-convergence.md)
- **Deferred.** Optimization follows numerical acceptance. See [backlog](#phase-4-optimization-backlog-not-prerequisites-to-c).

The following amendments govern historical save scope and the bounded SOR path. Later Krylov research has separate authorization.

## Scope amendment (user decision, 2026-12-07)

The historical `AO_Test` save and its exact 31-cell reproduction are excluded
from acceptance across all phases (including B, D and final review). They
remain historical observations, not PASS. Generalized R01 high-pressure
decay, B v3 defect reproduction, R14-C and other controlled regressions remain
in scope. No requirement to obtain or replay the original save. This explicit
amendment supersedes historical plan language without deleting its evidence.

## Scope amendment (owner decision, 2026-12-08; 0018)

The B04 inter-step SOR24 candidate is the critical path. Powered/dynamic
WeightedJacobi23 qualification is explicitly deferred, not passed; keep the
existing managed and passive B03b support and reject unsupported Native
selection. It is not a prerequisite to B05/B06/D for the bounded SOR path.
Do not infer actual changing in-solve affine epochs from six no-op updates
(epoch 1). Carry this mandatory gate into B05, resolve by B06 before B/D
integrated acceptance. See [59](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md).
No change to original numerical gates, production default or physical scope.

## Owner platform priority (2026-12-09)

RW17 (RimWorld 1.7) is the primary supported development, build and validation target for this project. The owner reports 1.7 has officially released and explicitly directs that 1.6 compatibility is desirable only when incidental: it must not constrain architecture, optimization choices or the critical path. Do not add a 1.6 fallback, conditional implementation or separate test/build campaign solely for compatibility. Do not deliberately break compatibility when no tradeoff is needed; do not remove historical 1.6 files, change package metadata or relocate shared sources as part of this decision. The 1.6/Source directory is still the shared input to the RW17 build. Existing fixture/build identity pins (including 1.7.5028 rev893) are reproducibility constraints for this batch, not a claim about the latest game revision. If a later game build differs, rebaseline explicitly instead of silently weakening the pin. All existing A/B/D gates and Legacy default remain unchanged.

## Bounded decisions and alternatives

The following decisions describe their original validation scope. See [historical checkpoints](checkpoint-history.md) for the associated chronology.

| Decision | Disposition / reason |
| --- | --- |
| Atmospheric correction | Restricted isolated nonducted supports; actual float32 storage energy guard; no blanket legacy deflation. [A design](phase-a-atmospheric-correction/design/01-phase35-a-design.md) |
| MultiAggregate | Experimental; matched controls and guard evidence retained; no production promotion. [Runtime verification](phase-a-atmospheric-correction/verification/10-multi-aggregate-runtime-verification.md) |
| PostSmooth / terminal constant projection | Restricted frozen experiments succeeded on measured supports. Generalization and Jacobi extension deferred, not C prerequisites. [Terminal verification](phase-a-atmospheric-correction/verification/20-native-terminal-projection-verification.md) |
| Base coupling | Prefer guarded implicit unique-port-cell block for C stability candidate; adaptive relaxation and fixed lag alternatives remain comparison records. No universal stability claim. [Study](phase-c-base-coupling/design/23-base-coupling-stationary-study.md) |
| R14-C | Bounded historical B v4 experiment; no higher live divisor, no production fallback to unstable legacy duct case. [Protocol](phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md) |
| Original AO_Test / exact 31-cell replay | OUT OF SCOPE (user-approved 2026-12-07), including B/D/final review. Generalized R01 and controlled defect tests remain in scope. |
| E4 | Measurement complete; clean Coarse solve +90.9%, local simulation step +25.4%; not measured game-wide MSPT. [E4](evidence/E4/22-e4-performance-results.md) |

## Phase 4 optimization backlog (not prerequisites to C)

Use these as options under [4-B](../phase4-performance-optimization/00-master-plan.md#phase-4-b--compare-architectures).
Measure the full pipeline in 4-A before prioritizing a kernel.

1. Recover packed SOR efficiency preserving coefficients and sweep semantics.
2. Reuse assembly workspace and topology metadata with explicit invalidation.
3. Separate numerical execution from diagnostic serialization/full-field evidence checks, retaining actual storage and recovery guards.
4. Consider support classification caching only with validated operator/topology invalidation.
5. Generalized terminal correction and Jacobi extension only if explicitly promoted and revalidated.
6. Dense solve optimization only if larger measured workloads justify it.
7. **Deferred proposal — reuse duct LDLᵀ for symmetric response assembly.** Independent of PCG and outside the GMRES integration path. In [DuctNetwork.cs](../../../1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs), use the final post-throttle Factorise result (order, lv, diag). The forward loop of Solve already gives V = L⁻¹CG in key storage for open positive-conductance ports. Compute one triangle of Y = G − VᵀD⁻¹V per component and mirror after unit scaling for bitwise symmetry. Preserve inactive zeros, full Ys layout and full solves for F0s, throttle prediction and FinishStep. No new factorization.
   - Profile response assembly first. For m active ports on n component keys, replacing m global backward traversals and indexed reads with m(m+1)/2 weighted dots of length n costs O(nm²) work and about 8nm scratch bytes for dense V plus a reusable scaled column. Compare against actual sparse fill, zero skips, component slicing overhead and whole-step time. Many ports on sparse networks may lose.
   - Require independent checks of PSD, expected conservation and null modes, structural zeros, diagonal cancellation and flow agreement with direct solves, including shared keys, closed ports and throttled branches. The existing 1e-300 pivot floor makes positive stored pivots insufficient evidence. Keep asymmetry guards until downstream paths are verified. No change to acceptance.
8. **TR-0002 backlog — bit-identical multicore exterior SOR (low priority, kept by owner request).** Parallelize the Recovery bounded solve's exterior red/black SOR per colour, the observe maxima and the full-array copies, and reuse the per-cut buffers. On Tiia after TR-0002a, these stages take ~15–18 ms of a ~75 ms worker cut (exteriorSor ~5.5, store ~3.4, observe ~2.7, entry ~4.4). The expected saving on 20 logical cores is ~10–12 ms. It is not needed for the current budget, but the owner wants it eventually. Preconditions: a test showing bit-identical pressure and flow to the serial path, rows ordered within each colour, and ordered or deterministic reductions for maxima and flow sums. It must not change coefficients; coefficient precomputation is a separate, non-bit-identical item.

Inherited physical-model changes remain out of scope unless required by an existing gate or separately approved. See original gate contract and simulation model reference.

## B03b decisions (accepted bounded closure)

| Decision | Disposition |
| --- | --- |
| Dynamic schedule | 23/24 sweeps, six real updates, coarse before coincident updates, last update before last sweep; terminal probe restored. No extra sweeps. |
| Epoch | Exact represented coefficients, response, support, topology and relaxation identity. Do not use a relative threshold as a version key. Reassemble each window. |
| Smoother | SOR24 and explicit WeightedJacobi23 (binary32 2/3) PASS in bounded fixture; unit Jacobi23 HOLD. No default change or universal optimal weight claim. |
| Choke reset | Reconcile represented face/sky and signed RHS before resetting caches; preserve positive repack signal. Detached manufactured override retired after evidence preserved. |
| Transaction | Own coefficient and pressure/Record mutation set after setup; restore on rejection, not full-step rollback. No unsafe Legacy fallback. |
| Physical checks | Existing one-cycle transport equations unchanged. Legacy 50 m/s regional exceedance retained in reports; 120 m/s frozen experiment cap is not a gameplay quality approval. |
| Cleanup | Seven reusable B03b partials isolated in Regression/B03b; historical offline readers retained; one-shot Native manufactured entry retired. Generalizing fixture-only adapter belongs to B04. |

The [closure](phase-b-dynamic-topology/43-b03b-closure.md) preserves numerical
and physical coverage gaps; actual RHS/sky change and arbitrary prepared
network support must not be inferred from detached controls.

## B04 decisions (0018 owner-approved scope disposition)

| Decision | Disposition |
| --- | --- |
| SOR24 critical path | Bounded B-v4 fixed165 accepted in 0015; 0016 rollback 2/2; commit `e246a39556c9e65e5a386f563c183d36d6962c79`. Keep fixed trial omega and 2000 Pa envelope fixture-specific, not universal settings. |
| Joint basis | Reuse A classifier, disjoint constant indicators, raw affine response with bounded symmetric correction preconditioner; no extra solver or duplicate correction. Retain energy/residual checks and documented optional trial discard. |
| Powered/dynamic WeightedJacobi23 | HOLD/NOT RUN, explicitly deferred by owner. Offline 9/24 does not authorize Native support. Revisit only with separate measured justification and approval; no parity research prerequisite to SOR path. |
| B04 diagnostic organization | Retain isolated v1/v2 adapters and historical readers for B05 reuse/replay; do not enable on normal maps. Consolidate or retire fixture-only probes before final upstream promotion; no common-source relocation. |


## Evidence and commit boundary

Preserve working changes. Record the actual source revision and relevant staged, unstaged and untracked inputs, build identity (DLL SHA-256 and MVID), fixture, request, expected and observed disposition, artifacts and limitations in the topic record. Verify provenance and manifests. Keep large archives and logs outside Git. Distinguish proposed, implemented, managed-tested, Native-tested, reviewed and admitted work. Commit only at a logically validated boundary with owner authorization. The [original discipline](checkpoint-history.md#update-discipline) documents the earlier workflow.

### Commit units for later upstream curation — owner decision 2026-12-16

`phase35-trial` is working history. The upstream PR will be rebuilt on a new
branch from upstream/main by picking commits, as the Phase 5 plan describes.
Existing commits are not rewritten. From now on:

- One behavior change per commit: one TR letter step (a, b, …) per commit.
  Do not combine two TRs or squash steps.
- Separate commits by kind and prefix: `fix:`/`feat:` for a behavior change
  with its tests; `diag:` for diagnostics, logging and timing; `trial:` for
  trial-build-only behavior (such as TR-0003 auto request); `docs:` for
  dev-docs records and evidence. Only `fix:`/`feat:` are upstream candidates.
- Each commit builds and its tests pass on its own, so a picked commit stands
  alone.
- Build output (obj, DLL, PDB) stays out of commits, as now.

Examples of the old pattern this replaces: `67b28b7` (TR-0001a–e in one commit),
`314217b` (TR-0005 diagnostics with the TR-0007a behavior change), `7d21cfe`
(admission change with solve-stage timing).
