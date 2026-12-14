# B10-0061 — R08 split and reconnect

**HOLD.** The single authorized isolated run completed 13 of 40 cycles. The ordinary worker rejected the stored port-block proposal during solve 14. Reconnection at 31 and subsequent recovery were not observed. Preserve this control. No retry, policy relaxation or production change.

## Evidence

The B v4 fan stayed stopped, the vent and door closed and grilles open. Before launch the fixture waits for gas ownership to clear and checks topology invalidation and network replacement. The solver requires a current preparation lease. The registry and built graph admitted the split. Solves 1–10 had 42 nodes and one component. Solves 11–13 had 41 nodes and two components, inside/exterior and A/B. Preparation generations 1–13 advanced with the solves. Exact, Record and synchronized flows agreed for 52 port observations. At solve 11 the pairs carried -0.1263153/+0.1263153 and +0.00117665/-0.00117665 Q. Room temperatures across the observed prefix ranged from 19.9260 to 21.1448 C, absolute gauge peaked at 259.823 Pa and wind at 0.05693 m/s. Peak absolute grille flow was 1.49195 Q.

Solves 1/10/11 passed the applicable R08 sparse-reference limits. Maximum pressure error 0.00002480 Pa and flow error 8.19e-8 Q. The packed response changed from one four-port block to two two-port blocks. No claim about unobserved operator states or full physical acceptance. The historical SOR24 result in [59](59-b04-closure-and-b05-handoff.md) cannot certify Immediate recovery.

The next launch at tick 276 faulted and was collected at tick 285. The exception was GuardedPortBlock: uncertified stored block energy. This requires a positive upper bound. It does not establish the exact sign or a causal connection to the split. The settled map paused with no pending duct gas. Save entry and reentry were blocked. This is containment only. No failed-cycle operands were exported because the ordinary writer handled only extended Jet blocks.

## Reproduction and limitations

Base 830cb92 plus the R08 changes, before the subsequent failure-only instrumentation. RW1.7 Release Immediate DLL SHA256 111EE32D9FA9AD62E62939DC7E42C761B0807132E505E05BD6CAF79C75464CFD, MVID 89359748-4bcb-487a-867d-2f9c4e2434b0. Reuse the isolated game, preparation and build procedure in [191](191-b10-immediate-vent.md). Local root 20261213_144841_934_4cfe8080daa34789bdbde3ef510967c1. One launch budgeted 1–2 minutes, 40 cycles with seven guarded sweeps and up to 36 GMRES steps each. No memory or performance admission.

~~~powershell
./Tests/RuntimeRegression/RunRegression.ps1 -GameDir $game -BuildManifest $manifest -FixtureBase $base -Fixture B -Solver RhsOnly -B10ImmediateGmres -B10CycleFault OrdinaryDirectFan -Measure 40 -FanSchedule '0:0' -VentSchedule '0:0' -DuctSchedule '0:1,10:0,30:1' -CloseOnCompletion
python Tests/RuntimeRegression/inspect_b10_immediate_r08.py $root --output "$root/summary.json"
~~~

The inspector validates the quarantined prefix only. The launcher correctly rejected incomplete execution. NativeDuctPreparation and existing layout checks ran before launch. The new R08-specific synthetic test was completed after launch. Its initial harness incorrectly reused a live preparation and compared compact flows in native order. After consuming each lease and projecting/expanding through the layout, the test passed stale rejection and split/rejoined mappings with permuted order. Python discovery ran 1012 tests with two skips.

## Replay proposal (authorized and executed in [193](193-b10-immediate-r08-energy.md))

Approve one fresh isolated diagnostic replay on the same 40-cycle target. Keep 40 Q working, 4 Q Record and the stored-energy guard unchanged. The post-run build adds failure-only export of the existing detached operands with cycle, window, preparation, epoch and components in b10-port-block-rejected-NNNN.csv. It compiled and passed managed checks. Native export is unverified. On recurrence, stop and independently evaluate the represented energy change from exact binary operands. If it completes, verify recovery and preserve the unexplained original failure. Do not launch repeated trials to seek a pass.
