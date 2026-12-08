# B03b — limited Native transport protocol (0027)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: implemented bounded one-cycle trial, Python 115/115 PASS. RW17
compile, deployment and all three actual completed-cycle arms NOT RUN.
B03b remains open. No generic low-pressure transport system or production
solver change. No additional pretransport preview phase; this is the actual
transport compatibility trial of the previously accepted Native SOR candidate.

## Fixed scope and pre-gradient authorization

Exactly three independent isolated C Default replays, same 250x250 fixture
save SHA-256 `66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`,
12x12 rooms, 9x1 corridor, ambient 2000 Pa, duct seed 1 Pa, A/B lobe
1600 Pa, normal divisor 1, SOR24, zero warmup, one measured cycle:
Legacy, CoupledCoarse, DynamicGuardedSolve RhsOnly/coarse ON. No faults,
Jacobi, sky duct, fans, nozzle, dynamic topology or extra sweeps. Do not
change the 0022 residual/terminal thresholds, B03a schedule, guarded block,
Native transaction or existing transport arithmetic. Jacobi23 remains HOLD.

New `-B03bTransport` is explicit and mutually exclusive with Jacobi/faults;
only the existing live replay ownership path may authorize it. Reuse actual
0020/0024 projection evidence, not a synthetic pressure field. Before
returning from `B03bLiveStopAfterSolve`, hash the complete actual existing
binary (magic/version and all payload bytes), omitting only the two initial
BinaryWriter string records for MVID and run ID after verifying them:

| Solver | Canonical SHA-256 |
| --- | --- |
| Legacy | `f284cbc9be36e32bfd3118cda87471c02345be65e0bd0ba3568eb7cb5df534fe` |
| CoupledCoarse | `181584f2e3dff08aa4a54cf60e874a6ad0cb9b9b48a47b14a09b6dfdb921bd17` |
| RhsOnly, coarse ON | `6df42372437ccd1f7d0a4077c719ee196f1bb91c620ca79bac0939ce5d4b0fc3` |

References: accepted 0020 archive `1ce2abdc0464ccf15e49cb1c69fbda0e3859b0ae66293293397e0981d5e976b7`
and 0024 archive `f7d8747626901d702f7cfca22ea264c8beb9193ada879e5b15330ef6434e1cd2`.
All three reference digest extractions rechecked locally. Any mismatch is
HOLD, not permission to substitute a new digest. Candidate additionally
requires exact final native working/recorded pressure/flow identity; Legacy
retains its historical tiny Record/working rounding difference. The actual
projection proof is replayed independently again offline, including 0022
quality/nonunit coverage for the candidate. No pressure equation re-design.

## Actual one-cycle transport and predeclared envelope

After exact authorization, let existing `ProjectAndFinalize`, wall leakage,
jet completion, `FinishDucts`, `Advect`, queued DuctGasStep, worker snapshot
and ordinary main-thread synchronization execute. Suppress unrelated gas
scheduler dispatch after the one-shot launch. Require no running gas task.
At the existing `FinishDucts` call, capture actual FinishStep inputs before
Advect and raw output before recovery clamps. This passive fixture has eight
nodes compressed to ONE mixing key, zero chain edges, two open floor ports.
Do not infer validation of multi-key/fan/chain transport from this trial.

- Keep existing projection gauge <=2000 Pa, active absolute >=1000 Pa,
  maximum standard flow <=0.1 m3/s; verify actual Record->GrilleQ conversion.
- Apply the 0021 proposed one-shot exchange fraction <=0.1 to actual port
  absolute pressure and dt, and existing 0021 key-balance tolerance
  `1e-12 + 1e-9 * sum(abs(incident Q))`. Node pressure in [1000,4000] Pa,
  fixed model amount .5; these are trial bounds, not physical gas inventory.
- Whole-grid finite fields; active pressure bounds as above, actual wind
  <= configured cap + .001 m/s (positive cap <=120 m/s), temperature between
  configured minimum and 100 C, nonnegative vapor/mist, oxygen 0..100.
  Raw duct scalar output finite and within bounds before model sanitization.
  Temperature ceiling and wind cap restriction are conservative fixture-only
  test decisions, not production assertions. No relative wind-ranking gate.
- Reconstruct represented mixing matrix and positive pivots, independently
  solve exact-rational mixing equations for actual pre-Advect node/source
  values, check raw node and outlet results (`rel_tol=1e-9`, `abs_tol=1e-10`).
  Do not infer physical mass/energy conservation from this mixing rule.
- Verify actual pending gas ledger equals FinishStep Q/amount/dt/port pressure;
  one entry, consumed by normal synchronization; no pending/running gas,
  GasAmountRef identity, finite nonnegative gas concentration/carry arrays.
  This does not inject a tracer or certify nonempty gas-species conservation.
- Require normal worker return and exactly one completed cycle, final grid,
  final node/flow consistency and cycle 0/1 trajectory/flow rows. Report all
  three final physical metrics for matched review; no further cycle allowed.
  No success marker from a projection-only or aborted run accepted.

The ordinary synchronization path is invoked once under a reentrancy guard
for the authorized worker. Unexpected worker failure uses the existing
quarantine path; a sync failure is a failed measurement, not a full-step
rollback. The map remains disposable and may not resume. Native transaction
atomicity established by 0026 is not extended to entire simulation steps.

## Execution and verification

Build/deploy the actual RW17 source tree (no relocation) and run:

```
python Tests/RuntimeRegression/run_b03b_baseline.py --fixture-base "$fixtureC" --candidate-transport
```

The runner verifies HEAD/branch/source blob set, staged build-source and
DLL identity, isolates environment and launches sequentially. Abort on the
first invalid arm, retain evidence. Output Downloads archive prefix
`AO-phase35-b03b-candidate-transport-`; success
`NATIVE_TRANSPORT_COLLECTED`, `ONE_CYCLE_TRANSPORT_ONLY`, not production
acceptance. Python tests 115/115 PASS (99 previous plus 16 new tests),
including actual single-key topology manufactured control, wrong Record,
wrong chain balance, bad raw output/ledger/field, canonical digest and
wire negative controls. No C# compiler or game runtime available here;
patch context checks and full reconstructed hashes for remote map, Ducts,
and launcher only. Real compile and three actual trials required.

After review, decide bounded SOR disposition and separately address the
Jacobi quality HOLD; no new B04 entry or C reopening. Legacy default,
no common C# relocation, no automatic commit, no generated artifacts staged.
