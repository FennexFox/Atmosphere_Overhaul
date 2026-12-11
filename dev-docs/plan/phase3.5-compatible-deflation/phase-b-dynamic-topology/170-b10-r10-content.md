# B10 — R10 selected content and delayed thermal attribution

Replay the original raw 0042 run from the repository root with
`python Tests/RuntimeRegression/audit_b10_r10_content.py (Get-Item ~/Downloads/AO-phase35-b10-0042-*.zip).FullName`.
The script pins the complete archive SHA-256
`f54583768949c4858eb4b8bb37db15d8751bc647ca30a95658a7f9722df4a547`.
The original report, member hashes, four source postimages (checkpoint
`f57fb84`), 278,880 stage rows, and original observer are the baseline.
This offline join uses the 35 sealed duct-room cells, the interior grille
2578, and the 40 projection clocks. Exterior grille 2585 is outside this room.

## What reaches projection

The overwrite left zero external input in this room. Recover the native
source proxy from each observed divergence increment times mask times
float32(dt × pressureAcceleration). Cumulative thermal application was
−0.189096110. Of the pre-conversion total, −0.114023138 arrived from the
previous cycle (60.3%) and −0.075072972 from the temperature application.
Other sampled intervals before consumption contributed zero net change
in each cell. The largest conversion discrepancy was 2.33e−11 per cell.
Delayed wall **air** application was separately +0.0000194231 signed
(0.0000276117 absolute). The wall heat operation generated −0.116122298
pending thermal, including −0.002099160 left after cycle 40. The 39
intercycle joins were exact for every cell. Jet and duct transport added
zero to pending thermal in this room. See ApplyWallLeakage,
AddThermalExpansionSources and EndPhaseChangeCapture.

## What actually reached room fields

The Record-to-enqueue join gave signed Q × dt of −0.588424 standard volume
(1.285324 absolute). For each field, independently sum the observed
afterDuctTransport minus afterJetTransport changes using DuctCellAmount
weights 5 × max(1000, float32(ambientPa + storedGaugePa)) / 101325.
The float32 store is important for reproducing the actual pressure sum.
All 40 room sums for both fields exactly reproduced the interior port's
acceptedContent in FinishDucts/DuctSpread. Temperature content totaled
−12.7273764, vapor content +1.41441552. Sums of absolute proposed-minus-
accepted discrepancies were 8.083e−5 and 1.133e−5 respectively.

The applied duct field changes have no corresponding second thermal source
in this path. Decide physical validity against the intended advective
closure, accounting for pressure already coupled through the grille law.
Blindly adding expansion would risk counting a transported contribution
twice. Thermal/wall proxies use 100000 Pa and duct content uses 101325 Pa
and a cell volume of 5. Their raw totals cannot be subtracted to claim
a missing volume. These are model field contents. Exterior spread, node
carry, complete pre-launch history, matched Legacy and SI conservation
remain outside this selected readback. Physical HOLD.
