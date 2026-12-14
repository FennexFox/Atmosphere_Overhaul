"""Export verified B06 windows and independently solve each represented matrix."""
import argparse
import hashlib
import json
import struct
from pathlib import Path, PurePosixPath
import tempfile
import subprocess
from array import array
from inspect_b03b_observation import replay, residual, mismatch, f32
from zipfile import ZipFile

from audit_b10_convergence import assemble, linalg, np
from inspect_b06_projection import inspect, need, read


ARCHIVE_SHA = '163b7c55b1a9bb7318aafbe69e4ace3ee2268cb6bb9026e106f5178fbfc9159f'
RUN = '20261210_151743_162_4f44cef7857f47beb90892612a95d9f2'
FILES = ('launcher.json', 'result/run.json', 'result/b06-record-0001.json',
         'result/b06-windows-0001.json', 'result/b06-stop-0001.json',
         'result/b03b-live-quarantine.json', 'result/b06-choke-0001.bin')
FIXED = ('width', 'height', 'paPerUnit', 'fPerQ', 'pressureLimitPa', 'flowLimitQ',
         'portCells', 'packedY', 'f0', 'mask', 'alpha', 'pn', 'omega', 'generation',
         'airStamp', 'components', 'order', 'counts', 'starts', 'offsets', 'open')


def archived_windows(path, choke_inputs=None):
    with path.open('rb') as stream:
        need(hashlib.file_digest(stream, 'sha256').hexdigest() == ARCHIVE_SHA, 'archive pin')
    with ZipFile(path) as archive, tempfile.TemporaryDirectory() as folder:
        names = {p.replace('\\', '/'): p for p in archive.namelist() if not p.endswith('/')}
        need(len(names) == len(set(n.casefold() for n in names)), 'ambiguous archive names')
        manifest = {}
        for line in archive.read('manifest.sha256').decode('utf-8-sig').splitlines():
            digest, name = line.split('  ', 1)
            name = name.replace('\\', '/')
            need(name not in manifest, 'ambiguous manifest member ' + name)
            with archive.open(names[name]) as stream:
                need(hashlib.file_digest(stream, 'sha256').hexdigest() == digest,
                     'member hash ' + name)
            manifest[name] = digest
        need(set(manifest) == names.keys() - {'manifest.sha256'}, 'manifest member set')
        root = Path(folder) / RUN
        for relative in FILES:
            name = str(PurePosixPath('runs', RUN, relative))
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(names[name]))
        windows = []
        verified = inspect(root, capture=windows, choke_inputs=choke_inputs)
        record = read(root / 'result/b06-record-0001.json')
    need(verified['binary']['changes'] == [1] * 6 and verified['binary']['epoch'] == 7
         and verified['binary']['corrections'] == [8, 16, 24] and verified['binary']['comparisonPass'],
         'pinned B06 run shape')
    groups = record['groups'] + record['atmosphericGroups']
    return dict(schema='ao.b10.changed-epoch-replay.v1', runId=RUN, archiveSha=ARCHIVE_SHA,
                nativeWitness=verified['binary'], groups=[g['cells'] for g in groups],
                windows=windows, **{k: record[k] for k in FIXED})


def compare(data, result=None):
    selected = {}
    if result is not None:
        need(result['runId'] == data['runId'] and result['archiveSha'] == data['archiveSha']
             and result['baselineMatches'] is True, 'managed replay identity')
        for trial in result['trials']:
            source = data['windows'][:len(trial['windows'])]
            observations = trial['windows']
            need(trial['label'] not in selected and len(observations) <= len(source)
                 and [(w['last'], w['epoch']) for w in observations] == [(w['last'], w['epoch']) for w in source]
                 and (trial['rejection'] is not None or len(source) == len(data['windows'])),
                 'managed window coverage')
            selected[trial['label']] = {w['last']:w for w in observations}
    report = []
    for window in data['windows']:
        a = dict(data, **window, pressure=window['pressureOut'])
        matrix, rhs, diag, cells, ports, y = assemble(a)
        reference = linalg.spsolve(matrix, rhs)
        pa, fq = a['paPerUnit'], a['fPerQ']
        need(max(abs((rhs-matrix @ reference)*pa/diag)) < 1e-8, 'direct reference residual')
        f0 = np.asarray(a['f0'])
        flow = lambda p: (f0+y @ p[ports])/fq
        rms = lambda v: np.sqrt(np.mean(v*v))

        def score(raw):
            stored = np.asarray(raw, np.float32)
            need(stored.shape == (a['width']*a['height'],) and np.isfinite(stored).all(), 'pressure field')
            p = stored[cells].astype(float)
            error = (p-reference)*pa
            residual = (rhs-matrix @ p)*pa/diag
            return dict(pressureRmsPa=rms(error), pressureMaxPa=max(abs(error)),
                        residualRmsPa=rms(residual), residualMaxPa=max(abs(residual)),
                        flowMaxErrorQ=max(abs(flow(p)-flow(reference))))

        entry = dict(last=window['last'], epoch=window['epoch'], nativeIn=score(window['pressureIn']),
                     nativeOut=score(window['pressureOut']))
        for label, windows in selected.items():
            if window['last'] in windows:
                entry[label] = score(windows[window['last']]['pressureOut'])
        report.append(entry)
    return report


