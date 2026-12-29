"""Verify each plotted point when the optional plotting dependency is present."""
import json
import unittest
from collections import Counter
from importlib.util import find_spec
from unittest.mock import patch

from study import ROOT, TASKS, Study, check_hashes


@unittest.skipUnless(find_spec("matplotlib"), "requires the optional figure dependencies")
class Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check_hashes()
        cls.data = Study.load()

    def render(self, name):
        import figures
        with patch.object(figures, "save") as save, figures.plt.rc_context(figures.STYLE):
            getattr(figures, name)(self.data)
        save.assert_called_once()
        fig = save.call_args.args[0]
        self.addCleanup(figures.plt.close, fig)
        return fig.axes

    def test_trajectories_and_goals(self):
        # Identify trajectories by data coordinates, excluding the line keys.
        axes = self.render("trajectories")
        self.assertEqual(len(axes), 2)
        for start, ax in zip((105, 39), axes):
            traces = [line for line in ax.lines if line.get_transform() == ax.transData]
            self.assertEqual(len(traces), 16)
            zero = self.data.starts["rack", start]["first_step"] + 5
            goals = []
            for cell, lines in zip(("CB", "CF"), (traces[:8], traces[8:])):
                for future, line in enumerate(lines, 1):
                    row = next(x for x in self.data.first["rack", start] if x["future"] == future)
                    last = row["end_" + cell] - zero
                    self.assertEqual(list(line.get_xdata()), list(range(last + 1)))
                    heights = [self.data.height[start, future, cell, zero+i]["height_cm"]
                               for i in range(last+1)]
                    self.assertEqual(list(line.get_ydata()), heights)
                    self.assertLessEqual(ax.get_ylim()[0], min(heights))
                    self.assertGreaterEqual(ax.get_ylim()[1], max(heights))
                    if row[cell]:
                        goals.append((last, heights[-1]))
            marks = [tuple(point) for artist in ax.collections for point in artist.get_offsets()]
            self.assertCountEqual(marks, goals)
            self.assertNotEqual(traces[0].get_linestyle(), traces[-1].get_linestyle())

    def test_all_starts_and_uncertainty(self):
        dots, effects = self.render("distribution")
        shown = Counter((round(y), x) for artist in dots.collections for x, y in artist.get_offsets())
        expected = Counter((int(r["task"] == "cabinet"), r["CB"] - r["CF"])
                           for r in self.data.first_counts())
        self.assertEqual(shown, expected)
        results = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
        intervals = [line for line in effects.lines if line.get_marker() == "|"]
        estimates = [line for line in effects.lines if line.get_marker() == "D"]
        self.assertEqual((len(intervals), len(estimates)), (2, 2))
        for i, task in enumerate(TASKS):
            row = results["first_correction"][task]["effects"]["stop_after_taking"]
            self.assertEqual(list(intervals[i].get_xdata()), row["pilot_95_points"])
            self.assertEqual(list(estimates[i].get_xdata()), [row["difference_points"]])
            self.assertEqual(list(intervals[i].get_ydata()), [1-i] * 2)


if __name__ == "__main__":
    unittest.main()
