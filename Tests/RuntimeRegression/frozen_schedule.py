"""Restricted opt-in schedule; never infer an experiment from observed sweeps."""


def post_smooth(data):
    flag = data.get('frozenPostSmooth', False)
    if type(flag) is not bool:
        raise ValueError('invalid frozenPostSmooth flag')
    return flag


def terminal_projection(data):
    flag = data.get('frozenTerminalProjection', False)
    if type(flag) is not bool or (flag and not post_smooth(data)):
        raise ValueError('invalid frozenTerminalProjection flag')
    return flag


def correction_schedule(n, post=False):
    if type(n) is not int or not 1 <= n <= 64 or type(post) is not bool:
        raise ValueError('invalid sweep budget')
    if post:
        if n != 24:
            raise ValueError('post-smoothing requires SOR24')
        return [4, 12, 20]
    return list(range(8, n, 8)) + [n]


def snapshot_schedule(n, post=False, terminal=False):
    if type(terminal) is not bool or (terminal and not post):
        raise ValueError('terminal projection requires post-smoothing')
    schedule = [('initial', 0)] + [(s, k) for k in correction_schedule(n, post) for s in ('before', 'after')]
    if post:
        schedule.append(('postSmooth', n))
    if terminal:
        schedule.append(('terminal', n))
    return schedule + [('final', n)]


def bind_request(data, launch):
    post = post_smooth(launch)
    if terminal_projection(data) != terminal_projection(launch):
        raise ValueError('frozen terminal request/evidence mismatch')
    if post != post_smooth(data):
        raise ValueError('frozen post-smoothing request/evidence mismatch')
    if post and not (launch.get('frozenPressure') is True and launch.get('frozenCoupled') is True
                     and launch.get('atmosphericCorrection') is True and launch.get('solver') == 'CoupledCoarse'
                     and data.get('path') == 'CoupledCoarseSor' and data.get('sweeps') == 24):
        raise ValueError('unsupported frozen post-smoothing request')
    return post
