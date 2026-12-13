# B10-0189 — choose the factor before a changing halo crosses the limit

[237](237-b10-bounded-interior.md) bounded the initial factor.
A qualifying passive room with an unrelated roof opening can pass
that check and lose its last window. Compare the same source-linked
inputs using python -B Tests/B10NoCoarseSchedule/MapMic/run.py with
--historical (two original solver blobs from 3edd70a) then without.
Manufactured coefficients and warm state, real Choke and affine row
refresh. The fractional faces, sky beta and RHS change at all six
boundaries. This is a resource counterexample, not gameplay incidence.

- At width 114, 2,280 duct-room cells, a positive-beta neighbor enters
  the correction after sweep 23. Work bound 15,987,622 → 16,256,839.
  The old direct lease refused before final evaluation, Record, Finish
  or queue. Explicit solve-local restoration and Finish refusal verified.
  No fallback or whole-cycle recovery.
- Under 0099 retain the same limits and numerical guards. At first
  selection also bound all possible immediate neighbors of ports and
  active zero-beta cells. Include potential underflow at Choke's
  minimum multiplier. The mask and port layout are fixed. Removing
  sorted cells cannot increase count or half-bandwidth. Use actual
  rows for each solve and keep the per-lease rejection backstop.
- Width 114 now selected MIC at entry, rebuilt seven times, 68 steps
  and no cap. Raw maximum residual 6.172e-7 Pa. Width 113 stayed
  direct throughout, 15,585,182 → 15,849,834 and 5.925e-7 Pa.
  Both max errors 4.471e-8 Pa. Record and Finish verified with a
  constructed queue and the real guard. The three original
  [291](291-b10-map-mic.md) controls passed. No game launches.

Repeat the [237](237-b10-bounded-interior.md) managed Release
--interior-checks, --interior-boundary and both --mic archives.
Prior f08ecf1ec73127887f86c1903c1922deb98be31dc4315947ee8c770268415394
and new aa42d0a1982215c5e547408d37ba2908fedf7356257d53a1d519408e142074a7.
All 47 reports identical except DLL identity, timings, allocation
and process peaks. Median allocations increased 5,384 bytes in each
cohort. Single-run medians 25.15 → 25.66 and 23.37 → 24.60 ms.
No inference about ordinary elapsed performance or independent
Native MIC service. Keep the detached high entry limits.

Independent review confirmed the one-ring bound for fixed masks,
ports and native Choke. Arbitrary replacement beta arrays are outside
that proof. The checks still reject an unexpected later overrun.
Both RW1.7 builds succeeded. No change to admission or policy.

Follow-up linked checks pin the actual minimum multiplier and recompute
atmospheric membership and the joint basis after each Choke update.
The separate pocket stayed excluded throughout both comparisons.
This does not waive the group-coverage guard on shrinking supports.
