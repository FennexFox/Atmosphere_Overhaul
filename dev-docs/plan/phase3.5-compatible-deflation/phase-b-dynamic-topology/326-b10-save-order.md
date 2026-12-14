# B10-0235 · Settle gas before serializing the map

## Reproduction and scope

RW1.7 writes vanilla gasGrid before map components. In the [323](323-b10-resume-series.md)
save (SHA256 8E0F93398FA1788722D02F55FC167124586D41274E8D138137A97A61528C6F9C),
the grid starts at line 617760 and the AO component at 618125.
A worker collected in ExposeData can pay a receiver after that word
was written. The saved AO balances can then disagree with vanilla.
StockOrderCases reproduces this order with installed Scribe/SafeSaver,
a stand-in packed word, linked queue checks, the actual bounded gas
mover and packed accessors. Of 1.5 owed, one unit is accepted.
Late collection persists 250 with 0.5 still due. Settling first
persists 251 with 0.5 due and identical sibling channels.

Under 0098, 0099 and 0191 fix this for the isolated staged path.
Zero launches here. No new save fields. The checkpoint remains a
prototype. This does not qualify an ordinary user save or exit.

## Boundary

- A paused map authenticates the exact completed batch before publishing
  scheduled gas, then checks ownership again at the ordinary drain.
  Only the latter consumes the cycle. No extra tick or solver retry.
- Preview the graph history and the merged original-cell ledger under
  one lock. Keep the live graph's credits intact across serialization
  or failure. Reject a mismatched survivor, unsupported replacement or
  unrepresentable sum. Keep standalone history capture strict.
- Bind the original graph and grid plus all packed words. Exclude late
  collection in the staged component. Recheck the map, receipts and
  serialized raw or deflated words before publication. The isolated
  250² map uses 250,000 bytes for each of two transient grid copies.
  The saved ledger and history use the existing formats.
- Detached restore attaches balances at most once to matching survivors.
  The terminal test harness still owns the paused cut and output path.
  Its manufactured inputs and other production save routes are outside
  the nonmutating graph preview claim.

## Checks

Run Tests/ElapsedTime/Transfer/run.py with --scribe and --legacy-b as in
[228](228-b10-delivery-save.md). Passed the ordering control, withheld
the drain on missing, substituted and altered batches before scheduled
gas publication, and contained worker, receiver and post-payment faults.
Staged tests rejected stale, missing, duplicate, long, wrong-map and
sibling-channel grid data. Prior SafeSaver overwrite, missing map,
failed publication, survivor, bitwise history and old-save controls passed.

Separately decoded the archived 323 gasDensityDeflate with raw zlib
as little-endian uint32. The linked staged reader matched all 62,500
words including 150/117/54/32 at 2323/2341/4829/7323. Substituting
116 for 117 at 2341 was rejected. This checks archive compatibility
only. Both RW1.7 builds, MapAdmission, 32 runtime groups and Python
discovery (1,255 with two skips) passed. The next live question is a
map-owned powered pause, exact staging and continued payment on reload.
