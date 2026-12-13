# B10-0080 — High-pressure wall and temperature history

The [matched Immediate run](208-b10-matched-r10.md) ended **0.63039112 °C warmer** at the coldest cell than the [ordinary Immediate run](187-b10-immediate-r01-native.md). The largest contribution was 1.75750065 °C less wall cooling. Pre-storage and local adiabatic changes offset 1.12710953 °C of that difference. Both arms still crossed 17 °C. Preserve the physical HOLD.

## Stored field comparison

Both C-v1 starts used 4000 Pa in the duct room and a 200 Pa lobe difference. Follow cell 3074 from 21 °C through 40 cycles. Its final stored temperature equals the observed minimum in each run. The two runs cover different game-time intervals. The signed differences below compare the same cycle count.

| Cell 3074, °C | Matched, 240 source ticks | Ordinary, 738 source ticks | Matched minus ordinary |
| --- | ---: | ---: | ---: |
| Input to pre-storage | −0.23788643 | +0.27238178 | −0.51026821 |
| Local adiabatic step | −4.25668144 | −3.63984013 | −0.61684132 |
| Wall transport | −0.90220261 | −2.65970325 | +1.75750065 |
| Remaining direct changes | 0 | 0 | 0 |
| Final temperature | 15.60322952 | 14.97283840 | +0.63039112 |

The [offline replay](../../../../Tests/RuntimeRegression/audit_b10_wall_history.py) rounds exported fields to binary32 before subtraction. This accounts for last-digit differences from [187](187-b10-immediate-r01-native.md), which summed decimal exports. Sum each stage separately, including adiabatic correction, projection, Jet and duct changes. Each of these last four sums was zero. Other cells and indirect effects can influence future inputs.

The matched and ordinary wall ledgers contained 140,617 and 140,619 rows. The existing wall verifier checked paired proposals, binary32 writes and delayed volume handoff. Verify the denominator against each launch's actual projection settings. For every room cell, start at the post-projection temperature, apply the observed heat writes in order and require the exact post-wall endpoint. Both runs passed all 1,400 cell-cycle joins and 1,365 intercycle temperature joins per arm. Each recorded 80 wall writes at cell 3074. The cumulative changes close exactly at the represented endpoints.

Across all recorded wall endpoints the summed absolute heat readbacks were 154.373071 and 455.647024 in native scalar units. Absolute delayed volume consumed was 0.00648327 and 0.02861457 respectively, with zero discarded volume in the observed consumption steps. These magnitudes count both endpoints. They do not measure net energy, mass or outstanding volume after the last producer.

## Applied sources in the sealed room

Reused [170](170-b10-r10-content.md) on both high-pressure histories and the [209](209-b10-passive-store.md) nominal arm. All three have zero external divergence at overwrite, exact intercycle pending thermal joins and no direct Jet or duct increment to pending thermal in the room. The maximum absolute conversion gap from stored pending thermal to applied divergence times mask and step scale was below 2.31e-11 per cell. The original 0042 archive still reproduces its −0.189096110 result.

| Input | Inherited thermal | Added through temperature | Applied thermal | Delayed wall air applied | Final pending thermal |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nominal matched | −0.04562302 | −0.07646598 | −0.12208900 | +0.00000260 | −0.00110039 |
| High matched | −0.03333127 | −0.05298456 | −0.08631583 | −0.00007529 | −0.00079247 |
| High ordinary | −0.09905866 | −0.05170202 | −0.15076067 | −0.00015828 | −0.00222917 |

These are signed source proxies in the existing AO convention. Keep duct standard volume and accepted scalar content separate. The nominal run also passed 140,617 wall records with zero discarded delayed volume. Its coldest final duct-room cell was the grille 2578 at 19.757835 °C. It had −1.887747 °C direct duct change, +0.627619 °C before storage and +0.017963 °C local adiabatic change. This cell differs from the high-pressure wall endpoint. No additional exposure claim follows.

## Scope and reproduction

This closes the arithmetic attribution of the observed final temperature difference at this cell. The comparisons differ in cadence, builds, smoke seeding and evolving source history. They cannot establish an isolated causal effect of timing, a gameplay time policy or the physical validity of the wall law. No model, thresholds or eligibility changed.

The inspector pins each historical revision, DLL SHA-256, MVID and raw wall and stage hashes, and checks the original Immediate run identity and completion. See 187 and 208 for the original builds, save, resource budgets and launches. Replayed offline with no additional simulation or builds.

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$matched = (Get-Item "$d/20261213_172802_024*").FullName
$ordinary = (Get-Item "$d/20261213_072822_783*").FullName
$nominal = (Get-Item "$d/20261213_173916_946*").FullName
python -B Tests/RuntimeRegression/audit_b10_wall_history.py $matched $ordinary --nominal $nominal
~~~
