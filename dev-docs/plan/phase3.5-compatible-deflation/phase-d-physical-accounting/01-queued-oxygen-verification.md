# D entry — ordered oxygen input verification 0001

**2026-12-15 · managed and installed Scribe PASS · Native NOT RUN**

## Scope and implementation

Base `08701b19429d00a18e5c087a4ac189b61613b4bb` (PR #5 head), with the
inherited uncommitted oxygen implementation and the two added ownership and
mixed-version regression checks. This record describes the tested source
postimages in the evidence archive, not an earlier B Native DLL.

Recovery records sparse ordered `(cell, value, fraction)` operations.
Fraction zero denotes signed addition; a positive fraction denotes replacement
with the supplied composition. Apply each to the receiving byte plus residual,
clamp and quantize at each operation. Heat mix weights remain unchanged.
The ordinary candidate path keeps its legacy aggregate and a first-cut shadow;
ordinary drain clears the shadow, and successful Recovery admission transfers
its ownership without replaying the previous cut. The default build remains Legacy.
Continuous oxygen-rate registration remains outside the existing Recovery
admission domain; flushed additive inputs follow the existing enqueue path.

The old additive channel remains a prefix for historical saves. New open-tail
magic is `0x36534F41` (AOS6); new pending-cut magic is `0x32514f41` (AOQ2).
The R2 outer envelope and existing payload budgets are retained. New pending
sections can contain old additive-only cuts. Preserve ordering and validate
payloads before installing them. No topology expansion or new physical model.

## Evidence

Archive `AO-phase35-d-oxygen-0001-20261214T235954Z-cdf6473a.zip`

SHA256 `1ED2762ED2880D3B55EACD1358A63D5D111B290FAC93FD892616B1466038D7DD`.
CRC, the 18 tracked source postimage IDs and two new C# SHA256 values were
checked against the supplied manifest/patch metadata; all matched. The
91 tracked dirty obj file hashes and before/after status records match.
The recorded 16 verification commands all exited zero; 3 setup checks also
exited zero. Total recorded command time including setup: 57.20 s.

- Source-linked actual release, reservation, application and independent
  calculation: two half replacements 20→60→80; interleaved +10 gives 85;
  ordinary aggregate control gives 100. First-cut clipping, mixed sources,
  quantization residuals, cell isolation, delayed delivery and receipt checks.
- First ordinary drain followed by Recovery admission: no shadow replay.
  Historical additive and ordered cuts in one pending envelope, two-cell
  results 87.5 and 39.75, untouched cell and duplicate claim refusal.
- Ordered raw tail and sealed queue codecs, canonical detached cold restore,
  malformed and oversized input refusal, installed Scribe/SafeSaver round trip.
  Transfer/Scribe/Harmony, MapAdmission and VentMap passed.
- NativeDuctPreparation linked default and bounded dispatches passed;
  RuntimeRegression 32/32 and CoupledPressure 11/11 managed groups passed.
  Python RuntimeRegression ran 1,293 tests (2 skipped), CoupledPressure 12.

RW1.7 local Release builds with .NET 10.0.15 references (all passed):

| Profile | AtmosphereOverhaul.dll SHA256 |
| --- | --- |
| Legacy | `CF75E9D91A7B0FE5F1AC0E67D8C9E00EB153F4D3D702E35E2C516A958B4C0702` |
| Bounded | `C01A7210F922F9823016C062004B2EA7528889B6899B25553AA4D8330BA2F7FA` |
| Interval | `9CA72E1BDA95FE10AFAE04C94D269E6D776D5613414CE603074730BE2AAE0DD6` |
| Recovery | `87CBF22EDA845FEC569B6BFD81531EFBC9721E851AFBFF3A0DA20B6C1CAEF417` |
| Amounts | `9BEF72E8450E00ADE1B02A747AD789A4C77FB6DE55EEC7E0D786DF805A153DF0` |

## Limits and next work

1,024 operation appends allocated 24,776 bytes on the test thread. This is
cumulative managed allocation in a detached fixture, not live memory or frame
time; live list growth and large releases remain unmeasured. Existing save
budgets may refuse oversized pending inputs without consuming them. This is
not a general overload recovery solution. The exceptional queue saturation
pre-activation blocker remains. Large multi-cell releases may wait for a worker.

No game launch, deployment or Native run was performed. Actual old archived
RWS replay options were not supplied; old-format synthetic cases and installed
Scribe round trips are not universal historical-save compatibility evidence.
The tests establish ordered input application, not invariance under physical
transport or diffusion between different cut schedules. The recorded DLL
hashes identify local builds; no Native evidence transfers automatically.
Preserve all B failure/HOLD records. D01–D10, full R01–R14 dispositions,
performance, wider duct support and default activation remain open.

Proceed with D01–D03 under the current approved plan unless the owner changes
work order. Do not treat this increment as the D exit or as authorization for
expanded support, a release or upstream submission.
