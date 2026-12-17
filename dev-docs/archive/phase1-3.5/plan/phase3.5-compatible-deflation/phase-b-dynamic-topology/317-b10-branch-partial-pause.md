# B10-0218 — paused final branch worker and input continuity

## Decision and budget under 0099, 0191 and 0197

[294](294-b10-branch-checkpoint-delivery.md) reached the next due
tick before saving. Its first renewed update represented six of
twelve ticks. [316](316-b10-stopped-partial.md) covers detached
owners only. Determine whether collecting the actual final worker
at a pause one tick after launch lets the existing partial codec
preserve the source clock and all four original receipts together.
This uses a held capture control. No time or save policy adoption.

At most two serial isolated RW1.7.5028 rev893 clients. Release with
ImmediateIntegration, StructureTrial, InteriorIntegration, BoundedDirect
and IntervalTrial on 9f30cfa plus this change. No production or Workshop
deployment. Reuse the 294 fixture and its settings. Stop on a missing
live task, invalid pause, owner, admission, clock, solver, numerical,
delivery or save failure. Audit existing bytes if an inspector fails.
No unchanged repeats. The old 294 gap and the unheld misses remain.

1. Use [293](293-b10-branch-delivery.md) held BIndependent v5 command,
   EndpointFan 200/200 Pa, plus -B10SaveCoast -B10PartialDelivery.
   Normal, no warmup, 150 cycles of 24 pairs, seven windows, six
   callbacks, .2 s, six ticks. Stop at tick 901 with cycle 150 live
   after launch 900. Watchdog 15 s. Require single collection, 600
   port joins, 13 selected references, source and edit audits, staged
   checkpoint with compact interval on 2323 and original-cell balances.
   Estimate 90–150 s including audits from 294, timeout 240 s.
2. Only after verification, same DLL, -Fixture BIndependent
   -B10RestoreCoast -B10Delivery -B10PartialDelivery -CheckpointRun
   CAPTURE. Paused restore followed by one ordinary unheld Normal
   worker at 906 with 24 pairs. Require five rate ticks and six
   represented, exact impulses, settled identities, actual gas reads
   and recollection within 120 game ticks. Estimate 70–120 s from
   294 and [299](299-b10-packed-scratch.md), timeout 210 s.

The terminal collection runs during pause. Report no ordinary
performance credit from its timestamps. Only this authenticated
terminal worker may satisfy the cadence observer at paused speed.
Keep the launch-tick-only probe separate.

## First capture failed before publication

Isolated 20261214_094427_550_e88cbdbe06ca43c49743272d7771058a,
MVID 0721f9e3-d483-436a-82fa-454ed6b3670d, SHA256
C542635E1B8FED8BE2A84A90A2F9A19180C4E667C9E6009224DC72A21D3B0F93.
150 collected at 901. The terminal producer row was 900/901, six
elapsed and no pending duct gas. The input codec refused capture
after the trial registration. No checkpoint published. No restore
or pass credit. The original generic rejection lost the cause.

## 0219 diagnostic budget

Distinguish an unsupported concurrent input from a clock, owner,
mask, shape or rate failure. Return reasons from the same checks,
including pending channel counts and first cell. Detached refusal
tests passed. Same pinned 0218 capture command and stop rules, one
fresh held client, 150 × 24 pairs at six ticks and .2 s. Expect
70–150 s from 0218, timeout 240 s, watchdog 15 s. On failure keep
all accepted inputs intact, stop and investigate the named reason.
Only on verified success allow the one unused 0218 restore on the
new matching build. No timing or policy credit.

## 0219 refusal and 0220 preflight budget

20261214_094722_482_f112c8c347814aa1985f651fffeabaf1,
6641aa82-d916-424f-9a93-7b011f6832b6, SHA256
E99EB56E99CC045A951864086284376D22498E574B8676D3D36538550B7B3403.
Same 900/901 final collection. This time the *earlier* empty
temperature/moisture check stopped the run before registration.
No publication or restore. Neither aborted process was reused.

Test whether the two failures share a concurrent producer. Inspect
all channels under both locks before any registration, even on a
nonempty heat or moisture queue. Preserve all admission conditions.
One 0220 isolated capture with 0219 settings, command, clock, budget,
estimate and stop rules. Stop on any preflight failure. No repeated
attempts to get a clean queue. Only a fully verified checkpoint
permits the unused matching restore above.

## 0220 refusal and producer

20261214_095008_030_96ee642637764526a6d697288fee57e2,
8ea65f53-4854-432b-98c4-67bc912000a8, SHA256
3B735E310CB17D9C93E00FC715E0EFFF0E0FA438E04469256660280C572AE695.
End tick 901, heat/water empty. Oxygen pending on 11,305 cells,
first cell 6, -2.5740482E-07, mask 1. No publication or restore.
This explains a refusal of the earlier codec. It cannot identify
the exact prior inputs. At map 0 tick 900 the 30-tick plant batch
can enqueue respiration, vapor and latent heat together. An
independent source review confirmed the producer, single normal
drain and separate risk of lost committed oxygen residuals and
plant clocks. Do not infer full state continuity from input bytes.

