# Phase 3.5 — progress and handoff

**2026-12-15 · B/C and GeneralDuct technical exit retained · limited trial readiness verification pending · D01–D03 next**

## Current decision

**Stage-1 upstream PR (2026-12-17).** The active track is the first upstream PR of the Duct Recovery solver. Its live handoff is [06-stage1-pr-handoff.md](06-stage1-pr-handoff.md): branch `stage1/duct-recovery` was pushed and opened upstream as [h7lu/Atmosphere_Overhaul#10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10) on 2026-12-17. The next track, rebuilding the dev branch from it and refactoring, is planned in [07-post-pr-plan.md](07-post-pr-plan.md) and starts on the owner's go. The entries below are history for that track.

**Trial track (2026-12-16).** Restricted Tiia trial work is listed by goal in
the [trial work index](trial-readiness.md#trial-work-index). TR-0001 and TR-0002
are done: Tiia runs within the Normal budget. TR-0003 (automatic request on
load) is built and waiting for the owner's Tiia run, which also covers TR-0004
(save/reload lifecycle). Legacy remains the default for the non-trial build.

The owner requested [trial readiness implementation](trial-readiness.md) after
G-0023 and the PR #6 review merge. A focused diagnostics/guidance patch is
prepared on `phase35-trial`; its linked tests,
ordinary Release builds and actual-save Native check are not yet verified.
Keep the trial conditional on the receipt and disposable-save rollback
acceptance. This is a side check, not a new phase or a prerequisite to
independent D accounting. Do not broaden support or waive 0266.

Under [0099](03-decisions-and-backlog.md#b10-0099-owner-delegation--2026-12-13),
the root accepts the bounded RW1.7 opt-in implementation for
[Phase D](phase-d-physical-accounting/README.md). The owner set Normal,
edit and save requirements in [0263](03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14)
and the exceptional overload disposition in
[0266](03-decisions-and-backlog.md#b10-0266-owner-decision--2026-12-14).
The technical exit is delegated. **Legacy stays default. No activation,
release, submission or expanded support.** All B launch budgets are closed.

The accepted B reference is `b61e996` on `feat/phase35-production-admission`.
[351](phase-b-dynamic-topology/351-b10-normal-candidate.md) identifies
the measured Release DLL at `63b1829`, the post-run door guard delta
and tests. Both Normal layouts and Legacy used one DLL. Room B had
6→0 adjacent open reversals and a minimum of 13.903→20.619 °C
on the shared published-open interval. The vent requests took 58/24
ticks to become visible. Both missed their first physical opportunity.
Each layout processed 900 ticks, reached steady service and cleared
whole intervals. Measured queue peaks were 10 and 8 of 24.

The independent numerical and execution reviews and the root audit
support this exit for the tested profiles. The last guard handles
a door opened before construction refresh and removal before service.
Linked tests cover those branches. No new Native run on that delta.
[350](phase-b-dynamic-topology/350-b10-stock-connection.md) separately
identifies the earlier pipe save and actual tracer runs.

**Fork PR cleanup after the tested revision.** Retired terminal R07Release
and R07Replace interventions and launcher switches. Keep the offline
readers for 288 and 297. The restored payment check now only builds
with interval support. Keep the separate checkpoint and receiver controls
for D, including the shared ledger. The RW1.7 project still links shared
sources. Its opt-in switches distinguish historical controls, the candidate
and optional amount tracing. The latter stays off for timing. Rechecked
default, bounded, interval, Recovery and amounts Release builds, linked
transfer and stock save tests, launcher syntax and Python discovery
(1,290 tests, two skipped). No new Native run. Phase 5 still owns the
final packaging and production dependency audit.

**PR #5 review delta.** See [build recipes and review limits](#fork-review-builds).
The review changes runtime code after `c31eeea`. Keep the earlier Native
results pinned to their measured DLL. At D entry identify the actual DLL
and revisit affected checks before transferring credit.

**D entry increment.** [Oxygen verification 0001](phase-d-physical-accounting/01-queued-oxygen-verification.md)
records the ordered oxygen implementation, source-linked and installed Scribe
checks and five build identities. No Native run, support expansion or activation.
The owner approved [general duct integration](general-duct-integration/README.md)
before further D accounting. The oxygen fix is the separate baseline commit.
[G-0023](general-duct-integration/README.md#g-0023--integration-exit-audit)
records the bounded integration technical exit for D. The measured
G-0019 and G-0021b DLLs remain the Native witnesses; the integration commit
does not itself represent a new build.

**PR #6 review follow-up (R02b verified).** See [review ledger](general-duct-integration/pr6-review.md).
All ten review findings have corrections; eight regression commands and
three Release builds passed on the published R02b source. Combined edits
are staged before mask publication while retaining the collecting owner.
Coincident original-cell/species residues are coalesced without a save
format change. Recovery DLL SHA256:
`847e600c71b17b1a5a6a23fb9023045f50c771171736fc05e304b9fe0905cf7d`.
No new Native run; do not transfer Native credit to changed paths without
an applicable check. G-0023 remains historical evidence. No activation.

## Resume

1. Check the [PR #6 review ledger](general-duct-integration/pr6-review.md),
   actual branch, HEAD and local changes, then read the [matrix](02-regression-matrix.md)
   and [owner decisions](03-decisions-and-backlog.md#owner-decisions).
   Review [trial readiness](trial-readiness.md) against the actual patch receipt;
   do not claim gameplay approval from the diagnostic implementation alone.
2. Resume [D01–D03](phase-d-physical-accounting/README.md#reconcile-what-the-game-actually-applied)
   on the reviewed GeneralDuct candidate after the logical integration commit.
   Verify the actual revision, build identity, flags and affected evidence.
   Use G-0019 for the matched published-open symptom and G-0021b for
   multi-fan/network edits and cold continuation: 198 cuts, peak queue 12/24,
   drained, zero saved debt. Reuse source-linked controls where applicable;
   identify the accounting question and missing evidence before any new Native
   run. No generalized debt-bearing Native save or physical acceptance credit.
   Preserve physical holds, support limits and the 0266 exceptional saturation
   gate. D01–D10, Phase 4 and activation remain unexecuted.
3. Return a newly unexplained large transient, invalid operator,
   material input loss or unsafe delivery to B. Do not reinterpret
   historical launch plans as authority for further runs.
4. After D exit review, complete [experiment cleanup](phase-d-physical-accounting/README.md#post-d-cleanup)
   and verify the cleaned build against D before 4-A timing.

## Gate snapshot

| Area | Evidence and limits |
| --- | --- |
| A and C | Preserve [A support](phase-a-atmospheric-correction/21-a-consolidated-disposition.md), E4 and [frozen passive C](02-regression-matrix.md#historical-c-comparison). The current bounded candidate reuses unchanged arithmetic and the independent controls below. Preserve nonport [155](phase-b-dynamic-topology/155-b10-independent-dispatch-checkpoint.md) and late [162](phase-b-dynamic-topology/162-b10-staged-native-checkpoint.md) failures. [249](phase-b-dynamic-topology/249-b10-bounded-open.md) checks the pinned bounded no-coarse replacement. Matched [233](phase-b-dynamic-topology/233-b10-local-comparison.md) declined unmodified replacements. [237](phase-b-dynamic-topology/237-b10-bounded-interior.md), [291](phase-b-dynamic-topology/291-b10-map-mic.md) and [296](phase-b-dynamic-topology/296-b10-choke-factor-budget.md) cover bounded selection, a late direct failure and preselected MIC. [268](phase-b-dynamic-topology/268-b10-bounded-r14.md) covers R14-C under its exposure limit. [274](phase-b-dynamic-topology/274-b10-epoch-transport.md) shows six actual changes within one solve through transport. |
| R01–04 | [263](phase-b-dynamic-topology/263-b10-bounded-r01.md) retains signed decay and post-start physical flags at 600/1600/4000 Pa. Exclude original AO_Test. [259](phase-b-dynamic-topology/259-b10-bounded-r02.md) qualified pinned fan-absent B2 and B v1, 300 and 400 flow joins. The high initial B v1 state required detached first-entry treatment. Fan-installed two-room operation is unqualified. Keep original rejection and [R03/R04 dispositions](03-decisions-and-backlog.md#physical-screen-dispositions). |
| Powered | [240](phase-b-dynamic-topology/240-b10-bounded-powered.md), [280](phase-b-dynamic-topology/280-b10-map-door.md), [284](phase-b-dynamic-topology/284-b10-inflight-grille.md), [289](phase-b-dynamic-topology/289-b10-inside-command.md) and [276](phase-b-dynamic-topology/276-b10-electrical.md) cover selected fan, door, in-flight grille and electrical edits. [245](phase-b-dynamic-topology/245-b10-bounded-split.md) and [265](phase-b-dynamic-topology/265-b10-split-delivery.md) split and rejoin with surviving ports. Preserve [193](phase-b-dynamic-topology/193-b10-immediate-r08-energy.md) physical FAIL and [192](phase-b-dynamic-topology/192-b10-immediate-r08.md) execution HOLD. [264](phase-b-dynamic-topology/264-b10-bounded-fanlong.md) separates ordinary FanLong thermal HOLD from the held result. |
| Other regions and boundaries | [250](phase-b-dynamic-topology/250-b10-inactive-branch.md) inactive R09, [258](phase-b-dynamic-topology/258-b10-bounded-r10.md) R10, [270](phase-b-dynamic-topology/270-b10-special-preflight.md) special exclusion including zero request. Retain [212](phase-b-dynamic-topology/212-b10-jet-exterior.md) Jet HOLD, historical negative controls and applicable special regressions. [292](phase-b-dynamic-topology/292-b10-independent-forcing.md) explains selected pressure drift. [293](phase-b-dynamic-topology/293-b10-branch-delivery.md) and [294](phase-b-dynamic-topology/294-b10-branch-checkpoint-delivery.md) reconcile actual branch receipts. Broader physical model accounting belongs to D. |
| Ordinary use | [351](phase-b-dynamic-topology/351-b10-normal-candidate.md) is the Normal pair. [330](phase-b-dynamic-topology/330-b10-normal-service.md) covers the longer staged fan sequence. Keep [256](phase-b-dynamic-topology/256-b10-accelerated-vent.md) accelerated deficits for 4 and [199](phase-b-dynamic-topology/199-b10-speed-goals.md) provisional. |
| Ownership and failure | [283](phase-b-dynamic-topology/283-b10-settled-issuer.md) settled issuer, [275](phase-b-dynamic-topology/275-b10-support-preflight.md) support limits, [269](phase-b-dynamic-topology/269-b10-map-containment.md) containment, [290](phase-b-dynamic-topology/290-b10-drain-journal.md) drain journal. Keep [whole-cycle recovery](phase-b-dynamic-topology/126-production-admission-recovery-contract.md) separate. No retry on mutation. [227](phase-b-dynamic-topology/227-b10-reset-accounting.md) and [228](phase-b-dynamic-topology/228-b10-delivery-save.md) require survivor and original-cell accounting. [288](phase-b-dynamic-topology/288-b10-retired-grille.md) removed the actual grille. [295](phase-b-dynamic-topology/295-b10-receiver-preflight.md) rejects invalid active ports before source consumption. [297](phase-b-dynamic-topology/297-b10-replacement-owner.md) verified settled replacement and one payment with a live successor. |
| Saves | [345](phase-b-dynamic-topology/345-b10-live-vent-reload.md) cold continuation, [350](phase-b-dynamic-topology/350-b10-stock-connection.md) stock collection and split restore, [351](phase-b-dynamic-topology/351-b10-normal-candidate.md) refusal before file rotation. No hot removal, downgrade or general multi-mod compatibility credit. |

## Evidence boundaries

- **Method.** Bounded interior factor with preselected MIC when required,
  packed exterior SOR, current operator and stored pressure through flow
  publication. [233](phase-b-dynamic-topology/233-b10-local-comparison.md)
  retains full Immediate 36/7 as control. No partially mutated retry.
  Coarse eligibility, safety and physical attribution are separate checks.
- **Selected amounts.** [258](phase-b-dynamic-topology/258-b10-bounded-r10.md)
  joins unrelated-room references and 160 thermal proposals.
  [293](phase-b-dynamic-topology/293-b10-branch-delivery.md) tracks actual
  branch payments. [350](phase-b-dynamic-topology/350-b10-stock-connection.md)
  reconciles 27 taken, 26 paid and 1.000191659 owed across the original
  cells. Preserve the difference between a modeled offer and accepted gas.
  Linked producer checks cover delayed heat, moisture, oxygen, mist,
  mixing, rates and points. Future producer reconstruction in
  [319](phase-b-dynamic-topology/319-b10-producer-boundary.md) remains limited.
- **Physical follow-up.** Preserve R01 under 0082, R08 and Jet flags,
  the 16.855 °C FanLong FAIL and the 500 Pa diagnostic. For the independent
  −662.064 Pa drift use [292](phase-b-dynamic-topology/292-b10-independent-forcing.md),
  [293](phase-b-dynamic-topology/293-b10-branch-delivery.md) and
  [308](phase-b-dynamic-topology/308-b10-ordinary-disjoint.md).
  Thermal forcing accounts for the bulk. D owns model validity, wider
  inventories, spatial spread, redistribution and consolidated regression.
- **Before activation.** [346](phase-b-dynamic-topology/346-b10-independent-entry.md)
  uses distinct stopped, staged and endpoint profiles. A stopped-only
  owner cannot become powered. Supported pipe edits retain all original
  receivers. Unknown hardware, conflicting replacements, unsupported
  producers and special maps remain guarded. GeneralDuct separately covers
  representative transitions in
  [G-0021b](general-duct-integration/README.md#g-0021b-executed-result-and-g-0022-exit-audit)
  and linked controls. All-map exit, wider live UI behavior, compatibility and
  exceptional overload recovery need review before activation. Quarantine
  protects prior saves but prevents saving further progress. Keep containment separate from
  rollback. Never rely on the regression issuer, driver or receipts in play.
  No production packaging credit. Keep accelerated optimization and the
  bounded variable step comparison in [Phase 4](../phase4-performance-optimization/00-master-plan.md).

## Fork review builds

From the repository root use PowerShell with `$game` pointing to the
RW1.7.5028 rev893 directory containing Assembly-CSharp.dll and `$refs`
to the .NET 10 reference pack's ref/net10.0 directory. Use forward slashes
and a trailing slash for each. These commands build without deploying.

```powershell
$base = @('build', '1.7/Source/AtmosphereOverhaul.csproj', '-c', 'Release',
    "-p:RimWorld17Dir=$game", "-p:Net10RefDir=$refs")
$candidate = @('-p:B10ImmediateIntegration=true', '-p:B10StructureTrial=true',
    '-p:B10InteriorIntegration=true', '-p:B10BoundedDirect=true',
    '-p:B10IntervalTrial=true', '-p:B10NormalRecovery=true')
foreach ($arm in 'Legacy','Recovery','Amounts') {
    $out = Join-Path $env:TEMP "AO-review/$arm"
    $flags = @()
    if ($arm -ne 'Legacy') { $flags += $candidate }
    if ($arm -eq 'Amounts') { $flags += '-p:B10RecoveryAmounts=true' }
    dotnet @base @flags --artifacts-path "$out/artifacts" "-p:OutputPath=$out/out/"
    if ($LASTEXITCODE) { throw "Build failed for $arm" }
    Get-FileHash "$out/out/AtmosphereOverhaul.dll"
}
```

Legacy uses no B10 properties. Recovery compiles the opt-in candidate for
eligible maps. Amounts adds receipt checks for diagnosis only. Keep it off for timing.
At review source `75dbb36`, all three builds and the intermediate bounded
and interval builds passed with .NET 10.0.15 references. The Recovery
build SHA256 was `5CF3464B87BCF173EDECABA82AA6619349808E63650AF2B48B3861D5757E7711`.
This is a local build identity. No Native run used this DLL.

Linked checks covered receiver and row preflight, opening removal and
replacement, source refusal, gas limits and the ordinary pre-grid drain.
The installed Scribe/Harmony suite intercepted the vanilla menu and OS exit
events and the faction rename delegate without executing destructive actions.
The runtime harness passed 32 groups. Python discovery ran 1,293 tests
with two skipped. These checks do not establish live replay timing.

The shared source changes also affect RW1.6. Ordinary worker collection now
precedes vanilla grid serialization, completed gas handles retain ownership
until collection, and rejected pump releases retain their stores. The
Recovery vent and door hooks remain conditional. No RW1.6 gameplay claim.

The paused collector, partial pause, interval gate, resume series, frame
recorder and `BoundedSaveAttempt.Queue` serve isolated replay and checkpoint
controls. Keep B03b proof helpers used by B06. Preserve the separate stock
save path and shared settlement, ledger and snapshot code during cleanup.
Exit and rename guards depend on the installed vanilla synchronous event
delegates. Rewrapped delegates and third-party suppression of save errors
remain unverified.

Under [0268](03-decisions-and-backlog.md#b10-0268-fork-review-scope--2026-12-14),
stopped-fan Recovery retains device-free common pipes in the same graph.
Only port-bearing components count toward the original four-port or
two-plus-two layouts. Numerical anchors and zero-flow advection leave
detached node state intact. No extra registry or save format is needed.

At `e8b2d07` all five build profiles above passed. The Recovery DLL
SHA256 was `C4439DAE1AD739CA2BBF9120BA5CB9FFA9ADF231054E72136D65D2E2460B0FC5`.
PR #5 follow-up verification passed the
linked Transfer suite with Scribe, including independent construction
and removal, split, pressure finish, advection, cold reload and reconnection.
MapAdmission, VentMap, NativeDuctPreparation and MapMic cover the adjacent
gates and existing controls. No new Native run or performance claim.
The queued oxygen fix now has [D entry evidence](phase-d-physical-accounting/01-queued-oxygen-verification.md).
Large absolute-temperature releases can still wait for the worker's engine
lock. Their frame cost is unmeasured.

## Maintaining this snapshot

Replace the active decision here when it changes. Keep [05](05-playability-review.md)
as the dated rationale. Record approvals in [03](03-decisions-and-backlog.md#owner-decisions)
and change [02](02-regression-matrix.md) only for authorized gate changes.
Use the [shared rules](../README.md#shared-working-rules) and [evidence discipline](03-decisions-and-backlog.md#evidence-and-commit-boundary).
Past [handoffs](checkpoint-history.md) and experiment instructions are historical.
