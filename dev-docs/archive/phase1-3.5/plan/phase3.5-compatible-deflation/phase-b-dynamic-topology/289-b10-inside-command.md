# B10-0179 — inside grille command during a powered solve

[240](240-b10-bounded-powered.md) used fixture dispatch. Live FullFan
covered [door](280-b10-map-door.md) and [outside](284-b10-inflight-grille.md).
The inside arm had a historical strict-store rejection in 214. Verify
the actual issuer, old launch command, next opening and stored response
together. Reuse 284's command and receipt. No seeded gas.

## Budget under 0099

One isolated RW1.7 1.7.5028 rev893 Release, B v4 as in 288,
200/200 Pa. Use 240 R06 plus -B10MapOwner. Normal six-tick request,
unheld, 0.2 s, no warmup. 40 × 24 paired sweeps in seven windows,
six callbacks each. Expect 1–2 minutes from 280/284. Timeout 180 s.
Keep 100% fan, change insideA at 10 and 30 with task incomplete.
Require grille 42660 cell 4846, unchanged launch opening, new opening
on 11 and 31, exact closed zero, 40 FullFan samples, 160 joins and
six selected references and projected checks. Use
`inspect_b10_immediate_powered.py ROOT R06 --bounded --map-grille --output REPORT`.
Stop on identity, edit, ownership, execution, numerical or unexplained
physical failure. No unchanged retry, hold, tracer or save.

## One client spent

18755db, MVID 6dc68ab6-5ef5-488a-ba41-c44639c6f8ce,
`20261214_062118_877_af9ebfab810142cc9ac35459808e56e2`. Default and opt-in
builds passed. Launcher preflight accepted R05 and R06 and refused
Immediate, independent and interval controls. Python discovery 1,204
with two skips. Both commands hit 42660 at 4846 while incomplete.

| Launch tick | Sampled → live | Q on sampled → next solve |
| ---: | --- | ---: |
| 150 | open → shut | .04844909 → 0 |
| 288 | shut → open | 0 → .37602894 |

40/40 FullFan, 160 synchronized joins. All six projected groups and
references passed with maxima .002505 Pa / .00001398 Q. Original
B04 screen passed (366.315 Pa, 1.275 Q, .05229 m/s, 19.495–21.161 °C).
Unheld end tick 401, 26/66 nominal slots missed. No tracer, elapsed
service or UI credit. Preserve the older strict-store failure.
