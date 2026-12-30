"""Check the coordinates and labels in the actual vector masters against the data.

The saved-figure checks use only the Python standard library. With optional plotting
packages installed, the tests also check new renders and PNG replacement behavior.
"""
from collections import Counter
from importlib.util import find_spec
import json
from pathlib import Path
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET

from study import ROOT, Study, check_hashes
from timing_check import recount

FILES = ["figure-1-rack-bottle-height", "figure-2-handoff-effect-on-success",
         "figure-3-recovery-schedules", "figure-4-paired-policy-effects",
         "method-controller-timing", "paired-cabinet-counts"]


def tree(index, folder=ROOT / 'figures'):
    return ET.parse(folder / (FILES[index - 1] + '.svg')).getroot()


def find(root, pattern):
    items = [node for node in root.findall('.//{*}g') if pattern in node.get('id', '')]
    return sorted(items, key=lambda node: node.attrib['id'].split('-')[-1])


def path(node):
    body = node.find('{*}path').get('d')
    coords = iter(map(float, re.findall('-?\\d+(?:\\.\\d+)?(?:e-?\\d+)?', body)))
    return list(zip(coords, coords))


def marker(node):
    p = node.find('.//{*}use')
    return (float(p.get('x')), float(p.get('y')))


class Artifacts(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        check_hashes()
        cls.pilot = Study.load()
        cls.rows, cls.timing, _ = recount()
        cls.summary = json.loads((ROOT / 'results/summary.json').read_text())

    def check_xy(self, actual, expected):
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(a, b, delta=2e-05)

    def test_trace_values_and_endpoints(self):
        svg = tree(1)
        n = 0
        for i, s in enumerate((105, 39)):
            first = self.pilot.starts['rack', s]['first_step'] + 5
            for j, arm in enumerate(('CB', 'CF')):
                prefix = f'-rack-{s}-{arm}-'
                self.assertEqual(len(find(svg, prefix + 'future-')), 8)
                for r in self.pilot.first['rack', s]:
                    f = r['future']
                    line, = find(svg, f'{prefix}future-{f}-')
                    vertices = path(line)
                    self.assertEqual(len(vertices), r['end_' + arm] - first + 1)
                    n += len(vertices)
                    for step, xy in enumerate(vertices, first):
                        cm = self.pilot.height[s, f, arm, step]['height_cm']
                        self.assertTrue(-10 <= cm <= 30)
                        self.check_xy(xy, (32 + 239 * i + 207 * (step - first) / 260, 37 + 93 * j + 63 * (30 - cm) / 40))
                    tag = 'placement' if r[arm] else 'timeout'
                    end, = find(svg, f'{prefix}{tag}-{f}-')
                    self.check_xy(marker(end), vertices[-1])
        self.assertEqual(n, 5555)

    def test_pilot_intervals_and_all_start_counts(self):
        svg = tree(2)
        for i, task in enumerate(('cabinet', 'rack')):
            hist = Counter((v['stop_after_taking'] for v in self.pilot.first_counts() if v['task'] == task))
            bars = find(svg, f'-{task}-count-')
            self.assertEqual(len(hist), len(bars))
            for (k, n), g in zip(sorted(hist.items()), bars):
                xs, ys = zip(*path(g))
                self.assertAlmostEqual((min(xs) + max(xs)) / 2, 57 + 233 * (k + 8.5) / 17, places=5)
                self.assertAlmostEqual(max(ys) - min(ys), 3.05 * n, places=5)
            effect = self.summary['first_correction'][task]['effects']['stop_after_taking']
            lo, hi = effect['pilot_95_points']
            y = 61 + 83 * i
            for actual, endpoint in zip(path(find(svg, '-interval-span-')[i]), (lo, hi)):
                self.check_xy(actual, (317 + (endpoint + 10) * 161 / 50, y))
            self.check_xy(marker(find(svg, "-interval-point-")[i]),
                          (317+(effect["difference_points"]+10)*161/50, y))

    def test_schedules_and_all_rate_bounds(self):
        svg = tree(3)
        for label, bits in {'B': '000', 'S': '100', 'P': '101', 'T': '110', 'F': '111'}.items():
            for stage, bit in enumerate(bits):
                self.assertEqual(len(find(svg, f'-schedule-{label}-allowed-{stage}-')), int(bit))
        for i, task in enumerate(('2', '9')):
            for j, arm in enumerate('BSTPF'):
                z = self.timing['contrasts'][task]['all']['success'][arm]
                k, y = (5 * i + j, 45 + 23 * j)
                for actual, v in zip(path(find(svg, '-interval-span-')[k]), z['exact95']):
                    self.check_xy(actual, (189 + 156 * i + (100 * v - 39) * 102 / 44, y))
                self.check_xy(marker(find(svg, "-interval-point-")[k]),
                              (189+156*i+(100*z["rate"]-39)*102/44, y))

    def test_paired_effects_and_simultaneous_bounds(self):
        svg = tree(4)
        for i, task in enumerate(('2', '9')):
            table = self.timing['contrasts'][task]['all']
            for j, name in enumerate(('S-F', 'S-B', 'P-F', 'S-P', 'T-S', '(F-P)-(T-S)')):
                rec = table['contrasts'][name]
                limits = rec['interval'] if j < 2 else table['mechanism'][name]['simultaneous95']
                k, y = (i * 6 + j, [40, 59, 96, 115, 134, 153][j])
                for actual, v in zip(path(find(svg, '-interval-span-')[k]), limits):
                    self.check_xy(actual, (121 + 186 * i + (100 * v + 20) * 132 / 50, y))
                self.check_xy(marker(find(svg, "-interval-point-")[k]),
                              (121+186*i+(100*rec["difference"]+20)*132/50, y))

    def test_companions(self):
        method, counts = (tree(5), tree(6))
        for arm in 'SPTF':
            self.assertEqual(len(find(method, '-flow-later-' + arm + '-' + arm + '-')), 1)
        actual = Counter("".join(r["success_"+k] for k in "FPS")
                         for (q, _), r in self.rows.items() if q==2)
        for bits, n in actual.items():
            self.assertEqual(len(find(counts, '-outcomes-' + bits + '-mark-')), 3)
            p, = find(counts, '-outcomes-' + bits + '-text-')
            self.assertEqual(int(p.find('{*}text').text), n)
        self.assertEqual(len(actual), 8)
        for name in ('P-F', 'S-P', 'S-F'):
            rec = self.timing['contrasts']['2']['all']['contrasts'][name]
            bars = find(counts, '-contrast-' + name + '-rect-')
            self.assertEqual(len(bars), 2)
            for box, k in zip(bars, ('gain', 'loss')):
                xs, _ = zip(*path(box))
                self.assertAlmostEqual(max(xs) - min(xs), 144 * rec[k] / 113, places=5)

    @unittest.skipUnless(all(find_spec(m) for m in ("matplotlib", "numpy", "lxml", "PIL")),
                         "Requires optional figure packages")
    def test_preview_preserves_only_matching_pixels_and_resolution(self):
        from PIL import Image
        from plotting.common import DPI, save_preview

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.png"
            original = Image.new("RGB", (32, 24), "white")
            original.save(path, dpi=(DPI, DPI), compress_level=0)
            uncompressed = path.read_bytes()
            save_preview(original, path)
            self.assertEqual(path.read_bytes(), uncompressed)

            changed = original.copy()
            changed.putpixel((0, 0), (0, 0, 0))
            save_preview(changed, path)
            with Image.open(path) as check:
                self.assertEqual(check.tobytes(), changed.tobytes())

            changed.save(path, dpi=(72, 72))
            save_preview(changed, path)
            with Image.open(path) as check:
                for value in check.info["dpi"]:
                    self.assertAlmostEqual(value, DPI, places=2)

            path.write_bytes(path.read_bytes()[:37])
            save_preview(changed, path)
            with Image.open(path) as check:
                self.assertEqual(check.tobytes(), changed.tobytes())

    @unittest.skipUnless(all(find_spec(m) for m in ("matplotlib","numpy","lxml","PIL")),
                         "Requires optional figure packages")
    def test_fresh_render(self):
        from figures import build
        with tempfile.TemporaryDirectory() as base:
            build(folder=Path(base))
            for i in range(1, 7):
                svg = tree(i, Path(base))
                self.assertEqual(svg.get('viewBox'), tree(i).get('viewBox'))
                self.assertEqual(svg.get('data-palette-sha256'), tree(i).get('data-palette-sha256'))
                self.assertEqual([t.text for t in svg.findall(".//{*}text")],
                                 [t.text for t in tree(i).findall(".//{*}text")])


if __name__ == '__main__':
    unittest.main()
