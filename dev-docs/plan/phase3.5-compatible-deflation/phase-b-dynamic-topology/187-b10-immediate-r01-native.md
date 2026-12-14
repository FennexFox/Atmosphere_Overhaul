# B10-0055 — Immediate R01 Native starts

The three authorized starts passed bounded numerical and execution checks. Generalized R01 remains open. Retain the original R10 physical HOLD. Legacy remains default.

## Entry and controls

Only opt-in C-v1 OrdinaryDirect R10 with selected accounting, 200 Pa lobe difference, zero warmup and 40 cycles accepts these starts. The initial detached seed uses the existing envelope classifier (2000 Pa / 200 Q, high case 4500 Pa / 400 Q). No preliminary coarse correction. The first stored GMRES correction must meet working limits (2000 Pa and 20/20/40 Q) before SOR and Choke. Later cycles use working limits throughout. Record retains 6/20/40 Q. No solver switch or retry.

[186](186-b10-immediate-r01-entry.md) replay passed all six comparisons using shared entry code. Working-only entry rejected all raw starts. Wrong high-case policy and tightened 1 Q stored guards on the two lower cases rejected without publication. AffinePortLayout, DynamicGuardedSolve and changed-epoch replay passed. Python suite ran 1009 tests with two skipped and no failures.

## Native evidence

| Start Pa | Raw peak Q at entry | First stored peak Q | Max Record Q | Max entry Q cycles 2–40 | Scheduled energy skips |
| --- | ---: | ---: | ---: | ---: | ---: |
| 600 | 47.00848 | 4.59033 | 4.59001 | 3.74612 | 1 |
| 1600 | 125.35595 | 12.30835 | 12.31198 | 4.99214 | 5 |
| 4000 | 231.18185 | 29.79284 | 29.80044 | 6.72814 | 2 |

First Record matched frozen direct-entry replay. All nine cycle 1/20/40 comparisons passed numerical and regional checks. Worst pressure error 0.000217695 Pa, flow error 0.00000113621 Q and regional RMS 0.0000182141. Per launch 40 factor builds, 1440 GMRES steps, 2000 full products, 1720 grid solves, 3440 projection products and 280 SOR sweeps. Energy skips discarded proposals. Every solve stayed at epoch 1. Live changing coefficients remain unverified here.

| Initial signed Pa | First terminal | Minimum terminal | Last | Last five max absolute | Sign reversals | Largest magnitude rebound Pa |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 599.99995 | 58.58533 | -31.53525 | -0.041944 | 0.165732 | 13 | 0.56437 |
| 1599.99994 | 157.14586 | -43.56966 | 0.029785 | 0.444701 | 30 | 5.594865 |
| 3999.99976 | 515.61894 | -4.66741 | 0.537931 | 0.537931 | 36 | 3.283628 |

Decay was nonmonotone. Last-five magnitudes stayed within 0.29% of first terminal magnitude, a descriptive observation. Maximum terminal-to-next-entry discrepancy across 234 port transitions was 1.15e-5 Pa. Different end ticks (749/792/755 from launch tick 6) limit weather comparisons.

Record, queue and synchronization reconciled across 240 port rows, 120 collections and 480 temperature/moisture rows. Signed inside queued standard volumes were +0.03447380, +1.80541065 and +6.16416061 with opposite exterior entries. Gas visits showed no nonzero species transfer. Queued volumes cannot establish accepted gas or close the full ledger.

## Physical HOLD

All exceeded original 500 Pa and 2 Q screens. Minimum temperatures were 17.863, 17.397 and 14.972838 C. Only the high case crossed 17 C. In cycle 1 cell 2080 went from 21 to 20.981537 before storage, 16.87311 after local adiabatic and 16.847136 after wall exchange. Jet and duct left it unchanged. For cycle 40's coldest cell 3074, cumulative changes from 21 C were +0.2723835 through pre-storage, -3.6398445 local adiabatic and -2.659701 wall, with zero direct Jet, duct or remaining changes. Indirect effects remain possible.

High-case exterior temperature content in cycle 1 was -5.40758294 proposed and -4.06966216 accepted in model units. The absolute gap of 1.337920776 accounts for nearly the entire 40-cycle absolute sum 1.337921732 (historical topic 110 reported 1.337954326). No recurring material gap observed. Mechanism and physical validity remain unresolved for Phase D. No Choke or model change.

## Reproduction

Base 491a0f4 plus this change. RW1.7 Release default and Immediate builds passed with SDK 10.0.404, reference pack 10.0.15. Isolated game 1.7.5028 rev893, Immediate DLL SHA256 2AA416D5B8346DCA5F749E11228F1E37655209969D6980B66EDEBFD102664690, MVID 224b8907-7fb4-4a25-ab0f-6d59ef0ae2f3. Prepared C base 20261206_100507_348_1a5ba157aa9843798781c81dd71a169d SHA256 66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d.

Use RunRegression.ps1 with matching -GameDir, -BuildManifest, -FixtureBase and the following arguments once per seed. Three launches took approximately 52/53/53 seconds. No memory or performance qualification.

~~~powershell
-Fixture C -Solver RhsOnly -Scenario R10 -B10CycleFault OrdinaryDirect -B10ImmediateGmres -Measure 40 -DuctPressurePa $seed -LobePressureDifferencePa 200 -CloseOnCompletion -B10SelectedAccounting
python Tests/RuntimeRegression/inspect_b10_immediate_r01.py $root --output "$root/summary.json"
~~~

Local roots under %LOCALAPPDATA%/AO-DuctDiagnostics/isolated-regression in ascending seed order

- 20261213_072610_173_ae278f52f684443aa08826ac4e70144d
- 20261213_072723_931_2858891393434f8fb4dc66e35b8c7795
- 20261213_072822_783_892df50b62384e56b7e59cfa9944fe0b
