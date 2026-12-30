"""Timing and intervention diagram. All glyphs drawn from primitives.
The rectangular tokens are command indices, not observed action magnitudes or a third-party illustration.
"""
import math
from .common import Art
from .records import PERMIT


def wire(a, pts, p, q, meaning, *, tone='ink', back=False, head=3.8):
    a.arrow(pts, origin=p, target=q, label=meaning, c=tone, ls=(0, (3, 2)) if back else '-', lw=1.0, head=head)


def plan(a, x, y, *, w=5.25, h=12, split=False, method='ink', count=10):
    # The fill shows executed indices only when split is true.
    for i in range(count):
        fill = split and i < 5
        a.box(x+w*i,y-h/2,w-1.5,h,method if fill else 'canvas',method if (fill or not split) else 'rule',
              lw=.82,z=4,name=f'command-{i+1}')


def views(a, x, y):
    # Abstract two-view pictogram, always vector. It is intentionally not an experimental frame.
    a.box(x + 6, y - 4, 27, 17, 'canvas', 'muted', lw=0.85, r=1, z=2)
    a.box(x, y, 27, 17, 'canvas', 'ink', lw=1, r=1, z=3)
    a.path([(x+4,y+12),(x+4,y+8),(x+6,y+6),(x+6,y+3),(x+8.5,y+3),
            (x+8.5,y+6),(x+10.5,y+8),(x+10.5,y+12),(x+4,y+12)],'ink',.85,z=4,name='schematic-bottle')
    a.path([(x + 15, y + 14), (x + 15, y + 9), (x + 23, y + 9), (x + 23, y + 14)], 'muted', 1, z=4, name='schematic-cabinet')
    a.line(x + 2, y + 14, x + 25, y + 14, 'muted', 0.83, z=4)
    a.path([(x + 14, y + 3), (x + 14, y + 6), (x + 18, y + 6), (x + 18, y + 3)], 'ink', 1, z=4, name='gripper')
    a.line(x + 16, y, x + 16, y + 3, 'ink', 1, z=4)


def gate(a, x, y):
    a.poly([(x-11,y-9),(x,y-9),(x+5,y-7.75),(x+9,y-4.5),(x+10,y),
            (x+9,y+4.5),(x+5,y+7.75),(x,y+9),(x-11,y+9)],'canvas','ink',lw=1.08,name='alarm-and-permission')
    a.center(x - 1.7, y, '&', b=True, size=10)


def switch(a, x, y):
    # Two inputs and one output at the selection point.
    a.marker(x - 4, y, 'o', 'ink', 1.65, False, lw=0.85, z=6)
    a.marker(x, y + 4, 'o', 'ink', 1.65, False, lw=0.85, z=6)
    a.marker(x + 4, y, 'o', 'ink', 1.65, True, lw=0.85, z=6)
    a.line(x + 3.5, y, x - 2.5, y - 2, 'ink', 1.0, z=5, name='select')


def junction(a, x, y):
    a.marker(x, y, 'o', 'ink', 2.45, True, lw=0.85, role='junction')


