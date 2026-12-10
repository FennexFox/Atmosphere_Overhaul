# B06-0005 — R10 native aggregate refinement

## 0004 review (regional HOLD)

`AO-phase35-b06-0004-20261209T005128Z-bf63a4b3.zip`, SHA256 `6bef9663a49512332cb204f266c793df7d61a2a1679b3d94b326dfd5265bc35d`.
HEAD `4a7f277c96857727b9393282d2f8feb6eff4f09d`; DLL MVID `d9141d9b-a1de-4925-bf80-b4fce58cb42f`,
SHA256 `6C253088BE48FF967EAF2787ADD47B49D9DAC6B1742B2D7B17A89241E8BC35ED`. 109 outer/101 inner manifest members and
55 exported normalized Git blobs verified. Managed 4/4, Python 719 tests
including 2 skipped, build and native 40/40 PASS per submitted logs.
Independent terminal reference and regional residual calculations on
1/20/40, 240 no-op epoch masks, 960 frame schedules and 40 Record/queue/
synchronized flow bindings verified. 3 coarse proposals discarded under the
existing guard. Original full structural checker PASS is submitted evidence,
not a re-execution of all Native or managed tests here.

The direct screens PASS, physical trajectory screen PASS, regional screen
FAIL (not a solver launch or evidence collection failure). Maximum regional
face-form RMS A/B/corridor = 0.0425904855 / 0.0425885108 / 0.0095202984.
Frozen limits 0.021629866114320256 / 0.020959532949702472 /
0.004763080304237742 remain unchanged. RMS/max direct pressure error
5.12578283 / 74.67671031 Pa (max across samples). Physical metrics:
{"maxGaugePa": 468.79156494140625, "maxWindMps": 6.941600100941194, "minTempC": 17.613447189331055, "maxTempC": 21.056476593017578, "maxGrilleQ": 1.5009478090782065}. Actual native 65.89 s, 991 elapsed game ticks
(run start/end 6/997), whole 106.464 s. No inference of matched physical
time or conservation.

## Diagnosis and bounded offline comparison

One indicator for the 297-cell enclosure cannot represent its differential
mode: represented residual sums at cycle 1 are A -1.30631712, B +1.30631568,
corridor +1.44572425e-6, total +2.36002506e-9. This cancellation is
independent of the precision of the Galerkin matrix factorization.
`screen_b06_r10_basis.py` reconstructs the sparse represented operator,
uses the completed 1/20/40 fields as identical starts for each comparison,
and performs 24 *additional offline* binary32 SOR sweeps, port block and
coarse corrections at 8/16/24. No extra Native sweep budget is requested.
This is not bitwise native replay, does not reproduce interval energy
certificates, and has no dynamic updates or transport. The reported
face-form RMS uses the same metric as 68; represented sums are separate.

| Basis | A max RMS | B max RMS | Corridor max RMS |
| --- | ---: | ---: | ---: |
| current 3 | 0.0389626830 | 0.0389604902 | 0.00866384463 |
| 5, one corridor aggregate | 0.0629718298 | 0.0629709406 | 0.336178616 |
| 13, native aggregate partition | 0.00337246433 | 0.00337247910 | 0.000004565972 |

All are maxima over three frozen terminal starts. For the 13-group
trial the first projection reduces direct error but initially increases
room-local RMS, so subsequent smoothing and actual runtime checks matter.
No approval from this offline comparison. Linear interpolation or new
weighted coarse bases are unnecessary at this point. Existing native
`BuildAggregates` separates each straight passage cell; the existing
`RestrictedAtmosphericSupport.Decision.Aggregates` already exposes the
disjoint partition. Reconstructed from actual X/Z on all 3 selected
records: 163, 144, 144 and nine 1-cell groups; add the 35-cell duct group,
total 13 groups, same 495 cells. There is no need to invent geometry in
the solver or expand the existing group/cell caps.

## 0005 contract (Native NOT RUN)

One exact R10 affine SOR24 replay using the same launch arguments as 68
(`-B05Affine -Scenario R10 -Solver RhsOnly`, C v1, 200/200 Pa, warmup 0,
40 cycles, Off). The explicit R10 request now uses `v6-r10-aggregate`,
retiring `v5-r10` on current Native code (historical v1 offline reader
remains). New `b06R10Aggregate` launch/run flag and receipt protocol
`b06-r10-v2-aggregate`; same additive receipt schema. Existing strictly
eligible atmospheric enclosures are unchanged, but the R10 adapter uses
their **native aggregate arrays** rather than one group per enclosure.
No fixture-coordinate partition in numerical code. Duct group unchanged.
Require one duct and two atmospheric enclosures, 13 groups and 495 cells;
16/4096 caps unchanged. Unexpected native partition is HOLD. Compare
actual aggregate membership at every in-solve epoch boundary and final
state; retain all existing transaction, pressure, flow, energy, update
and Finish checks. Record the actual detached coarse group arrays in
each Record; validate exact expected disjoint fixture membership and
reconstruct the native topology partition on 1/20/40. Existing native
per-correction row membership check remains. No other dispatch or
mathematical kernel modified. No generic fallback or topology-dependent
group-budget policy inferred from this one trial.

All direct, regional and physical criteria in 68 remain frozen. 40
Record/queue pairs, 960 frames, 240 update boundaries, 3 references, 3
selected topology/epoch receipts; 120 scheduled coarse corrections,
discards reported separately. Use the original 0004 archive for the
offline screen before building. Four managed projects, full Python,
RW17 build/deploy. One Native run only, 40 cycles, estimated 60–100 s
and 900–1500 ticks, total 2–3 min based on 0004 65.89 s / 991 ticks /
106.464 s including existing overhead, plus offline screen cost. No
automatic retries, commits, or pushes. Native compilation and runtime
not yet verified.

If the candidate passes, review whether and how the existing aggregate
basis should be generalized to other eligible enclosures within bounded
caps, including cap/rollback/eligibility controls before production.
Do not claim general R10-like geometry support from a fixture-only pass.
If it fails, diagnose the actual arrays without moving thresholds or
adding sweeps. R01–R04/B v3, R09/R13/R14, integrated A/B/D and the
real Jet physical HOLD remain open. Retire/consolidate fixture hooks
during closure audit. No Phase 4, source relocation, or default change.

## 0005 actual result

Native 40/40, direct and regional screens PASS; physical trajectory HOLD.
The 13 native groups passed the bounded R10 numerical trial without
changing caps, sweeps or criteria. See [70](70-b06-r10-review-and-r09-sentinel.md)
for actual evidence, remaining limits and next independent R09 sentinel.
Do not rerun the historical NOT RUN instructions above as current work.
