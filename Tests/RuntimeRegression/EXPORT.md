# Submission evidence export (Windows)

Close RimWorld before export. The utility reads isolated runs, not the live
map, and does not modify source logs, delete saves, launch the game or require
a rebuild. Python 3.9+ (standard library only) is required, as well as PowerShell
for the Windows wrapper. From repository root:

```powershell
# Latest per solver/scenario and matching experiment settings (default)
.\Tests\RuntimeRegression\ExportRegression.ps1 -Solver CoupledCoarse -LatestPerScenario

# Complete advanced C comparison, pinned to a known build
.\Tests\RuntimeRegression\ExportRegression.ps1 -Solver All `
    -Scenarios R09,R10,R11Sky,R11Open,R12Inlet,R12Outlet,R12Zero `
    -Mvid '50bb3461-d051-4358-a521-e67efaec853a' -LatestPerScenario

# All repeats/failures in a time window, not just the latest
.\Tests\RuntimeRegression\ExportRegression.ps1 -Solver Legacy `
    -Since '2026-12-06T14:00:00' -AllRuns

# Explicit failed or incomplete measurement root (directory name only)
.\Tests\RuntimeRegression\ExportRegression.ps1 `
    -RunIds '<run-directory-name>' -IncludeIncomplete -IncludePlayerLog
```

Default output: `%USERPROFILE%\Downloads\ao-regression-<solver>-<timestamp>.zip`.
Use `-Output` for another path (must be outside the regression root and must
not already exist), `-Root` for an alternate archive directory of extracted
runs, and `-IncludeTrackedDiff` to share the recorded tracked source diff.
`-Solver All` includes RhsOnly as well as Legacy and CoupledCoarse.
`-Since` is a local timestamp compared against directory names, not file mtimes.

Selection uses the launcher and run identity marker, not folder mtime.
Preparations are excluded. By default latest means latest per solver, scenario,
and matching fixture/profile/geometry/schedules/pressure/measurement settings;
this includes C-base, B03b observation/live/transport, weighted Jacobi,
dynamic candidate/coarse/fault and the historical manufactured flag. This
avoids silently merging different `Default` experiments. It may hide an
older failure or repeat of the same settings: use `-AllRuns` or explicit IDs
when investigating failures or repeatability. Aborted and known failed runs
remain eligible, and can be the latest result. Incomplete or unreadable windows
are excluded unless explicitly requested. A missing terminal record alone
cannot distinguish a crash from a live run; close the game first. The wrapper
checks for RimWorld processes, but do not start a new run while exporting.

Each ZIP retains the original directory names and byte-exact copies of all
regular `result/` files, `launcher.json`, the fixture/identity/bootstrap
markers, and available isolated log files for failed/aborted runs (or any
run with `-IncludePlayerLog`). If the actual Unity log lives outside the
isolated directory, the exporter warns and never substitutes an unrelated
global log. A Validator failure can occur after `run.json` reports completed;
use `-IncludePlayerLog` and explicit IDs when investigating such a run.
Saves, ShaderCache, Config and other game data are excluded. `tracked-diff.txt`
is opt-in because it can expose source changes; launch metadata and logs can
also contain local paths, so review the ZIP before external sharing.

`manifest.json` records the run IDs, build revision, assembly MVID/hash, fixture
hash, solver/scenario, runtime completion/abort status, file sizes and SHA-256
checksums. It warns about missing requested scenarios and mixed builds or
fixture identities. Pin `-Mvid` for controlled comparisons. A manifest status
of `completed` is not evidence validation or a physical PASS: existing
launchers do not persist the Python validator's exit code. The exporter labels
this `validatorStatus: not_recorded` instead of guessing, and does not rerun
validators. Failed validation evidence can still be packaged. Continue to use
`inspect_run.py` and `inspect_matrix_trace.py` for validation.

The exporter publishes a fully closed temporary sibling ZIP with an atomic,
no-replace hard link. Use a destination filesystem supporting hard links
(e.g. NTFS); unsupported filesystems fail rather than expose a partial ZIP.
An existing destination, including one created concurrently, is never replaced.
Case-insensitive archive member collisions are rejected.

Unit tests (no game needed):

```powershell
python -m unittest discover -s Tests/RuntimeRegression -p test_export_regression.py
```

## B03b bundles

`run_b03b_baseline.py` creates a mode-specific `AO-phase35-b03b-*.zip` in
Downloads, with a nested runtime ZIP, before/after source snapshots, build
identity, per-arm reports and hashes. See [B03b closure](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/43-b03b-closure.md)
for accepted archive identifiers. This is not the same schema as a single
`export_regression.py` runtime export. Preserve failed/incomplete runs and
never relabel them completed. Raw DLL/save bytes are not included by default.


### PR #3 packaging-only verification amendment

The original closure checkpoint `a7d382eb3684911c60eeefe24aeeca0dce3cc62b` used
exporter blob `0ea0789ba9e14767f1cb39943b02634ab6f6cdd8`.
The review follow-up extends default selection keys to retain distinct
experiment arms. The collector's exporter pin is updated to the exact new
blob; all Native, build, launcher and validator pins and branch/fixture gates
remain unchanged. The collector already supplies explicit run IDs and
`--all-runs`, so this amendment does not change its selection semantics,
archive schema, or existing B03b-v1 Native protocol. Historical results and
source snapshots are not rewritten or claimed to be rerun. For exact historical
reproduction use the original checkpoint on the required branch (e.g. a
separate clone); for new collection retain all current preflight gates.