def face_probe(inputs, state, p):
    """RecordChokedJets face expression, also evaluated on the unchoked branch."""
    h, initial, vx, vz, _ = inputs[0]
    rows = []
    for axis, stride, velocity in (("X", 1, vx), ("Z", h["width"], vz)):
        changed = np.flatnonzero(np.asarray(inputs[-1][1][axis]) != initial[axis])
        for cell in changed.tolist():
            nb = cell + stride
            mean = f32(.5*f32(velocity[cell]+velocity[nb]))
            phi = f32(f32(mean/h["h"])+f32(float(p[cell])-float(p[nb])))
            up, down = (cell, nb) if phi >= 0 else (nb, cell)
            high = f32(h["ambient"]+f32(float(p[up])*h["toPa"]))
            free = h["enc"][down] == 0 and h["roof"][down] <= .5
            low = h["ambient"] if free else f32(h["ambient"]+f32(float(p[down])*h["toPa"]))
            rows.append(dict(axis=axis, cell=cell, upstream=up, ratio=low/high if high else None,
                             multiplier=state["m"+axis.lower()][cell],
                             magnitude=f32(f32(h["k"]*state[axis][cell])*abs(phi))))
    return rows


def direct_path(data, inputs, state, endpoints):
    """Diagnostic only. Freeze transport and iterate the original rounded law."""
    header, _, vx, vz, temp = inputs[0]
    need(all((v, z, t) == (vx, vz, temp) for _, _, v, z, t in inputs), "transport changed")
    history = []
    for _ in range(24):
        a = dict(data, x=state["X"], z=state["Z"], beta=state["beta"], rhs=state["rhs"],
                 pressure=data["windows"][0]["pressureIn"])
        matrix, rhs, diag, cells, ports, y = assemble(a)
        direct = linalg.spsolve(matrix, rhs)
        need(np.max(np.abs((rhs-matrix@direct)/diag))*header["pa"] < 1e-8, "direct solve")
        p = np.zeros(header["n"], np.float32)
        p[cells] = direct
        after, change, _ = replay(header, state, array("f", p), vx, vz, temp)
        need(mismatch(header, after) == 0, "direct probe representation")
        history.append(dict(change=change, minXMultiplier=min(state["mx"]),
                            flowQ=((np.asarray(a["f0"])+y@direct[ports])/a["fPerQ"]).tolist(),
                            pressureSha=hashlib.sha256(p.tobytes()).hexdigest()))
        if all(state[k] == after[k] for k in state):
            endpoints.append((p, state))
            return dict(stationary=True, history=history, faces=face_probe(inputs,state,p))
        state = after
    return dict(stationary=False, history=history)


def component_header(inputs):
    h, state, x, z, t = inputs[0]
    wire = bytearray(struct.pack("<iii6f", h["width"], h["height"], h["encStamp"],
                                *(h[k] for k in ("ambient","discharge","h","dt","toPa","k"))))
    for v in (h["mask"], h["roof"], h["bx"], h["bz"], h["bs"], state["rhs"], x, z, t):
        wire.extend(v.tobytes())
    wire.extend(np.asarray(h["enc"], dtype="<i4").tobytes())
    wire.extend(h["holes"])
    return wire


