# B10-0209 — keep terminal references off the running clock

## Decision and limits

In [308](308-b10-ordinary-disjoint.md) all ten late slots after worker
six followed selected captures. [305](305-b10-ordinary-observers.md)
and [307](307-b10-sustained-observers.md) omitted references. Preserve
the exact observer and selection. On Coast and StagedFan only, copy the
large fields while the worker owns them. Capture compact JSON segments
in order, release the live references, join the selected tail at sync
and render to disk at the end of the run. The original serializer and
inspector remain authoritative. A hard crash before export can lose
the pending observations. No product or numerical policy uses them.

At 250², nine single-precision copies per selected sample retain
2.25 MB plus metadata. The 13 and 10 selections retain 29.25 and
22.5 MB of field data respectively until export. Charge the copies to
their actual workers. Source stages, compact reports, timing probes and
command drivers remain. No claim of pure product timing.

Local ao209/ref.csproj linked the new capture and original formatting
methods. Reassembled every 308 terminal file with all live fields
overwritten by NaN after capture. All 13 byte-identical. Both RW1.7
Release builds, 31 runtime groups and Python discovery (1228, two skips)
passed.

## Two serial isolated launches under 0099

One RW1.7 opt-in Release. Normal, unheld, six ticks, .2 s, 200/200 Pa,
24 pairs in seven windows per solve. No game warmup advances. Report
all samples including snapshots and the same 7 onward split. Compare
numerical, physical and service evidence separately.

1. As 308, v5 EndpointFan 150 cycles, full at 8, insideA close 16,
   reopen 32, fan off 40. Expect 70–120 s, timeout 240 s. Require
   13 independent references, both source audits, 600 port joins,
   response and damage. Check capture cost on all selected positions.
2. On intact work and evidence, B v4 FanLong as 301, 350 cycles,
   0/10/50/100/0% at 0/50/100/150/250. Expect about two minutes,
   timeout 300 s. Check ten independent references, 1400 port joins,
   thermal screen, shutdown and recovery.

Stop on identity, selection, numerical, ownership or safety mismatch.
Retain every miss, prior failure and physical HOLD. No repeat for noise.
