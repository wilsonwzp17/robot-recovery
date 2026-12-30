"""Shared paper drawing primitives. Coordinates are PostScript points, with y increasing downward."""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
from pathlib import Path
from itertools import combinations

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon
from matplotlib.colors import to_rgb, to_hex
import numpy as np
from PIL import Image, ImageChops
from lxml import etree as XML

ROOT = Path(__file__).resolve().parent
W = 486.0  # ICML text width, 6.75 in
SC = 234.0  # ICML column, 3.25 in
DPI = 600
sha = lambda data: hashlib.sha256(data).hexdigest()
PALSHA = sha((ROOT / 'paper-palette.yaml').read_bytes())
PAL = json.loads((ROOT / 'paper-palette.yaml').read_bytes())
CONTRACT = json.loads((ROOT / 'figures.json').read_bytes())
assert PAL['status'] == 'frozen' and PALSHA == 'c8b2e06efe62d91b9e22557688a8a172df0cdfa99974ac62d975f405295cdecc'
BASE = PAL['semantic']
ROLES = PAL['policy']
FONT = 'Arial'
NEUTRAL = 'neutral'
PAPER = 'canvas'
INK = 'ink'
CODES = dict(B='neutral', S='accent', F='secondary', P='pause', T='next', CB='accent', CF='secondary')
SHAPES = {k: v['marker'] for k, v in ROLES.items()}


def use_font():
    global FONT
    # Original masters were produced with Arial. Liberation Sans is a metric-compatible fallback.
    candidates = [os.environ['RR_FIGURE_FONT']] if os.environ.get('RR_FIGURE_FONT') else ['Arial', 'Liberation Sans']
    for candidate in candidates:
        try:
            for weight in ('normal', 'bold'):
                fm.findfont(fm.FontProperties(family=candidate, weight=weight), fallback_to_default=False)
            FONT = candidate
            return
        except ValueError:
            pass
    raise RuntimeError('Install Arial or set RR_FIGURE_FONT to a compatible sans-serif and review the output.')
use_font()


def save_preview(image, path):
    """Preserve an identical RGB preview across PNG encoders, after rendering afresh."""
    if path.is_file():
        try:
            with Image.open(path, formats=("PNG",)) as stored:
                stored.verify()
            with Image.open(path, formats=("PNG",)) as stored:
                if (stored.mode == image.mode == "RGB" and stored.size == image.size
                        and stored.n_frames == 1):
                    stored.load()
                    dpi = stored.info.get("dpi", ())
                    if (set(stored.info) == {"dpi"} and len(dpi) == 2
                            and all(abs(x - DPI) < 0.013 for x in dpi)
                            and ImageChops.difference(image, stored).getbbox() is None):
                        return
        except (OSError, SyntaxError, ValueError):
            # An unreadable or incomplete file is never evidence of a match.
            pass
    image.save(path, format="PNG", dpi=(DPI, DPI))


def style():
    return plt.rc_context({"font.family":FONT,"font.size":8.5,"text.color":BASE["ink"],
        "lines.solid_capstyle":"round","lines.dash_capstyle":"butt",
        "lines.solid_joinstyle":"round","lines.dash_joinstyle":"round",
        "svg.fonttype":"none","svg.hashsalt":"rr-frozen-1","pdf.fonttype":42,
        "pdf.use14corefonts":False,"text.usetex":False,"text.parse_math":False,
        "figure.facecolor":BASE["canvas"],"savefig.facecolor":BASE["canvas"],
        "savefig.bbox":None,"savefig.transparent":False,"path.simplify":False,
        "axes.unicode_minus":True,"image.composite_image":False,"pdf.compression":9})


def rgb(c):
    return np.asarray(to_rgb(c))


def grey(c):
    x = rgb(c)
    L = float(np.dot(np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4), [0.2126, 0.7152, 0.0722]))
    g = 1.055 * L ** (1 / 2.4) - 0.055 if L > 0.0031308 else L * 12.92
    return to_hex([g] * 3).upper()


