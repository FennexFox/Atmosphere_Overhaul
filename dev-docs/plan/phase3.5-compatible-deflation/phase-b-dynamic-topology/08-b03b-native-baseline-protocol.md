# B03b — first matched native baseline, not a candidate gate

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: baseline collection completed; candidate Native NOT RUN. See
[reviewed observations](09-b03b-baseline-observations.md). Keep B03b compile PASS, C closed,
Legacy default, and B04 blocked. Remote base observed 29632fd7a93382f42420e8267a0ded770829ab80;
assume patches 0006/0007 applied. No physics, C core, candidate or launcher
arithmetic changes. Do not set DYNAMIC_PORT or its protocol environment keys.

## Frozen request for baseline collection

Use a prepared nominal C Default fixture (12 x 12 rooms, 9 x 1 corridor),
200 Pa duct seed and 200 Pa lobe difference, stopped fans, no topology events,
Profile Off, zero warmup, one measured cycle. Use the same fixture save SHA,
actual 1.7 version, deployed DLL SHA/MVID, HEAD and source state for all four:

| Arm | Existing solver | Sweeps | MatrixTrace |
| --- | --- | --- | --- |
| 1 | Legacy | SOR24 | yes |
| 2 | CoupledCoarse | SOR24 | yes |
| 3 | Legacy | Jacobi23 | yes |
| 4 | CoupledCoarse | Jacobi23 | yes |

SOR24 is the default fixture request; reject if actual run settings differ.
Use the existing AO_DevTools RW17 build/deploy workflow before executing,
not the temporary compile DLL. Existing RunRegression.ps1 checks game
version, HEAD, deployment hash, loaded MVID, isolation and prepared replay;
ordinary inspect_run.py and inspect_matrix_trace.py must pass. Rebuild from
the actual accumulated source if manifest provenance is stale; this wrapper
records the existing manifest but does not establish dirty-source build identity
beyond its reported fields. Do not claim the old C fixture save is unchanged
unless the actual SHA matches. The fixture path is explicit. No auto-select
of a different save. No higher stiffness or higher seed in this increment.

```powershell
python .\Tests\RuntimeRegression\test_b03b_baseline.py -v
python .\Tests\RuntimeRegression\run_b03b_baseline.py --fixture-base "$fixtureC"
```

The wrapper strips inherited AO_REGRESSION_* keys from child processes, uses
only the existing validated launcher, and stops after any failed/ambiguous arm.
Exact run IDs are exported with existing exporter, including incomplete arms,
logs when present and tracked diff, only after the client is closed. If an
isolated client remains open, preserve the run root; close it manually before
exporting the retained IDs. No kill is added beyond existing launcher policy.
Outer ZIP in Downloads includes original runtime export, launch logs,
build manifest, before/after Git source snapshots/diffs/untracked hashes,
result and observed baseline metrics. Python inspector independently verifies
both manifests, exact arm set, run/fixture identities and correction cadence,
finite observations and metric reconstruction. Run manually with:

```powershell
python .\Tests\RuntimeRegression\inspect_b03b_baseline.py "$archive"
```

Expected BASELINE_COLLECTED means collection only. Neither inspector nor
launcher arms the candidate or authorizes any threshold.

## Scope and next gate

MatrixTrace captures port pressure, exact and working flow at correction
before/after and final; trajectory captures sampled regional pressure, wind,
temperature and flow. Those are not whole-map all-sweep maxima. Legacy exact
and recorded flows can differ; report the gap, not a physical truth criterion.
The nominal 200 Pa fixture may produce no nonunit choke multiplier update.
Before candidate activation, add observational whole-field/intermediate and
actual choke evidence as needed; freeze fixture-specific limits from matched
controls and independent reference scales. If nominal has no coefficient
transition, design a separately bounded transition fixture and matched
controls before testing it. Do not extrapolate the R14-C caps or promote a
no-op control to dynamic correctness. Candidate proof also needs enough
initial row/base/multiplier and geometry evidence to independently replay
updates and per-epoch port/coarse matrices; current sparse delta proof alone
is insufficient for all of these claims. Post-Record rollback and transport
remain separate gates. No automatic commit.

Local tooling validation: Python syntax and 7 synthetic archive cases
(valid, tampered hash, extra entry, identity, cadence, nonfinite, incomplete).
No actual PowerShell, game deployment, runtime export or native execution
in the patch-author environment. Re-run synthetic cases locally before launch.
