"""Compare detached fixed-row PCG and GMRES on the pinned B10 starts.

Run with OPENBLAS_NUM_THREADS=1. Each prefix is an independently scored possible
stop. Continuing a block keeps its double-precision recurrence. Both methods
store binary32 and restart from the raw residual after 12 steps. The extra
uninterrupted PCG trace is a fixed-operator sensitivity control only.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy import linalg as dense, sparse
from scipy.sparse import linalg

from audit_b10_general_convergence import (
    ARCHIVES, PROJECTED_LIMIT, R10_LIMITS, REFERENCE_KEYS, REFERENCE_LIMITS,
    VENT_LIMITS, assemble, ic0, need, receipts, verify,
)


BLOCK = 12
BUDGET = 36
SCORE_NAMES = ("pressureRmsPa", "pressureMaxPa", "rowRmsPa", "rowMaxPa", "flowErrorQ", "groupResidual")


def seed_pressure(label, a, cells, op, rhs, terminal, parity):
    start = terminal
    seed = "terminal correction"
    seed_check_pa = None
    if "windowWitness" in a:
        need(len(set(verify(a, a["solve"])["epochs"])) == 1, "changed operator requires epoch replay")
        start = np.asarray(a["windowWitness"][0]["pressureIn"], np.float32)[cells].astype(float)
        seed = "first window"
    if label.endswith("/setup-frozen") or label.startswith("0044/"):
        setup = np.asarray(a["pn"], np.float32)[cells].astype(float)
        if label.startswith("0044/"):
            if "/200/" in label:
                old = ic0((op + op.T) * 0.5, parity)
                old_factor = linalg.LinearOperator(op.shape, matvec=old, dtype=float)
                checkpoint = setup
                for _ in range(3):
                    checkpoint, info = linalg.gmres(op, rhs, x0=checkpoint, M=old_factor,
                                                    restart=12, maxiter=1, atol=0, rtol=0)
                    need(info >= 0, "archived starter breakdown")
                    checkpoint = checkpoint.astype(np.float32).astype(float)
                seed_check_pa = float(np.max(abs(checkpoint - start)) * a["paPerUnit"])
                need(seed_check_pa <= 1e-4, "archived post-starter mismatch")
            else:
                need(np.array_equal(setup, start), "control setup seed")
            seed = "source setup"
        else:
            seed = "setup pressure against final fixed operator before any coarse correction"
        start = setup
    return start, seed, seed_check_pa


def balanced(op, membership, factor, cholesky):
    if not membership.shape[1]:
        return factor
    transpose = membership.T.tocsr()
    bz = op @ membership
    ztb = (transpose @ op).tocsr()
    coarse = (ztb @ membership).toarray()
    if cholesky:
        # Z.T H Z is SPD for full-rank Z and SPD H. Remove arithmetic skew
        # from the explicitly assembled small matrix before factoring it.
        coefficients = dense.cho_factor((coarse + coarse.T) * 0.5)
        solve = dense.cho_solve
    else:
        coefficients = dense.lu_factor(coarse)
        solve = dense.lu_solve

    def precondition(residual):
        q = solve(coefficients, transpose @ residual)
        v = factor(residual - bz @ q)
        return v + membership @ (q - solve(coefficients, ztb @ v))

    return precondition


def pcg(op, precondition, residual, limit, work):
    correction = np.zeros_like(residual)
    product = None
    for _ in range(limit):
        z = precondition(residual)
        rz = float(residual @ z)
        work["preconditions"] += 1
        work["dots"] += 1
        if not np.isfinite(rz) or rz <= 0:
            raise ArithmeticError(f"nonpositive PCG preconditioned residual product {rz:.9g}")
        direction = z if product is None else z + (rz / product) * direction
        applied = op @ direction
        curvature = float(direction @ applied)
        work["krylovProducts"] += 1
        work["dots"] += 1
        if not np.isfinite(curvature) or curvature <= 0:
            raise ArithmeticError(f"nonpositive PCG curvature {curvature:.9g}")
        step = rz / curvature
        correction += step * direction
        residual = residual - step * applied
        product = rz
        yield correction
        if not residual.any():
            return


def gmres(op, precondition, residual, limit, work):
    preconditioned = precondition(residual)
    magnitude = np.linalg.norm(preconditioned)
    work["preconditions"] += 1
    work["norms"] += 1
    if not np.isfinite(magnitude) or magnitude <= 0:
        raise ArithmeticError(f"invalid GMRES initial preconditioned norm {magnitude:.9g}")
    basis = np.empty((limit + 1, len(residual)))
    basis[0] = preconditioned / magnitude
    hessenberg = np.zeros((limit + 1, limit))
    target = np.zeros(limit + 1)
    target[0] = magnitude
    for col in range(limit):
        candidate = precondition(op @ basis[col])
        work["krylovProducts"] += 1
        work["preconditions"] += 1
        for _ in range(2):
            for row in range(col + 1):
                dot = basis[row] @ candidate
                hessenberg[row, col] += dot
                candidate -= dot * basis[row]
                work["dots"] += 1
        norm = np.linalg.norm(candidate)
        work["norms"] += 1
        hessenberg[col + 1, col] = norm
        if norm:
            basis[col + 1] = candidate / norm
        active = col + 1
        weights = np.linalg.lstsq(hessenberg[:active + 1, :active], target[:active + 1], rcond=None)[0]
        yield weights @ basis[:active]
        if not norm:
            return


def run(method, op, raw, rhs, start, precondition, score, limits, working, terminal_q, groups, block=BLOCK):
    work = dict(krylovProducts=0, rawRestartProducts=0, preconditions=0, dots=0, norms=0)
    pressure = start
    residual = rhs - raw @ pressure
    work["rawRestartProducts"] += 1
    values, peaks, grid_residual = score(pressure, residual)
    published = np.asarray(peaks)
    provisional = published.copy()
    trace = []

    def record(steps, values, peaks, grid_residual):
        peak = np.maximum(published, peaks)
        fail = [name for name, value, limit in zip(SCORE_NAMES, values, limits) if value > limit]
        if peaks[1] > terminal_q:
            fail.append("terminalFlowQ")
        guard = [name for name, value, limit in zip(("workingPressurePa", "workingFlowQ"), peak, working)
                 if value > limit]
        # Count the recurrence's full-row work arrays. Common stored pressure,
        # raw verification and preconditioner scratch are outside this count.
        vectors = 0 if not steps else (5 if method is pcg else 5 + min(steps, BLOCK))
        charge = work | dict(rawTerminalProducts=int(bool(steps)), workVectors=vectors,
                             coarseSolves=2 * work["preconditions"] if groups else 0)
        trace.append(dict(steps=steps, scores=dict(zip(SCORE_NAMES, values)), work=charge,
                          terminalPaQ=list(peaks), publishedPeakPaQ=peak.tolist(),
                          prefixPeakPaQ=provisional.tolist(), gridResidualSum=grid_residual,
                          failedScreens=fail, failedGuards=guard))

    record(0, values, peaks, grid_residual)
    breakdown = None
    for first in range(0, BUDGET, block):
        # A previous endpoint's independently computed raw residual becomes
        # the restart residual. Attribute that product once to the new block.
        if first:
            work["rawRestartProducts"] += 1
        if not residual.any():
            break
        try:
            for local, correction in enumerate(method(op, precondition, residual, block, work), 1):
                stored = (pressure + correction).astype(np.float32).astype(float)
                if not np.isfinite(stored).all():
                    raise ArithmeticError("nonfinite stored correction")
                checked_residual = rhs - raw @ stored
                values, peaks, grid_residual = score(stored, checked_residual)
                provisional = np.maximum(provisional, peaks)
                record(first + local, values, peaks, grid_residual)
            if local < block:
                break
        except (ArithmeticError, np.linalg.LinAlgError) as error:
            breakdown = str(error)
            break
        pressure, residual = stored, checked_residual
        published = np.maximum(published, peaks)
    first_accuracy = next((row for row in trace if not set(row["failedScreens"]) - {"terminalFlowQ"}), None)
    first_guarded = next((row for row in trace if not row["failedScreens"] and not row["failedGuards"]), None)
    return dict(firstAccuracy=first_accuracy, firstGuarded=first_guarded, breakdown=breakdown, trace=trace)


def compare(label, a):
    cells, index, grid, raw, rhs, ports, y, f = assemble(a)
    pa, fq = a["paPerUnit"], a["fPerQ"]
    diagonal = grid.diagonal()
    parity = (cells % a["width"] + cells // a["width"]) % 2
    terminal = np.asarray(a["pressure"], np.float32)[cells].astype(float)
    start, seed, seed_check = seed_pressure(label, a, cells, raw, rhs, terminal, parity)
    groups = [index[group] for group in a["coarseGroups"]]
    need(all(np.all(group >= 0) for group in groups), "unrepresented coarse support")
    membership = sparse.csr_matrix((len(cells), 0))
    if groups:
        lengths = list(map(len, groups))
        support = np.concatenate(groups)
        need(np.all(lengths) and len(np.unique(support)) == len(support), "overlapping or empty coarse groups")
        membership = sparse.csr_matrix((np.ones(len(support)), (support, np.repeat(np.arange(len(groups)), lengths))),
                                       shape=(len(cells), len(groups)))

    def flow(pressure):
        return (f + y @ pressure[ports]) / fq

    need(np.allclose(flow(terminal), np.asarray(a["recordedFlow"])[np.flatnonzero(a["open"])] / fq,
                     atol=1e-10, rtol=1e-10), "terminal flow mismatch")
    exact = linalg.spsolve(raw, rhs)
    need(np.max(abs((rhs - raw @ exact) / diagonal)) * pa < 1e-8, "raw direct residual")
    exact_flow = flow(exact)

    def score(pressure, residual):
        absolute_q = flow(pressure)
        error, row = (pressure - exact) * pa, residual * pa / diagonal
        values = [np.sqrt(np.mean(error**2)), np.max(abs(error)), np.sqrt(np.mean(row**2)), np.max(abs(row)),
                  max(abs(absolute_q - exact_flow), default=0),
                  max((abs(residual[group].sum()) for group in groups), default=0)]
        return list(map(float, values)), (float(np.max(abs(pressure)) * pa), float(max(abs(absolute_q), default=0))), float(residual.sum())

    scene = label.split("/")[1]
    limits = {"R10": tuple(R10_LIMITS[key] for key in REFERENCE_KEYS),
              "Default": tuple(VENT_LIMITS[key] for key in REFERENCE_KEYS),
              "R11Sky": REFERENCE_LIMITS["R11Sky"],
              "R10OpenPassive": REFERENCE_LIMITS["R11Open"]}[scene] + (PROJECTED_LIMIT,)
    working = (2000, 40 if scene == "Default" else 20)
    terminal_q = 4 if scene == "Default" else 6
    sym = (raw + raw.T) * 0.5
    skew = raw - raw.T
    max_skew = float(abs(skew).max())
    margin = float(min(2 * sym.diagonal() - np.asarray(abs(sym).sum(axis=1)).ravel()))
    sym_exact = linalg.spsolve(sym, rhs) if max_skew else exact
    sym_scores, _, sym_residual_sum = score(sym_exact, rhs - raw @ sym_exact)
    diagnostics = dict(skewMax=max_skew, skewToDominance=max_skew / margin if margin > 0 else None,
                       dominanceMargin=margin,
                       skewRowSumMax=float(np.max(abs(skew.sum(axis=1)))),
                       skewColumnSumMax=float(np.max(abs(skew.sum(axis=0)))),
                       symmetricReferenceScores=dict(zip(SCORE_NAMES, sym_scores)),
                       symmetricReferenceRawResidualSum=sym_residual_sum)
    factor = ic0(grid, parity)
    arms = {}
    for method, op in ((gmres, raw), (pcg, sym)):
        if method is pcg and margin <= 0:
            arms[method.__name__] = dict(ineligible="symmetric part lacks strict row dominance")
            continue
        try:
            precondition = balanced(op, membership, factor, cholesky=method is pcg)
        except np.linalg.LinAlgError as error:
            arms[method.__name__] = dict(ineligible=str(error))
            continue
        arms[method.__name__] = run(method, op, raw, rhs, start, precondition, score, limits, working, terminal_q, bool(groups))
        if method is pcg:
            arms["pcgContinuous"] = run(method, op, raw, rhs, start, precondition, score, limits,
                                        working, terminal_q, bool(groups), block=BUDGET)
    managed = label.startswith("0044/") or label.endswith("/setup-frozen") and "/4000/" not in label
    return dict(label=label, managedStart=managed, seed=seed, seedCheckPa=seed_check, rows=len(cells),
                ports=len(ports), groups=len(groups), operators=diagnostics, methods=arms,
                historicallyTestedBudget=12 if groups else 36, referenceLimits=dict(zip(SCORE_NAMES, limits)),
                workingPaQ=list(working), terminalQ=terminal_q)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reports = [compare(label, data) for label, data in receipts(args.folder)]
    need(len({report["label"] for report in reports}) == len(reports) == 33
         and sum(report["managedStart"] for report in reports) == 14, "receipt coverage")
    args.output.write_text(json.dumps(dict(archiveSha256=ARCHIVES, block=BLOCK, budget=BUDGET, reports=reports),
                                     allow_nan=False), encoding="utf-8")
