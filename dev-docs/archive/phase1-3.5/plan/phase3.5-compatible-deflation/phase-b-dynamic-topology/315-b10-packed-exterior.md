# B10-0216 — exterior red-black stores

## Scope and cost decision under 0099 and 0197

[310](310-b10-unheld-speeds.md) and [312](312-b10-unheld-recovery.md)
leave recurring service short. Try one locally reversible change to
the 48 exterior passes per update. Keep only a measured saving with
identical stores, full guards and the same solve schedule. Stop on
disagreement. Offline .NET 10 Release, 1d97b2e plus the linked
interior change. Zero game launches. Local measurements in ao216.

For the bounded structure trial, start each contiguous vector on the
selected color. Every other lane reads opposite-color neighbors. Keep
excluded cells and the opposite color bitwise intact. Set selected
blocked cells to positive zero. Mask inactive divisions, preserve the
diagonal and numerator addition order and handle the tail scalarly.
Keep Smooth on the other paths and without hardware acceleration.
Independent review checked row and color boundaries, guards and the
fallback. No change to flow evaluation or the stored correction.

## Evidence

- Detached screen.py, scalar Smooth and vector row on 20 widths 3–321
  and five densities. 4,800 per-color full array comparisons identical.
  At 250², six warmup pairs and 16 alternating pairs per density. Time
  24 red-black pairs only. Paired median saving at 1/50/95/100 percent
  active was .962/4.158/3.276/.887 ms. Synthetic fields.
- B10NoCoarseSchedule --interior-checks with B10BoundedDirect and
  B10StructureTrial. Assert every float bit after each color on 75
  cases (3,600 comparisons), including excluded slots, signed zeros
  and irregular widths. Passed at eight and four accelerated float
  lanes, hardware disabled and default scalar build. Report the actual
  runtime path after review. MapMic passed all five through Record,
  Finish and queue. Both --interior-boundary trajectories matched
  [311](311-b10-private-rows.md) excluding elapsed and allocation.
  First allocated 550,928 vs 544,680 bytes, second unchanged at
  1,713,072. RW1.7 Release default and opt-in built with 6/5 warnings.
- compare.py replayed audit_b10_interior --mic on both sets and
  --compare --smoke using the 311 test DLL and the trial DLL SHA256
  e7ecc657b49607b5097cf4dd405db7a3f0ffcce087c355e5eeef18a7d658a616
  (before adding the test-only lane print). Compare sorted managed
  JSON before scoring excluding elapsedMs, allocatedBytes and
  peakWorkingSetBytes. All equal, including seed refusals. 23/23
  and 24/24 passed. Full Immediate, direct and local GMRES passed
  both openings. Across the 47 starts the usual warmup and three
  runs gave a paired median improvement of .630 ms, 33 faster.
  Allocations matched on 46 and fell 416 bytes on one.

## Paired timing on archived inputs

Disposable ab.py switched scalar and packed in the same binary.
Six warmup pairs, 16 measured pairs per input with reversed order
each round. Time LocalComparison.Solve only. Terminal flow recheck,
pressure bit comparison, sample assembly, serialization and Python
reference scoring outside timing. Retain in-solve safety checks.
Compare exact first sample pressure and flow on every repetition.
The initial wrapper omitted the report's elapsed and allocation
fields. Reused its original measurements and first sample with
the packed medians for scoring. No replacement timing run.

| Input | Scalar / packed median ms | Paired median saved ms | Faster pairs |
| --- | ---: | ---: | ---: |
| B06-0010 OpenAggregate 200/1 | 18.755 / 17.905 | .922 | 10/16 |
| B06-0010 CycleAggregate 200/11 | 17.330 / 17.052 | .924 | 12/16 |
| B04-0015 R05/1 | 18.206 / 17.110 | .371 | 10/16 |
| B04-0015 R08/11 | 17.403 / 16.756 | .171 | 11/16 |

Keep the scoped change. The measured improvement is small, with
no claim of a Native worker, allocation or deadline gain. These
frozen measurements omit assembly, live preparation, collection
and other simulation work. Do not spend a launch on this alone.
