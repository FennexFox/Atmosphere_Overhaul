"""Compare finite budgets on hash-pinned represented RW1.7 operators.

Run with OPENBLAS_NUM_THREADS=1. Only control witnesses supply initial fields.
"""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import numpy as np
from scipy import linalg as dense
from scipy import sparse
from scipy.sparse import linalg
from audit_b10_convergence import PINS, ic0
from inspect_b10_window_witness import need, verify
from inspect_b05_candidate import REFERENCE_LIMITS, REFERENCE_KEYS
from inspect_b06_r10_candidate import REFERENCE_LIMITS as R10_LIMITS
from inspect_b06_vent_candidate import REFERENCE_LIMITS as VENT_LIMITS, PROJECTED_LIMIT

ARCHIVES = {**PINS, "0044": "8a83695cd30edb71d216de2d6bf87c27b80b105b38348fd354b54714ffba513e"}


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def receipts(folder):
    for key, digest in ARCHIVES.items():
        path, = (p for p in folder.glob(f"AO-phase35-b10-{key}-*.zip")
                 if file_sha(p) == digest)
        with ZipFile(path) as archive:
            files = {n.replace("\\", "/"): n for n in archive.namelist() if not n.endswith(("/", "\\"))}
            members = set(files) - {"manifest.sha256"}
            if members:
                for line in archive.read(files["manifest.sha256"]).decode("utf-8-sig").splitlines():
                    sha, name = line.split("  ", 1)
                    members.remove(name.replace("\\", "/"))
                    need(hashlib.sha256(archive.read(files[name.replace("\\", "/")])).hexdigest() == sha, name)
            need(not members, "manifest coverage")
            for name, entry in files.items():
                if "/result/b10-direct-terminal-" not in name:
                    continue
                run = name.split("/result/")[0]
                if key == "0044" and run not in ("control", "ic36-200"):
                    continue
                cfg = {} if key == "0044" else json.loads(archive.read(files[run + "/launcher.json"]))
                scene = cfg.get("scenario", "R10OpenPassive")
                if key == "0025" and not (
                    (scene in ("R10", "R11Sky") and name.endswith("-0001.json"))
                    or (scene == "Default" and cfg.get("ventSchedule") == "0:0,10:1,30:0")
                ):
                    continue
                a = json.loads(archive.read(entry))
                need(a["schema"] == "ao.b10.direct-terminal.v1" and not a.get("nozzlePumps")
                     and a["recordedFlow"] == a["exactFlow"], name)
                seed_pa = cfg.get("ductPressurePa", 200 if run == "ic36-200" else 20)
                label = f"{key}/{scene}/{seed_pa}/{a['solve']}"
                yield label, a
                if key == "0025":
                    yield label + "/setup-frozen", a


