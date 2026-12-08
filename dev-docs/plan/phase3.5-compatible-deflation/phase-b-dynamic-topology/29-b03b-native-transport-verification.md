# B03b — reviewed limited Native transport evidence (0029)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: matched one-cycle transport 3/3 independently verified; SOR24/coarse
ON bounded physical-compatibility gate PASS. B03b remains open for Jacobi23
quality disposition. No production approval, no B04 entry, no Phase C reopening.

## Evidence identity and review

Developer archive `AO-phase35-b03b-candidate-transport-20261208T014257Z-e4lwjwik.zip`,
SHA-256 `4fe8b32cf259acf6387749ae9e92338d432ce28370214530930f9ac4ac468def`.
Outer manifest 22/22, nested export manifest 93/93 verified. Five before/after
source snapshot files byte-identical. Source identity map 49/49 and build-source
identity map 24/24 match the exact 0028 runner EXPECTED map. Base HEAD
`29632fd7a93382f42420e8267a0ded770829ab80`, branch
`feat/phase35-a-atmospheric-correction`. RW17 1.7.5028 rev893 build exit 0,
zero errors, five warnings; SDK 10.0.404, reference pack 10.0.15.
AO MVID `e0684e99-1dd0-46cd-a4b2-3bfbf25978bf`, DLL SHA-256
`eebd9560e26ab515990670c9c90c2646675e1be543f06ae96400413358ebbc48`.
Matched fixture save SHA-256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.
Re-ran 117/117 Python regression tests and the full 0028 transport inspector
against the nested original binary export, with result equal to the supplied
`transport-metrics.json` (3/3). Raw DLL/save bytes, managed stdout and Player.log
are not in this bundle; no independent claim of compiling or launching locally.

| Arm | Run ID |
| --- | --- |
| Legacy SOR24 | `20261208_104258_568_b5bdee5887564e47914db8b2025fabb0` |
| CoupledCoarse SOR24 | `20261208_104359_801_1430cb35459a457cbb73f70cb9885f50` |
| Dynamic SOR24/coarse ON | `20261208_104455_551_91b1e62c9482446db4113d5c8127f019` |

All three completed normally, target_reached, one measured cycle, zero warmup;
canonical projection digests match 0027's frozen 0020/0024 references exactly.
Actual candidate coefficient/epoch and terminal proof revalidated, epoch 7,
quality PASS against unchanged 0022 bounds. Existing one-key eight-node
passive topology, two grilles, zero chains. Actual Record-to-GrilleQ,
FinishStep, positive mixing pivot, exact-rational reference versus raw Advect
and outlet stores, final field checks, and one queued and consumed gas step
all PASS. No pending gas; GasAmountRef matches model amount; zero gas-species
concentration fields. No claim of nonempty tracer conservation.

## Matched results

| Metric | Legacy | CoupledCoarse | Dynamic/coarse ON |
| --- | ---: | ---: | ---: |
| Final max absolute gauge Pa | 545.3868408203 | 762.3875732422 | 779.1577148438 |
| Final min active absolute Pa | 1454.6131591797 | 1237.6124267578 | 1220.8422851563 |
| Final max wind m/s | 81.1652374268 | 21.2798824310 | 82.5622634888 |
| Final std grille Q magnitude m3/s | .007594084570814141 | .007585959522722914 | .0075851666658250175 |
| Max model cell exchange fraction | .015390212933206505 | .01537374854350215 | .015372141735221308 |
| Min mixing pivot | .0015198169367949637 | .001518191927152504 | .0015180333557705617 |
| Max raw Advect error | 3.552713678800501e-15 | 4.440892098500626e-16 | 7.105427357601002e-15 |
| Final A-B mean pressure difference Pa | 1069.8827730815 | 1480.1280979580 | 1539.7206378513 |
| Max temperature C | 21.6094360352 | 21.5162162781 | 21.7153053284 |
| Legacy regional wind guard exceeded | true | false | true |

All: 58946 active cells, configured wind cap 120 m/s; minimum temperature
3.9892427921 C, oxygen 6..21%, maximum vapor 2.8416359425, maximum mist 0.
The old 50 m/s regional guard exceedances are preserved (corridor only) and
are NOT normal gameplay approval. 0028 only reconciled observation with the
already declared 0027 envelope; the failed original 0027 run remains aborted.
Dynamic maximum wind is about 1.72% above Legacy and its A/B mean pressure
relaxation is slower in this one cycle. Neither Legacy nor the three-arm
comparison is an independent physical reference; do not claim better physical
accuracy or stability from the compatibility PASS. No transport equation or
solver acceptance threshold is changed.

## Disposition and next step

Accept the bounded SOR24/coarse ON Native integration, coefficient/terminal
consistency, 0026 transaction fault coverage and one-cycle transport gate.
This is not whole-step rollback, long-run stability, tracer conservation,
chain/fan/open/sky/nozzle validation or production default promotion.
Jacobi23 both arms remain HOLD against 0022 (max residual 68.1273 Pa and
terminal relative drift 21.9184%). Next use existing 0024 actual arrays to
investigate short-wavelength corridor smoothing and terminal update timing
in a detached analysis. If necessary propose a separately identified,
predeclared bounded candidate and test against unchanged 23-sweep budget
and limits; no silent scheduling change, support enlargement or tolerance
relaxation. No Jacobi transport until its quality gate passes, unless the
owner explicitly revises the scope. No further general transport infrastructure
is a prerequisite for this diagnosis. Do not reopen C; keep Legacy default
and common C# relocation separate. B03b not closed; no automatic commit.
