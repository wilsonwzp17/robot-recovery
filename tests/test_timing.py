"""Five-policy timing study. No model execution or new study draws."""
from importlib.util import find_spec
from unittest.mock import patch
import unittest

from timing_check import ARMS, check_start, gate, mcnemar, pair, recount, records, repeated_help


class Timing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.report, cls.returns = recount()
        cls.cabinet = [r for (t, _), r in cls.rows.items() if t == 2]

    def test_paired_roster(self):
        for task, expected in ((2, [989, 983, 893, 980, 891]), (9, [96, 111, 86, 107, 82])):
            group = [row for (t, _), row in self.rows.items() if task == t]
            self.assertEqual([sum(int(r["success_" + arm]) for r in group) for arm in ARMS], expected)
        self.assertEqual(pair(self.cabinet, "S", "F"), (103, 11))
        self.assertEqual(pair(self.cabinet, "S", "B"), (63, 69))
        self.assertEqual(pair(self.cabinet, "P", "F"), (14, 12))
        self.assertEqual(pair(self.cabinet, "S", "P"), (102, 12))

    def test_no_correction_and_gap(self):
        for key, r in self.rows.items():
            if r["case"] == "none":
                self.assertEqual(len({r["success_"+a] for a in ARMS}), 1)
            if r["case"] == "gap":
                self.assertEqual(r["source_P"], r["source_F"])
                self.assertEqual(r["source_T"], r["source_S"])
                if r["delayed_second"] == "1":
                    self.assertGreater(int(r["corrections_P"]), 1)
                    self.assertEqual(r["corrections_T"], "1")

    def test_malformed_tables(self):
        immediate = next(k for k, v in self.rows.items() if v["case"] == "immediate")
        absent = next(k for k, v in self.rows.items() if v["case"] == "none")
        gap = next(k for k, v in self.rows.items() if v["case"] == "gap")
        mistakes = [
            (absent, "activated", ""), (gap, "alias_of_P", "B"),
            (immediate, "stream", "pilot/main"), (immediate, "first_step", "41"),
            (immediate, "source_T", "B.main"), (immediate, "forecast_cost_next", "nan"),
            (immediate, "corrections_T", "3"), (gap, "searches_F", "-1"),
        ]
        for key, field, invalid in mistakes:
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_start(key, {**self.rows[key], field: invalid})
        altered = dict(self.rows[immediate], steps_F="300", corrections_F="61", searches_F="61")
        with self.assertRaises(ValueError):
            check_start(immediate, altered)

    def test_mcnemar_direction_and_gate(self):
        self.assertEqual(mcnemar(0, 0), 1)
        self.assertEqual(mcnemar(6, 0), .03125)
        self.assertEqual(mcnemar(0, 6), .03125)
        for win, loss in ((0, 0), (5, 0), (0, 6)):
            expected = {
                "primary": {"tested": True, "contrast": "S-F", "gain": win, "loss": loss,
                            "p": mcnemar(win, loss)},
                "second": {"tested": False, "contrast": "S-B"},
            }
            artificial = [{"success_S": int(i < win), "success_F": int(win <= i < win+loss)}
                          for i in range(12)]
            with patch("timing_check.mcnemar", wraps=mcnemar) as test:
                gate(artificial, expected)
                self.assertEqual(test.call_count, 1)
        with patch("timing_check.mcnemar", wraps=mcnemar) as test:
            gate(self.cabinet, self.report["decision"])
            self.assertEqual(test.call_count, 2)

    def test_return_after_pause(self):
        self.assertEqual(self.returns, {2: [277, 31, 6], 9: [43, 5, 0]})
        follow = records("after_pause.csv")
        first = next(iter(follow))
        follow[first]["first_permitted"] = str(int(follow[first]["first_step"]) + 5)
        with self.assertRaises(ValueError):
            repeated_help(self.rows, follow)

    def test_two_examples_same_layout(self):
        for key, vector in [((2, 481), "11000"), ((2, 178), "00101")]:
            r = self.rows[key]
            self.assertEqual(r["layout"], "30")
            self.assertEqual("".join(r["success_"+a] for a in ARMS), vector)

    @unittest.skipUnless(find_spec("matplotlib"), "requires Matplotlib")
    def test_schedules_and_paired_intervals(self):
        import timing_figures as fig
        self.assertEqual(fig.SCHEDULE, dict(B="000", S="100", P="101", T="110", F="111"))
        with patch.object(fig, "save") as save, fig.plt.rc_context(fig.STYLE):
            fig.schedule(self.report)
            fig.effects(self.report)
        for call in save.call_args_list:
            self.addCleanup(fig.plt.close, call.args[0])
        self.assertEqual(len(save.call_args_list), 2)
        chart, contrasts = [call.args[0] for call in save.call_args_list]
        for ax, key in zip(chart.axes[1:], ("2", "9")):
            expected = self.report["contrasts"][key]["all"]["success"]
            bars = [line for line in ax.lines if line.get_marker() == "|"]
            self.assertEqual(len(bars), 5)
            for line, arm in zip(bars, reversed(ARMS)):
                self.assertEqual(list(line.get_xdata()), [100*v for v in expected[arm]["exact95"]])
        for ax, key in zip(contrasts.axes, ("2", "9")):
            data = self.report["contrasts"][key]["all"]
            bars = [line for line in ax.lines if line.get_marker() == "|"]
            self.assertEqual(len(bars), 6)
            for line, (k, _) in zip(bars, fig.COMPARISONS):
                if k in ("S-F", "S-B"):
                    interval = data["contrasts"][k]["interval"]
                else:
                    interval = data["mechanism"][k]["simultaneous95"]
                self.assertEqual(list(line.get_xdata()), [100*v for v in interval])


if __name__ == "__main__":
    unittest.main()
