"""Figures 1–4. The diagram is built separately from the controller specification."""
from collections import Counter
from .common import Art, pos, fmt, num, ROLES, SHAPES
from .records import TASK, ARMS, N, PERMIT, CONTRASTS, timing, stop, paths


def trajectory_plot(a, x0, x1, y0, y1, start, k, *, yticks=True, xticks=True):
    traces, history = paths()
    arm = 'S' if k == 'CB' else 'F'
    X = lambda t: pos(t, 0, 260, x0, x1)
    Y = lambda z: pos(z, -10, 30, y1, y0)
    a.group = f'rack-{start}-{k}'
    for j in [-10, 0, 10, 20, 30]:
        if j != -10:
            a.line(x0, Y(j), x1, Y(j), 'stroke' if j else 'rule', 0.8, z=1)
        if yticks:
            a.right(x0 - 5, Y(j), fmt(j, 0), size=8, c='muted')
    a.line(x0, y0, x0, y1, 'muted', 0.8)
    a.axis(x0, x1, y1, range(0, 251, 50), X, show=xticks)
    placed = 0
    for f in range(1, 9):
        records = traces[start, k, f]
        final = history[start, f][k]
        placed += final
        t0 = records[0]['step']
        xs = [X(v['step'] - t0) for v in records]
        ys = [Y(v['height_cm']) for v in records]
        a.trace(xs, ys, c=arm, lw=0.85, ls='-' if k == 'CB' else (0, (4, 1.7)), name=f'future-{f}')
        if final:
            a.marker(xs[-1], ys[-1], 'o', arm, 3.6, False, role=f'placement-{f}', lw=1.1)
        else:
            a.marker(xs[-1], ys[-1], 'x', arm, 4.1, lw=1.1, role=f'timeout-{f}')
    return placed


def trajectories(mono=False):
    a = Art('01', 225, mono=mono)
    for i, (x0, start) in enumerate([(32, 105), (271, 39)]):
        x1 = x0 + 207
        a.panel(x0, 8, 'ab'[i], 'Rack ' + str(start))
        a.right(x1, 8, 'Decision at step ' + str(paths()[0][start, 'CB', 1][0]['step']), size=8, c='muted')
        for j, k in enumerate(['CB', 'CF']):
            arm = 'S' if j == 0 else 'F'
            y = 37 + 93 * j
            z = trajectory_plot(a, x0, x1, y, y + 63, start, k, yticks=True, xticks=bool(j))
            a.line(x0, y - 11, x0 + 14, y - 11, arm, 1.5, '-' if not j else (0, (3, 1.4)))
            a.t(x0 + 18, y - 11, 'Hand back control' if not j else 'Allow more corrections', b=True, c=arm)
            a.right(x1, y - 11, f'{z}/8 placed', c=arm, b=True)
    a.center(7, 115, 'Change in bottle midpoint height (cm)', rot=90)
    a.center(253, 218, 'Simulation steps after the shared correction')
    return a


def pilot(mono=False):
    a = Art('02', 195, mono=mono)
    a.panel(5, 8, 'a', 'Starts by paired difference')
    a.panel(312, 8, 'b', 'Mean change and 95% CI')
    x0, x1 = (57, 290)
    X = lambda x: pos(x, -8.5, 8.5, x0, x1)
    U = lambda x: pos(x, -10, 40, 317, 478)
    for i, q in enumerate(TASK):
        a.group = TASK[q]
        mean, ci, byid = stop(q)
        counts = Counter(byid.values())
        y = 79 + 83 * i
        Y = lambda c: y - 3.05 * c
        a.t(5, Y(15), TASK[q].capitalize(), b=True)
        a.t(5, Y(15) + 12, '32 starts', size=8, c='muted')
        for level in [8, 16]:
            a.line(x0, Y(level), x1, Y(level), 'stroke', 0.8)
            a.right(x0 - 4, Y(level), str(level), size=8, c='muted')
        a.right(x0 - 4, y, '0', size=8, c='muted')
        a.axis(x0, x1, y, range(-8, 9, 2), X, show=bool(i), sign=True)
        for k, c in sorted(counts.items()):
            col = 'muted' if k == 0 else 'S' if k > 0 else 'F'
            a.box(X(k) - 4.15, Y(c), 8.3, y - Y(c), col, col, lw=0.82, tint=0.1 if k == 0 else 1, z=3, name=f'count-{k}')
            if k == 0:
                a.center(X(k), Y(16) - 7.4, str(c) + ' ties', b=True, c='muted', size=8)
        if q == 9:
            for k, number in [(-8, 39), (8, 105)]:
                x = X(k)
                dx = 1 if k < 0 else -1
                assert byid[number] == k
                a.path([(x, Y(1) - 2.5), (x, Y(1) - 13), (x + dx * 7, Y(1) - 13)], 'muted', 0.85)
                a.t(x + dx * 10, Y(1) - 13, 'Rack ' + str(number), size=8, align='left' if dx == 1 else 'right')
        for tick in [-10, 0, 10, 20, 30, 40]:
            a.line(U(tick),y-32,U(tick),y,'stroke'if tick else 'muted',.8 if tick else 1.05,
                   "-" if tick else (0,(2.4,2)))
        a.axis(U(-10), U(40), y, range(-10, 41, 10), U, show=bool(i), sign=True)
        a.interval(U(mean), U(ci[0]), U(ci[1]), y - 18, col='ink', shape='D', ms=4.9, lw=1.4)
        a.center(U(15), y - 44, f"{num(mean, 2)}  [{num(ci[0], 2).lstrip('+')}, {num(ci[1], 2).lstrip('+')}]", b=True)
    a.center(X(0), 187, 'Extra placements after handoff (out of 8)')
    a.center(U(15), 187, 'Difference (percentage points)')
    return a


