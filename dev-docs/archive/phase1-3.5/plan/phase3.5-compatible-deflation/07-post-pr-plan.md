# After the stage-1 PR — rebase and refactor plan

**2026-12-17 · status: ready to start on the owner's go · owner of the decision: 형석 (FennexFox)**

Upstream PR: [h7lu/Atmosphere_Overhaul#10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10),
head `FennexFox:stage1/duct-recovery` at `1831b72` (5 commits on upstream
`ecb798d`), opened 2026-12-17, open and unreviewed at the time of writing.
The stage-1 work itself is described in
[06-stage1-pr-handoff.md](06-stage1-pr-handoff.md).

## Owner direction this plan carries out

- After the PR and before development resumes: rebase the dev branch onto
  the cleaned stage-1 branch, then refactor (harness code into tests, split
  large files, remove `#if` leftovers, isolate trial/diagnostic tools) and
  archive the fork docs.
- The dev branch keeps the Duct Recovery setting **on by default**; upstream
  (stage 1) keeps it off.
- Recovery runs at 1x only (TR-0017); Legacy at other speeds.
- No solver, physics, acceptance or production-behaviour change in this work.
  It is restructuring only. Anything else goes to the owner (AGENTS.md §3).
- **Folder layout stays the same as upstream (owner decision 2026-12-17).**
  The dev refactor splits and cleans up files only. Merging the 1.6/1.7
  split and tidying the Native/WebGPU locations is a separate layout step
  proposed upstream first (see "Layout step" below).

## Starting point (measured 2026-12-17)

- `phase35-trial` (`90d1d54`, local; origin at `5e9a334`): the dev branch.
  Its source differs from `stage1/duct-recovery` by about 527 files /
  77,000 added lines. Almost all of that is fork-only material: the
  `Regression/` harness (B03b, B06, PhaseA, PhaseB …), `Debugging/Regression*`,
  `TrialAutorun.cs`, `PatchDiagnostics.cs`, `AtmosphereMapComponent.Regression.cs`
  (2,100 lines) and `.RegressionFixture.cs` (1,510), the trial flow and cut
  logs, `Tests/RuntimeRegression`, `Tests/B10NoCoarseSchedule`,
  `Tests/ElapsedTime/CostProbe`, and dev-docs.
- Experiment symbols still compiled into dev sources: `AO_B10_BOUNDED` (208
  sites), `AO_B10_RECOVERY` (155), `AO_B10_GMRES` (43), `AO_B10_STRUCTURE`,
  `AO_B10_LOCAL_COMPARE`, `AO_B10_INTERVAL`, `AO_B10_INTERIOR` (24–31 each),
  `AO_B10_RECOVERY_AMOUNTS`, `AO_B10_PCG_COMPARE`. Stage 1 has none of them;
  it keeps only `RW17` and `BURST_AOT`.
- Largest production files: `AtmosphereMapComponent.cs` (4,856 lines on dev),
  `LocalAtmosphereEngine.cs` (2,079), `AtmosphereGasManager.cs` (1,795),
  `DuctNetwork.cs` (1,162), `GuardedPortBlock.cs` (1,109).
- No behaviour changed on `phase35-trial` after the TR-0018 build (`1a169b7`);
  later commits are docs and ignore files only.

## Recommended approach: rebuild dev from stage 1, do not replay history

A literal `git rebase` of `phase35-trial` (hundreds of commits, many touching
code that stage 1 rewrote or removed) onto `stage1/duct-recovery` would
conflict on almost every step and reintroduce the trial tooling. Instead:

1. **Archive the old dev branch.** Tag `archive/phase35-trial` at its tip
   (annotated, pushed) so every commit, experiment and evidence path stays
   reachable. Keep the branch itself until step 6 is verified.
2. **New dev branch from stage 1.** Create `dev` (name to confirm with the
   owner) from `stage1/duct-recovery`. If PR #10 changes during review,
   merge or rebase `dev` onto the updated head; `dev` is the only branch that
   follows the PR.
3. **Flip the default for dev only.** One commit: `ductRecovery` default true
   (`AtmosphereOverhaulSettings`), README/setting tip unchanged apart from the
   default. Keep it a single, easily revertible commit so it never leaks
   upstream.
4. **Bring back only what development still needs, outside the mod assembly.**
   - Docs: move `dev-docs/` from `phase35-trial` as an archive
     (`dev-docs/archive/phase1-3.5/…`), plus a short new live roadmap.
     Rewrite AGENTS.md's "Active phase" block to point to it.
   - Agent config (`.codex/`, `.claude/agents/`) and ignore files: copy as is.
   - Trial autorun: a separate dev-only assembly or a `Debugging/` file set
     excluded from Release builds, never in the shipped DLL. Re-create it from
     `d4337be:1.6/Source/AtmosphereOverhaul/Debugging/TrialAutorun.cs` and the
     scratch `LegacyCompareShim.cs` pattern rather than copying the old
     partials that reach into the map component.
   - Runtime regression harness (`Regression/`, `Debugging/Regression*`,
     `Tests/RuntimeRegression`): do not port by default. It drove the
     phase-3/3.5 fixtures (B v4 vent, BIndependent …) and is large. Port a
     piece only when a concrete next task needs it, into a test assembly that
     links production sources the way `Tests/AffinePortLayout` does.
   - `AO_B10_*` symbols: none come back. If a test still needs a variant,
     express it as a test-side seam, not a production `#if`.
5. **Refactor in small, behaviour-neutral commits on `dev`** (each builds and
   passes the managed tests):
   - Split `AtmosphereMapComponent.cs` and `LocalAtmosphereEngine.cs` into
     partials by concern (tick and ownership, save/load, ducts, public API).
   - Remove the test-only readers left in production (see 06 "Remaining
     steps": `RecoveryWarmup.NoteBasis`/`Basis()`, the warm-ups' `State()`,
     `AffineDynamicSolve` `packedTiming`, `AutoRecoveryState()` /
     `recoveryRequestRefusal`) or move them behind test-only accessors.
   - Fold `AffineRequest.Direct` (always true).
   - Move Recovery player notices to Keyed strings.
   Each of these could also go upstream later as a follow-up PR; keep them
   independent of the dev-default commit.
6. **Verify and switch.** On `dev`: build 0 errors; managed suites as in the
   PR's Testing table (AffinePortLayout, NativeDuctPreparation,
   CoupledPressure, GuardedPortBlock, DynamicGuardedSolve,
   DuctPreparationIdentity, DynamicOperatorEpoch, DynamicNativeTransaction,
   AtmosphericSupport, ElapsedTime Sources/MapAdmission/Transfer); then one
   in-game 1x run of `AO_Trial_Tiia` for 3,600 ticks with the new autorun and
   a room/grille sampler, compared with `AO_DevTools\stage1-tools\parity.py`
   against the stage-1 smoke logs (no faults, no quarantine, rooms within the
   documented run-to-run envelope). Then make `dev` the branch new work
   starts from and retire `phase35-trial` (branch deleted, tag kept), on the
   owner's go.