def paint(c, tint=1.0):
    if not c:
        return 'none'
    code = BASE[CODES.get(c, c)]
    if tint != 1.0:
        code = to_hex(rgb(code) * tint + rgb(BASE[PAPER]) * (1 - tint)).upper()
    return code


def fmt(x, dec=1, plus=False):
    if abs(x) < 0.5 * 10 ** (-dec):
        x = 0
    return (f'{x:+.{dec}f}' if plus and x else f'{x:.{dec}f}').replace('-', '−')


def same(a, b, err=1e-09):
    if not math.isclose(float(a), float(b), abs_tol=err, rel_tol=1e-09):
        raise ValueError(f'Mismatch {a} and {b}')


def num(x, prec=1):
    from decimal import Decimal, ROUND_HALF_UP
    t = Decimal(str(round(float(x), 12))).quantize(Decimal('1').scaleb(-prec), rounding=ROUND_HALF_UP)
    return (('+' if t > 0 else '') + str(t)).replace('-', '−')


def ident(s):
    return re.sub('[^a-zA-Z0-9_.-]', '-', str(s)).strip('-')


def pos(v, v0, v1, lo, hi):
    return lo + (hi - lo) * (v - v0) / (v1 - v0)


class Art:
    """A single coordinate system is shared by plotted data, labels and exported arrow ports."""

    def __init__(self, id_, height, width=W, *, name=None, mono=False):
        self.idx = id_
        self.info = CONTRACT[id_]
        self.w = width
        self.h = height
        self.name = name or id_ + '-' + self.info['name']
        self.gray = mono
        self.f = plt.figure(figsize=(width / 72, height / 72), dpi=144)
        self.a = self.f.add_axes([0, 0, 1, 1])
        self.a.set(xlim=(0, width), ylim=(height, 0))
        self.a.set_axis_off()
        self.a.patch.set_visible(False)
        self.offset_y = 0
        self.n = 0
        self.labels = []
        self.edges = []
        self.strks = set()
        self.allcolors = {}
        self.pnglayers = 0
        self._txtlevels = set()
        self.group = 'content'

    def col(self, k, tint=1.0):
        if k is None:
            return 'none'
        value = paint(k, tint)
        self.allcolors[k, tint] = value
        return grey(value) if self.gray else value

    def art(self, obj, name):
        self.n += 1
        obj.set_gid(f'{ident(self.name)}-{ident(self.group)}-{ident(name)}-{self.n:04d}')
        return obj

    def t(self, x, y, s, *, size=8.5, b=False, align='left', c='ink', rot=0, z=9, name='text', va='center'):
        self._txtlevels.add(size)
        y += self.offset_y
        obj=self.a.text(x,y,str(s),fontsize=size,fontweight="bold" if b else "normal",
             ha=align,va=va,color=self.col(c),rotation=rot,clip_on=False,zorder=z,linespacing=1.13)
        self.labels.append((obj, str(s), x, y, c))
        return self.art(obj, name)

    def center(self, x, y, s, **kw):
        return self.t(x, y, s, align='center', **kw)

    def right(self, x, y, s, **kw):
        return self.t(x, y, s, align='right', **kw)

    def line(self, x, y, x2, y2, c='ink', lw=0.85, ls='-', z=2, name='line'):
        return self.path([(x, y), (x2, y2)], c, lw, ls, z, name)

    def path(self, points, c='ink', lw=1.0, ls='-', z=2, name='path'):
        self.strks.add(lw)
        points = [(x, y + self.offset_y) for x, y in points]
        obj, = self.a.plot(*zip(*points), lw=lw, color=self.col(c), ls=ls, zorder=z, clip_on=False)
        return self.art(obj, name)

    def box(self, x, y, w, h, fc=None, ec=None, *, lw=0.85, r=0, tint=1.0, z=1, name='rect', ls='-'):
        if ec:
            self.strks.add(lw)
        y += self.offset_y
        kw = dict(fc=self.col(fc, tint), ec=self.col(ec), lw=lw if ec else 0, zorder=z, clip_on=False, linestyle=ls)
        obj = FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', **kw) if r else Rectangle((x, y), w, h, **kw)
        self.a.add_patch(obj)
        return self.art(obj, name)

    def poly(self, pts, fc, ec=None, *, lw=0.85, tint=1.0, z=3, name='polygon'):
        if ec:
            self.strks.add(lw)
        pts = [(x, y + self.offset_y) for x, y in pts]
        obj = Polygon(pts, closed=True, fc=self.col(fc, tint), ec=self.col(ec), lw=lw if ec else 0, zorder=z, joinstyle='round', clip_on=False)
        self.a.add_patch(obj)
        return self.art(obj, name)

    def marker(self, x, y, style='o', c='ink', ms=4.5, fill=True, *, lw=0.95, z=6, role='mark'):
        self.strks.add(lw)
        obj,=self.a.plot([x],[y+self.offset_y],ls='none',marker=style,ms=ms,mfc=self.col(c if fill else 'canvas'),mec=self.col(c),
                  mew=lw,clip_on=False,zorder=z)
        return self.art(obj, role)

    def method(self, x, y, arm, ms=4.6):
        return self.marker(x, y, SHAPES[arm], arm, ms, ROLES[arm]['filled'], role='policy-' + arm)

    def panel(self, x, y, letter, title, *, bold=True):
        self.t(x, y, letter.lower(), size=10, b=True, name='panel-letter')
        self.t(x + 12, y, title, size=10, b=bold, name='panel-label')

    def arrow(self, pts, *, label='', origin='', target='', c='ink', ls='-', lw=1.05, head=4.0, z=3):
        x1, y1 = pts[-2]
        x2, y2 = pts[-1]
        norm = math.hypot(x2 - x1, y2 - y1)
        v, w = ((x2 - x1) / norm, (y2 - y1) / norm)
        assert norm >= head * 1.7, (origin, target, pts)
        h0 = (x2 - v * (head - 0.45), y2 - w * (head - 0.45))
        self.path([*pts[:-1], h0], c, lw, ls, z, name='flow-' + origin + '-' + target)
        self.poly([(x2,y2),(x2-v*head-.55*w*head,y2-w*head+.55*v*head),
                   (x2-v*head+.55*w*head,y2-w*head-.55*v*head)],c,z=z+.2,name='tip-'+target)
        self.edges.append(dict(origin=origin, target=target, meaning=label, points=[(x, y + self.offset_y) for x, y in pts]))

    def axis(self, x0, x1, y, ticks, xmap, *, size=8, fs=8.5, label=None, show=True, sign=False, labels=None):
        self.line(x0, y, x1, y, INK, 0.85, name='axis')
        for i, k in enumerate(ticks):
            x = xmap(k)
            self.line(x, y, x, y + 2.6, INK, 0.84, name='tick')
            if show:
                self.center(x, y + 9.1, fmt(k, 0, sign) if labels is None else labels[i], size=size, c='muted')
        if label:
            self.center(0.5 * (x0 + x1), y + 21, label, size=fs)

    def interval(self, x, lo, hi, y, *, col='ink', shape='o', fill=True, ms=4.5, lw=1.25, name='interval'):
        assert lo <= x + 1e-07 and hi >= x - 1e-07, (x, lo, hi)
        self.line(lo, y, hi, y, col, lw, z=4, name=name + '-span')
        for k in [lo, hi]:
            self.line(k, y - 2.25, k, y + 2.25, col, 0.9, z=4, name=name + '-end')
        self.marker(x, y, shape, col, ms, fill, lw=1, z=5, role=name + '-point')

    def trace(self, xs, ys, *, c, ls='-', lw=1.0, name='trace', z=4):
        self.path(list(zip(xs, ys)), c, lw, ls, z, name)

    def audit(self):
        self.f.canvas.draw()
        renderer = self.f.canvas.get_renderer()
        bbs = []
        for obj, s, x, y, c in self.labels:
            b = obj.get_window_extent(renderer=renderer)
            k = 72 / self.f.dpi
            bbs.append([s, round(b.x0 * k, 2), round(self.h - b.y1 * k, 2), round(b.x1 * k, 2), round(self.h - b.y0 * k, 2)])
        errors = []
        for s, x0, y0, x1, y1 in bbs:
            if min(x0, y0, self.w - x1, self.h - y1) < 0.5:
                errors.append(f'edge {s} {(x0, y0, x1, y1)}')
        for (s, x0, y0, x1, y1), (q, a, b, d, e) in combinations(bbs, 2):
            overlap = (min(x1, d) - max(x0, a), min(y1, e) - max(y0, b))
            if min(overlap) > 0.1:
                errors.append(f'text {s!r}, {q!r}, overlap {overlap}')
        if len(self._txtlevels) > 3 or min(self._txtlevels) < 7:
            errors.append('font levels')
        if min(self.strks) < 0.8 or max(self.strks) > 1.6:
            errors.append('stroke out of range')
        return dict(id=self.name, width_pt=self.w,height_pt=self.h,font=FONT,sizes=sorted(self._txtlevels),
              lineweights=sorted(self.strks),palette_id=PAL['palette_id'],palette_sha256=PALSHA,
              roles={str(k)+("@"+str(t) if t!=1. else ''):v for (k,t),v in sorted(self.allcolors.items())},
              text=bbs,arrows=self.edges,issues=errors,raster_layers=self.pnglayers)

    def render(self, folder, mode='final', *, strict=True):
        folder = Path(folder)
        folder.mkdir(exist_ok=True, parents=True)
        check = self.audit()
        if check['issues']:
            print(self.name, *check['issues'][:15], sep='\n  ')
            if strict:
                raise ValueError('Review measured collisions in ' + self.name)
        dest = folder / self.name
        if mode == 'draft':
            self.f.savefig(dest.with_suffix('.png'), dpi=175, facecolor=self.col('canvas'))
        else:
            meta={'Title':self.info["title"],'Subject':f'{PAL["palette_id"]} {PALSHA}',
                  'CreationDate':None,'ModDate':None,'Creator':'Matplotlib','Producer':None}
            self.f.savefig(dest.with_suffix('.pdf'), dpi=DPI, metadata=meta)
            raw = io.BytesIO()
            self.f.savefig(raw, format='svg', dpi=DPI, metadata={'Date': None, 'Title': self.info['title']})
            root = XML.fromstring(raw.getvalue())
            root.set('data-palette-id', PAL['palette_id'])
            root.set('data-palette-sha256', PALSHA)
            root.set('role', 'img')
            root.set('aria-labelledby', 'title desc')
            ns = '{http://www.w3.org/2000/svg}'
            for old in root.findall(ns + 'title'):
                root.remove(old)
            for tag, v, i in [('title', self.info['title'], 0), ('desc', self.info['alt'], 1)]:
                n = XML.Element(ns + tag, id=tag)
                n.text = v
                root.insert(i, n)
            root.set('width', f'{self.w * 25.4 / 72:.6f}mm')
            root.set('height', f'{self.h * 25.4 / 72:.6f}mm')
            for n in root.iter():
                if n.tag == ns + 'text' and '  ' in (n.text or ''):
                    n.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
                s = n.get('style')
                if s:
                    n.set('style', re.sub('#[0-9a-fA-F]{6}\\b', lambda m: m[0].upper(), s))
            dest.with_suffix('.svg').write_bytes(XML.tostring(root, xml_declaration=True, encoding='UTF-8'))
            raw = io.BytesIO()
            self.f.savefig(raw, format='png', dpi=DPI, metadata={'Software': 'Matplotlib'})
            raw.seek(0)
            with Image.open(raw) as im:
                if 'A' in im.mode:
                    assert im.getchannel('A').getextrema() == (255, 255)
                save_preview(im.convert('RGB'), dest.with_suffix('.png'))
        plt.close(self.f)
        return check
