# B10-0173 — in-flight command and original receiver

## Decision and budget

[260](260-b10-bounded-map.md) changed openings before launches.
[282](282-b10-inflight-delivery.md) checked a detached post-publication
edit. Neither validates a live command between sampling and collection
or the [new issuer](283-b10-settled-issuer.md). Under 0099 use the
same B v4 base and FullFan R07Bridge request as 260. Change the actual
outside component after dispatches 10 and 30 while the task handle
is incomplete. Record the launch input and live command separately.
Skip fixture rewrites and require the new command on 11 and 31.
This tests state ownership, not UI interaction or a specific worker
instruction. Header owner now reflects the issued profile. An aligned
trial refuses an outstanding gas handle on entry instead of deferring
past its first slot. This arm is unheld.

One isolated RW1.7 1.7.5028 rev893 client. Normal six-tick request,
200/200 Pa, 100% fan, 40 cycles, no warmup, 24 pairs and seven windows,
six callbacks per solve. Expect 1–2 min from 260 and 280. Timeout 180 s.
Stop on a missing edit, wrong sample or identity, changed closed flow,
safety, reference, transport, debit or carry failure. Keep physical
limitations and actual clock. No retry, checkpoint or hold.
Both builds passed after correcting a test-only graph check. Admission,
support, 31 runtime groups and both preparation variants passed.
Python discovery 1,199 with two skips.

## One client spent

422d93c, MVID 7fe08e02-5cf7-40de-bb59-4b13ad46cb7e, SHA256
8ECF34EBE0794273589EEB41D104E869C8360BB5EC3D7309534E9FE28A07C4B0.
20261214_055226_586_221fbf7497db4c3bb43aab472059ca7a. Run
inspect_b10_immediate_powered.py ROOT R07 --bounded and
audit_b10_bounded_delivery.py ROOT --inflight-grille.

FullFan 40/40. Grille 42659 at 2355, edit ticks 150/294 with both
handles incomplete at observation. Exact synchronized Q on 10/11
was −.09921108/0, on 30/31 was 0/−.20630481. All 160 port receipts
joined. AO_BlindSmoke debited 12 and received seven. Outstanding
4.99978517254, including 4.50495684273 at 2355, retained there.
No discharge or complete between-drain accounting credit.

Forty direct factors, 960 sweeps, 280 windows, 240 callbacks.
Six references passed, worst .002505 Pa and .00001398 Q. Original
diagnostics 375.45 Pa, 1.27485 Q, .05229 m/s, 19.4816–21.1607 °C.
Solve median/max 62.01/135.51 ms. 402 source ticks, 240 represented,
sync 415 with 29/69 nominal slots missed. No cadence approval.
