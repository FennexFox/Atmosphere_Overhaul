"""Independent R14 dispatch, fixed-budget and full trace schedule checks."""
from collections import defaultdict
from inspect_matrix_trace import validate_envelope


def inspect_jacobi(run, launch, trace, evidence):
    errors = []
    def check(condition, message):
        if not condition:
            errors.append(message)
    sweeps = launch['jacobiSweeps']
    n = launch['measure']
    mode = launch['solver']
    if type(sweeps) is not int or not 1 <= sweeps <= 64 or sweeps % 8 == 0:
        return ['invalid Jacobi sweep request']
    schedule = list(range(8, sweeps, 8)) + [sweeps]
    check(type(n) is int and 1 <= n <= 40 and n * len(schedule) <= 120, 'Jacobi trace capacity')
    check(mode in ('Legacy', 'CoupledCoarse') and launch['profile'] == 'Off'
          and launch.get('scenario', 'Default') == 'Default' and launch.get('matrixTrace') is True, 'Jacobi request context')
    check(run['pressureIterations'] == sweeps and run.get('jacobiConfigured') is True, 'Jacobi runtime settings')
    try:
        validate_envelope(trace, launch['assemblyMvid'])
    except (ValueError, KeyError, TypeError, AttributeError) as ex:
        errors.append('Jacobi trace envelope: ' + str(ex))
        return errors
    path = 'Jacobi' if mode == 'Legacy' else 'CoupledCoarseJacobi'
    solves = trace['solveEnds']
    check([s['solve'] for s in solves] == list(range(1, n + 1)), 'Jacobi trace solve coverage')
    check(all(s['sweeps'] == sweeps and s['path'] == path for s in solves), 'Jacobi trace dispatch/sweeps')
    if mode == 'CoupledCoarse':
        observed = defaultdict(list)
        for c in trace['corrections']:
            check(c['kind'] == 'coupled_coarse', 'Jacobi correction kind')
            observed[c['solve']].append(c['sweep'])
        check(set(observed) == set(range(1, n + 1)) and all(observed[i] == schedule for i in range(1, n + 1)),
              'Jacobi coarse schedule (including final partial sweep)')
        check(all(s['localSolver'] == 'Jacobi' and s['sweeps'] == sweeps for s in evidence['samples']), 'Jacobi evidence dispatch/sweeps')
    else:
        check(all(s['path'] == 'Jacobi' and s['sweeps'] == sweeps for s in evidence['samples']), 'Legacy Jacobi evidence dispatch/sweeps')
    return errors
