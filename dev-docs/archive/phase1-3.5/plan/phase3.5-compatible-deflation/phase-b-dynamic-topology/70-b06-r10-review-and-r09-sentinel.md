# B06-0005 review and B06-0006 R09 inactive sentinel

## Accepted scope and provenance

`AO-phase35-b06-0005-20261209T010744Z-5b48feb7.zip` SHA256 `d2af009c634041aebeb98ea35ff8ac2f0c281f2bd3eed9ed5094808787520162`.
HEAD `4a7f277c96857727b9393282d2f8feb6eff4f09d`; DLL SHA256 `d943564f690896e0fa59fd2ec47ac28996401519755bf309fb43fccddeec6a32`,
MVID `4cb1740a-cbaf-4b5a-afec-7638b76463a7`. 113 outer / 101 inner
manifest members, 57 exported normalized Git blobs checked. Developer
logs: managed 4/4, Python 725 tests including 2 skips, RW17 build/deploy
PASS, Native 40/40. Independently recomputed all three terminal references
and regional metrics, exact support membership, selected native aggregate
partitions and epoch receipts, all 240 no-op masks, 960 frame schedules
and certificate fields, 40 Record/queue/trajectory flow bindings. Full
historical structural reader PASS is submitted evidence, not an independent
rerun of every predicate or the native/managed code. All 120 scheduled coarse
corrections applied; no discarded trial. Same 13 groups and 495 cells.
Native 71.501 s, elapsed game ticks 1069 (6..1075); whole 124.729 s.

| Gate (frozen in 68) | Actual maximum | Limit | Verdict |
| --- | ---: | ---: | --- |
| RMS pressure error Pa | .019004713 | 6 | PASS |
| Max pressure error Pa | .414547795 | 90 | PASS |
| Normalized RMS residual Pa | .000908396 | .011 | PASS |
| Normalized max residual Pa | .063901818 | .2 | PASS |
| Flow error Q | .000277415 | .001 | PASS |
| A RMS (face form) | .003633687766 | .021629866114 | PASS |
| B RMS (face form) | .003633682233 | .020959532950 | PASS |
| Corridor RMS (face form) | .000004798347 | .004763080304 | PASS |
| Gauge magnitude Pa | 485.548157 | 500 | PASS |
| Wind m/s | .573644519 | 8 | PASS |
| Min temperature C | 16.922798157 | 17 | HOLD |
| Max temperature C | 21.110977173 | 25 | PASS |
| Grille Q | 1.500947809 | 2 | PASS |

Numerical R10 PASS only within the exact passive fixture and protocol;
physical screen HOLD. Original 0004 regional HOLD remains historical.
The lower wind and residuals support the differential-mode diagnosis.
The peak flow error increased relative to 0004 but remains within the
frozen limit. The min-temperature failure is in corridor at cycle 39
(16.996387 C, tick 1064), then 40 (16.922798 C, tick 1075).
Do not round up or relax the floor.

## Existing thermodynamic evidence, no new R10 run

All four arms share initial combined A/B/corridor (297 cells) proxy
1598.40122154 kg and mean T 21 C. This proxy is sum V*p_abs/(R*T), not
actual dry-gas mass, excludes vapor correction and is not a flux ledger.

| Arm | Final tick | Corridor min C | Combined mean C | Combined proxy kg | Delta kg |
| --- | ---: | ---: | ---: | ---: | ---: |
| Legacy | 272 | 19.32655 | 20.03837 | 1598.44750 | +.04627 |
| CoupledCoarse | 330 | 19.69235 | 20.34407 | 1601.87556 | +3.47434 |
| 0004 enclosure | 997 | 17.61345 | 19.46356 | 1598.54873 | +.14751 |
| 0005 aggregates | 1075 | 16.92280 | 19.39518 | 1598.59089 | +.18967 |

