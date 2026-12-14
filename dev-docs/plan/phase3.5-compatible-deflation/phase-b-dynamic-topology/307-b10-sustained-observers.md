# B10-0206 — unheld sustained fan without observer writes

Under 0099 and 0197, [301](301-b10-recurring-fanlong.md) still had
eight later misses without exports. It predates [303](303-b10-choke-checks.md)
and includes synchronous source, topology and cycle writes. Apply
the [305](305-b10-ordinary-observers.md) observer separation to the
B v4 StagedFan arm only. Preserve every update, command and receipt
except reference exports, source rows and periodic console milestones.
Keep the raw seed, guard and port checks. Track worker allocation and
heap samples and evaluate the original screen, without new numerical
credit. Leave the ordinary inspector strict.

One isolated opt-in RW1.7 Normal launch from the 301 B v4 fixture.
200/200 Pa, six ticks, .2 s, no warmup advance, 350 cycles, 8400
sweep pairs in 2450 windows. All grilles open, 0/10/50/100/0% at
0/50/100/150/250 completed. No hold. Expect two minutes, 300 s timeout
from 301. Stop on identity, work, guard, port, drain, command or
safety mismatch. Check launch and sync, 1400 port joins, full history
and the existing 7–350 split. Retain all later misses. No repeats
for noise, no clearing 264 or admitting an operating policy.

## Result — launch spent, patch retired

5bf3f00 plus isolated ao192/lean206.patch SHA256
a124f88e8866419b2dd5d96c13a287bec5d961e4f885a8964c3410fdfaf90c98.
20261214_083445_850_a49909dfebf94274aaa649e9f8839106, MVID
98aed3c7-f04c-4f33-ba04-4fb57eb7ad27, SHA256
794d60c9a5a3d6559bdf37719575a2e1862ad423528b558676fa3c50e77a9a4e.
ao192/audit206.py verifies identity, expected reference rejection,
no terminal files, only the source header, nominal drain, 700 map
admissions, 350 work receipts and 1400 port joins. Reuse the FanLong
clock helpers with an empty export set. Also collect 14 stage stamps,
inner buckets, worker allocations and sampled heap. Remaining work
includes diagnostics. No frame clock or new independent reference.

* Full 2190/2100 ticks, 15 misses. Original screen inside limits,
  17.0674–21.1447 °C, 1175.01 Pa, .05693 m/s, 1.492 Q. Stopped at
  343. Max net queued below 8.14e−15. Keep 264 FAIL and physical HOLD.
* 7–350, 2088/2064 ticks including one incoming missed slot and three
  later misses, 60.00 TPS, P95 prior age 11 and sync gap 7 ticks.
  Prepared P50/P95/max 31.04/54.80/73.91 ms and whole worker
  39.37/77.04/105.78 ms. Median worker allocation 19.44 MB, of which
  7.37 MB in assembly and 11.98 MB in affine. Sampled managed heap
  1.91–3.78 GB. Off-thread allocations not included.

| After cycle | Launch to task start / end / sync ms | Assembly | Affine | Outside pressure |
| --- | ---: | ---: | ---: | ---: |
| 32 | .90 / 106.68 / 115.47 | 4.48 | 71.74 | 29.06 |
| 52 | .68 / 100.10 / 117.69 | 5.74 | 67.84 | 23.48 |
| 65 | 9.04 / 107.99 / 111.94 | 31.28 | 49.74 | 17.48 |

All three had zero recorded gen0 collections during the measured solve.
No exact first-due poll. Do not infer a GC cause or a universal budget.
No subsequent miss through stop and recovery. Different trajectories,
Choke guard and instrumentation preclude attributing the difference
from 301 to a single change. Avoid further unmodified launches. Check
whether the assembly tail is reproducible on matched snapshots before
considering any change to private checkpoint storage.
