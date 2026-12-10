# B06 — bounded engineering checkpoint (0020)

Status: 0019 layout smoke independently reviewed PASS. **Integrated Phase B
remains OPEN.** This checkpoint is not Phase B closure or production approval.
Read [81](81-b06-repository-audit-and-evidence-layout.md), [80](80-b06-preclosure-audit.md),
[master](../00-master-plan.md) and [matrix](../02-regression-matrix.md).

## 0019 review

Archive `AO-phase35-b06-0019-20261209T043234Z-ce214fd4.zip`, SHA256 `6e9558fb417fcc0d6d61dbcb45af2310f9512dbbc0910c3961dbd298f0fc0781`. Outer manifest 154/154,
nested manifests 22 + 101, source postimages 89/89 verified independently.
Submitted managed suites PASS, Python 748 tests (746 passed, 2 skipped),
RW17 build/deploy PASS; assembly MVID `06ac24cf-fdb4-4c53-839d-5b5f60fb1fe9`, SHA256
`80D720B30A1A1D3C94F2F0C0D75EB5F15CA6B6F91BC83776DA93821A6CA3C467`. This is the tested working-tree binary, not a
claim that the old HEAD alone identifies it. Two native launches, 43.211 s
and 67.709 s, total script 152.542 s. GroupCap reproduced actual cap error,
13 -> 17 disjoint groups covering exactly 495 cells, owned checkpoint
restored, lease retired, zero completed cycles, no Record/queue. Normal R10
40/40, ordered partition and exact Record/queue 40/40, 3 independent sparse
references replayed, maxima .019004713 Pa RMS, .414547795 Pa max error,
.063901818 Pa max normalized residual, .0002774154 Q flow error; regional
screens passed in submitted validator. 1069 elapsed game ticks. Physical
HOLD retained: min 16.986406 C vs 17 C floor, max gauge 480.308960 Pa.
No general schema or production coverage claim. Full common checker was
not separately rerun during review; 0020 replays it locally.

## Checkpoint scope and commit

Collect the verified B05/B06 bounded numerical coupling, lifecycle and
rollback changes, retained reproduction adapters and audit/layout docs in
one engineering checkpoint on the existing branch. The pre-commit runner
pins all non-generated changed paths, tests/builds, checks unchanged DLL
identity and replays the two 0019 archives without new game launches.
Stage only the exact verified non-generated path set, check index blob IDs
and whitespace, then create a local checkpoint commit. No push, PR, merge,
production default change or relocation. Existing generated changes stay
unstaged. Commit ID must be taken from the actual local result, not predicted.

## Original gates still binding

| Obligation | Disposition |
| --- | --- |
| B05 actual jet law/rollback; B06 passive actual coefficient change | Bounded PASS; not simultaneous all-source or full transport accounting |
| R10 / B-v4 vent / temporal / group-cap | Bounded numerical/lifecycle PASS; R10 physical HOLD; natural admission and Native cell-cap not qualified |
| R01 generalized high-pressure decay | OPEN; 600 Pa control scratch estimate exceeds current C-v1 20 Q bound; actual candidate not run, 1600 Pa control terminal exceeds 6 Q, original 4000 Pa exceeds 2000 Pa cap |
| R03/R04 long fan/recovery | HOLD; actual represented solution exceeds 2000 Pa, incomplete schedule; 0013 block-energy sign unclassified |
| R10, Jet, FanLong physical comparison | HOLD; differing elapsed ticks/cadence, incomplete selected source/accepted transport accounting |
| Integrated A/B and D | OPEN / D NOT RUN; no implicit transfer of B obligations to D |
| Weighted powered/dynamic Jacobi23 | Owner-deferred, not PASS |
| Phase 4 / Phase 5 | BLOCKED under existing entry conditions; Legacy remains default |

## Next decision (proposal only; owner approval required)

The original B requires generalized R01–R04 and selected source/flow
accounting. Phase 4 requires accepted numerical design/regressions, and
cadence/performance debt materially confounds the physical B comparisons.
Do not change the gate order implicitly. Two alternatives:

- Keep original sequence: remain in B, design bounded admission and matched
  elapsed-tick source/flow diagnostics using existing solver/limits; no
  performance implementation outside the approved scope. Escalate if
  existing cadence prevents meaningful comparison.
- Recommended: owner-authorized narrow pre-Phase-4 diagnostic increment
  within B, measuring stage costs (actual guards vs evidence I/O vs packed
  kernels), with matched tick/cadence and unchanged equations, caps, sweeps,
  ownership, dispatch and numerical gates. First collect baseline evidence;
  any optimization implementation or wider phase reordering needs a scoped
  plan and review. Then resolve R01 admission, 0013 energy witness, long fan
  and selected source/flow accounting before integrated B/A/D acceptance.
  No production promotion and no formal Phase 4 acceptance by this step.

Neither option is authorized merely by recording it. Do not rerun unchanged
FanLong blindly or relax the pressure/energy/flow/temperature screens. No
new Native runs are scheduled in 0020. After local checkpoint result and
owner gate-strategy decision, use these docs rather than earlier pending
launch instructions; preserve exact evidence hashes and failed outcomes.

## Owner disposition (2026-12-09, after 0020)

0020 local commit `da48490f48fa894080851cb531a7148abea25205` recorded; owner approved the recommended narrow diagnostic strategy. See [83](83-b07a-performance-and-cadence-attribution.md). This changes only the order of diagnosis within B, not any original acceptance criterion or Phase 4 entry.
