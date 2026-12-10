"""Shared evidence-only checks for fixed regression observations."""
import math


def need(ok, why):
    if not ok: raise ValueError(why)


def samples(rows, count, label, labels, fields):
    expected = {(c, k) for c in range(count + 1) for k in labels}
    seen = set()
    ticks = {}
    for row in rows:
        c = int(row['cycle']); k = row[label] if label else None
        need((c, k) in expected and (c, k) not in seen, 'observation coverage')
        seen.add((c, k))
        tick = int(row['gameTick'])
        need(ticks.setdefault(c, tick) == tick, 'observation tick mismatch')
        need(all(math.isfinite(float(row[f])) for f in fields), 'nonfinite observation')
    need(seen == expected, 'observation coverage')
    return [ticks[i] for i in range(count + 1)]


def window(ticks, run):
    need(ticks[0] == run['armTick'] and ticks[1] >= run['startTick'] and ticks[-1] == run['endTick']
         and all(b > a for a, b in zip(ticks, ticks[1:])), 'observation tick boundaries/order')


TRAJECTORY = ('meanGaugePa', 'minGaugePa', 'maxGaugePa', 'minTempC', 'maxTempC', 'maxWindMps')
C_REGIONS = ('ductRoom', 'A', 'B', 'corridor')
B_REGIONS = ('ductRoom', 'A', 'B', 'bathroom')


def port_cells(rows, ports):
    need(all((int(row['x']), int(row['z'])) == (ports[row['port']] % 250, ports[row['port']] // 250)
             for row in rows), 'flow label/cell identity')
