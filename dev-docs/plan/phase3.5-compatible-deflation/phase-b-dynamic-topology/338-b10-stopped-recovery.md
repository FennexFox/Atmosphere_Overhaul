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
