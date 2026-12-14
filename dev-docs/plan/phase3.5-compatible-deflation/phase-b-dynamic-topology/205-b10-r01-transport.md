# B10-0075 — Immediate R01 accepted scalar transport

Replay the three [187](187-b10-immediate-r01-native.md) C-v1 starts using the same revision, build, save and 40-cycle budgets. [194](194-b10-r01-accounting.md) already joined Record, enqueue and synchronized flows. This audit extends that join to both scalar fields and the exported cell changes. No new Native work, memory qualification or screen change.

## Results

Signed sums of accepted AO content in model units. The two columns for each port measure different fields. Room changes include local mixing, so adding both ports cannot establish conservation.

| Seed Pa | Inside temperature | Inside moisture | Outside temperature | Outside moisture |
| ---: | ---: | ---: | ---: | ---: |
| 600 | −13.290487 | +1.547575 | +3.109242 | −0.114543 |
| 1600 | −11.586917 | +1.451165 | +4.895436 | −0.286526 |
| 4000 | −6.444645 | +1.086423 | −2.352285 | −0.671336 |

All 480 proposals agree with the reconstructed mixing calculation within 2.63e−14 absolute. For each cycle use the actual queued volume magnitude, abs(Q) × dt. For positive Q multiply volume by enclosure mean minus grille value. For negative Q multiply by outlet concentration minus enclosure mean. The exterior calculation uses the grille value as the local mean. Outlet content is an observed input.

**Inside.** Join the 35 duct-room cells immediately after Jet transport and immediately after duct transport. Rebuild each amount as 5 × max(1000, ambient + gauge) / 101325 with binary32 pressure addition. Use the amount-weighted pre-duct mean. All 240 measured accepted values exactly equal the weighted sums of stored temperature or vapor changes, including reversals.

**Outside.** Individual exterior cells were absent from the stage export. On 239 of 240 rows the reported accepted content equals the binary32 single-cell estimate, including zero proposals and the [4000 Pa first temperature gap](198-b10-temperature-gap.md). This agreement permits offsetting unobserved changes. On the first 4000 Pa moisture row the proposal is −0.569309080, the grille estimate is −0.428453202 and the receipt is −0.569309499. An additional −0.140856297 beyond the local estimate is consistent with spread to other cells. The actual proposal-to-accepted difference is only 4.20e−7. Retain the unobserved spatial distribution for broader physical accounting.

**Species.** AO_BlindSmoke and AO_RotStink each have 120 visits and zero requested or accepted grid writes. Repeating these unseeded starts would provide no new nonzero transfer evidence. No claim about nonzero species delivery, duct storage balance, unrestricted initialization or general physical acceptance. Preserve the physical HOLD.

## Reproduction

The audit runs the original Immediate inspector first. The additional comparisons check representation and receipt consistency only.

~~~powershell
$base = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$roots = foreach ($id in '072610','072723','072822') { (Get-Item "$base/20261213_$id*").FullName }
python -B Tests/RuntimeRegression/audit_b10_r01_transport.py @roots
python -B -m unittest discover -s Tests/RuntimeRegression -p '*r01_transport*.py'
~~~

All three replays completed and all 14 focused tests passed, including altered interval, altered room readback and exterior capacity controls.
