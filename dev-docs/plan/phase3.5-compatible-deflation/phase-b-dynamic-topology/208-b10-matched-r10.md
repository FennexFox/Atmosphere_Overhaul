# B10-0078 — Matched nominal and high-pressure R10

**4000 Pa completed. Nominal 200 Pa stopped at solve 3.** The owner selected the two-arm comparison proposed in [207](207-b10-nominal-regional.md). Preserve the [physical dispositions](../03-decisions-and-backlog.md#physical-screen-dispositions), R10 HOLD and Legacy default. No live store-discard extension.

## Execution boundary

The isolated C-v1 Immediate trial borrows the pre-tick worker hold from PreTickV1. OrdinaryDirect owns preparation, Record, Finish, queue drain, collection and quarantine. No second cycle fence. Require the pinned save, two open grilles, 200 Pa lobe difference, zero warmup, 40 cycles, six-tick spacing, next-tick synchronization and selected accounting. Nominal uses WorkingOnly with 2000 Pa, 20 Q working and 6 Q Record. High retains [187](187-b10-immediate-r01-native.md) detached first entry and 40 Q working/Record. Only high arms the single [110](110-b09-high-pressure-checkpoint.md) smoke seed after Record at first drain. Keep pacing off in gameplay.

## High arm

The 40 launches ran from tick 6 to 240 with synchronization at 7 to 241. The initial observations, gas schedule, pending queue pattern, all 12 initial source digests and 120 actual use records agree with B09-0020. Its cycle-1 humidity header read zero before refresh. Both actual use sites read 0.84313726. Only 16/480 source digests agree across the window, including 4/120 applied inputs. State-dependent sources can diverge. Full exogenous equality remains unproved.

| After cycle zero | Paced historical affine | Matched Immediate |
| --- | ---: | ---: |
| Peak absolute gauge Pa | 548.507629 | 548.513428 |
| Peak absolute Q | 29.800482 | 29.800436 |
| Minimum °C | 15.603171 | 15.603230 |
| Peak wind m/s | 1.222029 | 1.222201 |

Both breach 500 Pa, 2 Q and 17 °C. The largest simultaneous duct-room minimum-temperature difference was 0.000083 °C and the largest mean gauge difference was 0.005044 Pa. A/B/corridor maximum absolute mean differences were 0.28634/0.28646/0.00627 Pa. The earlier unpaced Immediate minimum was 14.972838 °C across 738 elapsed source ticks versus 240 here. The reduced difference strongly supports timing sensitivity. Tracer and source history also differ from that unpaced arm. No attribution to timing alone or physical approval.

All 1/20/40 sparse references, duct support and regional checks passed. Maximum pressure error was 0.000192 Pa. Largest A/B/corridor RMS was 0.00000794 in solver units. Signed inside-minus-outside terminal pressure went from +515.619 to +0.353410 Pa with 36 reversals and last-five peak 0.439084 Pa. The first independent peak was 548.513576 Pa and 29.800436 Q. Total work was 40 factor builds, 1,440 GMRES steps, 2,000 full products, 1,720 grid solves, 3,440 projection products and 280 guarded sweeps.

All 160 thermal proposals reproduced within 2.66e-15 absolute. All 80 interior writes agreed with cell readbacks. The first exterior moisture difference from a one-cell estimate repeats [205](205-b10-r01-transport.md). Maximum absolute difference in any paired accepted content was under 0.000090 model units. AO_BlindSmoke requested 132.125948 from a 100-unit donor, took 100 and gave 99 on the first drain. Across 40 cycles the existing bridge checks reproduced 108 taken, 106 given, 17 writes and endpoint densities 7/91, matching 0020. Inter-drain grid deltas summed to zero. Amount and carry continuity were checked. These are grid counts with recirculation. Whole-system conservation remains in D.

## Nominal rejection

The first launch omitted the closed nominal basis from the Immediate support selector. The worker quarantined before a completed solve. The narrow correction requires the marked WorkingOnly nominal path with one duct basis group, two grilles, closed passive support and unchanged bounds. No general expansion.

The corrected arm synchronized only cycles 1 and 2 at ticks 7 and 13. First terminal reference max error was 0.000008499 Pa and regional limits passed. Maximum absolute differences from [87](87-b07b-selected-accounting.md) through those cycles were 0.000427 Q and 0.242 Pa in regional mean gauge. Solve 3 rejected at tick 18. The existing failure writer covered fan and Jet cases only. A fresh diagnostic process with only the failure export extended reproduced the rejection. The synchronized trajectory, Record, accounting clocks, source stages and thermal CSVs matched byte for byte. Both reported settled workers, no pending gas, blocked save and blocked reentry. No retry on mutated state. The nominal prefix lacks per-solve port arrays in evidence.json. The subsequent export change enables these arrays for future nominal trials and was build-tested only.

The diagnostic CSV SHA-256 is 5B7B302D5369E5CA4A34F3984BA2596FA836B168868EFC5E9C04C561B7421815. At generation 3, window 4, epoch 1, sweep 1, only exterior cell 2585 changed, by +9.313225746e-10 in solver units (one binary32 ULP). Exact rational evaluation gives +1.7639699401e-19 inside the exported positive interval. Strict rejection is correct. Both ratios to the existing row-local floor were below one (0.041803 and 0.013047). The source-linked AffinePortLayout test reproduced the exact operands and rejection, then the existing opt-in kernel retained the previous block with zero energy change and identical flow. The trial flow remained included in the checked envelope. Synthetic stationary neighbors isolate the port calculation. No proof about later windows or a completed nominal run.

**Owner decision needed.** Recommend extending [202](202-b10-immediate-port-floor.md) only to the matched nominal trial, logging every discarded proposal and keeping strict material rejection. Broader use would need explicit topology, eligibility and rejection coverage. Keeping strict rejection leaves the nominal path unsupported. A whole-cycle retry or solver switch is unsafe.

## Reproduction and cost

RW1.7.5028 rev893 Release at 181749f plus this increment. The two planned arms required four isolated process starts including a harness failure and one failure-only diagnostic. The failed arms retained their evidence and were closed gracefully. No performance or retained-memory qualification.

| Local isolated-regression root | Seconds | DLL |
| --- | ---: | --- |
| 20261213_172420_706_13a44f9f112347329c1572e0729e0499 | 50.6 | A, support rejection |
| 20261213_172625_099_0be9c12415134ef2beb07b241b7cc442 | 43.8 | B, nominal |
| 20261213_172802_024_65fbd798cbbd4ec3b573910021305cb7 | 57.0 | C, high |
| 20261213_172912_880_715cd2936a414d2e946bceb1432175f8 | 42.5 | C, nominal diagnostic |

| DLL | SHA-256 | MVID |
| --- | --- | --- |
| A | B193EF87CBE33853EE99EA69F2ED3EBF0D6FDB48DD77E69C39BE67854047D2EB | 793a1db1-0ee6-48b5-bf27-875922d39129 |
| B | 53AD29055C7BE48CCB6DF9109CACEC508D4136371F3569A4D182BD1BF4807263 | 391a6fb9-bada-47f4-a980-9e9a05aeb826 |
| C | 0869AFC49C6543CE859102852C07FD4A94CA90B4D3664A9296AF3562BAA2F377 | 5347b2f9-0c7c-4faf-9356-728ccf39f0a8 |

Final default and Immediate Release builds passed after the nominal receipt edit. RuntimeRegression ran 1,043 tests with two skips and no failures. AffinePortLayout passed. Use the pinned C base from 187 and the script below for provenance. The failed nominal run is intentionally excluded from the 40-cycle inspector.

~~~powershell
# Historical RunRegression.ps1 arguments per arm with the isolated game and matching build manifest
-B10MatchedR10 -Fixture C -Solver RhsOnly -Scenario R10 -FixtureBase $base -GameDir $game -BuildManifest $manifest -B10CycleFault OrdinaryDirect -B10ImmediateGmres -B10SelectedAccounting -Measure 40 -DuctPressurePa $seed -LobePressureDifferencePa 200 -CloseOnCompletion

$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$high = (Get-Item "$d/20261213_172802_024*").FullName
$diag = (Get-Item "$d/20261213_172912_880*").FullName
python -B Tests/RuntimeRegression/inspect_b10_matched_r10.py $high --output "$env:TEMP/ao78-high.json"
python -B Tests/RuntimeRegression/audit_b10_mist_store.py "$diag/result/b10-port-block-rejected-0003.csv"
dotnet run --project Tests/AffinePortLayout -c Release
~~~
