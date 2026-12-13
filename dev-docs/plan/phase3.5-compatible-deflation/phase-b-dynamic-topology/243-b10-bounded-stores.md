# B10-0113 — entry, correction and update service

## Detached challenges

On [237](237-b10-bounded-interior.md)'s actual binary receipt run
audit_b10_bounded_projection.py ROOT ARCHIVE0009. Independent reconstruction
on epochs 2/4/7 found the 35/163/297 original groups covered by the
496 coupled cells. Stored energy at sweeps 8/16/24 was −1.37017e−9,
−7.03944e−13 and −7.52228e−4. The max projected residual at 16 rose
from 1.11210e−7 to 1.63981e−7 despite lower energy. A detached rounded
Galerkin shift would produce 1.81584e−8 then, but is slightly uphill
(+1.18383e−21) at 8. The counterfactual was never applied. Historical
literal shift NOT RUN, no refined partition in that receipt. No claim
of monotone projected residual. Five negative/contrast tests passed.

In AO-DuctDiagnostics/ao-bounded-seed-comparison-20261214, replay
R01-{600,1600,4000} and R02-B-v1 with --grid-replay KEY-input.json OUT.
Test-only boundedSeedComparison or r02DetachedFourPort captures the
first six-step Immediate correction before exterior smoothing, then
enters WorkingOnly for a full frozen 24 sweeps with six no-op updates.
No fallback, live entry permission, Native trajectory or Record credit.
Both MIC and bounded direct produce identical binary32 pressures and
binary64 flows on all four inputs, also reproduced on the new build.

| Input | Raw peak Q | Initial working Q | Terminal Q | Limit Q |
| --- | ---: | ---: | ---: | ---: |
| R01 600 | 47.00848 | 4.59033 | 4.59002 | 6 |
| R01 1600 | 125.35595 | 12.30835 | 12.31198 | 20 |
| R01 4000 | 231.18185 | 29.79284 | 29.80044 | 40 |
| R02 B v1 | 23.50424 | 1.51417 | 1.51379 | 6 |

All raw inputs still reject ordinary entry. R01 uses the original general
seeds and archived omega. Worst continued cell error .0000573 Pa and
flow error .00000280 Q. R02 reproduces the projected peak of 19.27412 Pa
and uses fixed 1.65 for the continuation because the native map is absent.
Do not transfer the detached four-port exception to runtime.

## Recurring work

[241](241-b10-bounded-service.md) measured repeated pressure checks and
allocation in the dominant affine span. Clear only the sign bit for
ordering binary32 magnitudes. NaN and infinity sort above maximum finite.
One reduction covers every cell, then the existing scalar path identifies
the first violation. Keep every intermediate flow observation. Reuse only
the solve's private, fully overwritten pre-store scratch, endpoint residual
copy and coefficient buffers. Callbacks, source, epoch and captured windows
remain detached. Test retained callbacks after all updates and error paths.

Release, B10StructureTrial and B10BoundedDirect, managed DLL SHA256
449D81B8A8AEE9FB8734EDF033B3D2D2DD5C218F7C9DC52E3DA07C2AF99F9A0F.
Use [237](237-b10-bounded-interior.md) commands. ao113f-bounded23 and
24 matched every ao107-release sample field except time, allocation
and peak process bytes. Median 23.52/22.29 ms, 17.41 MB vs 24.92.
Roof and strong interface match apart from cost. Both 86-row R14-C
slices pass. The archives lack full stiffness inputs. Imposed changes
still fail at .273207 and compiled Choke passes cold and resumed.
--interior-checks passed with hardware intrinsics on and off. Six
related suites, default and opt-in builds passed.

## Prelaunch budget under 0099

Does the lower-allocation path actually reduce recurring service in game?
Use the pinned B v4 ordinary VentCycle and isolated RW1.7 Release flags
of [238](238-b10-bounded-cadence.md) including B10IntervalTrial. New
guard implementation and buffer ownership require fresh measurements.
One -B10MicTimingOnly arm, and only if delayed, a second with
-B10MicIntervalGate. Normal, interval six, zero warmup, 40 cycles of
24 sweeps each (seven windows), 1–2 min per launch based on 241,
180 s timeout per launch. Stop on identity, ownership, work, guards,
clock evidence or physical failure. Compare worker stages, allocations
and gaps to 241, then hold cost if needed. No captures or broader
acceptance. No policy change.
