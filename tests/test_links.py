"""Check repository navigation, figure names and binary formats without a browser."""
from html import unescape
from pathlib import Path
import re
import struct
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ("figure-1-rack-bottle-height", "figure-2-handoff-effect-on-success",
           "figure-3-recovery-schedules", "figure-4-paired-policy-effects",
           "method-controller-timing", "paired-cabinet-counts")


class LinksAndFigures(unittest.TestCase):
    def test_figures_are_reachable_in_order(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"!\[[^\]]+\]\(([^)]+)\)", text),
                         [f"figures/{stem}.png" for stem in FIGURES[:3]])
        timing = (ROOT / "TIMING.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"!\[[^\]]+\]\(([^)]+)\)", timing),
                         [f"figures/{FIGURES[i]}.png" for i in (4, 3, 5)])
        guide = (ROOT / "REPRODUCING.md").read_text(encoding="utf-8")
        for stem in FIGURES:
            for ext in ("png", "svg", "pdf"):
                url = f"](figures/{stem}.{ext})"
                with self.subTest(illustration=stem, extension=ext):
                    self.assertIn(url, text + timing)
                    self.assertIn(url, guide)

    def test_figure_formats(self):
        for stem in FIGURES:
            png = (ROOT / "figures" / (stem + ".png")).read_bytes()
            self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(png[12:16], b"IHDR")
            width, height = struct.unpack(">II", png[16:24])
            self.assertGreater(width, 1600)
            self.assertGreater(height, 540)
            self.assertEqual(png[-8:-4], b"IEND")
            svg = (ROOT / "figures" / (stem + ".svg")).read_text(encoding="utf-8")
            self.assertIn("<desc ", svg)
            self.assertIn("<text ", svg)
            self.assertNotIn("<image ", svg)
            self.assertNotIn("<script", svg)
            pdf = (ROOT / "figures" / (stem + ".pdf")).read_bytes()
            self.assertTrue(pdf.startswith(b"%PDF-"))
            self.assertTrue(pdf.rstrip().endswith(b"%%EOF"))

    def test_local_links_and_section_references(self):
        for doc in ROOT.glob("*.md"):
            for link in re.findall(r"\]\(([^ )]+)\)", doc.read_text(encoding="utf-8")):
                url = urlsplit(unescape(link))
                if url.scheme == "https":
                    continue
                with self.subTest(file=doc.name, href=link):
                    target = (doc.parent / unquote(url.path)).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.is_file())
                    self.assertEqual(target.relative_to(ROOT).as_posix(), unquote(url.path))
                    if url.fragment:
                        text = target.read_text(encoding="utf-8")
                        heads = re.findall(r"^#+ (.*)$", text, flags=re.MULTILINE)
                        slugs = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in heads}
                        self.assertIn(unquote(url.fragment), slugs)


if __name__ == "__main__":
    unittest.main()
