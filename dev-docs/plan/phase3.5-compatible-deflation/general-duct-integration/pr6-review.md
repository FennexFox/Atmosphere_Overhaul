# PR #6 review follow-up (R02)

Baseline: `2b6117c8f2f298dec9f158d911fa7ae25c64f00b`.
Source: [PR #6](https://github.com/FennexFox/Atmosphere_Overhaul/pull/6),
CodeRabbit review dated 2026-12-15. Ten findings (nine inline, one in review body).
The G-0023 technical exit is historical evidence; no activation, support,
physical acceptance, model or resource-budget change is authorized here.

## R01 proposed changes — local verification pending

| Finding | Change |
| --- | --- |
| Applied oxygen operations | Exclude only the claimed head's applied ordered oxygen operations from the collection-time source-cell guard; retain ownership, generation, other source checks and all pending ordered operations. |
| Closed ports in preflight | Share the actual general port selection predicate with dispatch; use active ports for coverage and cross-coupling checks, without changing historical layouts. |
| Zero coupling | Validate receiver and command identity first, then bypass duct enclosure support for atmosphere-only cuts. Recheck on later coupled cuts. |
| First empty boundary | Stage a verified empty registry despite the initial dirty flag, restoring the flag and registry references on refusal. |
| Quarantine smoke result | Report the latched original exception before the paused update returns, in the compile-gated smoke path only. Do not retry or change quarantine. |
| Retained islands | Skip dense advection only if every key already belongs to a retained device-free component; mixed/powered paths unchanged. |
| Second fan test | Isolate an invalid second chain in the fixture where the third fan is legitimately disconnected. |
| Published flow test | Check each published grille flow after FinishStep against the independent reference and require nonzero coverage. |

Targeted source-linked MapAdmission, AffinePortLayout, NativeDuctPreparation,
Transfer (including installed Scribe/Harmony), and RuntimeRegression discovery
plus three RW1.7 Release builds (Legacy, Recovery, NativeSmoke).
No deployment, new Native launches or performance measurement in R01.
Record actual outcomes and build identities before committing.
Do not attribute G-0019/G-0021b runtime results to this changed source.

## R02 proposed changes — local verification pending

Owner direction: preflight simultaneous wall/duct edits before publication.
For coincident fractional gas balances, prefer a small conservation-preserving
fix; do not extend the save format solely to reproduce payment timing.

1. **Combined mask/registry edits.** At an idle boundary, build detached
   prospective geometry using the actual mask builder and opened-cell
   initialization. Stage the candidate graph, donor values, command rebind,
   support budget, species and transport handoff against that geometry before
   publishing the live mask and generation. Publish the staged successor only
   after the existing live refresh checks. During collection, keep the claimed
   cut and old graph as the payment owner: reject invalid candidate registry,
   receiver/device identities, command rebind, support and donor checks before
   refreshing the live mask; perform the actual transport migration only
   after old gas is drained at the idle boundary. This is not rollback of
   arbitrary exceptions during live refresh/drain, nor a transaction spanning
   an in-flight worker. Legacy/default and historical gates remain intact.
2. **Coincident fractional delivery.** After graph payment, coalesce residual
   graph gives into existing map debt only for matching original cell/species,
   under the existing settled graph lock; then use the existing map payment
   rule. Stage all changes before transferring ownership. Preserve unrelated
   graph carries and retired receiver debt. No new save key/version, physical
   rule or universal bitwise replay requirement. Two 0.625 bridge residues
   can otherwise stay below the individual unit threshold indefinitely;
   combining 1.25 permits a one-unit receipt and leaves 0.25. Blocked or
   saturated receivers retain debt. The checkpoint already merges by original
   cell/species; this correction addresses the reported overlap, not every
   possible live/cold payment ordering.

Tests: MapAdmission exercises refused over-limit registry plus wall refresh
at idle and collecting boundaries, support refusal, and a valid staged donor
and ownership transfer. The source extraction also checks actual refresh
publication ordering. Transfer exercises coincident bridge residues, blocked
receiver, exact receipt and residual, cold history/ledger restore and retired
receiver debt. Keep all R01 tests/builds. The map-admission fixture models the
refresh boundary; it is not a full Native game edit. Detached preview engine
allocation and live frame cost are not measured here.

R02 supersedes R01 (or can follow its complete, uncommitted postimages).
All ten findings have proposed corrections; actual Windows compilation,
source-linked regression outcomes and integration review remain pending.
Do not resolve review threads, merge, or claim generalized debt-bearing
Native evidence on the basis of this package alone. No new Native launches
are required to execute this initial managed verification batch. Preserve all
existing Physical HOLD/FAIL, support restrictions and 0266 saturation gate.
Reuse Native evidence only for unaffected paths. Commit only after verification;
no push authorization.

## R02a result and R02b test-adapter correction

Evidence `AO-PR6-R02a-20261215T094143Z-34a1cebf.zip`.
All 19 patch images verified. AffinePortLayout default/bounded,
NativeDuctPreparation default/bounded, MapAdmission and Sources with
installed Scribe passed (4.161/2.826/2.319/2.320/2.299/7.414 s).
The map suite exercised the claimed oxygen head, active-only support,
zero-coupling, fresh opt-in and combined mask/device edits. The bounded
affine suite completed sixteen active and four closed cuts with 46
certified retries. Transfer stopped at compilation, CS0721 in the
extracted Legacy.cs: its fixture's static pressure stub cannot be an
instance geometry parameter. No Transfer execution, Python discovery,
Release builds or Native launches. No live publication; index, status and
568 generated entries unchanged. Preserve this failed harness run.

R02b names the existing nested instance fixture LocalAtmosphereEngine so
the extracted production donor sampler binds to the correct test type;
the separate namespace-level static pressure stub stays unchanged.
Exercise prospective versus live mask sampling without live mutation.
No production source delta from R02/R02a. Repeat the same eight tests and
three isolated Release builds before publication. No approval or commit
until the actual results have been reviewed.

## R02b executed result and R03 review closure

Evidence: `AO-PR6-R02b-20261215T094904Z-65d21644.zip`.
All 23 archive members passed CRC. The six returned package inputs match
the issued R02b package byte-for-byte. All 20 postimage Git blob pins agree
with the receipt and patch validation; the before/after generated inventories
(568 entries) agree. The 20 expected paths were published; the index was
preserved and no other non-generated changes are reported.

| Command | Seconds | Result |
| --- | ---: | --- |
| affine-default | 2.579 | PASS |
| affine-bounded | 2.392 | PASS |
| preparation-default | 2.031 | PASS |
| preparation-bounded | 2.041 | PASS |
| map-admission | 2.133 | PASS |
| sources-scribe | 5.249 | PASS |
| transfer-scribe | 6.326 | PASS |
| python-runtime | 23.445 | PASS |
| Legacy Release | 3.821 | PASS |
| Recovery Release | 2.853 | PASS |
| NativeSmoke Release | 2.419 | PASS |

Total command time 55.289 s; Python discovery 1,294 tests (1,292 passed,
two skipped). Bounded affine exercised sixteen active and four fully closed
cuts, 46 certified retries. MapAdmission passed applied oxygen head versus
pending ownership, zero coupling/active-only coverage, fresh opt-in and
combined mask/device refusal, collecting preflight and prospective donor
publication. Transfer passed prospective donor geometry, coincident bridge
residue live/cold, blocked receiver and retired debt, plus stock save,
installed Scribe/Harmony and historical transfer controls.

DLL SHA256 (isolated builds, .NET 10.0.15 references):
- Legacy: `73ea4a0fe74a84d57ecdfc525fe77551146984856202fe324339f139cb0efc25`.
- Recovery: `847e600c71b17b1a5a6a23fb9023045f50c771171736fc05e304b9fe0905cf7d`.
- NativeSmoke: `747902dc8aae31e53c210331dfb574b5095cfd30e05e4601d40839633fd02d3c`.

No deployment or Native launch. The smoke error path is compiled but not
fault-injected in a live client. Combined edits were checked at source-linked
boundaries, not as a simultaneous Native game edit; preview engine cost is
unmeasured. Coincident fractional delivery retains the existing checkpoint
format and does not assert universal exact live/reload payment timing.
R03 records the verified review correction as one logical local commit,
with no new runtime change. No repeat build is needed for these documentation
updates alone. Preserve the G-0019/G-0021b measured DLL identities; transfer
only unaffected evidence. Phase D, exceptional saturation, broader gameplay
readiness and Phase 4 remain open. GitHub thread resolution, push and merge
are separate owner actions.
