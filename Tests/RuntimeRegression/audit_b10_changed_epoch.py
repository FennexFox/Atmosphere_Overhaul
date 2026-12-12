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
            endpoints.append(p.astype(float)*header["pa"])
            return dict(stationary=True, history=history, faces=face_probe(inputs,state,p))
        state = after
    return dict(stationary=False, history=history)


def feedback(data, inputs, arm="balanced36Sor7", endpoints=None, engine=None):
    """Return the candidate pressure to the verified binary32 choke law."""
    dll = Path(__file__).parents[1]/"B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll"
    windows = []
    state = inputs[0][1]
    if engine:
        h, _, x, z, t = inputs[0]
        wire = bytearray(struct.pack("<iii6f", h["width"], h["height"], h["encStamp"],
                                    *(h[k] for k in ("ambient","discharge","h","dt","toPa","k"))))
        for v in (h["mask"], h["roof"], h["bx"], h["bz"], h["bs"], state["rhs"], x, z, t):
            wire.extend(v.tobytes())
        wire.extend(np.asarray(h["enc"], dtype="<i4").tobytes())
        wire.extend(h["holes"])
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
                windows.append(dict(pressureOut=p,pressureIn=windows[-1]["pressureOut"] if i else data["windows"][0]["pressureIn"],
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
    if not trial["rejection"]:
        need(len(windows)==len(trial["windows"])==7,"feedback coverage")
        if engine:
            subprocess.run(["dotnet", str(dll), "--choke-oracle", *engine], input=wire, check=True)
            result["engineSha256"] = hashlib.sha256(engine[0].read_bytes()).hexdigest()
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
            "control":(0,24), "balanced36Sor7":(36,7), "predict36Sor10":(36,10)}[arm], "work count")
        result["reference"] = [entry["nativeOut"] for entry in compare(dict(data,windows=windows))]
        if endpoints is not None:
            result["firstFaces"] = face_probe(inputs,inputs[0][1],windows[0]["pressureOut"])
            result["terminalFaces"] = face_probe(inputs,state,p)
            result["directContinuation"] = direct_path(data, inputs, state, endpoints)
    return result


def compare_feedback(data, inputs, engine=None):
    # Test each branch against the independent solution of its own rows.
    # Reset to the original pre-choke state for every arm.
    endpoints = []
    initial = direct_path(data, inputs, inputs[0][1], endpoints)
    results = [feedback(data,inputs,arm,endpoints,engine) for arm in ("control","balanced36Sor7","predict36Sor10")]
    if len(endpoints) == 4:
        for p, result in zip(endpoints[1:], results):
            delta = np.abs(p-endpoints[0])
            result["stationaryVsCold"] = dict(maxPa=float(delta.max()), cell=int(delta.argmax()),
                                              differentCells=int(np.count_nonzero(delta)))
    return dict(initialDirect=initial, arms=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--fixture', type=Path)
    parser.add_argument('--managed-result', type=Path)
    parser.add_argument('--feedback-output', type=Path)
    parser.add_argument('--compare-feedback', type=Path)
    parser.add_argument('--engine', type=Path, nargs=2, metavar=('AO_DLL','GAME_DIR'))
    args = parser.parse_args()
    if args.engine and not args.compare_feedback:
        parser.error("--engine requires --compare-feedback")
    inputs = [] if args.feedback_output or args.compare_feedback else None
    data = archived_windows(args.archive, inputs)
    if args.compare_feedback:
        args.compare_feedback.write_text(json.dumps(compare_feedback(data,inputs,args.engine),allow_nan=False,indent=2),encoding="utf-8")
    if args.feedback_output:
        args.feedback_output.write_text(json.dumps(feedback(data,inputs),allow_nan=False,indent=2),encoding="utf-8")
    if args.fixture:
        args.fixture.write_text(json.dumps(data, allow_nan=False, default=list), encoding='utf-8')
    result = read(args.managed_result) if args.managed_result else None
    args.output.write_text(json.dumps(compare(data, result), allow_nan=False, indent=2), encoding='utf-8')
