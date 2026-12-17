# B10-0051 · Bounded Native predictor dispatch

2026-12-12. Base fd63cac plus this source diff. Pre-existing generated files and RuntimeRegression README changes excluded. [182](182-b10-passive-predictor.md) covers managed layouts.

Build RW1.7 Release with B10PredictorIntegration=true. Use RunRegression.ps1 with matching isolated deployment, manifest and prepared fixture C (SHA256 66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d). Add -Fixture C -Solver RhsOnly -Scenario R10OpenPassive -B10CycleFault OrdinaryDirect -B10PredictorGmres -Measure 40 -DuctPressurePa 20 -LobePressureDifferencePa 20. Zero warmup, one launch. Run inspect_b10_no_coarse.py ROOT --output REPORT. Default build excludes the predictor.

Isolated 1.7.5028 rev893, SDK 10.0.404, reference pack 10.0.15. DLL SHA256 C7B730A05DD576828E0C1477B5AF0B9613D4E0C2B537C3F098AE69BFE60B3178, MVID 51558f7a-9beb-48a2-8041-2f70de5f7de5. Evidence under %LOCALAPPDATA%/AO-DuctDiagnostics/isolated-regression/20261212_184827_306_0aa4574f6d2b43dc9bd13f42524f4bde. About 57 seconds to export including startup against a 52 second historical estimate. No isolated solve timing or memory attribution.

All 40 cycles used the requested schedule with zero coarse groups. The 24-slot callback schedule produced 400 actual SOR sweeps, 1440 GMRES steps, 40 factor builds, 1920 full products, 1680 grid solves and zero projection products. Schedule and work checked before publication. No retry or fallback.

| Solve | Max pressure error Pa | Flow error Q |
| --- | ---: | ---: |
| 1 | 3.310462 | 0.00312491 |
| 20 | 0.218236 | 0.00016708 |
| 40 | 0.451569 | 0.00060168 |

PASS_BOUNDED_NO_COARSE. Selected exact and recorded flows agreed with actual grille samples. The independent R11Open diagnostic screen passed all three. All 40 collections completed, both consumers finished and no gas remained pending. Physical disposition HOLD. Queue completion alone cannot establish accepted quantities. No fault injected. Next check restoration before Record and containment after publication, and join accepted transfers to flow witnesses.

Both RW1.7 configurations built. RuntimeRegression ran 1005 tests with two skips after updating the Jet source contract for the separate Record sweep count. After tightening predictor identity and zero projection checks, 51 B10 inspector tests and the Native evidence recheck passed.