The 0005 proxy change is +0.01187 percent. At equal cycle 20 both affine
arms are at tick 595; corridor minima 18.87104/18.54910 C, while combined
mean temperatures are 20.11786/20.10935 C. This suggests changed spatial
thermal distribution, not proof of the causal transport stage. At nearly
equal tick 997/996, 0004 cycle 40 vs 0005 cycle 36, corridor minima
17.61345/17.21206 C, combined mean 19.46356/19.52874 C; different solve
counts and source histories remain. Cadence alone cannot explain all
observed spatial differences; no matched physical trajectory or actual
mass/energy conservation claim. Retain for D stage-local accounting and
Phase 4 cadence work. No extra R10 rerun or thermal model change in 0006.

## 0006 contract: same-binary inactive dispatch

R09 remains an independent integrated regression gate. It does not depend
on resolving R10's physical HOLD. Reuse C v1 exact prepared save
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`, 12/12/9/1, 200/200 Pa, 40 cycles, warmup 0,
Profile Off, fixed configured SOR24, no trace or other probe. Two fresh
isolated runs: (1) Legacy normal R09, (2) CoupledCoarse selector with
explicit existing `AO_REGRESSION_B04_AFFINE=v1` and `B04_ARM=R09` only.
The latter path in `SolveAffineNativeCore` explicitly asserts no active
duct and no affine preparation lease, calls the legacy solver and writes
one inactive receipt per solve. Require 40 matching receipts, zero
active Record/queue or reject evidence, actual legacy dispatch and 24
sweeps, zero grille flow, and common `inspect_run` validation. Existing
B04 R09 screen: abs gauge <=500 Pa, wind <=2 m/s, 15..25 C, zero flow;
report both arms against it and stop on failure. Require identical actual
path sequence across arms, not bitwise thermal trajectories with different
cadence. Keep all evidence, including raw failure archives. No new
selector, solver or physical code; no aggregate generalization in this
increment. A closed-grille inactive C fixture is not proof of all arbitrary
no-duct maps, temporal patches or performance equivalence.

Apply documentation patch; run four managed suites and full Python;
rebuild/deploy through AO_DevTools and require the exact 0005 AO DLL hash
and MVID, same source commit and source pins. Stop on any identity change
rather than claim same-binary regression. Reuse existing validators;
no numerical threshold change. Estimate ~40–55 s per inactive/Legacy
40-cycle run from ordinary C controls (0003 Legacy, 0003a CoupledCoarse),
~240–350 game ticks per run, ~80–110 s Native total, ~2–3 min whole
script. No extra runs, auto retry, commit or push. Native/Windows not run
in author environment. Generalize the aggregate partition only after
cap/eligibility/rollback policy is designed and tested; do not claim
R10-only basis implements all cases. R01–R04/B-v3, R13/R14, physical
R10/Jet HOLD, integrated A/B/D and closure remain open. Legacy default
unchanged. No Phase 4 entry or source relocation.

## 0006 actual result

Archive `AO-phase35-b06-0006-20261209T012057Z-f797face.zip`, SHA256 `31165d6ec55e9b8d326f8543315e756b2af9f408c0665334cddcdc07d7dcf3fb`.
120/120 outer, 82/82 nested manifest entries and 58/58 normalized source
blobs verified. Both R09 reports reproduced exactly using the exported
checker and original evidence. Both arms use the same 0005 assembly identity
(DLL/MVID above), actual PackedSor24 40/40 each. Explicit inactive receipts
40/40; Legacy receipts zero; no active Record/queue. Gauge maxima
294.575775/302.693634 Pa, peak wind .576699/.576699 m/s, minimum
T 19.326546/19.225552 C, max T 21.111183 C both, grille Q zero.
Elapsed 266/296 ticks; Native 52.799/53.486 s; whole 135.644 s.
Developer logs four managed suites and Python 725 tests (2 skips) PASS,
RW17 build/deploy PASS. No independent managed rebuild or whole-game replay.
Different cadence, no bitwise physical or performance equivalence claim.
Next [71](71-b06-aggregate-assembly-contract.md). Historical R10 and Jet
physical HOLD unchanged.
