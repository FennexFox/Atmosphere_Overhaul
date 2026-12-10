# PR #4 — standalone observation integrity (Review-0008)

Review-0007 PASS: manifest 51/51, 42/42 postimages, Python 916 PASS / 2 SKIP; five historical artifacts replayed, unchanged DLL/MVID `f8825fdd-2e60-49d1-a912-ba8cc709266d`. PR comment 7574057857. No new Native run.

## Review-body dispositions in this batch

Accept the missing/contradictory observation findings in the standalone readers:

- B04 and B05 candidates: require every expected cycle/region and cycle/port exactly once, including cycle-zero; check numeric samples before extrema, bind clocks to the run window and to each other. R09 uses C v1 regions/ports; active B04 uses B v4; B05 uses C v1. Historical finite physical limits retain their original meanings.
- R10 controls: trajectory ticks must match arm/start/end boundaries; RMS and absolute residual magnitude cannot be negative (signed sums remain signed).
- B-v4 vent/FanLong: check all trajectory and flow samples before aggregation, exact per-cycle clocks and port label/coordinates; FanLong requires one actual fan chain, including zero flow. The other vent arms retain their existing chain-count rule. FanLong report checks clock identity independently of the paced wrapper; ordinary FanLong controls require sealed room and correct x/z, not a flat-index alias. No new fan physics threshold.
- B06 projection CLI: bind the native witness audit to 250x250 with ports 2578 and 2585. Generic `row_math` remains generic. A small synthetic witness is not a valid native projection receipt.
- Historical cadence: require scenario R10 in each scenario row, compare cycle-zero topology between arms. Timing: anchor cycle zero at armTick. Nested timing capture identity is a separate pending schema issue, not solved by these checks.
- B05 controls: bind requested scenario/solver to run metadata. Jet verifier: strictly increasing completion ticks. B04 rollback: exact five outcome counters with integer zero values.
- Frozen R10 basis screen: reject report output aliased to the input archive (resolved path and existing samefile check).

## Verification

Eight additional Python unittest cases plus strengthened existing fixtures (complete trajectory and flow fields, invalid fan clocks/labels/nonfinite sample); 926 tests in reconstructed environment. Reuse immutable Review-0006 R11Open, Review-0003 FanLong, Review-0002 R10 CoupledCoarse, Review-0005 projection and Legacy Jet. Expect 470 completed historical cycles and 24 projection sweeps. Replay five negative mutations in temporary copies: missing trajectory row, nonfinite final sample, empty FanLong chain array, shifted R10 tick window, negative RMS. Do not rewrite the original ZIPs. No Native launch or C# changes; require identical DLL/MVID to Review-0007 before reusing Managed results.

No new physical acceptance, global limits or solver changes. Historical B04 active arms, ordinary FanLong control and cadence/timing archives are not replayed in this batch; synthetic coverage and source checks are not direct runtime evidence. Windows build remains owner-side verification.

## Remaining work

Review remaining non-inline items in PR #4: passive RHS history; frozen operator pump fields; admission JSON types; historical R01 seed binding; B04d archive snapshot digest; nested timing capture identity (historical headers must not acquire retroactive identity); runtime marker read boundary; redundant compact-flow work; remaining Managed test-quality observations. Check for additional comments, and record each disposition, including rejected or deferred suggestions. Do not expand solver/physics scope or require all historical experiments to be repeated. No merge before fixes are verified and pushed. Legacy default; generalized R01 and Integrated A/B OPEN; physical HOLD; Phase D NOT RUN; Phase 4 BLOCKED.
