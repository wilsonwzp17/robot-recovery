"""Offline regression checks. No network, simulator or NumPy required."""
from copy import deepcopy
from dataclasses import replace
import tempfile
from pathlib import Path
import shutil
import unittest

from check_policies import check, direct, fork
from reproduce import exact_bootstrap, files, lower, summarize
from study import ROOT, Study, check_hashes, keyed


class DiagnosticStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Study.load()
        cls.report, cls.counts = summarize(cls.s)

    def test_recount(self):
        check_hashes()
        generated = files(self.report, self.counts)
        for name, content in generated.items():
            self.assertEqual(content.encode(), (ROOT / "results" / name).read_bytes())
        a, b = (self.report["pilot"][t] for t in ("cabinet", "rack"))
        self.assertEqual([a["completions"][k] for k in "BFGMR"], [125, 124, 124, 124, 124])
        self.assertEqual([b["completions"][k] for k in "BFGMR"], [91, 87, 87, 87, 88])
        self.assertEqual((a["with_correction"], b["with_correction"]), (44, 132))
        self.assertEqual((a["immediate_repeats"], b["immediate_repeats"]), (34, 65))
        self.assertEqual(len(self.counts), 64)

    def test_conservative_limits(self):
        self.assertEqual(lower(0, 160), 0)
        self.assertAlmostEqual(lower(160, 160), (.05 / 8) ** (1 / 160))
        with self.assertRaises(ValueError):
            lower(.33, 160)
        intervals = self.report["pilot_equal_task"]
        self.assertEqual(intervals["G_minus_F"]["conservative_95_points"], [-3.75898366, 3.75898366])
        self.assertEqual(intervals["F_minus_B"]["conservative_95_points"], [-11.23087026, 8.22287365])

    def test_validation_support_and_late_errors(self):
        models = self.report["validation"]
        self.assertEqual(sum(x["before_td"] for x in models.values()), 9)
        for task, late, n in (("cabinet", 200, 768), ("rack", 180, 766)):
            r = models[task]
            self.assertEqual(r["branch_step_5"]["n_windows"], n)
            self.assertLess(r["value_mse"]["ensemble"], r["value_mse"]["baseline"])
            self.assertTrue(set(range(late, 301, 20)) <= set(r["elapsed_time_wins_at"]))

    def test_selection_diagnostic(self):
        p = self.report["first_correction"]
        for task, count in [("cabinet", 15), ("rack", 13)]:
            groups = p[task]["original_ties_post_hoc"].values()
            self.assertEqual(sum(g["starts"] for g in groups), 27)
            self.assertEqual(sum(g["more"] + g["fewer"] for g in groups), count)

    def test_estimates_and_sampling_unit(self):
        p = self.report["first_correction"]
        for task, expected, ci in (("cabinet", [86, 106, 42, 50], [10.15625, 34.375]),
                                   ("rack", [107, 121, 89, 107], [-6.25, 17.578125])):
            data = p[task]
            self.assertEqual(data["starts"], 32)
            self.assertEqual(list(data["completions"].values()), expected)
            handoff = data["effects"]["stop_after_taking"]
            self.assertEqual(handoff["pilot_95_points"], ci)
            self.assertEqual(handoff["difference_points"], 100 * (expected[1] - expected[3]) / 256)
            self.assertEqual(sum(handoff[k] for k in ("higher", "same", "lower")), 32)
            for result in data["effects"].values():
                # Independent enumeration and 10,000 Monte Carlo resamples differ
                # by at most two increments here. This is a dataset regression.
                for a, b in zip(result["enumerated_95_points"], result["pilot_95_points"]):
                    self.assertLessEqual(abs(a - b), 2 * 100 / 256)
        self.assertEqual(exact_bootstrap([8, -8]), [-100.0, 100.0])
        self.assertEqual(exact_bootstrap([0, 0, 0]), [0, 0])

    def test_examples_show_both_directions(self):
        extremes = {x["start"]: x["stop_after_taking"] for x in self.counts
                    if x["task"] == "rack" and abs(x["stop_after_taking"]) == 8}
        self.assertEqual(extremes, {39: -8, 105: 8})
        for i, success, first, second in ((105, 0, 40, 45), (39, 1, 45, 55)):
            key = ("rack", i)
            r = self.s.starts[key]
            self.assertEqual((r["B"], r["F"], r["first_step"]), (success, success, first))
            self.assertEqual({x["second_step_CF"] for x in self.s.first[key]}, {second})

    def test_skips_and_retests(self):
        for key, want in (("disruptions", (25, 17, 32, 980, 11, 83, 34)),
                          ("rescues", (20, 12, 77, 125, 8, 39, 63))):
            a = self.report["skip_audit"][key]
            fields = ("starts", "with_a_flip", "flips", "skips", "first_flips",
                      "retest_skip_wins", "retest_keep_wins")
            self.assertEqual(tuple(a[k] for k in fields), want)
            self.assertEqual(a["late_flips"], 0)
        for start, j, skip, keep in ((36, 2, 8, 0), (13, 1, 0, 8)):
            trials = self.s.retests["rack", start]
            self.assertEqual({r["correction"] for r in trials}, {j})
            self.assertEqual([sum(r[k] for r in trials) for k in ("skip", "keep")], [skip, keep])

    def test_first_veto_and_subsequent_changes(self):
        a = self.report["late"]
        self.assertEqual([a[k] for k in ("starts", "decisions", "prefix_still_ahead")], [25, 32, 31])
        self.assertEqual((a["change_first_veto"], a["change_later_vetoes"]), (-1, 1))
        self.assertEqual([(r["start"], r["first_veto_only"], r["G"]) for r in a["changed_starts"]],
                         [(22, 0, 0), (147, 0, 1)])

    def test_duplicate_key_and_corrupted_hash(self):
        with self.assertRaisesRegex(ValueError, "Repeated row"):
            keyed([{"i": 7}, {"i": 7}], "i")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data"
            shutil.copytree(ROOT / "data", path)
            with (path / "starts.csv").open("ab") as f:
                f.write(b"\n")
            with self.assertRaisesRegex(ValueError, "Checksum"):
                check_hashes(path)

    def test_missing_future_and_bad_clock(self):
        groups = deepcopy(self.s.first)
        groups["rack", 39].pop()
        with self.assertRaisesRegex(ValueError, "Futures"):
            replace(self.s, first=groups).validate()
        rows = deepcopy(self.s.first)
        rows["rack", 105][3]["second_step_CF"] = 40
        with self.assertRaisesRegex(ValueError, "second correction"):
            replace(self.s, first=rows).validate()

    def test_body_origin_cannot_substitute_for_the_center(self):
        example = [(k, r) for k, r in self.s.height.items() if k[:3] == (39, 8, "CB")]
        self.assertEqual(round(max(r["height_cm"] for _, r in example), 2), 20.08)
        self.assertEqual(round(max(r["base_change_cm"] for _, r in example), 2), 23.88)
        k, sample = max(example, key=lambda pair: abs(pair[1]["axis_z_change"]))
        changed = dict(self.s.height)
        changed[k] = dict(sample, height_cm=sample["base_change_cm"])
        with self.assertRaisesRegex(ValueError, "Bottle center height"):
            replace(self.s, height=changed).validate()

    def test_cannot_drop_a_failed_skip_or_extend_a_trace(self):
        skips = deepcopy(self.s.skips)
        skips["rack", 36].pop()
        with self.assertRaisesRegex(ValueError, "Missing skip"):
            replace(self.s, skips=skips).validate()
        h = self.s.height.copy()
        h[105, 1, "CB", 300] = {"height_cm": 28}
        with self.assertRaisesRegex(ValueError, "extends past"):
            replace(self.s, height=h).validate()


class TimingLogic(unittest.TestCase):
    def test_gap_does_not_use_up_a_future_correction(self):
        # One available correction, a nominal query, then a second opportunity.
        tree = (True, None, (False, (True, None, None), None))
        self.assertEqual(direct(tree, "P"), (1, 0, 1))
        self.assertEqual(direct(tree, "T"), (1, 0, 0))
        self.assertEqual(fork(tree, "D", 2), (1, 0, 0))

    def test_exhaustive_short_trees(self):
        n, cases = check()
        self.assertEqual(n, 33673)
        self.assertEqual(cases["delayed_second"], 1843)


if __name__ == "__main__":
    unittest.main()
