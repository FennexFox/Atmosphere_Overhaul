"""Compare B06 bounded stores with a detached shift on the same represented rows."""

import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import numpy as np

import inspect_b10_bounded_epoch as bounded
from inspect_affine_epoch import need, read
from inspect_b03b_candidate import exact_solve


def partition_membership(original, coupled_cells, refined=None):
    coupled = set(coupled_cells)
    need(len(coupled) == len(coupled_cells), 'duplicate coupled row')

    def membership(groups):
        cells = {}
        need(len(groups) > 0, 'empty partition')
        for index, group in enumerate(groups):
            need(len(group) > 0, 'empty group')
            for cell in group:
                need(type(cell) is int and cell in coupled, 'group row outside coupled support')
                need(cell not in cells, 'overlapping groups')
                cells[cell] = index
        return cells

    owners = membership(original)
    if refined is not None:
        children = membership(refined)
        need(children.keys() == owners.keys(), 'refinement does not cover original rows')
        for child in refined:
            need(len({owners[cell] for cell in child}) == 1, 'refinement crosses original groups')
    return owners


def represented_rows(rows):
    """Form exact rows of Bp=b on the coupled support, with exterior columns intact."""
    equations = {}
    ports = rows.header['ports']
    for cell, spec in rows.specs.items():
        _, diag, rhs, alpha, pn, _, *faces = map(Fraction, spec)
        coefficients = {cell: diag}
        source = rhs + alpha*pn
        for neighbor, weight in zip(rows.near[cell], faces, strict=True):
            if weight:
                coefficients[neighbor] = coefficients.get(neighbor, Fraction(0)) - weight
        for g, port in enumerate(ports):
            if cell == port:
                source -= rows.f0[g]
                for h, other in enumerate(ports):
                    coefficient = rows.y[g*len(ports)+h]
                    if coefficient:
                        coefficients[other] = coefficients.get(other, Fraction(0)) + coefficient
        equations[cell] = (source, coefficients)
    return equations


def projected_matrix(equations, groups, owners):
    result = [[Fraction(0) for _ in groups] for _ in groups]
    for cell, group in owners.items():
        for column, coefficient in equations[cell][1].items():
            if column in owners:
                result[group][owners[column]] += coefficient
    return result


def projected_residual(residual, groups):
    return [sum((residual[cell] for cell in group), Fraction(0)) for group in groups]


def row_residual(equations, pressure):
    values = {c: Fraction(float(pressure[c])) for _, row in equations.values() for c in row}
    return {c: rhs - sum(coef*values[j] for j, coef in row.items())
            for c, (rhs, row) in equations.items()}


def store_effect(equations, groups, before, after, residual_before):
    need(before.shape == after.shape and np.isfinite(before).all() and np.isfinite(after).all(),
         'invalid pressure store')
    writes = np.flatnonzero(before != after)
    need(set(writes).issubset(equations), 'pressure write outside coupled support')
    delta = {c: Fraction(float(after[c])) - Fraction(float(before[c])) for c in writes}
    action = {c: sum((coef*delta[j] for j, coef in row.items() if j in delta), Fraction(0))
              for c, (_, row) in equations.items()}
    after_residual = row_residual(equations, after)
    need(all(after_residual[c] == residual_before[c] - action[c] for c in equations),
         'represented residual update identity')
    energy = sum((d*(action[c]/2-residual_before[c]) for c, d in delta.items()), Fraction(0))
    return projected_residual(after_residual, groups), projected_residual(action, groups), energy


def audit_store(equations, groups, before, actual, energy_upper):
    owners = partition_membership(groups, tuple(equations))
    matrix = projected_matrix(equations, groups, owners)
    residual = row_residual(equations, before)
    projected = projected_residual(residual, groups)
    actual_after, action, energy = store_effect(equations, groups, before, actual, residual)
    need(type(energy_upper) in (float, int) and np.isfinite(energy_upper)
         and energy <= Fraction(energy_upper) <= 0, 'actual stored energy enclosure')
    need(all(a == b - d for a, b, d in zip(actual_after, projected, action, strict=True)),
         'projected residual update identity')

    shift = exact_solve(matrix, projected)
    detached = before.copy()
    for group, amount in zip(groups, shift, strict=True):
        indices = list(group)
        detached[indices] = before[indices].astype(np.float64) + float(amount)
    shift_after, _, shift_energy = store_effect(equations, groups, before, detached, residual)
    return dict(projectedMatrix=[[float(v) for v in row] for row in matrix],
                projectedBefore=list(map(float, projected)),
                actual=dict(projectedAfter=list(map(float, actual_after)),
                            projectedAction=list(map(float, action)),
                            exactStoredEnergy=float(energy), storedEnergyUpper=energy_upper),
                detachedShift=dict(values=list(map(float, shift)),
                                   projectedAfter=list(map(float, shift_after)),
                                   exactStoredEnergy=float(shift_energy),
                                   exactEnergyNonpositive=shift_energy <= 0))


