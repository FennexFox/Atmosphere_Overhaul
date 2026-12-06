"""R14-C passive impedance probe: evidence gate, not a physical PASS."""
import math


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def inspect_stiffness(launch, trace):
    errors, ratios = [], []
    divisor = launch.get('stiffnessDivisor')
    if type(divisor) is not int or not 1 <= divisor <= 1024:
        return ['invalid stiffness divisor'], None
    if (launch.get('fixture') not in ('B', 'B2') or launch.get('scenario', 'Default') != 'Default'
            or launch.get('jacobiSweeps') != 23 or launch.get('measure') != 1
            or launch.get('warmup') != 0 or launch.get('ductPressurePa') != 1
            or launch.get('lobePressureDifferencePa') != 1 or launch.get('fanSchedule') != '0:0'
            or launch.get('profile') != 'Off' or launch.get('matrixTrace') is not True):
        errors.append('invalid stiffness request context')
    if launch.get('fixture') == 'B' and any(launch.get(k) != v for k, v in
            dict(ventSchedule='0:0', doorSchedule='0:0', grilleSchedule='0:1', ductSchedule='0:1').items()):
        errors.append('stiffness topology schedule mismatch')
    mode = launch.get('solver')
    path = {'Legacy': 'Jacobi', 'CoupledCoarse': 'CoupledCoarseJacobi'}.get(mode)
    solves = trace['solveEnds']
    if (path is None or len(solves) != 1 or solves[0]['path'] != path
            or solves[0]['sweeps'] != 23 or solves[0]['solve'] != 1):
        errors.append('stiffness solve dispatch mismatch')
    if trace['errors'] != 0 or trace['assemblyMvid'].lower() != launch['assemblyMvid'].lower():
        errors.append('stiffness trace identity/error')
    records = trace['corrections']
    if [(r['solve'], r['sweep']) for r in records] != [(1, 8), (1, 16), (1, 23)]:
        errors.append('stiffness correction coverage')
    for r in records:
        if r.get('stiffnessDivisor') != divisor:
            errors.append('actual impedance divisor mismatch')
        if (r['skyPorts'] != 0 or r['nozzleCount'] != 0 or not r['fans']
                or any(f['command'] != 0 or f['spin'] != 0 for f in r['fans'])):
            errors.append('stiffness requires passive network')
        ports, matrix = r['ports'], r['Y']
        if not ports or len(matrix) != len(ports) or any(len(row) != len(ports) for row in matrix):
            errors.append('stiffness matrix shape'); continue
        components = [p['ductComponent'] for p in ports]
        if (r['ductComponents'] != 1 or any(type(c) is not int or c < 0 for c in components)
                or len(set(components)) != 1):
            errors.append('stiffness requires connected duct network')
        local = []
        for i, p in enumerate(ports):
            if p['open'] is not True or p['floor'] is not True:
                errors.append('stiffness port is not an open floor grille'); continue
            d, y = p['portDiagonal'], matrix[i][i]
            if not finite(d) or d <= 0 or not finite(y) or y < 0:
                errors.append('invalid stiffness coefficient'); continue
            ratio = y / d
            if not finite(ratio):
                errors.append('nonfinite stiffness ratio'); continue
            local.append(ratio)
        if not local or max(local) <= 0:
            errors.append('no positive measured stiffness')
        ratios.extend(local)
    return errors, max(ratios) if ratios else None
