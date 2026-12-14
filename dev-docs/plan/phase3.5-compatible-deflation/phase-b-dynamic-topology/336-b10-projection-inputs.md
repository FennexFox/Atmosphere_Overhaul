# B10-0249 — first projection after load

## Decision and limits

The worker finalizes pressure before wall exchange. [331](331-b10-recovery-edits.md)
observed nonzero wall volume and expansion at an edit. Losing these
pending numerators would drop accepted work even with an exact open
window and perfect visible fields. Compare the next linked pressure
setup on one nonzero pair using identical post-wall fields, neither,
each, both and a merged source. Stop at the first setup and one
no-replay check. No Native runs.

If both channels matter, add only their nonzero cell values to the
same isolated pending record. Preserve original indices, including a
cell that may have closed. Let the normal projection own mask handling.
No velocity or full trajectory save redesign. The expensive alternative
of completing later intervals at save entry would still leave the last
wall exchange pending. Variable intervals change the denominator but
do not remove the dependency. Keep standard saved-field quantization
separate from this exact-input comparison.

## Result at 5176c4a plus this change

Tests/ElapsedTime/Sources/run.py links the actual wall exchange,
thermal accumulation and managed CompressibleSetupPass. Two sealed
cells, 10 and 40 °C, +1600 and −400 Pa, unit conductances, six ticks.
The independent single-cell pressure equivalents use rhs divided by
alpha and the pressure conversion factor. No assertion of a solved
trajectory or full worker.

| Cell | Wall numerator | Expansion | Next RHS | Pressure equivalent Pa | Thermal subtraction Pa |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6 | −9.6e−6 | .00010979905 | .0002504976 | +10.019904 | +10.979904 |
| 8 | +9.6e−6 | −.000097325882 | −.00021931471 | −8.772588 | −9.732588 |

Visible fields alone produced zero. Wall alone loses the thermal
subtraction. Heat alone misses ∓.96 Pa. Merging preserves the RHS
but loses the separate heat input to StoreCompressiblePressure.
The writer and decoder took 28 bytes for two cells. Both arrays
matched on the first setup, both cleared on the second. Refusals
include duplicate index, negative cell, nonfinite and excess count.
The isolated R2 inner version supersedes the unshipped detached R1.
The installed SafeSaver case grew by 40 raw bytes for three cells,
including a now closed cell (688,489 interval characters). Worst case
4 + 12 × cells, no change to queue depth or ordinary save tags.

A distinct +10 °C offer after the wall showed a .388175 Pa equivalent
difference when rebuilding the cached pre-wall room mean from the new
visible fields. Copying the valid mean under the same mapping matched.
No lost impulse. This is an inherited thermal scale dependency for a
new input, not the already committed wall exchange. Keep that witness
for resumed numerical comparison. Do not serialize a cache keyed by
potentially renumbered rooms or change the model on that basis.
No equality claim across quantized saves.

Both Release configurations, Sources with and without installed
Scribe and with the 323 archive, 32 runtime groups, MapAdmission
and 1,285 Python checks (two skipped) passed. No launch.
