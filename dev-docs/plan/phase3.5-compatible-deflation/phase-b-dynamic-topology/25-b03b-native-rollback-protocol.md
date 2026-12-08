# B03b — bounded Native rollback protocol (0025)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: implemented, Native compile/run NOT RUN. Scope: accepted normalized C,
SOR24, coarse ON only. No changes to GuardedPortBlock, detached schedule, C closure,
Jacobi quality HOLD, physical criteria, or production defaults. No transport.

Use the same 0024 matched fixture and existing transaction. Request a separate
`--candidate-rollback` matrix, no inherited opt-ins, and one fresh isolated
client per fault. `Update` throws after the first actual nonunit update at 4;
`Scratch` throws after the second window at 8 (after its coarse correction,
before the second update); `Record` throws after the last accepted epoch and
actual DuctNetwork.Record at 24. No ordinary fallback. Success means rejection
and restoration, not an accepted solve or completed cycle.

| Fault | Completed scratch sweeps | Native affine evaluations | Record before rollback |
| --- | ---: | ---: | --- |
| Update | 4 | 13 | false |
| Scratch | 8 | 27 | false |
| Record | 24 | 82 | true |

Capture raw represented arrays and scalars at transaction entry, in the catch
before any restoration, and immediately after restoration before quarantine.
37 named array slots (20 owned plus 17 fixed-input sentinels) and 11 scalar
observations. Hold actual reference objects and compare ReferenceEquals to the
entry; offline audit compares bytes, including signed zeros, and the recorded
reference-identity booleans. The offline reader cannot independently dereference
.NET references. Check the complete named mutation set, immutable fields and
actual pressure/working/recorded flow; no proof if rollback or audit fails.
Evidence capture failure must not skip restoration. Diagnostic session.Fail is
an intentional failure outcome, not a restored success diagnostic.

`b03b-rollback.bin` (magic 0x42303352, v1) contains the three snapshots, actual
candidate coefficient-event prefix, evaluation count, last observed scratch
pressure/flow and a trailer. Independently replay choke events, tie entry and
failed coefficient arrays to the prefix, compare prefix and last scratch pressure
against the accepted 0024 SOR24 coarse-ON raw proof (canonical digests frozen
in inspect_b03b_rollback.py), check affine response, and require bit-identical
entry/restored bytes plus reference equality. Record must actually mutate
native state and match the final scratch pressure/flow. No accepted candidate
proof or success stop marker. Quarantine must show no pending duct gas, no
normal synchronization, no completed cycle; hadRecorded=false after rollback.
Historical prefix agreement is a deterministic matched-control gate, not a
universal tolerance. A new prefix mismatch is HOLD for investigation, not proof
of failed restoration by itself. The full raw snapshots do not establish a
full-step transaction; earlier setup and provisional state remain outside its
ownership, and the isolated map is discarded. No new solver or transport model.

Python manufactured negative controls cover raw bit changes, identity flags,
immutable mutation, wrong stage, no actual update, truncation, size and trailer.
99/99 Python tests PASS in reconstructed tree. Additionally, all three verifier
paths accept a replay fixture constructed from the original 0024 SOR24/coarse-ON
coefficient prefix and synthetic snapshots (3/3); this is not Native rollback
evidence. No .NET SDK, PowerShell, or RimWorld execution here. Verify the actual developer build, three fault trials,
and independent exported binary evidence before accepting rollback. Keep the
0022 thresholds, Jacobi HOLD, B03b open, C closed, no automatic commit, common
source relocation separate. Limited actual transport remains a closure gate.
