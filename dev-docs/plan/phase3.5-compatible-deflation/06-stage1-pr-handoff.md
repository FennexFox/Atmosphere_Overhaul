# Stage-1 upstream PR — handoff

**2026-12-17 · stage-1 series committed locally (`d4337be`, `09753cf`, `ea61dec`, `76e213c`, `1831b72`; not pushed) · Legacy comparison against `main` done · next: owner review, then push and PR on the owner's go**

This is the live handoff for preparing the first upstream PR ("stage 1") of
the Duct Recovery solver. It supersedes the "Current decision" in
[01-progress-and-handoff.md](01-progress-and-handoff.md) for this track.
Owner decisions are recorded in
[03-decisions-and-backlog.md](03-decisions-and-backlog.md); the dated TR
entries there are authoritative where this note is shorter.

## Goal

Deliver the Duct Recovery solver (the Phase 3.5 fix for violent duct airflow
reversals and cooling between complex rooms) to upstream
`h7lu/Atmosphere_Overhaul` as one reviewable PR, RimWorld 1.7 only, with
Legacy unchanged and still the default.

## Owner decisions that bind this work

- **1x only.** Players are assumed to run Recovery at 1x. Legacy itself cannot
  keep up above 2x, so full accelerated-speed support is out of scope.
  Above 1x, or when Recovery falls behind (queue full), the map hands over to
  Legacy through the TR-0008c path and re-enters after a calm hour at 1x
  (TR-0017). Entry with an inherited seed flow above the working limit runs a
  flow warm-up at MaxQ 200 Q until it is within the limit (TR-0018).
- **Default.** Upstream/stage 1: Legacy default; mod setting
  "Duct Recovery solver (experimental)" (`ductRecovery`, Scribe key
  `ductRecoveryExperimental`), off by default; when on, a player home map
  requests Recovery on load. Dev branch (`phase35-trial`): Recovery stays on
  by default (no setting there yet).
- **Cleanup scope "전부 정리" (clean everything).** Fold all regression and
  experiment build gates and delete dead code, area by area, each area verified
  with build, tests and a Tiia autorun.
- **Stage 1 as a continuous PR series** ("1단계 전체를 연속 PR로").
- **Commits.** One logical step per commit, each building and passing tests;
  prefixes `feat:`, `fix:`, `diag:`, `trial:`, `docs:`, `chore:`; never commit
  obj files, `1.7/Assemblies` DLL/pdb or saves; no squash/amend/rewrite unless
  the owner asks. **No push and no PR without the owner's explicit go.**
- **After the PR** and before resuming development: rebase the dev branch onto
  the cleaned branch, then refactor (move harness code into tests, split large
  files, remove `#if` leftovers, isolate trial/diagnostic tools) and archive
  the fork docs.
- Saves: new saves under new names only; never overwrite existing saves; never
  touch ModsConfig.

- **Setting off (owner decision 2026-12-17):** turning the setting off hands
  any running Recovery map (including one restored from a Recovery save) to
  Legacy through the TR-0008c handoff, with no re-entry until the setting is
  on again. Verified in game (see below).
- **PR shape (owner decision 2026-12-17):** the three existing stage-1
  commits go upstream as they are; the PR description gives the review order.
  Draft: `AO_DevTools\stage1-tools\PR-draft.md`.

## Layout

