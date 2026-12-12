"""Export verified B06 windows and independently solve each represented matrix."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile
import subprocess
from array import array
from inspect_b03b_observation import replay, residual, mismatch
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


def feedback(data, inputs):
    """Return the candidate pressure to the verified binary32 choke law."""
    dll = Path(__file__).parents[1]/"B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll"
    windows = []
    state = inputs[0][1]
    with tempfile.TemporaryDirectory() as tmp:
        fixture, output = Path(tmp)/"fixture.json", Path(tmp)/"trial.json"
        fixture.write_text(json.dumps(data,allow_nan=False,default=list),encoding="utf-8")
        with subprocess.Popen(["dotnet",str(dll),"--feedback-epoch",str(fixture),str(output)],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as process:
            for i, (header, _, vx, vz, temp) in enumerate(inputs):
                line = process.stdout.readline()
                if not line:
                    break
                p = array("f",json.loads(line))
                need(len(p)==header["n"] and mismatch(header,state)==0,"feedback input")
                after, change, _ = replay(header,state,p,vx,vz,temp)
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
    result = dict(rejection=trial["rejection"],built=trial["built"],stale=trial["staleRejections"],
                  changes=[w["change"] for w in windows],coarseAt=trial["coarseAt"])
    result["coarseSkips"] = [w["last"] for w in trial["windows"] if w["coarseSkipped"]]
    if not trial["rejection"]:
        need(len(windows)==len(trial["windows"])==7,"feedback coverage")
        for w, response in zip(windows,trial["windows"]):
            w["epoch"] = response["epoch"]
            need(w["pressureOut"]==array("f",response["pressureOut"]),"feedback accepted pressure")
        result["terminalResidual"] = residual(header,state,p,trial["windows"][-1]["flowOut"])
        result["originalProjectionScreens"] = (result["terminalResidual"]["rmsPa"] <= .30
                                               and result["terminalResidual"]["maxPa"] <= 5.5
                                               and windows[-1]["change"] <= .02 and not result["coarseSkips"])
        result["epochs"] = [w["epoch"] for w in windows]
        result["reference"] = [entry["nativeOut"] for entry in compare(dict(data,windows=windows))]
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--fixture', type=Path)
    parser.add_argument('--managed-result', type=Path)
    parser.add_argument('--feedback-output', type=Path)
    args = parser.parse_args()
    inputs = [] if args.feedback_output else None
    data = archived_windows(args.archive, inputs)
    if args.feedback_output:
        args.feedback_output.write_text(json.dumps(feedback(data,inputs),allow_nan=False,indent=2),encoding="utf-8")
    if args.fixture:
        args.fixture.write_text(json.dumps(data, allow_nan=False, default=list), encoding='utf-8')
    result = read(args.managed_result) if args.managed_result else None
    args.output.write_text(json.dumps(compare(data, result), allow_nan=False, indent=2), encoding='utf-8')
