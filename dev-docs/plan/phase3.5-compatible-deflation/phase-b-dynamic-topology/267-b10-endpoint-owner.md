# B10-0146 — map-owned endpoint and grille selection

## Scope under 0099

[266](266-b10-branch-checkpoint.md) exercises a single open-fan step
under map authority, with the longer trajectory issued by its test
driver. Keep that checkpoint path all-open. For a settled independent
branch allow one pinned floor grille ID at opt-in. Read actual speed
and ordered hardware on each launch. Zero target requires four open
ports even during coast-down. Full target permits the same four or
only the pinned one closed. Preserve registry, graph, callback and
preparation checks. Reject unsupported commands, graph replacement,
power policies and missing identities. Keep the regression driver for
ideal-power commands and evidence only. No new gameplay activation.

- RuntimeRegression 31 groups and both NativeDuctPreparation variants
  passed, including changed fan and grille IDs, wrong mask, support,
  target and trace-free dispatch checks. Opt-in and default Release
  built. Python 1162 tests, two skipped. Transfer with RW1.7 Scribe
  and B v4 passed. Both simulated fault boundaries used the linked
  worker and save guards and real bounded queue. A failed worker
  leaves the original queued step and amount. A post-drain failure
  leaves the accepted amount and no queue. Both retain the original
  cause and block retry and save. No live fault or whole-cycle credit.
- One new isolated 1.7.5028 client on a fresh copy of the pinned
  [253](253-b10-powered-recovery.md) v5 start and same arguments plus
  -B10MapOwner. No save, hold, speed change, artificial delivery or
  injection. Normal six-tick target, 200/200 Pa, zero warmup,
  150 × 24 sweeps in seven windows, 900 live checks, 13 selected
  references. Estimate 70–110 s from 266, timeout 240 s. Stop on
  first identity, safety, ownership, work, guard or reference failure.
  Require EndpointFan at the launcher, runtime and every worker,
  including closure and recovery. No unchanged repeat. Use
  inspect_b10_coast.py ROOT --map-owner --output REPORT.
