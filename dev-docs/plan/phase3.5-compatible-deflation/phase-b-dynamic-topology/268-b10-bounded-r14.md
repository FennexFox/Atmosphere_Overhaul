# B10-0147 — bounded candidate through R14-C transport

## Delegated budget under 0099

[244](244-b10-bounded-transport.md) verified the bounded 24-sweep
kernel on both archived 58,047-row inputs. The historical Jacobi23
worker cannot establish the candidate's actual Record, transport or
wind. Keep those findings and [original limits and amendments](../phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md).
No change to the pinned Jacobi adapter or its authorities.

Up to two serial 1.7.5028 launches on one isolated Release DLL
with 267 flags. Use fresh copies of B v4, SHA256
989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD.
Stationary stopped fan, all ports open, 1/1 Pa, Normal six-tick target,
zero warmup and exactly one measured 24-sweep solve per launch,
seven windows and six callbacks. No timing veto or save. Expect
1–2 min per client based on 244 and 266. Timeout 180 s. Use
RunRegression.ps1 -Fixture B -FixtureBase BASE -Solver RhsOnly
-B10CycleFault OrdinaryDirectFan -B10BoundedR14 -Measure 1
-DuctPressurePa 1 -LobePressureDifferencePa 1 -StiffnessDivisor 1
and the isolated game, manifest and -CloseOnCompletion.

Only after the divisor 1 control and independent review of its
receipts pass may the same request use divisor 128. Stop on any
identity, execution, work, guard, numerical or transport failure.
No higher divisor, alternate solve, changed guard or unchanged repeat.
Check tooling discrepancies against existing bytes first.

Require the original active field and 100 regional cells. Match
stiffness .0445005 or 5.696066 within 1%. Bound every working
observation by 16 Pa and 32 Q. Before publication require nonincreasing
full diagonal-scaled residual RMS, 5 Pa in the fixture regions and
.05 Q final. Verify final regional wind ≤.2 m/s, synchronized state,
ports and queue with an independent numerical comparison. Remain
separate from arbitrary-map admission and historical C approval.

Both NativeDuctPreparation build variants passed, including typed
envelope, wrong divisor, actor and widened-cap rejections. Default
and opt-in game builds passed preflight. The override is restricted
to the authenticated isolated control with a stopped fan. It cannot
be requested by the map opt-in or a powered dispatch.

## Control observation gap

One launch on 512334d (MVID 0d779f37-6850-4364-acfe-444a6c20b232),
20261214_040238_802_b9deb230b3e742b0b48c3afa9210f4a0, stopped the batch. Exact
244 operands, independent operator, 16/32 working, regional
1.792631 Pa, .010328 Q, .0003794 m/s and .283596 to .000337 Pa RMS
passed. All four Record values matched synchronized flows at tick 41
and the bounded runtime consumed one queue. However the stopped
fan observer omitted the actual queued values, dt and substeps.
No independent payload comparison is possible from these bytes.
Retain incomplete status. Divisor 128 NOT RUN on this revision.

Extend the existing four-port queue observer to this one stopped
case. No change to queue publication, algorithm or gates. Under 0099
register one replacement divisor 1 and one conditional 128 on the
same new DLL, same pinned fixture, stationary Normal 1 × 24 each,
seven windows, six callbacks, 1–2 min each (44 s control), 180 s
timeout. All preceding stop rules apply including exact exported
payload agreement. No further unchanged control repetition.

## B10-0148 and 0149 results

73e5302, MVID 7ee3dd9c-e0ef-4aaf-bf3d-3e39966fbe13, SHA256
A8EBF723DE67BE81C63EDA61291B5A255F8481D78239D3C3A96ED5D38EF94245.
Run inspect_b10_bounded_r14.py ROOT HISTORICAL_244_ROOT with
--mvid and --sha256 above, matching divisor. Two passes.

| Divisor and root | Stiffness | Working max Q | RMS Pa start → final | Final max Q | Reference max Q error | Wind m/s | Launch → sync |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 20261214_040433_927_f5ae09e7054c4a1b92ac994b059995a5 | .044500514 | .125235 | .283596 → .000336782 | .01032824 | .000017391 | .00037938 | 6 → 40 |
| 128 20261214_040714_589_bfb444ecec454db99cea3e0da3d37bca | 5.69606577 | 16.030073 | .285326 → .000336781 | .01465571 | .000024774 | .00043572 | 6 → 41 |

Both matched all 58,047 represented rows against 244. Working max
13.90625 Pa, final full 13.61468 and regional 1.792631 Pa, independent
max error .002505 Pa or less. One 264-row factor, 2,860 nonzeros,
17,983 updates, 152,880 triangular and 24,960 lift visits each.
Four same-port Record, queue and sync joins per run, dt .200000003,
one subdivision and no pending delivery. Independent review confirmed
the control and payload before 128. Six represented ticks per run
give no cadence credit. No general stiffness, gameplay or recovery claim.

Retired the temporary selector, override, observer and associated
launch controls back to 5e55f50 after capture. Reproduce only at
73e5302 with new authority. Retained both inspectors and evidence.
Python discovery after retirement ran 1,166 with two skips and no failures.