## 0221 additive window budget

Check whether the existing bound can preserve real plant inputs.
Opt in only for the stopped branch. AOS3 extends AOS2 sorted cells
with oxygen bits only when present. No lossy fallback. Retain the
dense byte ceiling, mask, digest, registry and pre-mutation checks.
Preserve unrelated heat and moisture. The controlled source requires
an empty target for both. Old windows and ordered-cut admission stay
separate. Source-linked round trip, malformed input, capacity,
busy target and no-replay cases passed. Both Release builds passed.

One new isolated 0221 capture and conditional matching restore,
same settings, commands, clocks, counts, timing estimates and stop
rules as 0218. Capture 150 × 24 pairs with six callbacks, restore
1 × 24 pairs unheld. Check live dense queue hashes against decoded
sparse bytes at both cuts. At 906 require the oxygen queue still
matches before drain and check every resulting percent, fractional
residual and cleared slot immediately after. Record nonzero residual
counts separately at both cuts. No adoption or timing credit.

## 0221 additional release owner and 0222 budget

20261214_095432_323_2fb82032c68042639d4ed1f0c83443eb,
0f5a9c67-d379-4446-afc6-33d40b81d24e, SHA256
413E62F09B60F766BC0FACC5B5307551B5B889F79320F5CF01C0E5B8C11B008F.
Stopped before publication at 901. Four cells had moisture, mist,
mix weight and heat. At 35800 the amounts were 64.75417, .6457827,
.003750001 and .37500012. Consistent with SteamGeyserRelease.
AddVolumeSourceAtTemperature also submits an ordered point volume.
Preserving the mix alone could silently lose that part of the input.
The earlier partial scope did not check the point dictionary.

One bounded follow-up with coupled release support. Same isolated
capture and conditional restore as 0221, Normal 150 × 24 + 1 × 24,
same clock, timeout, expected times and stop rules. Keep AOS3 for
oxygen alone. AOS4 additionally stores sparse mist and paired mix
records plus point volumes in producer order within the same ceiling.
Validate staged fields, rejection, original-cell order and one-time
consumption. Refuse point volumes on an older or unsupported path.
Check actual cleared queues, heat, water, mist, oxygen and prepared
point order at the first resumed worker. A release absent at the cut
only earns detached release coverage. No sampling for a favored case.
Stop Native expansion for another unsupported producer and review
the storage boundary. Managed coupled refusals and both builds passed.

## 0222 result — input and survivor continuity, residual loss

Capture 20261214_095839_235_70177fc4944245e8bfb85a2e730634aa and
restore 20261214_100034_927_d90fdd4c166c46a099918a71c42d63e5. MVID
30c8fa91-c66a-429f-ae37-dd06ec451609, assembly SHA256
1A145FB37CEFB062B23C8550CEDE0BC0F2D6637DA8E6166D143DA804FD389975.
Checkpoint 60BC53A1184782A8B7A3C0900C07660DB324170D3AB916C6D1ABAE40B9D383B3.
Both launcher commands returned failure at client close after the audits.
Closed only the identified isolated processes. Rechecked both archives
without relaunch using audit_b10_coast_checkpoint.py CAPTURE RESTORE
--delivery-checkpoint --partial-delivery. Checked audit_b10_coast_sources.py
CAPTURE --map-owner --interval-gate --delivery-checkpoint --partial-delivery
with and without --disjoint.

* Held 150/150, 13 selected numerical references, 600 port joins,
  20 bathroom and 24 disjoint cells, 900 represented source ticks.
  Terminal live launch 900 collected once at paused 901.
* AOS4 188,994 bytes. Heat 1, moisture 5, oxygen 11,305, mist/mix
  4 and point volumes 4. Both dense incoming oxygen arrays matched
  the decoded sparse data, SHA256
  E38FC059FE1349696D92B8238699516D825916A717FA018ED99AA664565E0D66.
  Grille 42715 at 2323 received .125/.03125 once plus five ticks
  to .28125/.109375. Worker saw .27751765/.109375 after intervening
  preparation. Keep that difference visible.
* First ordinary launch 906 represented all six ticks, 24 pairs,
  synchronized 933. All four original fractional balances returned
  to their surviving IDs and cells. The first resumed drain took
  and gave zero whole units and recollected fractional balances.
  Paused-to-pre-drain grid changes -111/-86/-39/-25 are separate.
  No direct integer payment or steady cadence credit.
* All 62,500 resumed drain checks passed against the loaded state.
  **Committed oxygen residual continuity failed.** Nonzero count
  dropped from 2,107 to zero. Base Scribe carries oxygen bytes only.
  The incoming queue check cannot cover the residual used before
  quantization. Plant and breathing cursors also restart on load.
  First new flux boundary 930 falls after the observed launch.
  No full-state continuity or B acceptance.

Source-linked Sources suite passed including coupled malformed inputs,
ordered points and old schemas. RuntimeRegression 32 groups passed.
Python discovery ran 1,238 tests with two skipped. Both RW1.7 Release
variants built with existing warnings. No production change.
