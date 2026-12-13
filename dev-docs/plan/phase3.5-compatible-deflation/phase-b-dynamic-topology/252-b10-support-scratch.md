# B10-0122 — bounded support validation scratch

## Delegated feasibility change under 0099

The [251](251-b10-elapsed-vent.md) ordinary worker allocated 33.32 MB
at the median after five and missed 18 slots. Support classification is
needed for the initial groups and before, during and after the solve.
Reuse two private integer maps **within that solve only**. Fill the
reverse basis with −1 each time. Clear the separate partition map before
each validation. Keep the original ordering, real partitions, invalid
metadata rejection and detached decisions. No change to acceptance,
callback order, rollback or publication. No frame or process cache.

Tests/AtmosphericSupport Release passed 51 assertions including dirty
scratch, changed IDs, malformed coverage and detached output. Nine
250² checks allocated 6,753,456 versus 502,888 bytes on the managed
thread. Savings include array headers. Two live maps use 500,000 bytes
of payload on this grid, at most 2 MiB within the existing bounded cap.
A source-linked allocation measurement cannot establish Native time
savings. No new launches here. Observe cost on the next changed run.