def check_window_identity(window, frames, first, last, epoch):
    observed = tuple(window[key] for key in ('first', 'last', 'epoch', 'factorEpoch'))
    need(all(type(value) is int for value in observed)
         and observed == (first, last, epoch, epoch), 'window or factor epoch mismatch')
    need(window['method'] == 'direct', 'audit requires actual direct factor')
    need([frame['sweep'] for frame in window['frames']] == list(range(first, last+1))
         and [(frame['sweep'], frame['epoch']) for frame in frames]
         == [(sweep, epoch) for sweep in range(first, last+1)], 'frame or Record epoch mismatch')


def audit(root, archive):
    result = root/'result'
    record_path = result/'b06-record-0001.json'
    windows_path = result/'b06-windows-0001.json'
    binary_path = result/'b06-choke-0001.bin'
    paths = (archive, root/'launcher.json', result/'run.json', result/'b06-stop-0001.json',
             result/'b03b-live-quarantine.json', record_path, windows_path, binary_path)
    hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    base = bounded.inspect(root, archive)
    need(base['disposition'] == 'PASS_CONTROLLED_BOUNDED_LIVE_EPOCH_PROJECTION'
         and base['work']['method'] == 'direct', 'bounded projection prerequisites')
    record, evidence = read(record_path), read(windows_path)
    inputs = []
    pinned = bounded.archived_windows(archive, choke_inputs=inputs)
    _, _, *frozen_inputs = inputs[0]
    reader, header, original = bounded.binary_initial(binary_path)
    need(original == pinned['groups'], 'original partition identity')
    need('coarseGroups' not in record, 'unexpected refined partition in this receipt')
    cold_state = bounded.read_state(reader, header['n'])
    cold_pressure = reader.vec('f', header['n'])
    reader.vec('d', len(header['ports']))
    _, state, pressure, _ = bounded.initialization(reader, header, cold_state, cold_pressure,
        pinned['windows'][1], inputs[1][1], frozen_inputs, record['omega'], evidence)

    first, epoch = 1, 1
    effects = []
    for index, (window, last) in enumerate(zip(evidence['windows'], bounded.REFERENCE_ENDS, strict=True)):
        boundary, after, _ = bounded.read_event(reader, header, state, last, last == 24, frozen_inputs)
        frames = record['frames'][first-1:last]
        check_window_identity(window, frames, first, last, epoch)
        rows = bounded.WindowRows(header, state, original, record['omega'])
        need(rows.cells == window['cells'] and not rows.skew, 'expected symmetric coupled support')
        partition_membership(original, rows.cells)
        p = np.array(pressure, dtype=np.float32)
        for frame, receipt in zip(window['frames'], frames, strict=True):
            rows.smooth(p, 0)
            rows.smooth(p, 1)
            need(p[rows.cells].tobytes() == np.asarray(frame['before'], dtype=np.float32).tobytes(),
                 'pre-store matches rounded exterior replay')
            before = p.copy() if frame['sweep'] in bounded.ARCHIVED_SHIFT_SWEEPS else None
            p[rows.cells] = np.asarray(frame['after'], dtype=np.float32)
            if before is not None:
                need(frame['energyUpper'] == receipt['blockEnergyUpper'], 'Record energy receipt mismatch')
                effect = audit_store(represented_rows(rows), original, before, p, frame['energyUpper'])
                need(effect['actual']['projectedAfter'] == base['windows'][index]['projectedGroupResidual'],
                     'projected residual disagrees with bounded inspector')
                effects.append(dict(sweep=frame['sweep'], epoch=epoch, coupledRows=len(rows.cells),
                    coordinate=frame['coordinate'], **effect))
        need(p.tobytes() == boundary.tobytes(), 'replayed store differs from binary Choke boundary')
        if last < 24:
            state = after
            epoch = base['transitions'][index]['afterEpoch']
        pressure, first = boundary, last+1

    need([effect['sweep'] for effect in effects] == list(bounded.ARCHIVED_SHIFT_SWEEPS),
         'missing historical SOR correction slot')
    need(all(hashes[path.name] == hashlib.sha256(path.read_bytes()).hexdigest() for path in paths),
         'audit inputs changed during replay')
    return dict(disposition='PASS_SAME_INPUT_STORED_CORRECTION_AUDIT',
                runId=base['runId'], build=base['build'], inputSha256=hashes,
                archivedProjectionDisposition=base['disposition'], originalGroupSizes=list(map(len, original)),
                refinedPartition='NO_REFINED_PARTITION_IN_RECEIPT', sameInputEffects=effects,
                originalCoarseShiftWitness='NOT_RUN', detachedShift='COMPARISON_ONLY',
                compiledChokeOracle='NOT_RUN_THIS_AUDIT', completedCycles=0, transportAuthorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.root, args.archive), indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
