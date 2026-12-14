"""Exact check for a rejected single-cell store on a separated affine port block."""
import argparse
import csv
from fractions import Fraction
import json
import math
from pathlib import Path

from review_observation_checks import need


def exact_store(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        data = list(csv.reader(stream))
    schema, width, sweep, size, ports, lo, hi = data[0]
    n = int(size)
    need(schema == "ao.b10.port-block.v1" and n == int(ports) and n in (2, 3, 4) and int(width) == 250
         and len(data) == 2 * n + 2 and data[-1][0] == "operator", "unexpected port witness")

    def operands(row, kind, length):
        need(row[0] == kind and len(row) == length, "operand layout")
        return [Fraction.from_float(float(v)) for v in row[1:]]

    rows = [operands(r, "row", 17) for r in data[1:n+1]]
    response = [operands(r, "port", 3+n) for r in data[n+1:-1]]
    cells = [r[0] for r in rows]
    need(len(set(cells)) == n and all(0 < c < 250**2 and c.denominator == 1 for c in cells)
         and [r[0] for r in response] == cells, "port order")
    need(all(abs(c-d) not in (1, 250) for c in cells for d in cells), "adjacent ports")
    changed = [i for i, r in enumerate(rows) if r[10] != r[11]]
    need(len(changed) == 1, "requires exactly one changed store")
    i = changed[0]
    row = rows[i]
    cell, diag, rhs, alpha, pn, _ = row[:6]
    before, after = row[10:12]
    delta = after - before
    offset, *y = response[i][1:]
    residual = rhs + alpha*pn - diag*before + sum(f*p for f, p in zip(row[6:10], row[12:]))
    residual -= offset + sum(v*r[10] for v, r in zip(y, rows))
    energy = delta * ((diag + y[i])*delta/2 - residual)
    need(float(lo) <= energy <= float(hi), "outside exported energy interval")
    # Counterfactual only. Reproduce LocalResidual association on both
    # stores for each singleton, retaining that row's own term scale.
    def local(j, column):
        r = list(map(float, rows[j]))
        f0, *coeff = map(float, response[j][1:])
        b, storage, diagonal = r[2], r[3]*r[4], r[1]*r[column]
        value = b + storage - diagonal
        scale = abs(b) + abs(storage) + abs(diagonal)
        for face, adjacent in zip(r[6:10], r[12:]):
            value += face * adjacent
            scale += abs(face * adjacent)
        value -= f0
        scale += abs(f0)
        for v, other in zip(coeff, rows):
            term = v * float(other[column])
            value -= term
            scale += abs(term)
        return abs(value), scale
    ratios = []
    for j in range(n):
        old, s0 = local(j, 10)
        trial, s1 = local(j, 11)
        floor = (8 / 16777216) * max(s0, s1)
        need(math.isfinite(floor) and floor > 0, "degenerate row")
        ratios.append(max(old, trial) / floor)
    return dict(rowFloorRatios=ratios, cell=int(cell), sweep=int(sweep), generation=int(data[-1][1]),
                window=int(data[-1][2]), epoch=int(data[-1][3]), delta=float(delta),
                residual=float(residual), energy=float(energy), positive=energy > 0,
                exact=str(energy), storeUlp=abs(float(delta)) / (2**(math.frexp(float(before))[1]-24)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("witness", type=Path)
    print(json.dumps(exact_store(parser.parse_args().witness), indent=2))
