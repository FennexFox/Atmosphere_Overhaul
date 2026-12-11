"""Pinned B10 fixed-operator experiments. Run with OPENBLAS_NUM_THREADS=1."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from scipy import sparse
from scipy.sparse import linalg
from inspect_b10_window_witness import verify, need
from inspect_b05_candidate import REFERENCE_LIMITS, REFERENCE_KEYS
from inspect_b10_no_coarse import inspect, SELECTED
from audit_b04d_reference import reference

PINS = {
    "0030": "65eee5e50b293b320db194ca10b5ca3ae9920fea932810ffcd09bc34809979e3",
    "0032": "83b06f2f6a7068a6e36f5295eab4b8c2c9dd0272b2d51c32164cb5227f7d2ab5",
    "0037": "ef1fd30ada6f185905dafdb530f86e5b9cda1bab830eb49123235df9e5e6af59",
    "0025": "4b67b2458214e37d8820620f371eb2889d86511fdf408c9e5af82727f4629ff1",
}


def inputs(folder):
    for key, pin in PINS.items():
        path, = (p for p in folder.glob(f"AO-phase35-b10-{key}-*.zip")
                 if hashlib.sha256(p.read_bytes()).hexdigest() == pin)
        with ZipFile(path) as z:
            names = {s.replace("\\", "/"): s for s in z.namelist() if not s.endswith("/")}
            manifest = {}
            for line in z.read("manifest.sha256").decode("utf-8-sig").splitlines():
                digest, name = line.split("  ", 1)
                name = name.replace("\\", "/")
                need(name not in manifest and hashlib.sha256(z.read(names[name])).hexdigest() == digest,
                     "member hash " + name)
                manifest[name] = digest
            need(set(manifest) == names.keys() - {"manifest.sha256"}, "member set")
            for name in sorted(manifest):
                if "/result/b10-direct-terminal-" not in name:
                    continue
                launch = name.split("/result/")[0] + "/launcher.json"
                cfg = json.loads(z.read(names[launch]).decode("utf-8-sig"))
                if key == "0025":
                    if cfg["scenario"] != "R10" or not name.endswith("-0001.json"):
                        continue
                else:
                    need(cfg["scenario"] == "R10OpenPassive", "scenario")
                a = json.loads(z.read(names[name]).decode("utf-8-sig"))
                need(a["schema"] == "ao.b10.direct-terminal.v1" and a["open"] == [1, 1]
                     and a["order"] == [0, 1] and a["counts"] == [2] and a["offsets"] == [0]
                     and a["starts"] == [0] and a["portCells"] == [2578, 2585]
                     and a["exactFlow"] == a["recordedFlow"] and not a.get("nozzlePumps")
                     and name.endswith(f"-{a['solve']:04d}.json"), "receipt identity")
                label = f"{key}-{cfg['ductPressurePa']}Pa-{a['solve']}"
                yield label, a


def assemble(a):
    w, h = a["width"], a["height"]
    nums = np.arange(w*h)
    mask, x, z, alpha, beta, pn, rhs = (np.asarray(a[k], np.float32)
                                       for k in ("mask", "x", "z", "alpha", "beta", "pn", "rhs"))
    cells = nums[(mask > 0) & (nums % w > 0) & (nums % w < w-1) & (nums // w > 0) & (nums // w < h-1)]
    index = np.full(w*h, -1)
    index[cells] = np.arange(len(cells))
    ports = index[a["portCells"]]
    need(min(ports) >= 0 and np.all(np.asarray(a["pressure"])[index < 0] == 0), "fixed cells")
    diag = (x[cells-1]+x[cells]+z[cells-w]+z[cells]+alpha[cells]+beta[cells]).astype(float)
    y = np.asarray(a["packedY"]).reshape(2, 2)
    coords = [index[cells], np.repeat(ports, 2)]
    cols = [index[cells], np.tile(ports, 2)]
    values = [diag, y.ravel()]
    for shift, face in ((-1, x[cells-1]), (1, x[cells]), (-w, z[cells-w]), (w, z[cells])):
        valid = index[cells+shift] >= 0
        coords.append(np.flatnonzero(valid))
        cols.append(index[cells[valid]+shift])
        values.append(-face[valid].astype(float))
    matrix = sparse.csr_matrix((np.concatenate(values), (np.concatenate(coords), np.concatenate(cols))))
    b = rhs[cells].astype(float) + alpha[cells].astype(float)*pn[cells]
    b[ports] -= a["f0"]
    return matrix, b, diag, cells, ports, y


def ic0(matrix, parity):
    # These grids plus the long port edge are bipartite. Adjacent rows have
    # no shared lower neighbours, so only the diagonal needs a dot product.
    lower = sparse.tril(matrix, -1, format="csr")
    i, j = lower.nonzero()
    need(np.all(parity[i] != parity[j]), "IC shortcut requires bipartite graph")
    pivots = matrix.diagonal()
    for row in range(len(pivots)):
        for k in range(lower.indptr[row], lower.indptr[row+1]):
            lower.data[k] /= pivots[lower.indices[k]]
            pivots[row] -= lower.data[k]**2
        if pivots[row] <= 0:
            raise ValueError("IC pivot")
        pivots[row] = pivots[row]**0.5
    factor = linalg.splu((lower + sparse.diags(pivots)).tocsc(), permc_spec="NATURAL", diag_pivot_thresh=0)
    return lambda r: factor.solve(factor.solve(r), trans="T")


def compare(label, a):
    matrix, b, diag, cells, ports, y = assemble(a)
    pa, fq = a["paPerUnit"], a["fPerQ"]
    symmetric = (matrix + matrix.T)*0.5
    skew = abs(matrix - matrix.T).max()
    margin = np.min(2*symmetric.diagonal() - np.asarray(abs(symmetric).sum(axis=1)).ravel())
    need(margin > 0 and min(diag) > 0, "symmetric part certificate")
    sol = linalg.spsolve(matrix, b)
    need(max(abs((b - matrix @ sol)/diag))*pa < 1e-8, "direct residual")
    terminal = np.array(a["pressure"], np.float32)[cells].astype(float)

    def flow(p):
        return (np.asarray(a["f0"]) + y @ p[ports])/fq

    def metrics(p):
        stored = p.astype(np.float32).astype(float)
        error = (stored-sol)*pa
        residual = (b-matrix @ stored)*pa/diag
        rms = lambda v: np.sqrt(np.mean(v*v))
        vals = [rms(error), max(abs(error)), rms(residual), max(abs(residual)), max(abs(flow(stored)-flow(sol)))]
        need(np.isfinite(vals).all(), "finite metrics")
        return dict(metrics=vals, openScreen=bool(np.all(np.array(vals) <= REFERENCE_LIMITS["R11Open"])))

    need(np.allclose(flow(terminal), np.array(a["recordedFlow"])/fq, rtol=1e-12, atol=1e-12), "affine readback")
    start = terminal
    report = dict(label=label, active=len(cells), margin=margin, skew=skew, archived=metrics(terminal),
                  start="terminal correction", groups=len(a["coarseGroups"]), f0=a["f0"], trials=[])
    if "windowWitness" in a:
        report["epochs"] = verify(a, a["solve"])["epochs"]
        need(len(set(report["epochs"])) == 1, "fixed-history comparison needs one epoch")
        first = a["windowWitness"][0]
        start = np.array(first["pressureIn"], np.float32)[cells].astype(float)
        report["start"] = "observed initial"
    parity = (cells % a["width"] + cells // a["width"]) % 2
    for pre in ("diagonal", "IC0"):
        begin = perf_counter()
        if pre == "IC0":
            apply = ic0(symmetric, parity)
        else:
            d = matrix.diagonal()
            apply = lambda r: r/d
        setup = (perf_counter()-begin)*1000
        for method in (["cg", "gmres"] if skew == 0 else ["gmres"]):
            for budget in (12, 24, 48):
                calls = [0, 0]
                def multiply(p):
                    calls[0] += 1
                    return matrix @ p
                def solve(r):
                    calls[1] += 1
                    return apply(r)
                op = linalg.LinearOperator(matrix.shape, matvec=multiply, dtype=float)
                m = linalg.LinearOperator(matrix.shape, matvec=solve, dtype=float)
                begin = perf_counter()
                if method == "cg":
                    p, info = linalg.cg(op, b, x0=start, M=m, rtol=0, maxiter=budget)
                else:
                    p, info = linalg.gmres(op, b, x0=start, M=m, restart=12, rtol=0, maxiter=budget//12)
                elapsed = (perf_counter()-begin)*1000
                need(info >= 0, "breakdown")
                report["trials"].append(dict(method=method, pre=pre, budget=budget, calls=calls,
                                             setupMs=setup, solveMs=elapsed, maxPa=np.max(abs(p))*pa,
                                             maxQ=max(abs(flow(p))), **metrics(p)))
    return report


def check_managed(root):
    """Check the actual Native SOR24 inputs before passing them to the linked test."""
    native = inspect(root)
    dll = Path(__file__).parents[1] / "B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll"
    reports = []
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "managed.json"
        for ordinal in SELECTED:
            path = root / "result" / f"b10-direct-terminal-{ordinal:04d}.json"
            a = json.loads(path.read_text(encoding="utf-8-sig"))
            need(a["solve"] == ordinal, "selected ordinal")
            report = compare(f"native-{ordinal}", a)
            subprocess.run(["dotnet", str(dll), "--fixed-krylov", str(path), str(output)], check=True)
            report["managed"] = []
            for result in json.loads(output.read_text(encoding="utf-8")):
                scores = reference(a, result, a["width"], a["height"])
                result["metrics"] = [scores[k] for k in REFERENCE_KEYS]
                result["openScreen"] = all(x <= limit for x, limit in
                                           zip(result["metrics"], REFERENCE_LIMITS["R11Open"]))
                del result["pressure"]
                report["managed"].append(result)
            reports.append(report)
    return dict(native=native, comparisons=reports)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--native-root", type=Path)
    args = parser.parse_args()
    results = [compare(name, a) for name, a in inputs(args.downloads)]
    need(len(results) == len({r["label"] for r in results}) == 11, "archive coverage")
    report = dict(archives=results)
    if args.native_root:
        report.update(check_managed(args.native_root))
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
