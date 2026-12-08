# B03b live rejection prefix: background pressure initialization (0019)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Accepted diagnostic evidence (not projection success)

Archive `AO-phase35-b03b-live-projection-20261208T000212Z-5fbvwu09.zip`,
SHA256 `85b2ac58016d36fcecde8d867040c7a51a7a902b806c4be83b6f73d6b4edf4dc`.
Outer 17/17 and inner 26/26 manifest files match; all five pre/post
snapshot files identical. 20 reported staging blobs match expected list;
RW17 build exit 0, 5 warnings, MVID `928d6b01-81f0-4738-8abe-9f38dfe38f85`,
DLL SHA256 `bfb31821e8a3b76061b95aa6529013d3020461be2bc8a6803ca37d942429d9ed`.
Original DLL/save and isolated Player.log not included. Independent
`inspect_live_rejected_root` recomputation equals the submitted diagnostic.
Legacy24 only; 0 completed cycles; no recorded flow or pending duct gas;
quarantine clears duct references and skips normal synchronization.

At setup, inside/outside port gauge pressures 0.9999999404/0 Pa;
all four outside neighbors -4.6249998808 Pa. After sweep 1 the ports are
0.8780818284/-3.6354299784 Pa. Exact standard Q changes from 0.0783474656
to 0.3536222320 m3/s; peak working Q 0.3598654506; both exceed 0.1.
Y = [[0.095262689075,-0.095262689075],[-0.095262689075,0.095262689075]],
F0 zero, PaPerUnit=12, FPerQ=0.101325. Independently recomputed affine flow
matches raw sample. 57,496 initial cells share -4.6249998808 Pa, 163 share
-13.9062495232 Pa; no coefficient mismatch. First sweep residual RMS
5.728570739 Pa, max 405.860320638 Pa (57992 rows). No choke update reached.

`RestoreEngineSnapshot` decodes savedCompressibleBytes using [-303975,303975]
Pa. `AtmosphereScribeUtility.EncodeInt16` truncates t*65535; `DecodeInt16`
reconstructs in float32. Exact zero encodes signed -1 and decodes -4.625 Pa.
This matches the dominant observed background and strongly implicates the
save codec, but the original saved bytes were not included. Do not generalize
this finding into an attribution of earlier physical regressions.

## 0019 change

Normalize only the isolated live pilot stored gauge field after existing
fixture initialization; preserve and verify all 332 fixture air cells and
outside grille seeds, set remaining expected-zero cells to exactly zero.
323 nonzero seed cells, 62177 zero cells. Export a separate initialization
marker (including prior background range/count). Recheck exact stored field
before PrepareStep and at initial observation; check initial pn/pressure
against declared field to 0.001 Pa (conversion rounding only). Independent
reader checks the full 250x250 initial arrays against fixed C geometry.
New launches require marker; historical 0018 rejected evidence remains
valid diagnostic-only evidence. No production codec/solver change, no
change to 0.1 m3/s, pressure guards, stiffness, sweep counts, inputs or
transport exclusion. No claims of actual transition or full-cycle success.

Python 63/63 PASS; C# build and new Native run pending. If guard still
rejects, preserve prefix, do not automatically widen bounds. Phase C closed,
common source relocation deferred; dynamic candidate NOT RUN; no commit.
