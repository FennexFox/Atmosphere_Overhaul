"""Compare a predeclared three-arm frozen schedule experiment, not a production gate."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
from audit_schedule_native import audit_native_pair, verify_export
from compare_atmospheric_roundoff import compare_rows
from frozen_schedule import post_smooth, terminal_projection
from inspect_frozen_pressure import load, require


def audit(root):
    files = verify_export(root)
    manifest = load(root/'manifest.json')
    groups = {}
    for entry in manifest['runs']:
        run = root/entry['runId']
        launch = load(run/'launcher.json')
        require(not terminal_projection(launch), 'terminal arm not supported in 08g audit')
        pressure = launch['lobePressureDifferencePa']
        require(pressure in (50, 200, 400, 800) and launch['ductPressurePa'] == 200, 'unexpected pressure')
        arm = ('post' if post_smooth(launch) else 'baseline') if launch['solver']=='CoupledCoarse' else 'legacy'
        require(launch['solver'] in ('Legacy','CoupledCoarse') and not (arm=='legacy' and post_smooth(launch)), 'unexpected solver')
        arms = groups.setdefault(pressure,{})
        require(arm not in arms, 'duplicate arm')
        arms[arm] = run
    require(set(groups)=={50,200,400,800}, 'missing or unexpected pressure group')
    results=[]
    for pressure, arms in sorted(groups.items()):
        require(set(arms)=={'legacy','baseline','post'}, 'missing arm')
        legacy, baseline, post = (arms[k] for k in ('legacy','baseline','post'))
        old = audit_native_pair(legacy,baseline)
        new = audit_native_pair(legacy,post)
        a,b = (load(p/'result'/'frozen-pressure.json') for p in (baseline,post))
        direct = compare_rows(a['before'],a['after'],b['after'],a['width'],a['toSolver'])
        require(Fraction(direct['exactEnergyGap'])==Fraction(new['exactEnergyGap'])-Fraction(old['exactEnergyGap']), 'energy gap identity')
        results.append(dict(pressurePa=pressure, baselineVsLegacy=old, postVsLegacy=new,
                            postVsBaseline=direct, strictLegacyNonRegression=Fraction(new['exactEnergyGap'])<=0))
    return dict(filesVerified=files, results=results, allStrictLegacyNonRegression=all(r['strictLegacyNonRegression'] for r in results))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    result=audit(a.root)
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result['allStrictLegacyNonRegression'] else 1)