def component_effects(inputs, engine, pressure, state, native=()):
    h = inputs[0][0]
    wire = component_header(inputs)
    wire.extend(struct.pack("<2i2d4d", *h["ports"], h["pa"], h["fq"], *h["Y"]))
    wire.extend(h["pn"].tobytes())
    wire.extend(pressure.tobytes())
    for key in ("X","Z","beta","mx","mz","ms"):
        wire.extend(state[key].tobytes())
    wire.append(bool(native))
    for values in native:
        wire.extend(values.tobytes())
    dll = Path(__file__).parents[1]/"B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll"
    run = subprocess.run(["dotnet",str(dll),"--effects",*engine], input=wire, check=True, stdout=subprocess.PIPE)
    from screen_b03b_pretransport import HOLD
    result = json.loads(run.stdout)
    expected = np.reshape(h["Y"],(2,2)) @ np.asarray(pressure,dtype=float)[h["ports"]]/h["fq"]
    need(result["substeps"]==1 and np.allclose(result["q"],expected,rtol=1e-12,atol=1e-12),
         "component flow identity")
    v, out = result["volume"]
    need(v>0 and v==-out and result["outlet"][0]==0,"passive transfer")
    mixed = (HOLD*result["nodeT"]+v*result["inletT"])/(HOLD+v)
    need(abs(result["outlet"][1]-mixed*v)<1e-12,"one-key outlet content")
    return result


def transport_control(root, engine):
    """Positive control with its own 0029 pressure, velocity and accepted fields."""
    from inspect_b03b_transport import canonical, REFERENCE, wire, before_advection
    from inspect_b03b_observation import Reader, read_header, read_state
    from inspect_b03b_candidate import read_event
    rid = "20261208_104455_551_91b1e62c9482446db4113d5c8127f019"
    mid = "e0684e99-1dd0-46cd-a4b2-3bfbf25978bf"
    raw = (root/"b03b-candidate.bin").read_bytes()
    need(canonical(raw,rid,mid,True)==REFERENCE["RhsOnly"],"0029 canonical control")
    r = Reader(raw)
    h = read_header(r,candidate=True)
    n = h["n"]
    need(r.i32()==1 and len(r.ints(4096))==35,"0029 coarse group")
    state = read_state(r,n)
    r.vec("f",n)
    r.vec("d",2)
    for end in (4,8,12,16,20,23):
        _,state,_ = read_event(r,h,state,end,False)
    pos = r.f.tell()
    p,_,_ = read_event(r,h,state,24,True)
    r.f.seek(pos+6)
    need(r.vec("f",n)==p,"0029 terminal")
    inputs = [(h,state,r.vec("f",n),r.vec("f",n),r.vec("f",n))]
    final = (root/"b03b-transport-final.bin").read_bytes()
    before = (root/"b03b-transport-before.bin").read_bytes()
    need(hashlib.sha256(final).hexdigest()=="5bf5aad45ae6271ee572a00dd5ef7f5137de23b1b90c9a525fff741a9edcc564"
         and hashlib.sha256(before).hexdigest()=="9e1fb4d2021ca4f22cae54dd52023aea13f29b7831aea0bf2bec65fbf38b1e72",
         "0029 transport pins")
    b = before_advection(before,rid,mid)
    f = wire(final,3,rid,mid)
    need(f.i32()==n and f.f32()==120,"0029 final shape")
    f.f32()
    gauge,mask,x,z,t = [f.vec("f",n) for _ in range(5)]
    need(mask==h["mask"],"0029 mask")
    result = component_effects(inputs,engine,p,state,(gauge,x,z,t))
    need(result["q"]==b["grilleQ"] and result["substeps"]==b["steps"],"0029 finish")
    return result


