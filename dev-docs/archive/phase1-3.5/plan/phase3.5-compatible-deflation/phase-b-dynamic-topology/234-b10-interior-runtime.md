# B10-0104 — bounded interior MIC in RW1.7

## Delegated choice and managed checks

On 50f92ac plus this change, the [matched alternatives](233-b10-local-comparison.md)
leave a strong-interface defect or symbolic fill limit. Use [232](232-b10-interior-krylov.md)'s
grid MIC with one additional exterior layer where coupling to the original
interior and port set dominates. No recursive growth. Keep the current raw
operator for residual and final flow, stored energy checks and 40/4 Q limits.
This selects a stopped-fan experiment under 0099. No change to admission.

The manufactured interface grew from 1,937 to 2,112 rows. Maximum pressure
error fell from 0.000569 to 0.000007585 and flow error from 0.00014054 to
0.000000467 in fixture units, with 889 vs 896 inner steps. The connected
roof result in 232 tests the large mode separately. Neither defines a gate.

Release source-linked B10NoCoarseSchedule with B10StructureTrial=true,
`--interior-checks`, `--interior-boundary` and audit_b10_interior.py
with `--mic` on the [233](233-b10-local-comparison.md) archives passed
23/23 and 24/24 with `--powered`. Three high R01 starts retain detached
local-first handling. Do not transfer that credit to runtime. See
%LOCALAPPDATA%/AO-DuctDiagnostics/ao104-halo{23,24}.json after excluding fixed
halo neighbors (Release SHA256 BE126F4D6D0811F14874DF00A76954890CBDBF219F1E93FD89E01141DC49C9CA).
Median managed durations were 39.13 and 36.38 ms, allocating 36.65 MB,
versus 78.10 ms and 54.15 MB for the full control in 233. Different runs,
no Native timing inference. See also the preceding ao104-stiff.json
(partial R14-C rows only) and ao104-epoch.json. Cold and resumed feedback
passed the compiled Choke check. The imposed change still fails. Managed
interruptions after window, after update and before return preserved the
caller. They do not prove whole-cycle recovery. Six related managed suites,
the 23 regression window groups and native preparation checks passed.

## Native budget recorded before launch

One isolated 1.7.5028 rev893 prepared [191](191-b10-immediate-vent.md)
B v4 replay, 250², 200/200 Pa, Normal ordinary clock, zero warmup,
40 cycles, fan stopped, vent opens at 10 and recloses at 30. Seven windows
and six callbacks per solve, 24 coupled sweeps each, at most 960 sweeps
and 61,440 inner steps. No speed probe, tick hold or port-floor trial.
Allow 1–2 minutes from [196](196-b10-matched-vent-cost.md)'s 45–53 s,
timeout 180 s. Changed pressure updates and timing invalidate prior trajectory
credit. Stop on identity mismatch, rejection, exception, deadline, missing
evidence or failed numerical or trajectory screen. Preserve any prefix.
No retry on mutated state. Review actual stored references, synchronized
flows, queue and update gaps before expanding. No species or playability
credit from a short success.

Use a disposable game copy, all three B10ImmediateIntegration,
B10StructureTrial and B10InteriorIntegration flags true. Replace
`-B10ImmediateGmres` in 191 with `-B10InteriorMic -TimeoutSeconds 180`.
Inspect with inspect_b10_interior_vent.py and the build SHA256 and MVID.

## Result — numerical pass, missed launches

Run `20261213_230733_148_3bae3d3f7332488d9d2e045b01b7917b` under
%LOCALAPPDATA%/AO-DuctDiagnostics/isolated-regression on d6bce4d.
DLL SHA256 D6DC56980417763DE53CE125ECD87497A970E24A6B7ED888C11230648F748EE9,
MVID 6d8615be-18b5-4ea5-9149-ec2859116323. Release SDK 10.0.404, five
warnings, zero errors. Launch through result 54.48 s. Unrelated dirty
inputs as in 233, including generated files and the regression README.

40/40 completed. At 1/10/11/30/31/40, independent sparse reference
maximum errors were .002505 Pa and .00001756 Q, scaled row residual
.000483 Pa and absolute group residual <1.62e-7. 160 port joins through
synchronization and a drained queue. No accepted-species credit. The
40 factors used 264 or 265 rows and 37,968 steps with no cap or reuse.
The 240 callbacks remained at epoch one. No live within-solve change
or constant-shift witness. Peak guarded frame flow was 25.047 Q.

Original B06 screen passed. Peak absolute room gauge 207.84 Pa,
room wind .1092 m/s, sampled temperatures 19.719–21.145 °C and peak
grille flow 1.492 Q. No adjacent sign flips at any port on 11–30.
Vent speed fell from 8.278 to .030 m/s, B-side peak .4771 Q.
This gives no long-term, damage or independent-layout credit.

Normal clock from tick 6 to 474 in 7.872 s (59.45 TPS, 5.08 Hz).
Median prepared solve 97.00 ms. Excluding the six reference captures
as in 196, worker min/median/max 73.83/101.52/124.41 ms, 18/34 above
100 ms. Registration gaps imply 462 source ticks for 240 nominal
pressure ticks. 28/39 subsequent intervals exceeded six ticks. The
last drain adds another 12 ticks. This is inferred from registration,
not a measurement of applied source dt. Selected exports alone cannot
explain the loss. No cadence, memory stability or frame-tail credit.
Keep the 0052 control and Legacy default.
