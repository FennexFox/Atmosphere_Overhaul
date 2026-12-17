# B06-0007 — bounded aggregate assembly contract

Status: source refactor and managed test additions; Native NOT RUN.
Read [70](70-b06-r10-review-and-r09-sentinel.md) for accepted 0006 R09
and 0005 R10 dispositions. R10 numerical PASS and physical HOLD retained.

## Purpose and scope

The master plan requires reuse of the existing AO enclosure/aggregate
hierarchy. 0005 proved the 13-group R10 partition, not a general policy.
Extract a reusable detached assembly function in AffineDynamicSolve;
keep RestrictedAtmosphericSupport as sole eligibility owner, and
GuardedPortBlock as represented row and Galerkin validation owner. No new
geometry, correction algorithm, sweeps, epoch schedule or default selector.
Native activation remains ONLY the existing explicit R10 protocol. Other
joint arms retain their enclosure indicators. No historical wire change.

## Frozen policy

- Preserve original native order and duct groups. Each eligible enclosure
  must have a nonempty, complete, disjoint native aggregate partition.
  Never split a duct group or mix aggregates from different enclosures.
- Reject invalid indices, empty groups, duplicates, cross-enclosure cells,
  incomplete coverage and overlap with duct/previous atmospheric groups.
  Return detached arrays. Eligibility, actual row validity and in-solve
  membership checks remain owned by the existing classifier and solver.
- Use the existing 16-group and 4096-cell caps (named constants, same
  values in the coarse core). Reject oversize requests before pressure
  mutation; the existing transaction handles failure. No partial selection,
  cap increase, silent enclosure fallback or automatic Legacy fallback.
  This is a bounded fail-closed policy, not a solution for arbitrary maps.
- Empty valid assembly maps to null at the native caller. No new no-coarse
  dispatch is authorized by this helper. Existing R10 exact 13/495 fixture
  guard, epoch membership checks, rollback and Record/Finish remain intact.

## Verification and next boundary

Three source-linked test groups in existing AffinePortLayout suite: ordered
partition/detachment/empty and duct-free input, group/cell exact limits and
first overflow, invalid/overlapping/incomplete partition rejection. No new
test project or native test-only fault injection. Run all four managed
projects, full Python regression, RW17 build/deploy. Run one unchanged R10
v6 aggregate SOR24 (40 cycles; 200/200 Pa, C v1, warmup 0, Off). Require
all 40 ordered coarse partitions identical to the accepted 0005 witness,
all original structural and numerical checks from 68/69. Report the existing
physical screen separately, retain earlier thermal HOLD regardless of one
replay. The script returns success for a structurally collected numerical
pass, not physical acceptance. No numerical or physical limit change.
Expected Native ~60–100 s, 900–1500 ticks; total ~2–3 min based on 0005
71.501 s/1069 ticks/124.729 s. No R09 or Jet repeat. Stop on unexpected
failure and retain evidence; no commit or push.

No claim of general Native overflow rollback until exercised under owned
preparation; managed rejections are detached. Generalizing activation and
handling over-cap maps are OPEN. Continue with remaining R01–R04/B v3,
R13/R14 and bounded integrated A/B/D gates, and consolidate experiment
hooks at closure. R10/Jet physical HOLD, Legacy default and Phase 4 block
unchanged. No production promotion or relocation.

## 0007 reviewed result

Archive `AO-phase35-b06-0007-20261209T013050Z-1e711db8.zip`, SHA256 `b21930702854e6f33f56bc1aac4bdbe6613831b56d0ca46cd6d8ab1c96ce3426`. Outer manifest 113/113, normalized postimage blobs 59/59. MVID `42f8da0b-dfd3-42b1-b64d-8b42ba4a1601`, DLL SHA256 `71B8725DBBD0E14B42788D0328D6F0061F50F18371BB4F839A75E7DAE65AC13C`. Four managed suites and three new aggregate groups PASS; Python 723 PASS/2 skipped, RW17 build/deploy PASS. 40/40 R10 cycles and ordered partitions match 0005, all reference and regional gates PASS, 240 no-op masks; 120 coarse attempts with no skips. Native 64.508 s, 1009 elapsed ticks; total 101.653 s. Current thermal screen PASS (min 17.124 C) does not erase 0005 violation or establish physical accuracy. General activation/overflow rollback OPEN. Next [72](72-b06-b-vent-controls.md).
