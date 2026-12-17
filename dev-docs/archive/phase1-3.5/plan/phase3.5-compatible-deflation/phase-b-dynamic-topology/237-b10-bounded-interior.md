# B10-0107 — bounded interior factor and live coefficient proof

## Decision under 0099

Keep the [235](235-b10-interior-cost.md) coupled rows and all 24 exterior
pairs. The cost of 24 MIC corrections motivated trying the smaller direct
factor on the same rows. Choose once, on the first validated operator,
before the first sweep. Use the original direct comparison only as a
detached control. The exact raw response still supplies residual and flow.
The Schur preconditioner uses a symmetric part. Keep the stored energy or
skew residual guard, including coordinate stores.

For n sorted nonport rows, b is the greatest index distance within one map
stride. Natural elimination cannot widen the band. Summing the columns
of that band bounds lower entries F by (n−b)b + b(b−1)/2 and elimination
updates W by (n−b)b(b+1)/2 + (b−1)b(b+1)/6. With m distinct ports require
n positive, F+nm ≤ 1,048,576 and W+m(2F+n) ≤ 16,000,000 for direct.
Otherwise retain MIC. Rebuild on every changed lease. Reject if a later
direct bound, pivot or store fails. No mid-solve method change.
The limits cover setup. A growing halo, Schur conditioning and full work
on intermediate rooms still need review before broader admission.

## Detached results

Release .NET 10 B10NoCoarseSchedule with B10StructureTrial and
B10BoundedDirect. Base 0aac544 plus the shared changes here. DLL
2C24367163626935C22EE4895982233EDACA264F5B7C75FF13F81792615C2E6E
before adding a separate installed factor epoch receipt. Use 235 commands
with the added build property. Local diagnostics ao107-release-*.

- Both audit_b10_interior.py --mic histories passed, 23/23 and powered
  24/24. Direct on 44 ordinary starts. The three high R01 starts remain
  detached seed controls with MIC. Median 24.87/24.77 ms vs 34.18/33.16
  in 235. Median 24.92 MB allocated, process peak up to 152.82 MB on
  reported starts. No Native end-to-end inference. Worst independent
  max pressure error .002505 Pa, flow error .00001159 Q.
- Strong interface 2,112 rows, 96,605 stored factor entries, max error
  .000007585 and flow .000000467. Both 59,004-row connected roof controls
  use MIC and recover the exact store in four sweeps. Both available R14-C
  slices match all 86 rounded values each after removing a test-only null
  MIC statistics read on direct. Full R14-C still open.
- Compiled feedback cold epoch 1 and resumed epochs 1–7 pass, terminal
  probe 0/.0023672. Imposed changes still FAIL at .273207. The original
  constant-shift proof is absent. Coverage of grouped cells and projection
  diagnostics do not replace it. Interior checks include holes, disconnected
  rows, roof refusal, budget bounds, lease reuse and injected faults.
- Independent review reproduced 494 grid rows and two ports on the pinned
  checkpoint with F ≤ 15,741 and W ≤ 264,605. Separated direct and MIC row
  counters. The cache reports its installed epoch separately from the window.

## Budget before launch

One isolated RW1.7 C v1 launch under 0099. The changed backend needs new
live coefficient evidence. Use [195](195-b10-immediate-live-epoch.md)'s
prepared 1/1600 Pa request and pinned 0009 archive, replacing
`-B10ImmediateGmres` with `-B10BoundedProjection`. Fresh Release in
the temporary game with B10ImmediateIntegration, B10StructureTrial,
B10InteriorIntegration and B10BoundedDirect. No interval gate. Off profile,
one preparation, four seed sweeps, one live checkpoint update, 24 guarded
sweeps over seven windows and six callbacks plus a discarded probe.
Stop after Record before gradient, zero completed cycles and no delivery.
Estimate 1–2 min from 195. Stop earlier on identity, ownership, guard,
reference or runtime failure. Require actual atmospheric change, direct
factor receipts and independent stored checks including compiled Choke
before crediting this path. Inspect retained data first on any failure.

## Live result

PASS through Record only. One launch on 325500e, isolated RW1.7
1.7.5028 rev893, SHA256 64D647A6B50EFE35B72C5EB620754979E24F00BA0C89ADF3EAECFA1B896EFC78,
MVID 54f81f4b-b6cb-4ff5-b393-38aa4f4e1585, root
20261213_234505_979_21607500b6194438afadbfa795b9538a.
Use inspect_b10_bounded_epoch.py with that root, archive and --engine
pointing at the matching deployed DLL and isolated game. Compiled Choke
replay passed. Six changes to an X face at 4/8/12/16/20/23. All seven
leases installed a fresh direct factor on 496 coupled rows with 7,880
entries each. 484,792 elimination updates, 580,108 triangular visits
including the 14 setup solves and 23,712 lift visits over 24 corrections.
No stored guard loss. Final unscaled RMS/max .000004016/.0001688 Pa over
57,992 rows, discarded probe .0023672. Independent final pressure error
RMS/max .000002199/.00002288 Pa and max flow error 1.652e-8 Q.
Expected post-Record quarantine. No gradient, completed cycles or transport.
Cold onset, constant shifts and wider admission remain unverified.