def feedback(data, inputs, arm="balanced36Sor7", endpoints=None, engine=None, effects=False):
    """Return the candidate pressure to the verified binary32 choke law."""
    dll = Path(__file__).parents[1]/"B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll"
    windows = []
    state = inputs[0][1]
    resumed = arm == "resumed36Sor7"
    if engine:
        wire = component_header(inputs)
        if resumed or arm == "balanced36Sor7":
            wire.extend(struct.pack("<?", resumed))
    if resumed:
        seed = data["windows"][0]["pressureOut"]
        state, delta, _ = replay(inputs[0][0], state, seed, *inputs[0][2:])
        need(delta > 0 and all(state[k] == inputs[1][1][k] for k in ("X","Z","beta","rhs")), "resume checkpoint")
        if engine:
            wire.extend(array("f",seed).tobytes())
            wire.extend(struct.pack("<f",delta))
            for key in ("X","Z","beta","rhs","mx","mz","ms"):
                wire.extend(state[key].tobytes())
    with tempfile.TemporaryDirectory() as tmp:
        fixture, output = Path(tmp)/"fixture.json", Path(tmp)/"trial.json"
        fixture.write_text(json.dumps(data,allow_nan=False,default=list),encoding="utf-8")
        with subprocess.Popen(["dotnet",str(dll),"--feedback-epoch",str(fixture),str(output),arm],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as process:
            for i, (header, _, vx, vz, temp) in enumerate(inputs):
                line = process.stdout.readline()
                if not line:
                    break
                p = array("f",json.loads(line))
                need(len(p)==header["n"] and mismatch(header,state)==0,"feedback input")
                if arm == "control":
                    need(p == data["windows"][i]["pressureOut"], "feedback SOR24 control pressure")
                after, change, _ = replay(header,state,p,vx,vz,temp)
                if engine:
                    wire.extend(p.tobytes())
                    wire.extend(struct.pack("<f", change))
                    for key in ("X","Z","beta","rhs","mx","mz","ms"):
                        wire.extend(after[key].tobytes())
                if arm == "control" and i < 6:
                    for key in ("X", "Z", "beta", "rhs"):
                        need(after[key] == inputs[i+1][1][key], "control update " + key)
                need(mismatch(header,after)==0, "feedback output")
                windows.append(dict(pressureOut=p,pressureIn=windows[-1]["pressureOut"] if i else data["windows"][int(resumed)]["pressureIn"],
                                    last=data["windows"][i]["last"], epoch=i+1, x=state["X"],z=state["Z"],
                                    beta=state["beta"],rhs=state["rhs"],change=change))
                if i < 6:
                    update = dict(x=after["X"],z=after["Z"],beta=after["beta"],rhs=after["rhs"])
                    print(json.dumps(update,allow_nan=False,default=list),file=process.stdin,flush=True)
                    state = after
            need(process.wait(timeout=30)==0,"feedback process")
        trial = read(output)
    need(trial["label"] == arm, "schedule identity")
    result = dict(arm=arm, guardedSweeps=trial["guardedSweeps"], steps=trial["issuedKrylovSteps"],
                  rejection=trial["rejection"],built=trial["built"],stale=trial["staleRejections"],
                  changes=[w["change"] for w in windows],coarseAt=trial["coarseAt"])
    result["coarseSkips"] = [w["last"] for w in trial["windows"] if w["coarseSkipped"]]
    if arm == "balanced36Sor7" or resumed:
        need(trial["built"] > 1 if resumed else trial["built"] == 1, "unexpected feedback branch")
        result["integrated"] = trial["integrated"]
        need(result["integrated"] == dict(KrylovSteps=36,FactorBuilds=trial["built"],FullProducts=50,GridSolves=43,
             ProjectionProducts=86,Sweeps=7,FinalEpoch=trial["built"],updates=[1,2,3,4,5,6],coarse=[2,4,7]),
             "integrated immediate work")
    if not trial["rejection"]:
        need(len(windows)==len(trial["windows"])==7,"feedback coverage")
        if engine:
            with tempfile.TemporaryDirectory() as tmp:
                command = ["dotnet", str(dll), "--choke-oracle", *engine]
                if arm == "balanced36Sor7" or resumed:
                    fixture = Path(tmp)/"immediate.json"
                    fixture_data = data
                    if resumed:
                        first = dict(data["windows"][1], last=4, epoch=1)
                        fixture_data = dict(data, windows=[first, *data["windows"][1:]])
                    fixture.write_text(json.dumps(fixture_data,allow_nan=False,default=list),encoding="utf-8")
                    command.append(fixture)
                subprocess.run(command, input=wire, check=True)
            result["engineSha256"] = hashlib.sha256(engine[0].read_bytes()).hexdigest()
            if effects:
                result["effects"] = component_effects(inputs,engine,p,state)
        for w, response in zip(windows,trial["windows"]):
            w["epoch"] = response["epoch"]
            need(w["pressureOut"]==array("f",response["pressureOut"]),"feedback accepted pressure")
            expected = np.asarray(header["F0"]) + np.reshape(header["Y"],(2,2)) @ np.asarray(w["pressureOut"])[header["ports"]]
            need(np.allclose(expected, response["flowOut"], atol=1e-12, rtol=1e-12), "accepted flow")
        result["terminalResidual"] = residual(header,state,p,trial["windows"][-1]["flowOut"])
        result["originalProjectionScreens"] = (result["terminalResidual"]["rmsPa"] <= .30
                                               and result["terminalResidual"]["maxPa"] <= 5.5
                                               and windows[-1]["change"] <= .02 and not result["coarseSkips"])
        result["epochs"] = [w["epoch"] for w in windows]
        result["changedFaces"] = [int(np.count_nonzero(np.asarray(w["x"]) != windows[0]["x"])) for w in windows]
        result["peakPa"] = max(float(np.max(np.abs(w["pressureOut"])))*header["pa"] for w in windows)
        result["peakQ"] = max(max(map(abs,w["flowOut"]))/header["fq"] for w in trial["windows"])
        need((result["steps"],result["guardedSweeps"]) == {
            "control":(0,24), "resumed36Sor7":(36,7), "balanced36Sor7":(36,7), "predict36Sor10":(36,10),
            "pcg36Sor7":(36,7), "pcg36Sor10":(36,10), "pcg42Sor10":(42,10)}[arm], "work count")
        result["reference"] = [entry["nativeOut"] for entry in compare(dict(data,windows=windows))]
        if endpoints is not None:
            result["firstFaces"] = face_probe(inputs,inputs[0][1],windows[0]["pressureOut"])
            result["terminalFaces"] = face_probe(inputs,state,p)
            result["directContinuation"] = direct_path(data, inputs, state, endpoints)
    return result


def compare_feedback(data, inputs, engine=None, effects=False, pcg=False):
    # Test each branch against the independent solution of its own rows.
    # Reset to the original pre-choke state for every arm.
    endpoints = []
    initial = direct_path(data, inputs, inputs[0][1], endpoints)
    arms = ["control","balanced36Sor7","predict36Sor10"]
    if pcg:
        arms.extend(("pcg36Sor7","pcg36Sor10"))
    results = [feedback(data,inputs,arm,endpoints,engine,effects) for arm in arms]
    if effects:
        need(len(endpoints)==len(arms)+1,"missing stationary endpoint")
        initial["effects"] = component_effects(inputs,engine,*endpoints[0])
    if len(endpoints) == len(arms)+1:
        for (p,state), result in zip(endpoints[1:], results):
            delta = np.abs(p.astype(float)-endpoints[0][0])*inputs[0][0]["pa"]
            if effects:
                result["directContinuation"]["effects"] = component_effects(inputs,engine,p,state)
            result["stationaryVsCold"] = dict(maxPa=float(delta.max()), cell=int(delta.argmax()),
                                              differentCells=int(np.count_nonzero(delta)))
    return dict(initialDirect=initial, arms=results)


def epoch_trial(data, inputs, engine, arm=None, *, method=None):
    """Challenge a candidate on archived or pressure-driven rows."""
    from inspect_b03b_candidate import check_coarse, guard_field

    dll = Path(__file__).parents[1]/"B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll"
    feedback = arm is not None and arm != "archived"
    resumed = arm in ("resumedInterior", "resumed")
    direct = method in (None, "direct")
    total_sweeps = 24 if direct else 7
    wire = component_header(inputs) if feedback or method is not None else None
    accepted = []
    state = inputs[0][1]

    def append_update(pressure, after, change):
        wire.extend(pressure.tobytes())
        wire.extend(struct.pack("<f", change))
        for key in ("X", "Z", "beta", "rhs", "mx", "mz", "ms"):
            wire.extend(after[key].tobytes())

    if resumed:
        seed = data["windows"][0]["pressureOut"]
        state, delta, _ = replay(inputs[0][0], state, seed, *inputs[0][2:])
        need(delta > 0 and all(state[k] == inputs[1][1][k]
                               for k in ("X", "Z", "beta", "rhs", "mx", "mz", "ms")),
             "interior post-Choke checkpoint")
        append_update(seed, state, delta)

    with tempfile.TemporaryDirectory() as tmp:
        fixture, output = Path(tmp)/"fixture.json", Path(tmp)/"trial.json"
        fixture.write_text(json.dumps(data, allow_nan=False, default=list), encoding="utf-8")
        if method is None:
            command = ["dotnet", str(dll), "--interior-epoch", str(fixture), str(output)]
            if feedback:
                command.append(arm)
        else:
            command = ["dotnet", str(dll), "--compare-local", str(fixture), str(output), method, arm]
        if feedback:
            with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as process:
                for i, (header, _, vx, vz, temp) in enumerate(inputs):
                    line = process.stdout.readline()
                    if not line:
                        break
                    pressure = array("f", json.loads(line))
                    need(len(pressure) == header["n"] and mismatch(header, state) == 0,
                         "interior feedback input")
                    after, change, _ = replay(header, state, pressure, vx, vz, temp)
                    need(mismatch(header, after) == 0, "interior feedback output")
                    append_update(pressure, after, change)
                    accepted.append((pressure, state, change))
                    if i < 6:
                        update = dict(x=after["X"], z=after["Z"], beta=after["beta"], rhs=after["rhs"])
                        print(json.dumps(update, allow_nan=False, default=list), file=process.stdin, flush=True)
                        state = after
                need(process.wait(timeout=30) == 0, "interior feedback process")
        else:
            subprocess.run(command, check=True)
        result = read(output)

    need(result["runId"] == data["runId"] and result["archiveSha"] == data["archiveSha"] and
         result["baselineMatches"] is True, "interior replay identity")
    trial = result["trial"]
    observations = trial["windows"]
    need(trial["label"] == (arm or "interior") and len(observations) <= 7 and
         (len(observations) == 7) == (trial["rejection"] is None) and
         (not feedback or len(observations) == len(accepted)), "interior window coverage")
    need(trial.get("method") == method, "comparison method identity")
    if trial["rejection"] is not None:
        need(trial["rejectedAt"] == data["windows"][len(observations)]["last"], "interior rejection boundary")
    if not feedback:
        for i, (header, archived, vx, vz, temp) in enumerate(inputs[:len(observations)]):
            pressure = array("f", observations[i]["pressureOut"])
            _, change, _ = replay(header, archived, pressure, vx, vz, temp)
            accepted.append((pressure, archived, change))
            if method is not None:
                oracle_pressure = data["windows"][i]["pressureOut"] if i < 6 else pressure
                after, oracle_change, _ = replay(header, archived, oracle_pressure, vx, vz, temp)
                need(mismatch(header, after) == 0, "archived Choke probe representation")
                if i < 6:
                    need(all(after[key] == inputs[i+1][1][key]
                             for key in ("X", "Z", "beta", "rhs", "mx", "mz", "ms")), "archived Choke prelude")
                append_update(oracle_pressure, after, oracle_change)

    report = []
    reference = []
    previous = None
    pressure_in = data["windows"][int(resumed)]["pressureIn"]
    version = 0
    for i, (response, (pressure, represented, change), captured) in enumerate(
            zip(observations, accepted, data["windows"])):
        header = inputs[i][0]
        need(pressure == array("f", response["pressureOut"]), "interior accepted pressure")
        guard_field(header, pressure, response["flowOut"])
        mask = (128 if previous is None else
                int(any(represented[key] != previous[key] for key in ("X", "Z", "beta"))) |
                (2 * int(represented["rhs"] != previous["rhs"])))
        version += int(mask != 0)
        need(response["last"] == captured["last"], "comparison window boundary")
        frames = response.get("frames")
        if frames is not None:
            count = captured["last"]-captured["first"]+1 if direct else 1
            need(response["epoch"] == version and response["change"] == mask and
                 len(frames) == count, "comparison work cadence")
        window = dict(last=captured["last"], epoch=version, pressureIn=pressure_in, pressureOut=pressure,
                      x=represented["X"], z=represented["Z"], beta=represented["beta"], rhs=represented["rhs"])
        reference.append(window)
        a = dict(data, **window, pressure=pressure)
        matrix, rhs, diag, cells, _, _ = assemble(a)
        slots = {c: row for row, c in enumerate(cells)}

        def row_residual(p):
            return rhs - matrix @ np.asarray(p, dtype=np.float32)[cells].astype(float)

        before, after = row_residual(pressure_in), row_residual(pressure)
        checked_residuals = [(after, "FinalResidual")]
        if direct:
            checked_residuals.append((before, "InitialResidual"))
        for raw, key in checked_residuals:
            if key not in response:
                continue
            scaled = abs(raw/diag)*data["paPerUnit"]
            summary = [len(cells), np.sqrt(np.mean(scaled*scaled)), max(scaled)]
            need(np.allclose(summary, response[key], rtol=1e-9, atol=1e-10), "interior residual mismatch")
        projections = []
        for group in data["groups"]:
            rows = [slots[c] for c in group]
            covered = sum(represented["beta"][c] == 0 or c in data["portCells"] for c in group)
            projections.append(dict(rows=len(group), interiorRows=covered,
                                    before=float(before[rows].sum()), after=float(after[rows].sum())))
        for frame in frames or ():
            witness = frame.pop("coarseWitness", None)
            if witness is None:
                continue
            if frame["CoarseSkippedEnergy"]:
                need(all(row[11] == row[12] for row in witness["rows"]) and
                     not any(witness["shift"]) and witness["ports"] == witness["portAfter"],
                     "comparison skipped coarse changed state")
            elif not frame["ResidualGuardUsed"]:
                check_coarse(header, represented, witness, data["groups"], witness["portAfter"])
            need(all(pressure[int(row[0])] == row[12] for row in witness["rows"]) and
                 witness["flow"] == response["flowOut"], "comparison stored coarse pressure and flow")
        window_report = dict(last=response["last"], epoch=version, change=mask, chokeProbe=change,
                           changedFaces={key: int(np.count_nonzero(np.asarray(represented[key]) != previous[key]))
                                         for key in ("X", "Z")} if previous is not None else dict(X=0, Z=0),
                           projectedResidual=projections, frames=frames,
                           initialMaxPa=response.get("InitialMaxPa"), initialMaxQ=response.get("InitialMaxQ"),
                           elapsedMs=response["elapsedMs"], allocatedBytes=response["allocatedBytes"])
        if method is not None:
            digest = hashlib.sha256()
            for key in ("X", "Z", "beta", "rhs"):
                digest.update(represented[key].tobytes())
            window_report["rowSha256"] = digest.hexdigest()
            for key in ("FirstSweep", "LastSweep", "FactorBuilds", "KrylovSteps", "InteriorNonzeros", "ExteriorPairs",
                        "InteriorWork", "evaluations"):
                if key in response:
                    window_report[key] = response[key]
        report.append(window_report)
        pressure_in, previous = pressure, represented

    result = dict(arm=arm or "archivedInterior", windows=report, rejection=trial["rejection"],
                  rejectedAt=trial["rejectedAt"], guardedSweeps=trial.get("guardedSweeps"),
                  evaluations=trial["evaluations"], originalCoarseWitness="UNVERIFIED")
    if method is None:
        need(trial["guardedSweeps"] == sum(len(w["frames"]) for w in report) and
             trial["staleRejections"] == trial["unobservedRejections"], "interior receipts")
        result.update(staleRejections=trial["staleRejections"], unobservedRejections=trial["unobservedRejections"])
    else:
        result["method"] = method
        for key in ("FactorBuilds", "KrylovSteps", "FullProducts", "GridSolves", "ProjectionProducts", "ExteriorPairs",
                    "InteriorNonzeros", "InteriorWork", "rejectedMs", "rejectedBytes"):
            if key in trial:
                result[key] = trial[key]
        result["timingScope"] = "managed solve and operator refresh integration, excluding callback validation and I/O"
        result["elapsedMs"] = sum(w["elapsedMs"] for w in report) + trial.get("rejectedMs", 0)
        result["allocatedBytes"] = sum(w["allocatedBytes"] for w in report) + trial.get("rejectedBytes", 0)
    for entry, errors in zip(report, compare(dict(data, windows=reference))):
        entry["reference"] = errors["nativeOut"]
    if wire is not None:
        result["engineSha256"] = hashlib.sha256(engine[0].read_bytes()).hexdigest()
        result["compiledChoke"] = "NOT RUN"
    if trial["rejection"] is None:
        need(trial["guardedSweeps"] == total_sweeps and (feedback or version == 7), "completed work count")
        if method is None:
            need(trial["staleRejections"] == version-1, "interior stale rejection count")
        else:
            need(trial["FinalEpoch"] == trial["FactorBuilds"] == version and
                 trial["KrylovSteps"] == sum(w["KrylovSteps"] for w in report) and
                 trial["ExteriorPairs"] == sum(w["ExteriorPairs"] for w in report) and
                 [w["ExteriorPairs"] for w in report] == ([3, 3, 3, 3, 3, 2, 0] if method == "local" else [0]*7) and
                 trial["evaluations"] == sum(w["evaluations"] for w in report), "comparison work metrics")
            coarse = [w["last"] for w in report for frame in w["frames"] if frame["coarse"]]
            skipped = [w["last"] for w in report for frame in w["frames"] if frame["CoarseSkippedEnergy"]]
            need(coarse == ([] if direct else [8, 16, 24]), "comparison coarse schedule")
            result["coarseAt"] = coarse
            result["coarseSkips"] = skipped
            if not direct:
                result["originalCoarseWitness"] = "FAIL" if skipped else "PASS"
        last_pressure, last_rows, probe = accepted[-1]
        end = residual(inputs[-1][0], last_rows, last_pressure, observations[-1]["flowOut"])
        result["terminalResidual"] = end
        result["terminalProbe"] = probe
        result["terminalResidualPass"] = end["rmsPa"] <= .30 and end["maxPa"] <= 5.5
        result["terminalProbePass"] = probe <= .02
        if method is not None:
            coarse_status = result["originalCoarseWitness"]
            numerical = result["terminalResidualPass"] and result["terminalProbePass"]
            result["originalProjectionScreens"] = False if not numerical or coarse_status == "FAIL" else (
                True if coarse_status == "PASS" else None)
        if method != "full":
            result["interiorCoarseRowCoverage"] = all(g["rows"] == g["interiorRows"]
                                                      for w in report if w["last"] in (8, 16, 24)
                                                      for g in w["projectedResidual"])
        if wire is not None:
            oracle = "--choke-oracle-resumed" if resumed else "--choke-oracle"
            checked = subprocess.run(["dotnet", str(dll), oracle, *engine], input=wire, capture_output=True)
            result["compiledChoke"] = "PASS" if checked.returncode == 0 else "FAIL"
            if checked.returncode:
                result["compiledChokeFailure"] = checked.stderr.decode(errors="replace").strip()
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--fixture', type=Path)
    parser.add_argument('--managed-result', type=Path)
    parser.add_argument('--feedback-output', type=Path)
    parser.add_argument('--immediate-pair', type=Path, help='Verify cold and post-choke Immediate feedback')
    parser.add_argument('--interior-epoch', type=Path, help='Compare archived, cold and post-Choke interior replays')
    parser.add_argument('--compare-local', type=Path, help='Compare full Immediate, direct interior and local Immediate')
    parser.add_argument('--compare-feedback', type=Path)
    parser.add_argument('--engine', type=Path, nargs=2, metavar=('AO_DLL','GAME_DIR'))
    parser.add_argument('--effects', action='store_true')
    parser.add_argument('--pcg', action='store_true')
    parser.add_argument('--transport-control',type=Path)
    args = parser.parse_args()
    if args.pcg and not args.compare_feedback:
        parser.error("--pcg requires --compare-feedback")
    if args.effects and not args.engine:
        parser.error("--effects requires --engine")
    if args.transport_control and not args.effects:
        parser.error("--transport-control requires --effects")
    if args.engine and not (args.compare_feedback or args.immediate_pair or args.interior_epoch or args.compare_local):
        parser.error("--engine requires --compare-feedback, --immediate-pair, --interior-epoch or --compare-local")
    if (args.interior_epoch or args.compare_local) and not args.engine:
        parser.error("--interior-epoch and --compare-local require --engine")
    if args.interior_epoch or args.compare_local:
        managed = Path(__file__).parents[1]/"B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll"
        if args.engine[0].samefile(managed):
            parser.error("--engine requires the AtmosphereOverhaul engine DLL, not the managed replay DLL")
    inputs = [] if (args.feedback_output or args.compare_feedback or args.immediate_pair or
                    args.interior_epoch or args.compare_local) else None
    data = archived_windows(args.archive, inputs)
    if args.interior_epoch:
        report = []
        for arm in (None, "interior", "resumedInterior"):
            report.append(epoch_trial(data, inputs, args.engine, arm))
            args.interior_epoch.write_text(json.dumps(report, allow_nan=False, indent=2), encoding="utf-8")
    if args.compare_local:
        report = []
        for arm in ("archived", "cold", "resumed"):
            for method in ("full", "direct", "local"):
                report.append(epoch_trial(data, inputs, args.engine, arm, method=method))
                args.compare_local.write_text(json.dumps(report, allow_nan=False, indent=2), encoding="utf-8")
    if args.interior_epoch or args.compare_local:
        need(not any(s.get("compiledChoke") == "FAIL" for opts in (args.interior_epoch, args.compare_local)
                     if opts for s in read(opts)), "compiled Choke cross-check failed")
    if args.immediate_pair:
        pair = [feedback(data,inputs,arm,engine=args.engine,effects=args.effects)
                for arm in ("balanced36Sor7","resumed36Sor7")]
        args.immediate_pair.write_text(json.dumps(pair,allow_nan=False,indent=2),encoding="utf-8")
        need(all(x["originalProjectionScreens"] for x in pair), "Immediate projection screens")
    if args.compare_feedback:
        report = compare_feedback(data,inputs,args.engine,args.effects,args.pcg)
        if args.transport_control:
            report["nativeControl"] = transport_control(args.transport_control,args.engine)
        args.compare_feedback.write_text(json.dumps(report,allow_nan=False,indent=2),encoding="utf-8")
    if args.feedback_output:
        args.feedback_output.write_text(json.dumps(feedback(data,inputs),allow_nan=False,indent=2),encoding="utf-8")
    if args.fixture:
        args.fixture.write_text(json.dumps(data, allow_nan=False, default=list), encoding='utf-8')
    result = read(args.managed_result) if args.managed_result else None
    args.output.write_text(json.dumps(compare(data, result), allow_nan=False, indent=2), encoding='utf-8')