## Layout step (upstream first)

Owner decision 2026-12-17: the 1.6/1.7 unification and the Native/WebGPU
location cleanup are proposed to upstream as their own PR before `dev`
changes its layout.

- Scope: unify the split between `1.6/` and `1.7/` (today the 1.7 project
  compiles `1.6/Source/**` with `RW17`; `Native`, `Compat`, `Defs` and
  `Languages` are split per version folder, see `LoadFolders.xml`) and move
  native libraries such as WebGPU to one location. Package it together with,
  or alongside, the open WebGPU move PR
  [h7lu/Atmosphere_Overhaul#5](https://github.com/h7lu/Atmosphere_Overhaul/pull/5)
  (`webgpu_reloc`).
- Order: after the dev rebuild (steps 1–6 above) or in parallel with it, but
  never inside the dev refactor commits. Prepare it on its own branch from
  upstream `main`; push and PR only on the owner's go.
- Once the maintainer accepts it, `dev` follows the merged layout.
- If the maintainer does not respond or declines, stop and re-decide with the
  owner whether to apply the layout change in `dev` only.
- This revises the 2026-12-09 platform decision ("do not relocate shared
  sources") only through this upstream path; it does not authorize moving
  shared sources in `dev` on its own.

## Install and environment notes

- Installed dev mod: `RimWorld\Mods\Atmosphere_Overhaul_Dev`. WebGPU lives at
  the root `Native\WebGpu` (fork layout, upstream PR #5 `webgpu_reloc`).
  Stage 1 and upstream look in `1.6\Native\WebGpu`, so a build from `dev`
  (based on stage 1) loads WebGPU only if `webgpu_reloc` is merged into `dev`
  or a copy sits under `1.6\Native\WebGpu`. Decide this in step 2: merging
  `webgpu_reloc` into `dev` is the smaller change. Check the log for
  `GPU climate engine: WebGPU/FP32` after every install.
- Before each install or launch: `Get-Process RimWorld*` must be empty.
  Never overwrite saves; new saves under new names only; never touch
  ModsConfig.
- Build: `AO_DevTools\stage1-tools\build-stage1.ps1 -Root <tree> -Name <n>`;
  autorun: `AO_DevTools\Run-AOTrial.ps1` (needs a build with an autorun).

## Risks

- PR #10 review may ask for changes; keep `dev` rebasable on the PR head and
  do not stack refactors into the PR branch without the owner's go.
- Dropping the runtime regression harness removes the fixture replays used
  as evidence in phase 3/3.5; they stay reachable through the archive tag.
- The dev-default commit must never be included in an upstream PR.

## Stop conditions

Stop and ask the owner if a refactor step would change behaviour, test
counts or save format, if a needed dev tool cannot live outside the mod
assembly, or if PR #10 is closed or substantially reworked upstream.