def _controller(a, letter='a'):

    a.group = 'controller'
    a.panel(5, 8, letter, 'One query of the frozen controller')
    a.right(480, 8, 'Fit on 512 episodes and 6,144 branches', size=8, c='muted')
    # The upper lane can always supply the nominal plan.
    views(a, 20, 31)
    a.center(36, 58, 'Two RGB views', size=8)
    a.center(36, 69, 'Task + noise', size=8, c='muted')
    wire(a, [(59, 38), (82, 38)], 'camera-prompt-noise', 'actor', 'Image pair, instruction and fixed query noise')
    a.box(82, 24, 69, 28, 'neutral', 'muted', tint=0.055, lw=0.9, r=1.2)
    a.center(116.5, 33, 'π0.5 policy', b=True)
    a.center(116.5, 44, 'MLX port', c='muted', size=8)
    wire(a, [(151, 38), (178, 38)], 'actor', 'nominal', 'Clipped nominal commands')
    plan(a, 182, 38, w=6, h=12)
    a.center(211, 22, 'Nominal plan', b=True)
    a.center(211, 56, '≤10 steps × 7 values', size=8, c='muted')
    wire(a, [(245, 38), (364, 38)], 'nominal', 'selector', 'Keep nominal commands unless a replacement qualifies')
    a.center(313, 28, 'Keep by default', size=8, c='muted')
    a.poly([(364, 38), (376, 26), (388, 38), (376, 50)], 'canvas', 'ink', lw=1.05, name='selector')
    switch(a, 376, 38)
    wire(a, [(388, 38), (415, 38)], 'selector', 'simulator', 'Use the first five commands or stop at the endpoint')
    plan(a, 419, 38, w=6, h=12, split=True)
    a.center(442, 22, 'Execute ≤5 steps', b=True)
    a.center(448, 56, 'Observe again', size=8, c='muted')
    # State history enters both the current alarm and the dynamics model.
    a.group = 'recovery'
    a.center(37, 91, 'Views + state', b=True)
    a.center(37, 104, '128 + 128 + 8', size=8, c='muted')
    X = 8
    for length in [128, 128, 8]:
        width = length * 58 / 264
        a.box(X, 78, width - 1, 5, 'muted', z=3, name='feature-block')
        X += width
    wire(a, [(72, 90), (92, 90)], 'features', 'monitor', 'Visual and robot features, with time')
    a.center(129, 78, 'Critic alarm', b=True)
    # Five member estimates are combined by a mean.
    for i in range(5):
        a.marker(97, 86.5 + 3.65 * i, 'o', 'muted', 1.6, False, lw=0.82)
        a.line(99.4, 86.5 + 3.65 * i, 108, 94, 'muted', 0.8)
    a.center(114, 94, 'μ', size=10, b=True)
    a.center(129, 94, '>', b=True, size=10)
    xs = range(121)
    a.trace([142 + t * 0.155 for t in xs], [101 - 14 / (1 + math.exp((t - 60) / 10)) for t in xs], c='ink', lw=1.2, name='alarm-threshold')
    a.center(129, 113, 'Mean over ≤3 frames', size=8, c='muted')
    wire(a, [(166, 92), (190, 92)], 'monitor', 'and', 'Mean measured cost exceeds the time-dependent alarm threshold')
    gate(a, 201, 96)
    a.center(202, 126, 'Permission', b=True)
    wire(a, [(201, 119), (201, 105)], 'permission', 'and', 'Schedule permits intervention at this query')
    wire(a, [(211, 96), (251, 96)], 'and', 'search', 'Search is eligible at this alarm')
    a.box(251, 71, 102, 48, 'neutral', 'muted', lw=0.9, r=1.2, tint=0.05)
    a.center(302, 81, 'Search arm motions', b=True)
    a.center(302, 93, 'CEM   5 × 256 plans', size=8)
    a.center(302, 106, 'Dynamics + same critic', size=8, c='muted')
    junction(a, 265, 38)
    wire(a, [(265, 38), (265, 71)], 'nominal', 'search', 'Perturb six arm coordinates, retain the nominal gripper')
    junction(a, 80, 90)
    wire(a, [(80, 90), (80, 137), (280, 137), (280, 119)], 'features', 'search', 'Current and previous features with prior action history', tone='muted')
    a.t(84, 127, 'State and action history', size=8, c='muted')
    wire(a, [(353, 96), (376, 96), (376, 50)], 'search', 'selector', 'A lower mean predicted cost and a changed prefix are required')
    a.t(386, 76, 'Replace only', b=True)
    a.t(386, 88, 'if cost falls and the', size=8)
    a.t(386, 99, 'arm prefix changes', size=8)


def architecture(mono=False):
    a = Art('M1', 312, mono=mono)
    a.group = 'query-branches'
    a.panel(5, 8, 'a', 'Two permissions after the first correction')
    a.right(480, 8, 'One query every five steps', size=8, c='muted')
    a.center(47, 31, 'Correction', b=True)
    a.center(47, 43, 'Step t', size=8, c='muted')
    a.center(194, 31, 'Next query', b=True)
    a.center(194, 43, 't + 5', size=8, c='muted')
    a.center(310, 31, 'Later queries', b=True)
    a.center(310, 43, 'From t + 10', size=8, c='muted')
    plan(a, 13, 94, w=7.1, split=True)
    a.center(47, 111, 'Shared prefix', size=8)
    a.line(87, 94, 112, 94, 'ink', 1.1)
    a.line(112, 68, 112, 120, 'ink', 1.1)
    for i, k in enumerate([0, 1]):
        y = [68, 120][i]
        wire(a, [(112, y), (155, y)], 'shared-first', 'next-' + str(k), 'Next query ' + ('allowed' if k else 'blocked'))
        a.box(155, y - 10, 78, 20, 'canvas', 'muted', lw=1.0, r=1.4)
        a.center(194, y, ['Off', 'Allowed'][i], b=True)
        a.line(233, y, 250, y, 'ink', 1.1)
        a.line(250, y - 12, 250, y + 12, 'ink', 1.05)
        for j in (0, 1):
            y1 = y + [-12, 12][j]
            arm = next((m for m, v in PERMIT.items() if v == (1, i, j)))
            wire(a, [(250, y1), (286, y1)], 'next-' + str(k), 'later-' + arm, 'Later permission ' + str(j))
            a.center(310, y1, 'Allowed' if j else 'Off', b=bool(j), c='ink' if j else 'muted')
            wire(a, [(334, y1), (371, y1)], 'later-' + arm, arm, 'Policy defined by this pair of permissions', tone=arm)
            a.method(379, y1, arm, 5.2)
            a.t(389, y1, arm, b=True, c=arm, size=10)
            a.t(403, y1, dict(S='Stop after one', T='Next only', P='Pause once', F='Full recovery')[arm], c=arm, b=True)
    a.method(9, 149, 'B', 5.1)
    a.t(20, 149, 'B   Unaided throughout', b=True, c='B')
    a.right(480, 149, 'Permission enables a search only when the alarm fires.', size=8, c='muted')
    a.line(5, 162, 480, 162, 'stroke', 0.92)
    # Reuse the identical controller below the timing intervention.
    a.offset_y = 166
    _controller(a, letter='b')
    return a
