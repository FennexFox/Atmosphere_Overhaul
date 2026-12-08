"""Validate B v4 transition observations; conditional pressure reference, not a transient physics verdict."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

STAGES = ("beforeVent", "setup", "solved", "conductanceUpdated", "gradient",
          "projectionEnd", "beforeClamp", "afterClamp", "afterJets", "finalized", "observed")
COLUMNS = ("cell", "mask", "roof", "storedPa", "p", "vx", "vz", "tempC",
           "left", "right", "down", "up", "pLeft", "pRight", "pDown", "pUp",
           "alpha", "beta", "pn", "rhs")
DTYPES = (int, float)
LEGACY = {"Sor", "Jacobi", "PackedSor", "AdaptiveSor"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def finite(value):
    return type(value) in DTYPES and math.isfinite(value)


def integer(value):
    return type(value) is int


def positive(value):
    return finite(value) and value > 0


def vector(values, length, label):
    require(isinstance(values, list) and len(values) == length
            and all(finite(v) for v in values), label)
    return np.asarray(values, dtype=np.float64)


def same32(values):
    return np.array_equal(values, values.astype(np.float32).astype(np.float64))


def speed(row):
    return math.hypot(row[5], row[6])


def geometry(fixture, width, height):
    require(fixture["fixture"] == "B" and fixture["geometryVersion"] == 4
            and fixture["bCells"] == fixture["bathroomCells"] == 15
            and fixture["ventDirX"] == 1 and fixture["ventDirZ"] == 0
            and fixture["ventOpenSpeedMps"] == 10, "B v4 geometry")
    x, z = fixture["ventX"], fixture["ventZ"]
    require(integer(x) and integer(z) and x == fixture["originX"] + 6
            and z == fixture["originZ"] + 25, "vent identity")
    require(4 <= x < width-4 and 3 <= z < height-3, "vent geometry outside map")
    vent = z*width+x
    cells = sorted([vent] + [(z+j)*width+x+i for j in range(-2, 3)
                            for i in (-3, -2, -1, 1, 2, 3)])
    return vent, cells


def read_stage(stage, name, cells, vent, opened):
    require(stage["stage"] == name and positive(stage["ambientPa"]), "stage/ambient")
    coeff = name in {"setup", "solved"}
    ncol = 20 if coeff else 16
    require(isinstance(stage["rows"], list) and len(stage["rows"]) == len(cells),
            "row count")
    rows = np.asarray([vector(r, ncol, "row shape or nonfinite") for r in stage["rows"]])
    require(rows[:, 0].tolist() == cells and all(integer(r[0]) for r in stage["rows"]),
            "cell membership/order")
    require(same32(rows[:, 1:]), "non-float32 cell fields")
    require(np.all(rows[:, 1:3] >= 0) and np.all(rows[:, 8:12] >= 0),
            "negative mask/roof/face")
    # A closed vent is a blocked cell, not an atmospheric sample.
    vi = cells.index(vent)
    require(bool(rows[vi, 1] > 0) == opened
            and np.all(np.delete(rows[:, 1], vi) > 0), "unexpected active cell support")
    require(type(stage["chokeActive"]) is bool, "choke flag")
    if stage["chokeActive"]:
        factors = vector(stage["chokeFactor"], 2, "choke factors")
        require(np.all((0 <= factors) & (factors <= 1)), "choke factor range")
    else:
        require(stage["chokeFactor"] is None, "inactive choke has factors")
    faces, conductance, limit = stage["ventFaces"], stage["conductance"], stage["ventLimit"]
    if faces is None:
        require(not opened and conductance is None and limit is None, "missing vent definition")
    else:
        require(isinstance(faces, list) and len(faces) == 2 and all(integer(i) for i in faces)
                and all(i in {-1, vent-1, vent} for i in faces)
                and finite(limit) and limit == (10 if opened else 0),
                "vent identity/limit")
        if opened:
            require(sorted(faces) == [vent-1, vent], "open vent face coverage")
        cond = vector(conductance, 2, "conductance")
        require(np.all((0 <= cond) & (cond <= 1)), "conductance range")
    return rows


def conditional_reference(stage, rows, width, to_solver):
    """Reassemble actual atmospheric rows and affine duct coupling; hold all
    uncaptured neighbors and ports at their observed pressure in this stage."""
    free = rows[rows[:, 1] > 0]
    cells = [int(c) for c in free[:, 0]]
    lookup = {c:i for i,c in enumerate(cells)}
    n = len(free)
    p = free[:, 4]
    A = np.zeros((n,n), dtype=np.float64)
    b = free[:, 19] + free[:, 16]*free[:, 18]
    require(np.all(free[:, 16] > 0) and np.all(free[:, 17] >= 0), "storage/sky coefficients")
    crossing = 0
    offsets = (-1, 1, -width, width)
    for i,row in enumerate(free):
        A[i,i] = row[16]+row[17]
        for k,off in enumerate(offsets):
            w, pn = row[8+k], row[12+k]
            if w == 0:
                continue
            A[i,i] += w
            j = lookup.get(cells[i]+off)
            if j is None:
                crossing += 1
                b[i] += w*pn
            else:
                require(free[j,8+(k^1)] == w and free[j,4] == pn,
                        "inconsistent shared face or pressure")
                A[i,j] -= w
    ports = stage["ports"]
    require(isinstance(ports,list) and 1 <= len(ports) <= 64
            and all(integer(c) and c >= 0 for c in ports), "port membership")
    m = len(ports)
    F0 = vector(stage["F0"], m, "F0")
    Y = np.asarray([vector(r,m,"Y row") for r in stage["Y"]])
    require(Y.shape == (m,m), "Y shape")
    pp = vector(stage["portPressure"],m,"port pressure")
    flows = vector(stage["workingFlow"],m,"working flow")
    recorded = vector(stage["recordedFlow"],m,"recorded flow")
    recp = vector(stage["recordedPressure"],m,"recorded pressure")
    require(type(stage["recorded"]) is bool and positive(stage["paPerUnit"])
            and positive(stage["fPerQ"]), "duct scale/recorded flag")
    require(same32(pp), "port pressure precision")
    for g,c in enumerate(ports):
        i = lookup.get(c)
        if i is None:
            continue
        require(pp[g] == p[i], "inconsistent interior port pressure")
        b[i] -= F0[g]
        for h,cc in enumerate(ports):
            j = lookup.get(cc)
            if j is None:
                b[i] -= Y[g,h]*pp[h]
            else:
                A[i,j] += Y[g,h]
    r = b-A@p
    exact = F0+Y@pp
    result = dict(freeCells=n, fixedBoundaryFaces=crossing,
                  externalPorts=sum(c not in lookup for c in ports),
                  residualRms=float(np.sqrt(np.mean(r*r))),
                  signedResidual=float(r.sum()),
                  workingFlowGap=float(np.max(np.abs(exact-flows))),
                  recordedFlowGap=float(np.max(np.abs(exact-recorded))) if stage["recorded"] else None,
                  recordedPressureGap=float(np.max(np.abs(pp-recp))) if stage["recorded"] else None)
    # Report an abnormal operator rather than mistake it for a validated
    # transient. It is an observed linearization, not a global pressure solve.
    symmetric = np.allclose(A,A.T,atol=1e-12,rtol=1e-10)
    if not symmetric:
        result["referenceStatus"] = "nonsymmetric"
        return result
    try:
        np.linalg.cholesky(A)
        ref = np.linalg.solve(A,b)
    except np.linalg.LinAlgError:
        result["referenceStatus"] = "not_spd"
        return result
    q = np.abs(b)+np.abs(A)@np.abs(ref)
    q = np.maximum(q,1e-12*max(1.,float(q.max())))
    backward = float(np.max(np.abs(b-A@ref)/q))
    require(backward <= 1e-12 and math.isfinite(backward), "reference backward error")
    err = p-ref
    result.update(referenceStatus="conditional_spd", backwardError=backward,
                  pressureErrorRmsPa=float(np.sqrt(np.mean(err*err))/to_solver),
                  energyError=float(.5*err@A@err))
    return result


def update_expected(row0, row1, h, limit):
    # Mirror float32 evaluation of UpdateVentConductance, not a physical
    # orifice-flow model. A lagged estimate can differ from actual velocity.
    f = np.float32
    u = f(f(.5)*f(f(row0[5])+f(row1[5]))+f(f(h)*f(f(row0[4])-f(row1[4]))))
    a = abs(float(u))
    value = 1. if a <= limit else float(max(f(1e-4),f(f(limit)/f(a))))
    return float(u), value


def inspect_cycle(cycle, cells, vent, width, vent_csv, path_set, requested_sweeps):
    k = cycle["cycle"]
    opened = 11 <= k <= 30
    require(type(cycle["open"]) is bool and cycle["open"] == opened, "cycle command")
    require(integer(cycle["gameTick"]) and cycle["gameTick"] == int(vent_csv["gameTick"])
            and int(vent_csv["cycle"]) == k
            and int(vent_csv["actualOpen"]) == int(vent_csv["commandOpen"]) == int(opened),
            "cycle/CSV identity")
    require(cycle["path"] in path_set and integer(cycle["sweeps"]) and cycle["sweeps"] > 0
            and (requested_sweeps is None or cycle["sweeps"] == requested_sweeps), "solver path/sweeps")
    require(all(positive(cycle[x]) for x in ("dt","acceleration","h","toSolver")), "solve scales")
    stages = cycle["stages"]
    require(isinstance(stages,list) and len(stages) == len(STAGES), "stage count")
    rows = {name:read_stage(s,name,cells,vent,opened) for name,s in zip(STAGES,stages)}
    stages = dict(zip(STAGES,stages))
    vi = cells.index(vent)
    li, ri = cells.index(vent-1), cells.index(vent+1)
    solved = rows["solved"]
    updated = rows["conductanceUpdated"]
    require(np.array_equal(solved[:,:16],updated), "conductance update changed cell fields")
    # An open target's two faces are identified by actual native face slots.
    predicted = []
    if opened:
        for idx, face in enumerate(stages["solved"]["ventFaces"]):
            left, right = (li,vi) if face == vent-1 else (vi,ri)
            slot = 8 if face == vent-1 else 9
            old = stages["solved"]["conductance"][idx]
            value = stages["conductanceUpdated"]["conductance"][idx]
            u, expect = update_expected(solved[left],solved[right],cycle["h"],10.)
            if solved[vi,slot] == 0:
                expect = old
            require(math.isclose(value,expect,rel_tol=2e-6,abs_tol=2e-7),
                    "native conductance update mismatch")
            predicted.append(dict(face=face, estimatedFaceVelocity=u,
                                  previousConductance=old, nextConductance=value,
                                  effectiveFace=solved[vi,slot]))
        pre = rows["beforeClamp"][vi]
        post = rows["afterClamp"][vi]
        require(post[5] == max(-10.,min(10.,pre[5])) and post[6] == 0,
                "native vent velocity clamp mismatch")
    observed = rows["observed"][vi]
    expected_p = float(observed[3]) if opened else 0.
    expected_wind = speed(observed) if opened else 0.
    require(math.isclose(expected_p,float(vent_csv["ventGaugePa"]),rel_tol=1e-10,abs_tol=1e-7)
            and math.isclose(expected_wind,float(vent_csv["ventWindMps"]),rel_tol=1e-10,abs_tol=1e-7)
            and float(vent_csv["speedLimitMps"]) == (10. if opened else 0.),
            "synchronized vent CSV mismatch")
    # Reconstruct the vent-cell gradient from the observed stencil. A Burst
    # implementation can differ in roundoff/order; retain the gap as evidence.
    v = solved[vi]
    gradient_gap = None
    if opened:
        xw, zw = v[8]+v[9], v[10]+v[11]
        gx = ((v[13]-v[4])*v[9]+(v[4]-v[12])*v[8])/xw if xw else 0.
        gz = ((v[15]-v[4])*v[11]+(v[4]-v[14])*v[10])/zw if zw else 0.
        predicted_v = (v[5:7]-cycle["acceleration"]*np.array([gx,gz]))*v[1]
        gradient_gap = float(np.linalg.norm(predicted_v-rows["gradient"][vi,5:7]))
    ref = conditional_reference(stages["solved"],solved,width,cycle["toSolver"])
    return dict(cycle=k,open=opened,gameTick=cycle["gameTick"],ambientPa=stages["solved"]["ambientPa"],
                preSolvePressureDifferencePa=float(rows["beforeVent"][ri,3]-rows["beforeVent"][li,3]),
                solvedPressureDifferencePa=float((solved[ri,4]-solved[li,4])/cycle["toSolver"]),
                ventSpeeds={name:speed(r[vi]) if opened else None for name,r in rows.items()},
                gradientPredictionGapMps=gradient_gap, conductance=predicted, reference=ref)


def inspect(data, launch, run, fixture, csv_rows, run_id):
    require(data["schema"] == "ao.vent-transition.v1" and data["runId"] == run_id
            and data["enabled"] is False and data["unfinished"] is False and data["error"] is None,
            "vent transition envelope")
    require(launch.get("ventTransition") is True and run.get("ventTransition") is True
            and launch["fixture"] == "B" and launch["geometryVersion"] == 4
            and launch.get("scenario","Default") == run["scenario"] == "Default"
            and launch["profile"] == run["profile"] == "Off"
            and launch["solver"] == run["solver"] and launch["solver"] in {"Legacy","CoupledCoarse"}
            and launch["warmup"] == run["warmupCompleted"] == 0 and run["status"] == "completed"
            and launch["measure"] == run["measurementCompleted"] == run["measurementTarget"] == data["started"] == 40
            and launch["ventSchedule"] == "0:0,10:1,30:0" and launch["fanSchedule"] == "0:100"
            and launch["doorSchedule"] == "0:0" and launch["grilleSchedule"] == launch["ductSchedule"] == "0:1"
            and not launch.get("frozenPressure") and not launch.get("frozenCoupled")
            and not launch.get("temporalProbe") and launch.get("nativeProbe","None") == "None"
            and not launch.get("jacobiSweeps") and not launch.get("stiffnessDivisor"),
            "vent transition request")
    require(data["assemblyMvid"] == launch["assemblyMvid"] == run["assemblyMvid"]
            and data["mapId"] == run["mapId"], "vent transition identity")
    require(tuple(data["columns"]) == COLUMNS and integer(data["width"]) and integer(data["height"])
            and data["width"] > 8 and data["height"] > 6, "capture dimensions/columns")
    vent,cells = geometry(fixture,data["width"],data["height"])
    require(data["vent"] == vent, "capture vent index")
    require(isinstance(csv_rows,list) and [int(r["cycle"]) for r in csv_rows] == list(range(41)),
            "vent CSV cycle coverage")
    cycles = data["cycles"]
    require(isinstance(cycles,list) and [c["cycle"] for c in cycles] == list(range(1,41))
            and all(integer(c["cycle"]) for c in cycles), "capture cycle coverage")
    paths = LEGACY if run["solver"] == "Legacy" else {"CoupledCoarseJacobi" if run["jacobiConfigured"] else "CoupledCoarseSor"}
    sweeps = None if run["solver"] == "Legacy" else run["pressureIterations"]
    reports = [inspect_cycle(c,cells,vent,data["width"],csv_rows[c["cycle"]],paths,sweeps) for c in cycles]
    return dict(cycles=len(reports), stages=len(reports)*len(STAGES),
                conditionalReferenceStatuses={s:sum(r["reference"]["referenceStatus"]==s for r in reports)
                                              for s in ("conditional_spd","nonsymmetric","not_spd")},
                transition=[r for r in reports if r["cycle"] in (9,10,11,12,29,30,31,32)],
                maxObservedOpenWind=max(r["ventSpeeds"]["observed"] for r in reports if r["open"]))


def inspect_root(root):
    def load(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))
    root = Path(root)
    result = root/"result"
    path = result/"vent-transition.json"
    require(path.stat().st_size <= 16*1024*1024, "vent transition byte cap")
    with (result/"vent.csv").open(encoding="utf-8-sig",newline="") as f:
        rows = list(csv.DictReader(f))
    return inspect(load(path),load(root/"launcher.json"),load(result/"run.json"),
                   load(result/"fixture.json"),rows,root.name)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(inspect_root(a.root),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError) as ex:
        p.exit(1,"FAIL: vent transition: "+str(ex)+"\n")
