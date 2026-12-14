# B10-0114 — actual grid acceptance and missing full operator

## Prelaunch budgets under 0099

Two independent questions on isolated RW1.7 1.7.5028 rev893 with the
[240](240-b10-bounded-powered.md) build flags, no interval trial. All use
the [238](238-b10-bounded-cadence.md) pinned B v4 save and Normal with
zero warmup. One launch at a time, 1–2 min each from 240/243 and original
R14-C start-to-finish times, 180 s timeout each. Stop the affected batch
on a guard, identity, work, integrity or execution failure.

1. One bounded R07 replay as 240 plus -B10Delivery. 40 synchronized
   six-tick target cycles of 24 sweeps. No historical receipt contains
   these four-port cell writes. On the first clean drain only seed
   AO_BlindSmoke at inside (100) and outside (255) on the isolated map.
   All further gas behavior is native. Check exact Finish payload identity,
   grid writes and measured readback, closed interval, bridge carries and
   room/duct storage. A lack of nonzero gives cannot earn delivery credit.
   No real save or exit, graph replacement or general mass-balance claim.
   The physical comparison is diagnostic for the tracer.
2. At most two isolated [R14-C](../phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md)
   full captures. Both original accepted receipts contain just 86 of 58,047
   active rows. These cannot establish a changed backend's full response.
   Use -Fixture B -Solver RhsOnly -GuardedPortBlock -B10StiffCapture
   -Measure 1 -JacobiSweeps 23 -DuctPressurePa 1 -LobePressureDifferencePa 1
   -StiffnessDivisor 1. Keep all original controls. Only after the Native
   control and the one detached 24-sweep bounded comparison pass may 128
   run once with the same screens. No greater divisor or changed timing.
   Check all 16 Pa / 32 Q intermediates and 5 Pa regional, .05 Q final,
   nonincreasing whole-field RMS and original Native wind and stiffness.
   A frozen comparison earns no bounded Native wind or transport credit.

The temporary observation in the historical C adapter changes its blob
identity. Keep the original B03b baseline pin intact and retire capture
wiring after recording the missing operands. No baseline run during
instrumentation. Keep earlier failures, integrated C credit and current
B development evidence separate.

## Observations, budgets spent

Revision 672c62d, assembly SHA-256
594746E811C7BD90FC4BBC12F1DBF823A30308D711994A3D8C86AF101205CC09,
MVID 81e75ec7-f05e-4b99-b4d7-5f43944da309. Run IDs below are relative to
LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression.

**R07Bridge** `20261214_004026_909_0d2995c7666a4c5591abff41f8c7a8e7`.
Run inspect_b10_immediate_powered.py ROOT R07 --bounded and
audit_b10_bounded_delivery.py ROOT. Six reference joins passed. 40 actual
drains of 42 nodes each and 160 port readbacks. The seed total of 355
ended at 350. Debits of 9 and 3 at 2346 and 2355, seven actual credits.
Final outstanding at 2346/2355/4846/7346 respectively
0.432739818 / 4.504956843 / 0.026264014 / 0.035819743. Remaining
0.00021958 in mixing holds within rounding. Fractional take requests do
not represent withdrawn gas. The sum of graph concentration samples
times node amounts is not transferable inventory.

Outside 2355 stayed at 255 with zero flow and payment and a 5.504956837
carry during 11–30. Its three credits at 3/38/40 used space freed by a
take within the same drain. No independent emptying with idle flow, no
replacement or persistence credit. Current transport may skip payment
without tracer or a queued step. Retain [228](228-b10-delivery-save.md)
obligations for the original cell, storage and recovery.

**R14-C**. Both Native Jacobi23 controls passed, including 92/92 exact
stores each. The full-grid observer was retired after these captures,
restoring the historical adapter pin. Independently replay the frozen
58,047 rows with audit_b10_bounded_stiff_full.py CONTROL --dll DLL,
then add --control-report FIRST_JSON --stiff STIFF. Managed DLL SHA-256
25DAC21F58D7C18E29A8D8C408BE70F904E2F4422DC0AC8D509A5F9D5100E060.

| Divisor | Run | Capture SHA-256 |
| --- | --- | --- |
| 1 | `20261214_004122_456_3f6767289da3400295a418fda5bee731` | 6a36d34d64031d4dd33a33e1b02407efae25c43ba8334944fd669b6fbc06c7b7 |
| 128 | `20261214_004425_379_3bc776264b954416b758e1f7a70c45bd` | e9a6c0042e3c98342817f8da0fda6cd7bbaa5d69e40afccbe12f613acfa82956 |

| Divisor | Stiffness | Initial / control / bounded RMS Pa | Native wind | Bounded peak Pa / Q | Bounded final region Pa / Q | Max absolute errors Pa / Q |
| --- | ---: | --- | ---: | --- | --- | --- |
| 1 | .044501 | .283596 / .070326 / .000337 | .000742 | 13.90625 / .125235 | 1.792631 / .010328 | .002505 / .00001740 |
| 128 | 5.696066 | .285326 / .070336 / .000337 | .036245 | 13.90625 / 16.030073 | 1.792631 / .014656 | .002505 / .00002478 |

Both detached comparisons passed with 24 exterior pairs, 260 interior
rows plus four ports, one factor build, 2,860 entries and 17,983 updates.
Neither changes earlier no-coarse failures. Bounded Native R14-C and
its wind and transport remain NOT RUN. After retirement both builds
passed, RuntimeRegression ran 1,085 with two skips, and Transfer including
B v4 and RW1.7 Scribe passed.
