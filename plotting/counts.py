"""Descriptive companion to the paired timing contrasts."""
from collections import Counter
from .common import Art, pos, num
from .records import rows, timing


def accounting(mono=False):
    """New descriptive decomposition of the already measured cabinet pairs."""
    a = Art('S8', 221, mono=mono)
    observed = [r for r in rows('timing') if r['task'] == 2]
    patterns = Counter((tuple((r['success_' + k] for k in 'FPS')) for r in observed))
    patterns_order = ['111', '000', '001', '011', '100', '110', '010', '101']
    assert len(patterns) == len(patterns_order) == 8 and sum(patterns.values()) == 1280
    a.panel(5, 8, 'a', 'Cabinet outcomes')
    a.panel(236, 8, 'b', 'Placements gained and lost')
    a.t(5, 27, 'Pattern', size=8, c='muted')
    a.right(197, 27, 'Starts', size=8, c='muted')
    yrow = [47, 64, 85, 102, 123, 140, 161, 178]
    for k, x in zip('FPS', [66, 98, 130]):
        a.center(x, 27, k, b=True, c=k)
    for j, (txt, pos_) in enumerate(zip(['All agree', 'S wins', 'F wins', 'P differs'], [47, 85, 123, 161])):
        a.t(5, pos_ + 8.5, txt, size=8, c='muted')
        if j:
            a.line(5, pos_ - 10.5, 198, pos_ - 10.5, 'stroke', 0.8)
    for y, pat in zip(yrow, patterns_order):
        p = tuple(map(int, pat))
        a.group = 'outcomes-' + pat
        for k, x, b in zip('FPS', [66, 98, 130], p):
            a.marker(x, y, 'o', k, 5.4, fill=bool(b), lw=1)
        a.right(196, y, str(patterns[p]), b=True)
    a.group = 'outcome-key'
    a.line(5, 190, 198, 190, 'rule', 0.85)
    a.marker(9, 205, 'o', 'ink', 4.9)
    a.t(16, 205, 'Placed', size=8)
    a.marker(68, 205, 'o', 'ink', 4.9, False)
    a.t(75, 205, 'Timed out', size=8)
    a.right(197, 205, f'{sum(patterns.values()):,}', b=True)
    a.line(216, 23, 216, 209, 'stroke', 1.0)
    effects = timing(2)['effects']
    x0, x1 = (300, 444)
    X = lambda n: pos(n, 0, 113, x0, x1)
    for t in [0, 50, 100]:
        a.line(X(t), 35, X(t), 172, 'stroke', 0.8)
    a.t(236, 27, 'Contrast', size=8, c='muted')
    a.right(480, 27, 'Net', size=8, c='muted')
    a.center((x0 + x1) / 2, 27, 'Changed outcomes', size=8, c='muted')
    for i, (name, y) in enumerate(zip(['P-F', 'S-P', 'S-F'], [51, 98, 145])):
        a.group = 'contrast-' + name
        row = effects[name]
        assert all((sum((v for p, v in patterns.items() if p['FPS'.index(name[0])] - p['FPS'.index(name[-1])] == sign)) == row[tag] for sign, tag in [(1, 'gain'), (-1, 'loss')]))
        a.t(236, y + 7, name.replace('-', ' − '), b=True)
        a.right(480, y + 7, num(row['net'], 0), b=True)
        for offset, tag, txt in [(0, 'gain', 'Gain'), (14, 'loss', 'Loss')]:
            v = row[tag]
            a.right(x0 - 6, y + offset, txt, c='muted', size=8)
            a.box(x0, y + offset - 3, X(v) - x0, 6, 'ink' if not offset else 'canvas', 'ink' if offset else None, lw=0.9, z=3)
            a.t(X(v) + 4, y + offset, str(v), size=8)
    a.axis(x0, x1, 172, [0, 50, 100], X)
    assert effects['P-F']['net'] + effects['S-P']['net'] == effects['S-F']['net']
    a.center(358, 205, 'Full (F), pause (P), stop (S) on the same starts', size=8, c='muted')
    return a
