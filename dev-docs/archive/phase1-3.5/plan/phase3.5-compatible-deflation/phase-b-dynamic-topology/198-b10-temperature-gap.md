# B10-0068 — High-seed exterior temperature proposal gap

Offline audit of the stored 4000 Pa B10-0055 run in [187](187-b10-immediate-r01-native.md). No new launch or source/physics change.

## Finding

The exterior temperature proposal is reconstructed exactly from the recorded inward flow, outlet content and local source temperature. On cycle 1, port 1 (cell 2585) has `Q = -29.8004362349`, `dt = 0.20000000298 s`, and requested volume `5.9600873358`. Its outlet target is `16.858924629 °C`; source temperature is `17.766223907 °C`. The recorded proposal `-5.4075829395` AO content units equals `volume × (target − source)`.

The pressure operands must be added in binary32. The direct gauge plus ambient rounds to 90898.0390625 Pa, exactly the queued port pressure. This gives a cell weight of 4.485469482482112. Multiplying by the change from the source temperature to the binary32 target gives -4.069662163246128, exactly the accepted content. The proposal exceeds that single-cell change by 1.3379207763 in magnitude. The measured remainder is therefore fully accounted for at the write boundary.

DuctSpread starts at the grille, limits queue expansion at 48 cells and only redistributes residual across a positive enclosure. Neither the visited cells nor their individual changes are in this receipt. The equality establishes zero additional net accepted content at reported precision. It does not prove the exact neighbor or enclosure history.

Across the 40 port-1 temperature rows, absolute proposed-minus-accepted content is `1.3379217320`; cycle 1 accounts for `99.9999286%`. Cycles 2–40 total `9.56e-7` absolute units, with a maximum single-cycle gap of `4.09e-7`. This is a one-time bounded spread/readback gap, not evidence of recurring source mismatch or solver error. Values are AO model content, not joules or an energy-conservation result. Physical validity remains a Phase D question; no threshold or production behavior changes.

## Reproduction

Run the focused offline audit against the stored isolated run root:

```powershell
$root=(Get-Item "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression/20261213_072822_783_892df50b62384e56b7e59cfa9944fe0b").FullName
python Tests/RuntimeRegression/audit_b10_r01_temperature_gap.py $root
```

The audit joins the cycle-1 enqueue, selected thermal receipt, thermodynamic pressure and independent direct-terminal pressure; it checks all 40 gap rows and verifies the LF-normalized duct source SHA-256 (`8F701455…58103CD4A`) against the B10-0055 source. Stored run identity: revision `491a0f4`, fixture base SHA-256 `66B7E4F3…592AF0B5D`, Immediate MVID `224b8907-7fb4-4a25-ab0f-6d59ef0ae2f3`.