def assemble(a):
    w, h = a["width"], a["height"]
    pos = np.arange(w*h)
    active = ((np.asarray(a["mask"]) > 0) & (pos % w > 0) & (pos % w < w-1)
              & (pos // w > 0) & (pos // w < h-1))
    c = pos[active]
    idx = np.full(len(pos), -1)
    idx[c] = np.arange(len(c))
    x, z, alpha, beta, pn, rhs, fixed = (np.asarray(a[k], np.float32) for k in
                                          ("x", "z", "alpha", "beta", "pn", "rhs", "pressure"))
    d = (x[c-1]+x[c]+z[c-w]+z[c]+alpha[c]+beta[c]).astype(float)
    b = rhs[c].astype(float) + alpha[c].astype(float)*pn[c]
    rows, cols, data = [idx[c]], [idx[c]], [d]
    for shift, face in ((-1,x[c-1]), (1,x[c]), (-w,z[c-w]), (w,z[c])):
        neighbor = idx[c+shift]
        valid = neighbor >= 0
        rows.append(idx[c[valid]])
        cols.append(neighbor[valid])
        data.append(-face[valid].astype(float))
        b[~valid] += face[~valid].astype(float)*fixed[c[~valid]+shift]
    grid = sparse.csr_matrix((np.concatenate(data), (np.concatenate(rows), np.concatenate(cols))))
    ids = np.flatnonzero(a["open"])
    ports = idx[np.asarray(a["portCells"], dtype=int)[ids]]
    need(np.all(ports >= 0), "unrepresented open port")
    y = np.zeros((len(a["open"]),)*2)
    for count, start, offset in zip(a["counts"], a["starts"], a["offsets"]):
        group = a["order"][start:start+count]
        y[np.ix_(group, group)] = np.reshape(a["packedY"][offset:offset+count**2], (count,count))
    y = y[np.ix_(ids, ids)]
    f = np.asarray(a["f0"])[ids]
    incidence = sparse.csr_matrix((np.ones(len(ids)), (ports, np.arange(len(ids)))), shape=(len(c),len(ids)))
    op = grid + incidence @ sparse.csr_matrix(y) @ incidence.T
    return c, idx, grid, op, b-incidence@f, ports, y, f


def managed_replay(a, start, cells, ports, y, f, budget, scratch_limit, compare_krylov=False, break_even=False):
    components = np.full(len(a["open"]), -1)
    for group, (size, first) in enumerate(zip(a["counts"], a["starts"])):
        components[a["order"][first:first+size]] = group
    data = {key:a[key] for key in ("width","height","mask","x","z","alpha","beta","pn","rhs",
                                   "paPerUnit","fPerQ","coarseGroups")}
    if "omega" in a:
        data["omega"] = a["omega"]
    p = np.zeros(a["width"]*a["height"])
    p[cells] = start
    data.update(ports=cells[ports].tolist(), response=y.tolist(), offset=f.tolist(), start=p.tolist(),
                components=components[np.flatnonzero(a["open"])].tolist(),
                flowLimitQ=scratch_limit, budget=budget, compareKrylov=compare_krylov, breakEven=break_even)
    dll = Path(__file__).parents[1]/"B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"input.json"
        output = Path(tmp)/"output.json"
        path.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        subprocess.run(["dotnet",str(dll),"--grid-replay",str(path),str(output)], check=True)
        return json.loads(output.read_text(encoding="utf-8"))


def compare(label, a, managed=False, compare_krylov=False, break_even=False):
    c, idx, grid, op, b, ports, y, f = assemble(a)
    diag = grid.diagonal()
    pa, fq = a["paPerUnit"], a["fPerQ"]
    terminal = np.asarray(a["pressure"], np.float32)[c].astype(float)
    flow = lambda p: (f+y@p[ports])/fq
    need(np.allclose(flow(terminal), np.array(a["recordedFlow"])[np.flatnonzero(a["open"])]/fq,
                     atol=1e-10, rtol=1e-10), "terminal flow mismatch")
    exact = linalg.spsolve(op, b)
    need(np.max(np.abs((b-op@exact)/diag))*pa < 1e-8, "direct residual")
    start = terminal
    if "windowWitness" in a:
        epochs = verify(a, a["solve"])["epochs"]
        need(len(set(epochs)) == 1, "changed operator requires epoch replay")
        start = np.asarray(a["windowWitness"][0]["pressureIn"], np.float32)[c].astype(float)
    groups = [idx[g] for g in a["coarseGroups"]]
    need(all(np.all(g>=0) for g in groups), "group membership")
    seed = "first window" if "windowWitness" in a else "terminal correction"
    seed_check_pa = None
    if label.endswith("/setup-frozen"):
        start = np.asarray(a["pn"], np.float32)[c].astype(float)
        seed = "setup pressure against final fixed operator before any coarse correction"
    if label.startswith("0044/"):
        setup_pressure = np.asarray(a["pn"], np.float32)[c].astype(float)
        if "/200/" in label:
            # Reproduce the original binary32 restart stores from the RW setup
            # seed before comparing candidates on the same pre-starter state.
            old = ic0((op+op.T)*0.5, (c%a["width"] + c//a["width"])%2)
            old_factor = linalg.LinearOperator(op.shape, matvec=old, dtype=float)
            checkpoint = setup_pressure
            for _ in range(3):
                checkpoint, info = linalg.gmres(op,b,x0=checkpoint,M=old_factor,
                                                restart=12,maxiter=1,atol=0,rtol=0)
                need(info >= 0, "archived starter breakdown")
                checkpoint = checkpoint.astype(np.float32).astype(float)
            seed_check_pa = np.max(abs(checkpoint-start))*pa
            need(seed_check_pa <= 1e-4, "archived post-starter mismatch")
            seed = "source setup reproduced through archived starter"
        else:
            need(np.array_equal(setup_pressure,start), "control setup seed")
        start = setup_pressure

    def score(p):
        p = p.astype(np.float32).astype(float)
        residual = b-op@p
        error, row = (p-exact)*pa, residual*pa/diag
        return [np.sqrt(np.mean(error**2)), np.max(abs(error)), np.sqrt(np.mean(row**2)), np.max(abs(row)),
                max(abs(flow(p)-flow(exact)), default=0), max((abs(residual[g].sum()) for g in groups), default=0)]
    sym = (op+op.T)*0.5
    margin = min(2*sym.diagonal()-np.asarray(abs(sym).sum(axis=1)).ravel())
    skew = abs(op-op.T).max()
    scene = label.split("/")[1]
    limits = {"R10": tuple(R10_LIMITS[k] for k in REFERENCE_KEYS),
              "Default": tuple(VENT_LIMITS[k] for k in REFERENCE_KEYS),
              "R11Sky": REFERENCE_LIMITS["R11Sky"],
              "R10OpenPassive": REFERENCE_LIMITS["R11Open"]}[scene]
    if compare_krylov:
        trials = managed_replay(a,start,c,ports,y,f,36,40 if scene=="Default" else 20,True)
        need([(t["method"],t["budget"]) for t in trials] ==
             [(m,k) for k in (6,12,24,36) for m in ("gmres","pcg","pcgContinuous")
              if m!="pcgContinuous" or k>12],"comparison coverage")
        for t in trials:
            stored = np.asarray(t.pop("Pressure"),np.float32)[c].astype(float)
            need(t["steps"] == t["budget"] and np.allclose(flow(stored),np.asarray(t["Flow"])/fq,
                 atol=1e-10,rtol=1e-10),"comparison work or raw flow")
            scores = t["scores"] = score(stored)
            t["passed"] = bool(all(v<=limit for v,limit in zip(scores[:5],limits))
                               and (not groups or scores[5]<=PROJECTED_LIMIT)
                               and max(abs(flow(stored))) <= (4 if scene=="Default" else 6))
        return dict(label=label, seed=seed, skew=skew, margin=margin, trials=trials)
    parity = (c%a["width"] + c//a["width"])%2
    begin = perf_counter()
    factor = ic0(grid, parity)
    setup = (perf_counter()-begin)*1000
    # Woodbury uses Y directly, so singular closed-component response is allowed.
    begin = perf_counter()
    columns = np.zeros((len(c), len(ports)))
    for j, port in enumerate(ports):
        unit = np.zeros(len(c))
        unit[port] = 1
        columns[:, j] = factor(unit)
    compact = np.eye(len(ports)) + y @ columns[ports]
    lu = dense.lu_factor(compact) if len(ports) else None
    def corrected(r):
        v = factor(r)
        return v - columns @ dense.lu_solve(lu, y @ v[ports]) if lu else v
    extra_setup = (perf_counter()-begin)*1000
    choices = [("diagonal", lambda r:r/diag), ("gridIC0", factor), ("gridIC0Port", corrected)]
    coarse_setup = 0.
    if groups:
        begin = perf_counter()
        membership = sparse.csr_matrix((np.ones(sum(map(len,groups))),
                                        (np.concatenate(groups), np.repeat(np.arange(len(groups)), list(map(len,groups))))),
                                       shape=(len(c),len(groups)))
        bz = op @ membership
        ztb = (membership.T @ op).tocsr()
        coarse = dense.lu_factor((ztb @ membership).toarray())
        def balanced(r):
            q = dense.lu_solve(coarse, membership.T @ r)
            v = factor(r-bz@q)
            return v + membership @ (q-dense.lu_solve(coarse, ztb@v))
        choices.append(("balancedGridIC0", balanced))
        coarse_setup = (perf_counter()-begin)*1000
    trials = []
    for pre, apply in choices:
        for method in (["pcg", "gmres"] if pre in ("diagonal", "gridIC0") and skew == 0 and margin > 0 else ["gmres"]):
            for budget in (12, 24, 36):
                calls = [0, 0]
                peak = [0., 0.]
                def observe(p):
                    peak[0] = max(peak[0], np.max(abs(p))*pa)
                    peak[1] = max(peak[1], max(abs(flow(p)), default=0))
                def mult(p):
                    calls[0] += 1
                    return op @ p
                def solve(r):
                    calls[1] += 1
                    return apply(r)
                observe(start)
                B = linalg.LinearOperator(op.shape, matvec=mult, dtype=float)
                M = linalg.LinearOperator(op.shape, matvec=solve, dtype=float)
                begin = perf_counter()
                if method == "gmres":
                    p, info = linalg.gmres(B,b,x0=start,M=M,restart=12,maxiter=budget//12,
                                           atol=0,rtol=0,callback=observe,callback_type="x")
                else:
                    p, info = linalg.cg(B,b,x0=start,M=M,maxiter=budget,atol=0,rtol=0,callback=observe)
                ms = (perf_counter()-begin)*1000
                need(info >= 0 and np.isfinite(p).all(), "breakdown")
                trials.append(dict(pre=pre, method=method, steps=budget, scores=score(p), calls=calls,
                                   peakPaQ=peak, ms=ms))
    def check_scores(scores):
        need(all(v <= limit for v,limit in zip(scores[:5],limits)), label+" reference error")
        need(not groups or scores[5] <= PROJECTED_LIMIT, label+" projected residual")

    replay = None
    if managed and (label.startswith("0044/") or label.endswith("/setup-frozen") and "/4000/" not in label):
        steps = 12 if groups else 36
        replay = managed_replay(a,start,c,ports,y,f,steps,40 if scene == "Default" else 20,break_even=break_even)
        result = replay["result"]
        stored = np.asarray(result.pop("Pressure"),np.float32)[c].astype(float)
        need(np.allclose(flow(stored),np.asarray(result["Flow"])/fq,atol=1e-10,rtol=1e-10), "managed flow")
        replay["scores"] = score(stored)
        check_scores(replay["scores"])
        record_limit = 4 if scene == "Default" else 6
        need(max(abs(flow(stored))) <= record_limit, "terminal magnitude")
        for key, sweeps in (("distributed",7),("predictor",10),("pcg42",10)):
            arm = replay[key]
            if not arm:
                continue
            short = np.asarray(arm.pop("pressure"),np.float32)[c].astype(float)
            need(np.allclose(flow(short),np.asarray(arm["flow"])/fq,atol=1e-10,rtol=1e-10), "short flow")
            if arm["rejection"] is None:
                need(arm["sweeps"] == sweeps and arm["steps"]==(42 if key=="pcg42" else 36), "short schedule coverage")
                arm["scores"] = score(short)
                if key=="pcg42":
                    arm["passed"] = bool(all(v<=limit for v,limit in zip(arm["scores"][:5],limits))
                                         and max(abs(flow(short)))<=record_limit)
                    continue
                check_scores(arm["scores"])
                need(max(abs(flow(short))) <= record_limit, "guarded terminal magnitude")
        need(result["Checkpoints"][-1]["KrylovSteps"] == steps, "managed budget")
    return dict(label=label,managed=replay,n=len(c),ports=len(ports),groups=len(a["coarseGroups"]),skew=skew,margin=margin,
                seed=seed,seedCheckPa=seed_check_pa,
                setupMs=setup,portSetupMs=extra_setup,coarseSetupMs=coarse_setup,archived=score(terminal),trials=trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--managed", action="store_true")
    parser.add_argument("--compare-krylov", action="store_true")
    args = parser.parse_args()
    if args.compare_krylov:
        reports = [compare(label,a,compare_krylov=True) for label,a in receipts(args.folder)
                   if label.startswith("0044/") or label.endswith("/setup-frozen") and "/4000/" not in label]
        need(len({r["label"] for r in reports})==len(reports)==14,"managed comparison coverage")
        args.output.write_text(json.dumps(reports,allow_nan=False),encoding="utf-8")
        raise SystemExit
    reports = [compare(label, a, args.managed) for label,a in receipts(args.folder)]
    need(len({r["label"] for r in reports}) == len(reports) == 33 and
         {r["ports"] for r in reports} >= {1,2,4}, "receipt coverage")
    args.output.write_text(json.dumps(reports,allow_nan=False),encoding="utf-8")
