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
