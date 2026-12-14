"""Compare the B10-0079 nominal Immediate R10 run to its paced controls."""
import argparse
import json
from pathlib import Path
from zipfile import Path as ZipPath, ZipFile

from audit_b10_general_convergence import file_sha
from audit_b10_nominal_regional import ARCHIVE_SHA
from inspect_b07b_accounting import inspect as control_accounting, need
from inspect_b07b_pacing import inspect as paced
from inspect_b10_cycle_fault import obj
from inspect_b10_immediate_r01 import inspect as immediate
from inspect_b10_matched_r10 import candidate_clock, compare_inputs, compare_trajectory, physical

CONTROL_RUNS = {
    'Legacy': 'runs/20261209_163820_332_158487b7cc534185a19e8e8e2020a94a',
    'CoupledCoarse': 'runs/20261209_163908_709_c2a673dbf4e04fc6acfc87a4b30e73ea',
}
IMMEDIATE_SHA = '68c8dfbce289cb47ced5abfbc1cd11fb29f59ed15d7818e3d1e7a2995aa4fbc6'
IMMEDIATE_MVID = '0278df06-3914-40e4-bf84-27427fcda485'


def audit(root, archive):
    need(file_sha(archive) == ARCHIVE_SHA, 'paced archive identity')
    launch = obj(root/'launcher.json')
    need(launch['assemblySha256'].lower() == IMMEDIATE_SHA
         and launch['assemblyMvid'].lower() == IMMEDIATE_MVID, 'B10-0079 assembly identity')
    report = immediate(root, matched=True)
    need(report['ductPressurePa'] == 200 and report['screens']['referenceWithinGate']
         and report['screens']['regionalWithinGate'], 'nominal Immediate reference')
    candidate = candidate_clock(root/'result')
    controls = {}
    with ZipFile(archive) as z:
        for name, run in CONTROL_RUNS.items():
            control = ZipPath(z, run + '/')
            cfg = obj(control/'launcher.json')
            need(cfg['solver'] == obj(control/'result'/'run.json')['solver'] == name,
                 'control solver identity')
            match = ('fixture', 'geometryVersion', 'baseSaveSha256', 'gameVersion', 'scenario',
                     'ductPressurePa', 'lobePressureDifferencePa', 'warmup', 'measure', 'profile')
            need(all(cfg[key] == launch[key] for key in match), 'control launch identity')
            clock = paced(control)
            differences = compare_trajectory(clock, candidate)
            fields = ('dt', 'ambientTempC', 'ambientHumidity', 'ambientWindX', 'ambientWindZ')
            launch_differences = {}
            for cycle, (before, after) in enumerate(zip(clock['observedLaunchSettings'],
                                                       candidate['observedLaunchSettings'], strict=True), 1):
                changed = {field: new - old for field, old, new in zip(fields, before, after, strict=True)
                           if new != old}
                if changed:
                    launch_differences[cycle] = changed
            sources = compare_inputs(control_accounting(control, clock), report['selected'])
            need(not sources['firstSourceDifferences'] and not sources['useDifferences'],
                 'unmatched first source or applied settings')
            controls[name] = dict(run=run, physical=physical(clock), sourceComparison=sources,
                                  observedLaunchDifferences=launch_differences,
                                  trajectoryDifferences=differences)
    return dict(archive=archive.name, archiveSha256=ARCHIVE_SHA, immediateRun=root.name,
                immediateRevision=report['revision'],
                immediateAssemblySha256=IMMEDIATE_SHA, immediateAssemblyMvid=IMMEDIATE_MVID,
                matchedProducerTicks=candidate['producerTicks'], synchronizedCycles=len(candidate['syncTicks']),
                immediatePhysical=physical(candidate), controls=controls)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.root, args.archive), indent=2, allow_nan=False))
