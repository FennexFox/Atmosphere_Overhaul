# B03b — reconcile one-cycle transport regional observation (0028)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

0027 compiled and deployed on RW17 (managed 19/19, Python 115/115,
5 prior warnings, zero errors). Legacy ran the entire one-cycle transport
and normal synchronization, but the old regional observation guard rejected
its 81.16523742675781 m/s corridor wind. `run.json` remains aborted,
`harness_exception`, measured 1/1, `failure.txt` after_synchronization.
Do not reclassify this historical run as a completed regression.

Evidence: B03b-0027-legacy-failure.zip, SHA-256 `52847f59450ed27747b6ec567051307c1197d38f70b7687227f708eec2584546`,
32/32 manifest files verified; projection replay and canonical digest
`f284cbc9be36e32bfd3118cda87471c02345be65e0bd0ba3568eb7cb5df534fe`
match accepted 0020. Actual GrilleQ +/-0.007594084570814141 std m3/s,
max model exchange fraction 0.015390212933206505; exact mixing reference
max error 3.552713678800501e-15; one gas step consumed, zero pending,
no gas concentration species present. Final whole-grid 545.3868408203125
Pa maximum absolute gauge, minimum active absolute 1454.6131591796875 Pa,
maximum wind 81.16523742675781 m/s (configured cap 120). Original full
transport binary checks passed independently; flow CSV lacks cycle 1 rows
because regional capture threw before flow export. Other two arms NOT RUN.

The 50 m/s general fixture abort guard was not reconciled with 0027's
predeclared configured-cap + .001 m/s envelope (cap <=120). 0021 predicted
raw Legacy jet 82.24 m/s. The fix selects the existing 0027 envelope for
region observation ONLY after the authenticated isolated one-cycle worker,
normal synchronization, final-field validation, gas checks and sync marker
write succeeded. Require exact C Default, cycle 1 and current owner;
ordinary fixture guard remains 50 m/s, pressure guard unchanged. Preserve
legacyRegionalWindGuardExceeded and per-region values in independent metrics;
this is not evidence of acceptable ordinary gameplay or long-term stability.
Do not change the 0022 quality gates, any projection reference digests,
solver schedule, transport equations, or 0027 predeclared envelope. Repeat
all three matched SOR24 arms. Jacobi23 remains HOLD, C remains closed.
No production promotion, no automatic commit.
