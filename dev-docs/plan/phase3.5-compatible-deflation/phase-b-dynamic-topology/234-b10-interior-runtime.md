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
