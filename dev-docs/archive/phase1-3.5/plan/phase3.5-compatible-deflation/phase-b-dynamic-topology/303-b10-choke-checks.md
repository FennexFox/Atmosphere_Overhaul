# B10-0201 — exact Choke representation checks

## Cost decision under 0099

[302](302-b10-ordinary-pair.md) measured 42.34 ms in the affine
remainder on late workers without terminal export. Of these 16 first
due observations, taskEnd followed due by 4.66–55.04 ms. This is a
lower bound before completion and collection. One source of repeated
work is the guard on X, Z and sky coefficients on entry, before and
after each of six updates and on exit. That is 42 array checks and
2,625,000 elements on this mesh. Do not infer a service pass by
subtracting isolated costs.

For AO_B10_STRUCTURE use ordered vector comparisons for the existing
coefficient ranges, then compare the same binary32 product. A matching
product is necessarily finite. Opposite signed zeros remain equal.
On the first suspect vector, fall through to the original scalar scan
from its first lane. Preserve shape, exception text and exact failure
precedence. No new state, policy, callback or allocation. Independent
review concurred with this scope. Keep the scalar fallback.

## Matched checks

* Local ao201/pairs.txt, Release in the private Waylith .NET 10 host
  from 300. Original and new method bodies on three manufactured
  250² fields, including retained fractional multipliers. Six warmup
  pairs then 16 alternating pairs of 42 calls. Eight lanes. Median
  7.877 vs .976 ms, paired median saving 6.795 ms, zero allocation.
* ao201/map.py adapts the source-linked MapMic harness in a disposable
  directory. Use 250², room width 13, changing Choke pocket, packed
  scratch and guard on entry/exit. Compare the old method from a74f386
  against the new one in the same process on fresh engines. Six warmup
  pairs then 16 alternating pairs. Time Run through queue checks with
  the fixture checks and terminal digest included. Seven epochs,
  six actual changes to face, sky and RHS. Identical terminal pressure
  digest A5B73C5F4A178681EC527A4993E5015FB7D32E2111452BE62FEBD9F96E1E3142
  and flow ±.14983953474365602. Median 27.894 vs 22.725 ms, paired
  median saving 3.207 ms, faster in 12/16. This sparse manufactured
  case does not estimate full gameplay.
* Release AffinePortLayout passed default, B10BoundedDispatchTest,
  and the latter with hardware intrinsics disabled, including adjacent
  failures, odd tails, signed zeros and nonfinite inputs. Unmodified
  MapMic passed all five checks through Record, Finish and queue.
  RW1.7 default and opt-in Release built. No new game launches here.

Retain this local improvement. It alone cannot explain or clear the
larger recurring misses. Check support validation and the remaining
cost on identical input before another launch.
