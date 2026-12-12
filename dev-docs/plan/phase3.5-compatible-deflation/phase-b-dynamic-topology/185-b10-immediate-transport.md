# B10-0053 · Immediate transport and R01 entry decision

2026-12-13, base 9c198ee plus this source diff. Existing generated files and RuntimeRegression README changes excluded. [184](184-b10-immediate.md) established bounded Record and containment. The nominal run had no content ledger. The remaining question was whether the accepted scalar writes and queue actually correspond to this schedule.

## Existing selected ledger

Use the same 20 Pa Immediate replay with -B10SelectedAccounting. The existing SelectedOrdinaryV1 protocol is additionally allowed only for the 40-cycle Immediate open passive control without faults. No new tracer, solver changes or relaxed numerical screens. The first launch (20261213_070938_628) stopped at fixture bootstrap before measurement because the independent fixture guard still excluded accounting. Narrowed that check to match the launcher and regression admission.

RW1.7 1.7.5028 rev893 Release, B10ImmediateIntegration=true. DLL SHA256 ba500d1f78036d519bfd8be50e8e6e673e07a24319e1afad60ecd89d5475c770. Local evidence in %LOCALAPPDATA%/AO-DuctDiagnostics/isolated-regression/20261213_071049_689_4a3a6e5f6dac41bf962f90171d4c07d5. One completed launch, about a minute including startup, 40 cycles, 280 guarded sweeps and 1440 Krylov steps. No solve-only time or allocation claim. The two launches used the same prepared save as 184.

Run inspect_b10_no_coarse.py ROOT --output REPORT. Both this and the previous uninstrumented receipt passed the bounded reference screen. RuntimeRegression ran 1006 tests, two skipped. All 80 converted Record values matched enqueue and synchronized flow by cycle and cell exactly. Queue identity, drain and actual clocks passed inspect_b10_accounting. The elapsed ticks differ between runs. Do not compare them as matched forcing histories.

| Cell | Signed queued standard volume | Accepted temperature content | Accepted moisture content |
| --- | ---: | ---: | ---: |
| 2578 | 3.21435852 | -2.65077107 | .03935157 |
| 2585 | -3.21435852 | 44.70267043 | -5.34505717 |

Content is the sum of actual weighted scalar readbacks in model units. Maximum absolute proposed minus accepted per write was 4.17e-6 for temperature and 1.05e-6 for moisture. Queue volume is not accepted species volume. The 80 species visits had no take/give writes. No claim of nonzero species delivery, conservation, equal clock histories, or physical approval.

## R01 decision requested

Rechecked the local 20261210 result/b10-r01-seeds.csv files listed below. All 40 rows per run were present. Only solve 1 used initial coarse. These are historical SOR24 observations, not Immediate results. [169](169-b10-original-gate-evidence-reconciliation.md) and [94](94-b09-r01-decay-contract.md) retain the signed decay evidence and diagnostic status of the 1% tail.

| Run prefix | Pa | Raw max Q | After initialization Q | Later raw max Q | Scratch / Record Q |
| --- | ---: | ---: | ---: | ---: | ---: |
| 201838_064 | 600 | 47.00848 | 4.62239 | 3.74613 | 20 / 6 |
| 201946_221 | 1600 | 125.35595 | 12.40033 | 4.99215 | 20 / 20 |
| 204306_423 | 4000 | 231.18185 | 30.00821 | 6.72814 | 40 / 40 |

Immediate currently requires WorkingOnly. The historical GuardedPortBlock initialization is coupled to a four-sweep first window. Calling that window unchanged would reintroduce the withdrawn startup. Allowing raw high seeds into GMRES would extend the admitted state and require separate safety evidence.

Historical proposal superseded by the paired comparison in [186](186-b10-immediate-r01-entry.md). Permit the existing detached, guarded initial coarse correction alone before Immediate for the three bounded R01 fixtures when the working envelope rejects the raw seed. Preserve the existing exact energy or high-seed residual certificate, reevaluated flow, scratch and Record limits. No preliminary SOR or Choke callback, no fallback. Start with source-linked checks and the original signed decay and accepted-flow obligations. The alternative is to retain WorkingOnly and leave generalized R01 open. No production domain follows from these fixtures.
