# B10-0252 — Normal after the B v4 vent closes

## Decision and budget

Can the original vent case retire its queued work and return to
cadence under 0237? [331](331-b10-recovery-edits.md) ended at 280
with 240 ticks committed. At the observed gain of 27 ticks per 34
steps it would take another ~50 to pay 40 ticks, before checking the
tail. Extrapolation cannot establish clearance. Reuse the 150-step
length of [334](334-b10-live-map-refresh.md) for a post-recovery
window. Extend only the explicit StoppedFan service contract. No
scheduler work, queue expansion, new storage or Phase 4 investment.

Under 0099, 0242 and 0244 use at most three serial isolated 0104
RW1.7 clients on one Release recovery DLL. Normal unheld, 200/200 Pa,
six ticks per input, 0.2 s, no solver trace or amount probe. Bounded
uses 24 pairs in seven windows with six refreshes per step. Keep all
startup receipts. Separate first six from warmed costs, count main
thread edit checks and avoid production timing claims.

1. B v4 StoppedFan, 150 steps. Retain 331 requests at 66/186, check
   launch, service and publication separately, 600 port joins,
   surviving cells and all 900 represented ticks. Preserve any miss.
2. Only with intact receipts, same-build B v4 Legacy 40 steps, SOR24.
   Original ticks 6–240 only. 331 has a different assembly and cannot
   satisfy the matched build check. Do not extend Legacy.
3. If the new build supports a comparison, BIndependent v5 EndpointFan
   150 steps, fan 0/100/0% at 0/8/40, insideA close/reopen 16/32.
   Require 600 port joins. 334 predates pending resume integration
   and cannot establish simultaneous coverage on this assembly.

Allow 70–120 s per extended arm (240 s timeout), 1–2 min for Legacy
(180 s), based on 331 and 334. Stop affected work at any eligibility,
map, safety, chronology, ownership, accuracy or receipt failure.
Inspect the archive before further work. No noise repeats or gate
changes. Retain the older pressure HOLD and 264 FAIL.

## Result — budget closed

7c3b66c, 1.7.5028 rev893, MVID cf6eabef-43f2-4111-8003-1d7cc8941200,
SHA256 A99567D805B7EAE30929AF5F00CF24533B0104AA148E1382A18478D6B2021D93.
All three clients returned 0. Before launch, default and opt-in builds,
32 runtime groups and linked MapAdmission passed. The Python discovery
run passed with two skips. Focused service and frame tests passed
again after the report-only terminal balance change. Archived 331
still reports six cuts outstanding.

| Arm | Isolated root |
| --- | --- |
| B v4 vent | 20261214_134307_027_0b1c947faef648eeb23efbeac9af826f |
| Legacy | 20261214_134424_703_b87e591591524b688f7ebe9548deca93 |
| Independent v5 | 20261214_134519_362_a37b4729b5ad40809a160d06cd77281b |

audit_b10_elapsed_vent.py matched all 235 ticks, with just one
shared launch and source interval. Requests at 66/186 missed first
physical launches 70/189. The correct input ends were serviced at
127/235 and visible at 139/241. Keep the 73/55 tick response lags.
Both edits preserved 59,001 active survivors and carry, with 11/9
queued. Cell 7345 again retained inactive leak and expansion on
close (−1.318e−9 and −3.257e−5). No redistribution credit.

InsideB adjacent reversals fell from 7 to 0 on common serviced ticks
127–185 and 4 to 0 on common published ticks 139–187. Published Q
range −22.454 to +27.120 vs −.33164 to −.02267, B minimum 13.849 vs
20.619 °C. The candidate stayed negative from step seven through
150. Full vent screen within limits. No equal-input inference.

| Unheld Normal | Vent | Independent |
| --- | ---: | ---: |
| Committed / final sync | 900 / 902 | 900 / 902 |
| Late launches / peak depth with active | 75 / 14 | 40 / 11 |
| First / last whole deficit cleared | 466 / 466 | 251 / 388 |
| Final on-time launches | 73 | 108 |
| TPS after six | 59.72 | 59.85 |
| Worker median / P95 ms | 48.71 / 115.89 | 38.12 / 83.33 |
| Median worker MB allocated | 15.91 | 15.97 |
| Launch to receipt median / P95 ms | 59.13 / 121.00 | 49.76 / 97.99 |
| Capture median / P95 ms | .605 / 1.046 | .476 / .791 |
| Main frame work P95 / max ms | 6.13 / 89.57 | 8.87 / 41.59 |
| Frames over 50 ms | 2 | 0 |
| Sync spacing median / P95 / max ticks | 6 / 8 / 12 | 6 / 7 / 9 |
| Sync minus input end median / P95 / max ticks | 4 / 75 / 82 | 3 / 57 / 63 |
| Bathroom minimum °C / Pa | 19.015 / −478.38 | 18.903 / −648.84 |
| Maximum regional wind m/s | .07564 | .06870 |

Timing and spacing rows omit the first six. Use service start and
finish timestamps and frames starting at or after launch seven.
Costs include receipt collection and real edit checks. Worker bytes
are allocations, not peak resident memory. The independent room
reached 18.651 °C and −662.07 Pa. Keep [308](308-b10-ordinary-disjoint.md),
264 FAIL and physical HOLD. No observed HP or roof loss.

audit_b10_recovery_service.py joined both 150-step timelines,
1,200 port flows, no command discrepancy or veto. Both retired all
whole intervals with just two open ticks. No new generic dirty
notification. This establishes return to cadence on these workloads.
A terminal balance alone cannot establish exactly-once species
and source amounts, arbitrary UI edits, or general save safety.
Defer further speed margin to Phase 4. The live activation and
diagnostic dependencies still block ordinary use.
