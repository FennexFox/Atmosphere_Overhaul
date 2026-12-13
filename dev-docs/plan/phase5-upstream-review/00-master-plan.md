# Phase 5 — final verification, upstream contribution and release preparation

## Entry and objective

Prepare the upstream contribution and the maintainer’s release candidate
from one verified revision. Track their readiness separately.
A source change may be ready for review while activation or distribution
remains unresolved.

Bring the [Phase 3 evidence](../phase3-runtime-regression/09-review-validation-closure.md),
reviewed [Phase 3.5 results](../phase3.5-compatible-deflation/00-master-plan.md)
and [Phase 4 measurements](../phase4-performance-optimization/00-master-plan.md).
Review any proposed deferral and its impact explicitly against the
[contract](../phase3.5-compatible-deflation/02-regression-matrix.md) and
[owner decisions](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-decisions).
Check the [handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md)
for unresolved dependencies. This plan grants no activation or publication.

## Prepare the review candidate

- Identify the intended upstream revision. Inspect intervening pressure,
  duct, topology, temporal and runtime changes before a reviewed rebase
  or merge. Keep logical commits for the fix, safety boundaries and
  maintainable regressions. Remove temporary probes and dependencies on
  test-only code from production. Keep diagnostics off by default.
- Preserve the shared source layout, Native/WebGpu structure, package and
  assembly names, defaults and tracked artifact policy. Exclude local
  tools, generated output, saves and logs. Audit the actual upstream diff.
- Build and test RW1.7 Release after cleanup. Record revision, loaded
  DLL identity, settings, game version and module dependencies. Under the
  [platform decision](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-platform-priority-2026-12-09),
  1.6 compatibility is incidental. Preserve shared sources in `1.6/Source`.
  Do not require a separate 1.6 campaign or claim untested compatibility.

## Stage the release candidate

Use the [isolated deployment procedure](../phase0-development-environment/00-master-plan.md)
to stage a clean runtime package outside the repository. Assemble from
verified outputs and required assets. The checkout contains tracked DLLs
and build intermediates. Record the file manifest, hashes, build options
and the loaded assembly MVID so stale copies are detectable.

- Check [mod metadata](../../../About/About.xml), the Harmony dependency
  and [load folders](../../../LoadFolders.xml) against the staged files.
  Include the main and global engine assemblies, definitions, patches,
  translations, textures, asset bundles, Native/WebGpu payload and applicable
  compatibility modules. Document which optional combinations were tested.
- Exclude source, test tools, local settings, logs, saves, build intermediates
  and Workshop publishing identity from the isolated copy. Leave upstream
  metadata and Workshop files untouched. Enable only one copy of
  `acutus.AtmosphereOverhaul.release` and restart.
- Check a clean install and upgrade from the previous supported setup on
  disposable copies. Verify startup, actual solver selection, existing save
  load, save/reload and the package replacement steps required for rollback.
  Rehearse restoring the previous package and pre-upgrade save on fresh state.

## Verify the staged build

1. Use the isolated B v4 Legacy control to establish the failure. Verify the
   candidate's response on B v4 and the independent complex powered layout
   under ordinary clocks. Repeat longer stability and matched performance
   checks. Verify signed pressure and flow, temperature, wind, damage,
   accepted transfers, unaffected rooms and synchronized cadence together.
2. Repeat applicable [canonical R01–R14](../phase2-native-duct-pressure/02-regression.md)
   and targeted 3.5/4 regressions within approved limits. Cover controlled
   transients, topology, boundaries, mixed regions and relevant temporal,
   packed or adaptive paths. Preserve every disposition, including blocked
   or untested cases. Keep generalized R01 mandatory and the original
   AO_Test save excluded. Past launch permissions do not carry over.
3. Check save compatibility on disposable copies, edits, pause, reload,
   memory bounds, rejection before mutation, fault behavior and recovery.
   Verify selection without a regression harness. Never retry on partially
   mutated state. Keep Legacy default pending a separate decision. Its
   known instability limits its use as a fallback.

A cleanup, rebase or packaging change can invalidate prior evidence. Return
numerical or safety regressions to B, accounting issues to D and sustained
performance gaps to Phase 4. Verify the resulting revision again. Identify
what was repeated and justify any carried evidence.

## Upstream contribution

Prepare a reviewable patch and proposed PR title and body with minimal
reproduction, root-cause evidence and uncertainty, derivation, change
rationale, build instructions, final regression matrix, benchmark summary,
compatibility limits and rollback. Link claims to evidence. Check licenses
and obtain permission before sharing user material or external references.
After an authorized submission, track review feedback and verify revisions
against the same affected gates. Identify any difference between the
reviewed, merged and staged revisions.

## Release handoff and exit review

Prepare release notes for players covering the symptom, intended version,
activation, dependencies, known limits, save precautions, upgrade and
rollback. Give the maintainer the staged manifest, assembly identities,
test and performance results, unresolved issues and rollout recommendation.

Report **upstream review readiness** and **release readiness** separately
with evidence and blockers. A successful build or merged PR cannot establish
playability. Withhold a playable-release recommendation if the packaged
path is unreachable in ordinary use, unverified, or differs from the build
that passed. Revalidate affected checks after any change in rollout settings
or package contents.

Keep comparison controls, activation and default selection subject to
owner and maintainer review. Opening a PR, publishing a release and
updating Workshop each require explicit authorization.