| Where | What |
|---|---|
| `C:\Users\techn\source\repos\FennexFox\Atmosphere_Overhaul` | main checkout, branch `phase35-trial` (dev; Recovery on by default) |
| `...\Atmosphere_Overhaul-stage1` | `git worktree`, branch `stage1/duct-recovery`, based on upstream `ecb798d` |
| `...\AO_DevTools` | not a git repo; trial runner, logs and the stage-1 helper scripts |
| `AO_DevTools\stage1-tools\` | `build-stage1.ps1`, `verify.ps1` (dev), `parity.py`, `tr6.py`, `unifdef.py`, `resync-stage1.sh` |
| `AO_DevTools\artifacts\trial-logs\` | every autorun log quoted here |

Remotes: `origin` = FennexFox fork, `upstream` = h7lu. Nothing from this
track is pushed.

### Commits

`phase35-trial` (local, unpushed): `1bc851a`, `db05c60`, `fa59f24`, `cf0838e`,
`dc3b3f4` (TR-0017), `6986f66`, `1a169b7` (TR-0018), `5fb5f61` (docs), plus
the owner's `daf9be8`, `5e9a334`, and this handoff.

`stage1/duct-recovery` on `ecb798d` (local, unpushed):

| Commit | Content | Verified |
|---|---|---|
| `d4337be` feat: experimental Duct Recovery solver for RimWorld 1.7 | solver, guards (TR-0008/0017/0018), setting, tests; still carries the trial autorun and logs | build 0 errors; APL 80, NDP 17, Sources 46, MapAdmission 14, Transfer 43, CoupledPressure 3/3; Tiia runs in the table below |
| `09753cf` chore: remove the in-game trial tooling | autorun, status, flow/cut-timing logs, interior capture, per-cut warm-up lines; notices renamed into `RecoveryNotices.cs` | build 0 errors; APL 79 (flow-log test removed with the log), others unchanged; reviewer: no behaviour change; smoke runs below |
| `ea61dec` docs: README section | what it fixes, enabling, limits incl. 1x only | — |
| `76e213c` chore: production-role headers, fork ids out of tests | header comments only in 19 production files; test labels lose B0x/B10/TR-xxxx; `Tests/ElapsedTime/CostProbe` removed (drove the excluded B10NoCoarseSchedule project) | build 0 errors; test output identical to `ea61dec` apart from labels and timings (APL 79, NDP 17 pass lines); CoupledPressure 3/3, GuardedPortBlock 29/29, DynamicGuardedSolve 15/15, DuctPreparationIdentity 8/8, DynamicOperatorEpoch 6/6, DynamicNativeTransaction 4/4, AtmosphericSupport 51; Sources 46, MapAdmission 14, Transfer 43 |
| `1831b72` docs: README reproducing layout | indoor–outdoor ducts plus two rooms joined by an ordinary vent, fan off | — |

The original plan split stage 1 into foundation → Recovery → safety guards
(TR-0008/0017/0018) → setting → README. The stage-1 tree was produced by
folding the whole dev branch and then cleaning it area by area, so the solver,
its guards and the setting are interwoven in the same files; a retroactive
split into those steps is not feasible without re-deriving each. The series
is therefore the fewest honest steps listed above. Splitting further (if the
owner wants it for review) means rebuilding the series from `ecb798d`
step by step, not slicing these commits.

## How stage 1 was produced (do not rerun)

1. `resync-stage1.sh` mirrored `phase35-trial` source and tests into the
   worktree (robocopy /MIR) and ran `unifdef.py`, which maps every B10 build
   symbol to `RW17` and every diagnostic symbol to false. **Rerunning it now
   wipes all cleanup**, and it also deleted 27 tracked obj files once
   (restore with `git checkout -- 1.6/Source/AtmosphereOverhaul/obj`).
2. Cleanup areas, each built, tested and compared in game:
   ① map harness and regression owner paths (−2,929 lines);
   ② engine experiment adjudication (−6,365);
   ③ mixed files and checkpoints, save format unchanged (−1,631);
   ④ profiler, coupled diagnostics, matrix trace, dead coupled-coarse solve
   path and test-only members (≈ −3,100 production, −1,100 tests);
   then renames (B0x/regression names, ticket ids in comments), the setting,
   trial-tooling removal and the README section.
3. Snapshots and deleted-file copies of each area live in the session
   scratchpad (`C:\Users\techn\AppData\Local\Temp\claude\s\841175925981\scratchpad\pre-area1..4`, `pre-trial`, `removed*`).
   They are temporary; the commits are the durable record.

## Build, test, run

Stage 1 (from the worktree root):

```powershell
powershell -File C:\Users\techn\source\repos\FennexFox\AO_DevTools\stage1-tools\build-stage1.ps1   # "errors: 0"; output $env:TEMP\AO-verify\stage1\out
dotnet run --project Tests/AffinePortLayout -c Release        # 80 lines matching PASS (case-insensitive)
dotnet run --project Tests/NativeDuctPreparation -c Release   # 17
python -B Tests/ElapsedTime/Sources/run.py --scribe "C:/Program Files (x86)/Steam/steamapps/common/RimWorld"    # 46 ^PASS
python -B Tests/ElapsedTime/MapAdmission/run.py                # 14
python -B Tests/ElapsedTime/Transfer/run.py --scribe "C:/Program Files (x86)/Steam/steamapps/common/RimWorld"   # 43
```

`Tests/CoupledPressure` is 3/3 groups after area ④.

Dev (`phase35-trial`): `AO_DevTools\stage1-tools\verify.ps1 -Root <repo> -Full`
— Recovery16/Legacy16/LegacyDiag16 0 errors, AffinePortLayout 56/80,
Sources 46, MapAdmission 14, Transfer 43, RuntimeRegression 1297 OK.

Install a build (RimWorld must not be running — check `Get-Process RimWorld*`):
copy `AtmosphereOverhaul.dll` and `AtmosphereOverhaul.Perf81.dll` from the
build's `out` folder to
`C:/Program Files (x86)/Steam/steamapps/common/RimWorld/Mods/Atmosphere_Overhaul_Dev/1.7/Assemblies`.
The installed dev mod's `1.7/Languages/English/Keyed/Interface.xml` currently
holds the stage-1 version (adds the setting strings; harmless for dev).

### Autorun (`AO_DevTools\Run-AOTrial.ps1`)

Needs a build containing `Debugging/TrialAutorun.cs`: every `phase35-trial`
build and stage-1 `d4337be`. For later stage-1 commits, build a throwaway copy
of the tree with `TrialAutorun.cs` from `d4337be` added back and its
`RecoveryFallbackState()` reference replaced by
`recoveryFallback ?? "none"` (that is how the final smoke runs were made;
never commit it). Uses the installed
mod list as is; quits on its own; copies `Player.log` to
`artifacts\trial-logs\<LogName>`.

`-Save <name> -Ticks N -TimeoutSeconds S -LogName x.log [-SaveAs new]
[-Speed 1|2|3] [-NormalAt ticks] [-Explode ticks] [-PlaceCheck] [-RecoveryOff]`

- `-NormalAt` returns the game to 1x after N ticks; `-Explode` triggers a
  test explosion; `-RecoveryOff` turns the stage-1 setting off for the run
  (in memory; the settings file is not written; the dev build ignores it).
- Saves: `AO_Trial_Tiia` (the trial colony; it already carries a Recovery
  checkpoint), `AO_Trial_Tiia_Legacy`, `AO_Trial_Tiia_stage1a3` (stage-1
  save/reload witness). The mod pack of these saves is why runs must use the
  installed mod list.

### Comparing runs

`python AO_DevTools\stage1-tools\parity.py base.log cand.log` compares room
samples, grille flows, cut counts, faults and worker timing, and prints room
envelopes. Baselines: `baseline-phase35-1bc851a.log`,
`baseline2-phase35-cf0838e.log` (Tiia, 1x, 3,600 ticks).

Run-to-run variance of the **same** build: up to 1,149 Pa in the freezer
(room (90,194)) and 44 Pa elsewhere. The freezer pressure oscillates, so
compare its envelope (min/mean/max) instead of samples: the two baselines span
−1,155 … 1,608 Pa. Accept a candidate when: no faults or quarantine, cut count
equal (590 in 3,600 ticks), non-freezer mean-pressure differences within
~45 Pa, freezer envelope within the baseline span, worker timing not worse.

| Run | Faults | Worker avg/max ms | Freezer envelope Pa | Max non-freezer Δp |
|---|---|---|---|---|
| baseline 1 / 2 | 0 | 80 / 537 | −321…1,270 / −1,155…1,608 | 44 |
| folded | 0 | 89 / 520 | −246…1,457 | ≤45 |
| area ① / ② / ③ | 0 | 68 / 417, 72 / 470, 72 / 458 | in span | ≤45 |
| area ④ | 0 | 72 / 475 | −292…1,484 | 22 |
| setting on | 0 | 70 / 458 | in span | 19 |

Final smoke on `09753cf` + autorun shim (no room/flow comparison possible,
the flow logs are gone): `parity6-stage1-final.log` (1x, 3,600 ticks, no
faults); `final-2x-then-1x.log` (handoff "game speed above 1x" at once,
re-entry 2,500 ticks (one calm hour) after returning to 1x, pressure warm-up 9,846 Pa settled
at cut 4, flow warm-up settled at cut 3, no quarantine);
`final-setting-off-2.log` (handoff "Duct Recovery setting is off", no
re-entry). `final-setting-off.log` hung after the load before the first game
frame and was killed by the runner; the identical rerun passed. This is the
second such one-off load hang with this mod pack (the first was a dev-build
2x run), not reproduced.

Setting-off runs (`setting-off-tiia.log`, `setting-off-checkpoint.log`):
Recovery restored from the checkpoint, then "handed map 0 to Legacy …
(Duct Recovery setting is off); delivery debt none", no re-entry, no AO
errors. Area ③ save/reload: `AO_Trial_Tiia_stage1a3` reloaded with
"Recovery restored from checkpoint" and ran 1,200 ticks clean.

## Remaining steps

1. **Owner:** review the PR draft (`AO_DevTools\stage1-tools\PR-draft.md`)
   and approve the push of `stage1/duct-recovery` to the fork and the PR to
   `h7lu/Atmosphere_Overhaul` `main` (keep the fork's attribution lines at the
   top of the body). Nothing else blocks the PR.
2. Done on 2026-12-17: Legacy comparison against `main` (below), header
   comments and fork test names (`76e213c`), PR draft Problem rewritten from
   the owner's correction (indoor–outdoor ducts plus two rooms joined by an
   ordinary vent, fan off; no exact fixture layout).
3. Optional before the PR (small, test-only or wording; none changes
   behaviour):
   - test-only readers left in production: `RecoveryWarmup.NoteBasis`/`Basis()`
     (still called every cut, never read), the warm-ups' `State()`,
     `AffineDynamicSolve` `packedTiming` (production passes null),
     `AutoRecoveryState()` and `recoveryRequestRefusal` (read only by it);
   - `Tests/ElapsedTime/Trial.cs` may be fork-only tooling; some test
     summary lines still name fork ids such as "B04c" or "B03a" in counts;
   - player notices in `RecoveryNotices.cs` are hard-coded English (not
     Keyed) and the refusal notice shows raw solver reasons.
4. After the PR: rebuild the dev branch from the cleaned branch, refactor and
   archive the fork docs: steps, verification and risks in
   [07-post-pr-plan.md](07-post-pr-plan.md). PR opened 2026-12-17 as
   [h7lu/Atmosphere_Overhaul#10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10).

## Known risks and limits

- In-game witnesses missing: the TR-0018 relaxed 200 Q path and the TR-0017
  queue-full branch are covered by unit tests only.
- `Tests/ElapsedTime` fails without `--bounded-gap`; `Tests/B10NoCoarseSchedule`
  (MapMic) does not compile — both pre-existing.
- Area ④ dropped the manual-only `Boundary.cs` check that a save split at
  offsets 1..11 equals a continuous run; no runner called it.
- The freezer pressure oscillation is inherent run-to-run variance, not a
  stage-1 regression; see the envelope criterion above.
- RimWorld 1.6 is not installed here, so the 1.6 project was never built.
  Both upstream `ecb798d` and stage-1 `ea61dec` compile with 0 errors when the
  1.7 project is built without `RW17` (the 1.6 code paths against 1.7
  references); real 1.6 references remain unverified.
- Legacy equality with the setting off is not proven. Equal-input in-game
  comparison (scratch builds `legcmp-ecb798d` / `legcmp-ea61dec`, each with
  the throwaway `LegacyCompareShim.cs` sampler, `AO_Trial_Tiia_Legacy`,
  3,600 ticks at 1x, two runs each, logs `legcmp-*-{1,2}.log` in
  `AO_DevTools\artifacts\trial-logs`): 0 AO faults; Legacy on Tiia is not
  repeatable on one build, so cross-build differences (room |dp| 17.7–26.1 kPa,
  grille |dQ| 148–185) only stay within `main`'s own run-to-run spread
  (20.0–20.2 kPa, 165–169). A first attempt ran with WebGPU missing (the
  upstream loader reads `1.6/Native/WebGpu`; the fork install has it at the
  root) and was discarded as `legcmp-ecb798d-1-nowebgpu.log`; the rerun used a
  temporary `1.6\Native\WebGpu` copy in the installed mod, removed afterwards.
  Upstream ships WebGPU under `1.6/Native`, so stage 1 does not need the
  fork's WebGPU move commit. A bit-level managed check of a Legacy step was
  not run (upstream has no test harness for the full engine).
- `AffineRequest.Direct` is now always true and could be folded later.
- `Tests/B10NoCoarseSchedule` (does not compile, fork experiment) is left
  out of stage 1; it remains on `phase35-trial`.
- Rare load hang of the trial mod pack (two one-offs, see above): the runner
  kills the game after its timeout; rerun once before suspecting a build.

## Agents

Roles are in [AGENTS.md §7](../../../AGENTS.md#7-agents--delegation); the
Claude Code definitions are in `.claude/agents/` and the Codex ones in
`.codex/agents/` (explorer, worker, investigator, analyst, reviewer). The root
owns builds, installs and game launches; never run two RimWorld launches or
builds against the same output at once.