def policy_label(a, x, y, k):
    a.t(x, y, k, c=k, b=True)
    name = {'B': 'Unaided', 'S': 'Stop after one', 'P': 'Pause once', 'T': 'Next only', 'F': 'Full recovery'}[k]
    a.t(x + 13, y, name)


def rate_axis(a, x0, x1, y0, y1):
    X = lambda z: pos(z, 39, 83, x0, x1)
    for tick in range(40, 81, 10):
        a.line(X(tick), y0, X(tick), y1, 'stroke', 0.8, z=1)
    a.axis(x0, x1, y1, range(40, 81, 10), X)
    return X


def rate_point(a, X, r, k, y, end):
    lo, hi = r['bounds']
    a.interval(X(r['rate']), X(lo), X(hi), y, col=k, shape=SHAPES[k], fill=ROLES[k]['filled'], ms=4.8, lw=1.35)
    a.right(end, y, num(r['rate']).lstrip('+') + '%', size=8.5, b=True, c=k)


def schedules(mono=False):
    a = Art('03', 171, mono=mono)
    a.panel(5, 8, 'a', 'Recovery allowed')
    a.panel(189, 8, 'b', 'Cabinet')
    a.panel(345, 8, 'c', 'Rack')
    xperm = [100, 132, 164]
    yrows = [45, 68, 91, 114, 137]
    for x, label in zip(xperm, ['First', 'Next', 'Later']):
        a.center(x, 26, label, size=8, c='muted')
    for i, q in enumerate(TASK):
        x0 = [189, 345][i]
        x1 = x0 + 102
        a.center((x0 + x1) / 2, 26, 'Success (%)', size=8, c='muted')
        a.right(x0 + 135, 8, f'n = {N[q]:,}', c='muted')
        X = rate_axis(a, x0, x1, 35, 150)
        for y, k in zip(yrows, ARMS):
            a.group = TASK[q] + '-' + k
            rate_point(a, X, timing(q)['rates'][k], k, y, x0 + 135)
    a.line(5, 56.5, 480, 56.5, 'stroke', 0.8, z=0)
    for y, k in zip(yrows, ARMS):
        a.group = 'schedule-' + k
        policy_label(a, 5, y, k)
        for stage, (x, permit) in enumerate(zip(xperm, PERMIT[k])):
            if permit:
                a.box(x - 3, y - 3, 6, 6, k, z=3, name=f'allowed-{stage}')
            else:
                a.line(x - 2.8, y, x + 2.8, y, 'muted', 1.1, z=3, name=f'unavailable-{stage}')
    a.box(6, 159, 5.5, 5.5, 'ink')
    a.t(15, 162, 'Allowed', size=8)
    a.line(60, 162, 65.5, 162, 'muted', 1.1)
    a.t(70, 162, 'Off', size=8)
    return a


def forest_scale(a, x0, x1, first, last, domain, ticks):
    X = lambda v: pos(v, *domain, x0, x1)
    for t in ticks:
        a.line(X(t),first,X(t),last,'stroke' if t else'muted',.8 if t else 1.1,
               '-' if t else (0,(2.3,1.8)),name='zero'if not t else 'grid')
    a.axis(x0, x1, last, ticks, X, sign=True)
    return X

LABELS = ['Stop vs full', 'Stop vs unaided', 'Pause vs full', 'Stop vs pause', 'Next only vs stop', 'Interaction']


def contrasts(mono=False):
    a = Art('04', 198, mono=mono)
    a.t(5, 8, 'Policy comparison', b=True, size=10)
    yrows = [40, 59, 96, 115, 134, 153]
    a.t(5, 23, 'Main contrasts', size=8, b=True, c='muted')
    a.t(5, 79, 'Timing contrasts', size=8, b=True, c='muted')
    a.line(5, 69, 480, 69, 'stroke', 0.85)
    for j, (y, k, label) in enumerate(zip(yrows, CONTRASTS, LABELS)):
        if j < 5:
            a.t(5, y, k.replace('-', ' − '), b=True)
        a.t(35 if j < 5 else 5, y, label, b=j == 5)
    for i, q in enumerate(TASK):
        a.group = TASK[q]
        x0 = [121, 307][i]
        x1 = x0 + 132
        a.panel(x0, 8, 'ab'[i], TASK[q].capitalize())
        a.right(x0 + 173, 8, f'n = {N[q]:,}', c='muted')
        a.t(x0, 23, 'Gated tests, pointwise 95% CI' if i == 0 else 'Descriptive, pointwise 95% CI', c='muted', size=8)
        a.t(x0, 79, 'Simultaneous 95% bounds', c='muted', size=8)
        X = forest_scale(a, x0, x1, 86, 165, (-20, 30), range(-20, 31, 10))
        for tick in range(-20, 31, 10):
            a.line(X(tick),32,X(tick),65,"stroke" if tick else"muted",.8 if tick else 1.1,
                   '-' if tick else (0,(2.3,1.8)),name='zero'if not tick else 'grid')
        for j, (y, k) in enumerate(zip(yrows, CONTRASTS)):
            e = timing(q)['effects'][k]
            lo, hi = e['bounds']
            v = e['mean']
            col = 'ink' if j < 2 else 'muted'
            a.interval(X(v), X(lo), X(hi), y, col=col, shape='D' if j < 2 else 'o', fill=j < 2, ms=4.0 if j < 2 else 4.3)
            a.right(x0 + 173, y, num(v, 2), b=True, c=col)
    a.center(279, 190, 'Paired difference in success (percentage points)')
    return a
