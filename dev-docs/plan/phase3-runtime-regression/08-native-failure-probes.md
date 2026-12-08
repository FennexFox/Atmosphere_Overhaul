# Phase 3 review hardening — native failure and wall-leak probes

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Status: implementation/verification procedure proposed; native build and game
execution NOT RUN at authoring. Base: `609d9ff9cf16da81b29c46f9ffd227f97a2d69c1`.
The preceding normal hardening replay set (17 runs / 420 measured cycles) is
historical matched evidence, not a substitute for the fault-path probes.

## Scope and isolation

`RunRegression.ps1 -NativeProbe` is explicitly opt-in and available only on a
prepared, disposable replay. The existing actual save-data folder, active mod,
MVID, prepared-save SHA and identity gates remain required. The native probe is
configured after those checks. The launcher and native bootstrap independently
limit the context to CoupledCoarse, Profile Off, zero warmup, MatrixTrace,
standard seeds, no Jacobi/stiffness overrides. Normal runs use `None` and do not
inject faults or collect the new wall table snapshots. No pressure operator,
tuning default, save schema or production temporal support is changed.

| Probe | Injection / observation | Required result |
| --- | --- | --- |
| Arm | Fresh directory at `result/progress.tsv`, forcing actual required `AppendAllText` failure | Actual IO exception, failed arm, bootstrap error, paused, no new primary cycle, owner/run cleared |
| FineFault | Completed faulted Task handle + exception at the eligible fine relaunch point, immediately before native completion collection, only with both task handles empty and after at least one measured cycle | Native handle consumed, fault flagged and one `fine_task_failed` event, normal regression guard aborts without advancing another primary cycle; no later events |
| Export | Fresh directory at `result/simulation-observation.json`, after observation serialization and immediately before actual file write | Target reached but export fails at this write, active-before captures verified, actual post-cleanup capture flags off; no ordinary run.json |
| WallLeak | Read existing `engine.WallLeak` table immediately after real initial refresh and after each door/vent transition | Closed pair exists, positive air and heat conductances; open pair absent; restored on closing, correct mask and coordinates, five-cycle normal replay PASS |

FineFault uses a synthetic already-faulted TaskCompletionSource handle to
represent the completion-between-checks state deterministically. It does not
execute a failing real fine worker or exercise all OS scheduling interleavings.
A valid result establishes collection/abort of that specific native state,
not universal concurrent task correctness. Do not resume or save a faulted
replay. A timeout or unrelated exception is a failed/incomplete probe, not a
successful expected failure. Keep the client paused and close it after retaining
all evidence. If no eligible fine relaunch occurs in the bounded window, record
NOT RUN/FAIL according to the evidence; do not automatically repeat or increase
stiffness.

The two file-collision probes use directories in the isolated result path only;
no existing files are overwritten or removed. `native-probe.txt` is atomically
published after the real cleanup via a sibling temporary file and no-overwrite
move. It reports raw observations, not a native self-certified PASS. The
independent inspector checks the launcher/fixture/assembly identity, actual
exception class and outcome, cleanup flags, and (FineFault) the ordinary aborted
run and observation stream. `finishCompleted=1` for Export means the measurement
target was reached, not that normal evidence export completed. The directories
used for collisions are not regular files and need not appear in exported ZIPs;
no `run.json` is expected for Arm or Export. Do not send these probes through the
ordinary completion validator as successful numerical runs.

WallLeak reads the stored table and never calls the builder to regenerate a
reference. The two known one-cell barriers in B v4 have independently specified
left/right endpoints, and default Door/Vent extensions have positive air/heat
factors. The inspector checks the actual pair multiplicity, endpoint masks,
conductances, initial arm tick and ordered transition records. This proves only
the inspected pairs and refresh points, not the full map table or actual
integrated leak flux/energy conservation. A C fixture full leakage ledger
remains a later physical-validation topic.

## Windows sequence

After applying the patch on the PR branch, run the Python and both native
harness test suites. Commit before rebuilding/deploying so the manifest matches
HEAD. Use the same prepared C v1 and B v4 roots as the preceding hardening runs.
Close other RimWorld clients before each invocation. Run the probes one at a
time and stop on any unexpected result; the launcher closes only its own
verified isolated client after validation.

```powershell
$since = Get-Date
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -Scenario R10 -NativeProbe Arm -MatrixTrace -Measure 10 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -Scenario R10 -NativeProbe FineFault -TemporalProbe -MatrixTrace -Measure 10 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -Scenario R10 -NativeProbe Export -TemporalProbe -MatrixTrace -Measure 10 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -NativeProbe WallLeak -FanSchedule '0:0' -DoorSchedule '0:0,1:1,2:0' -VentSchedule '0:0,3:1,4:0' -MatrixTrace -Measure 5 -CloseOnCompletion
.\Tests\RuntimeRegression\ExportRegression.ps1 -Since $since -AllRuns -IncludeIncomplete -IncludePlayerLog
```

Arm, FineFault, Export use the dedicated `inspect_native_probe.py` gate instead
of requiring a successful ordinary run. WallLeak still runs the ordinary
`inspect_run.py` and matrix inspector, then the dedicated pair inspector.
The launcher records the requested nativeProbe field; the exporter groups by
that field, preserving the separate cases. `-IncludeIncomplete` is essential
for Export. Expected failure probes may be classified as bootstrap_failed,
aborted or incomplete by the exporter; those statuses must not be relabeled as
normal completed runs. A mixed B/C fixture hash warning is expected. Offline
inspection of an unpacked run root:

```powershell
python Tests/RuntimeRegression/inspect_native_probe.py $runRoot
```

## Gates / follow-up

- Local Python tests include synthetic valid and mutated evidence; neither
  these tests nor context-only patch application establish C# correctness.
- Native 1.7 build, launcher parsing, Windows IO failures and game execution
  must be verified on the developer machine. Review the four probe sidecars
  and original traces before closing the review gate.
- Once satisfied, rerun the performance comparison on the final approved
  build with nativeProbe=None. Preserve the old measured baseline and build
  identities, and do not rerun R14-C solely for review hardening.
