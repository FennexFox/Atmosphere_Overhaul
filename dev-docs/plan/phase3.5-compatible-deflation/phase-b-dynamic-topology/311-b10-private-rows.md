# B10-0212 — private operator rows across refreshes

## Decision under 0099 and 0197

[310](310-b10-unheld-speeds.md) leaves a large recurring transaction
cost. Separate validation from copying. Profile the 250² source-linked
MapMic case from [303](303-b10-choke-checks.md), room width 13, with
the 13 fixed inputs checked at packed boundaries. Compare a frozen
room and one with six real Choke transitions. Six warmup pairs and
16 ordered pairs per arm, reverse the order each round. Require all
fixture assertions, pressure digest, flows and ownership to agree.
Inspect allocations and time before considering another launch.
Zero game launches. Local ao212/map.py and pair.py, .NET 10 Release.

On the changing input, 22 lease checks, seven observations and 19
preparation checks with the fixed arrays. Median 1.99, 2.90 and
2.69 ms respectively. Entry lease checks overlap factor timing.
All six callback bodies together cost 3.32 ms including support,
Choke and copying. These are nested, manufactured measurements.

## Ownership

Keep all checks. Under AO_B10_STRUCTURE each previously validated
private float row can serve the next snapshot if every value matches.
Compare signed zeros as before. Each different row must be detached
and validated before installing a changed lease. Do not publish a
borrowed view. Preserve error order, invalid capture rejection, exact
change flags and rebuilds. The actual pressure input stays untouched.

For a scoped bounded solve without window capture, transfer the already
detached working input after final checks. Clone pressure and flow,
which still belong to the last retained window. Unscoped callbacks and
witnesses keep full detachment. Independent review found no blocker.

## Paired results

Base 381466e. Alternate old and new branches in the same process.
Measure packed RunPassiveCandidate including entry/exit preparation
and applicable Choke checks. Exclude engine construction, snapshot
setup, terminal digest and subsequent transport checks. No inner
timers in these pairs. Keep fixture assertions in callbacks.

| Input | Median ms old / new | Median paired saving | Faster | Median allocated MB old / new |
| --- | ---: | ---: | ---: | ---: |
| Frozen | 11.056 / 10.358 | .434 ms | 9/16 | 10.179 / 8.178 |
| Six changes | 17.959 / 15.506 | 2.709 ms | 14/16 | 30.288 / 20.769 |

Both pressure digests matched within each arm and both had terminal
flow ±.14983953474365602. Allocation fell on all pairs. The frozen
time result is inconclusive. All 80 bounded workers in 310 held one
epoch with one factor build. Only the terminal row transfer removes
large payloads there, 2 MB per update. Do not project the additional
7.5 MB changing-case saving onto those histories or infer a clock pass.
No cross-update pool, solver, admission, save or clock change.

## Verification

* Release DynamicOperatorEpoch default and AO_B10_STRUCTURE, AffinePortLayout
  default and B10BoundedDispatchTest, B10NoCoarseSchedule with B10BoundedDirect
  and B10StructureTrial --interior-checks. Repeat the opt-in checks without
  hardware intrinsics. All passed. Mutate returned coefficients and groups,
  check response and retained window separation, change one carried row
  at a time, reject a late NaN after a valid edit without advancing the
  prior lease. Unmodified MapMic passed all five through Record, Finish
  and queue. Both RW1.7 Release builds passed, 6/5 warnings.
* Run [234](234-b10-interior-runtime.md) --mic and --mic --powered.
  Managed SHA256 a9c019185333745ff763aa6e15b82108b428a1e34506db1fb2b5bd15cc1ac25d.
  23/23 and 24/24 passed, both --interior-boundary trajectories matched
  [296](296-b10-choke-factor-budget.md). Against its archived reports,
  the separate Python quadraticChange dot product differed by at most
  2.73e−12. No reference, intermediate guard or work differences.
* To resolve that discrepancy, build the same test project from the
  381466e blobs. Call audit_b10_interior.run_managed with the same data
  for both DLLs at each audit request. Compare the entire sorted raw
  JSON except elapsedMs, allocatedBytes and peakWorkingSetBytes before
  Python scoring. Identical for all 47 starts and both --compare --smoke
  openings across all three methods including Immediate. These replay
  tests check numerical behavior. They do not all take the scoped
  terminal transfer. Keep the changing-row tests above separately.
