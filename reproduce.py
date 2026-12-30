"""Recount both studies from the compact tables, using only Python."""
import argparse
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import io
import json
import math

import timing_check
from statistics import mean

from study import ARMS, CONTRASTS, ROOT, TASKS, Study, check_hashes, require, table


def points(x):
    return round(100 * x, 8)


def percentiles(hist, total):
    """Linear 2.5th and 97.5th percentiles of a saved histogram of bootstrap totals."""
    require(sum(hist.values()) == 10000, "Expected 10,000 resamples")
    samples = sorted(hist.elements())

    def at(q):
        i = (len(samples) - 1) * q
        j = math.floor(i)
        return points((samples[j] + (i - j) * (samples[j + 1] - samples[j])) / total)

    return [at(.025), at(.975)]


def exact_bootstrap(delta):
    """Independent sensitivity check. Enumerate the paired bootstrap distribution by convolution.

    Each history contributes an integer from -8 to +8. Combining the empirical histogram
    with itself n times counts the totals of all n**n ordered resamples without drawing them.
    """
    source = Counter(delta)
    n = len(delta)
    distribution = Counter({0: 1})
    for _ in range(n):
        nxt = Counter()
        for total, ways in distribution.items():
            for d, freq in source.items():
                nxt[total + d] += ways * freq
        distribution = nxt
    require(sum(distribution.values()) == n**n, "Incorrect resampling mass")

    def bound(numerator):
        count = 0
        for x, mass in sorted(distribution.items()):
            count += mass
            if 40 * count >= numerator * n**n:
                return points(x / (8 * n))
        raise ValueError("Empty bootstrap distribution")

    return [bound(1), bound(39)]


def bootstrap_histograms():
    h = defaultdict(Counter)
    for row in table("bootstrap"):
        key = row["task"], row["contrast"]
        value = row["difference_total"]
        require(value not in h[key] and -256 <= value <= 256 and row["frequency"] > 0,
                f"Bad histogram bin at {key}")
        h[key][value] = row["frequency"]
    require(set(h) == {(t, c) for t in TASKS for c in CONTRASTS}, "Histogram missing")
    return h


@lru_cache(maxsize=None)
def lower(k, n):
    """One end of a 98.75% two-sided Clopper–Pearson interval, n <= 160 here."""
    require(type(k) is int and type(n) is int and 0 <= k <= n <= 160, "Expected pilot counts")
    if k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    coeff = [math.comb(n, j) for j in range(k, n + 1)]
    for _ in range(56):
        p = (lo + hi) / 2
        tail = math.fsum(c * p**j * (1 - p)**(n - j) for j, c in enumerate(coeff, k))
        if tail < .05 / 8:
            lo = p
        else:
            hi = p
    return (lo + hi) / 2


def equal_task_interval(pilot, contrast):
    """Four directional rates across two tasks. Protect all four together."""
    bounds = []
    for task in TASKS:
        record = pilot[task]
        flips = record[contrast]
        g, l, n = flips["gain"], flips["loss"], record["starts"]
        bounds.append((lower(g, n) - (1 - lower(n - l, n)),
                       (1 - lower(n - g, n)) - lower(l, n)))
    return [points(mean(ends)) for ends in zip(*bounds)]


def first_effects(rows, task, histograms):
    selected = [x for x in rows if x["task"] == task]
    total = 8 * len(selected)
    effects = {}
    for name in CONTRASTS:
        delta = [x[name] for x in selected]
        effects[name] = dict(
            difference_points=points(sum(delta) / total),
            pilot_95_points=percentiles(histograms[task, name], total),
            enumerated_95_points=exact_bootstrap(delta),
            higher=sum(x > 0 for x in delta),
            same=delta.count(0),
            lower=sum(x < 0 for x in delta),
        )
    return dict(starts=len(selected), futures_per_condition=total,
                completions={k: sum(x[k] for x in selected) for k in ARMS}, effects=effects)


def audit_skips(s, keys):
    rates, changed = [], []
    for key in keys:
        flips = [x for x in s.skips[key] if x["skip"] != s.starts[key]["F"]]
        rates.append(len(flips) / len(s.skips[key]))
        changed.extend(flips)
    selected = [key for key in keys if key in s.retests]
    retests = [x for key in selected for x in s.retests[key]]
    return dict(starts=len(keys), with_a_flip=sum(r > 0 for r in rates),
                skips=sum(len(s.skips[k]) for k in keys), flips=len(changed),
                equal_start_percent=points(mean(rates)), first_flips=sum(r["correction"] == 1 for r in changed),
                late_flips=sum(r["late"] for r in changed),
                retested_starts=len(selected), retest_pairs=len(retests),
                retest_skip_wins=sum(r["skip"] for r in retests),
                retest_keep_wins=sum(r["keep"] for r in retests))


def paired(rows, a, b):
    return dict(both=sum(x[a] and x[b] for x in rows),
                gain=sum(x[a] > x[b] for x in rows), loss=sum(x[a] < x[b] for x in rows),
                neither=sum(not x[a] and not x[b] for x in rows),
                difference_points=points(mean(x[a] - x[b] for x in rows)))


def original_ties(s, task):
    """Post hoc description of the cases missed by restricting attention to pilot flips."""
    result = {}
    for outcome, label in ((0, "both_failed"), (1, "both_succeeded")):
        rows = [r for r in s.first_counts() if r["task"] == task
                and s.starts[task, r["start"]]["B"] == s.starts[task, r["start"]]["F"] == outcome]
        d = [r["stop_after_taking"] for r in rows]
        result[label] = dict(starts=len(rows), more=sum(x > 0 for x in d),
                             same=d.count(0), fewer=sum(x < 0 for x in d))
    return result


def validation():
    """Aggregate saved validation errors. These were also used to pick checkpoints."""
    rows = json.loads((ROOT / "data" / "validation.json").read_text(encoding="utf-8"))
    result = {}
    for task in TASKS:
        r = rows[task]
        bins = r["value_by_time"]
        require([x["start"] for x in bins] == list(range(0, 301, 20)), "Incomplete bins")
        require(all(x["n_frames"] >= x["n_episodes"] > 0 for x in bins), "Invalid bin size")
        frames = sum(x["n_frames"] for x in bins)
        weighted = {k: round(sum(x["n_frames"] * x[k] for x in bins) / frames, 8)
                    for k in ("ensemble", "baseline")}
        dynamics = {x["step"]: x for x in r["branch_dynamics"]}
        require(set(dynamics) == {1, 5, 10}, "Incomplete dynamics check")
        require(len(r["selected_epochs"]) == 5, "Expected five value estimators")
        result[task] = dict(
            fit_episodes=r["fit"]["n"], validation_episodes=r["validation"]["n"],
            value_frames=frames, value_mse=weighted,
            before_td=sum(x <= 5 for x in r["selected_epochs"]),
            elapsed_time_wins_at=[x["start"] for x in bins if x["ensemble"] > x["baseline"]],
            branch_step_5=dynamics[5],
        )
    return result


def summarize(s):
    counts = list(s.first_counts())
    histograms = bootstrap_histograms()
    out = {"validation": validation(), "pilot": {}, "first_correction": {}, "skip_audit": {}, "repeat": {}}
    for task in TASKS:
        rows = [r for (t, _), r in s.starts.items() if t == task]
        out["pilot"][task] = dict(
            starts=len(rows), completions={a: sum(r[a] for r in rows) for a in "BFGMR"},
            with_correction=sum(r["corrections"] > 0 for r in rows),
            immediate_repeats=sum(r["immediate"] == 1 for r in rows),
            F_minus_B=paired(rows, "F", "B"), G_minus_F=paired(rows, "G", "F"),
        )
        out["first_correction"][task] = first_effects(counts, task, histograms)
        out["first_correction"][task]["original_ties_post_hoc"] = original_ties(s, task)
        keys = [key for key in s.repeats if key[0] == task]
        out["repeat"][task] = dict(
            starts=len(keys),
            flips={a: sum(s.starts[k][a] != s.repeats[k][a] for k in keys) for a in "BF"},
        )
    out["pilot_equal_task"] = {
        key: dict(difference_points=mean(out["pilot"][t][key]["difference_points"] for t in TASKS),
                  conservative_95_points=equal_task_interval(out["pilot"], key))
        for key in ("F_minus_B", "G_minus_F")
    }
    for label, result in (("disruptions", 0), ("rescues", 1)):
        keys = [k for k in s.skips if s.starts[k]["F"] == result]
        out["skip_audit"][label] = audit_skips(s, keys)
    late = [r for r in s.starts.values() if r["late"]]
    out["late"] = dict(
        starts=len(late), decisions=len(s.late),
        prefix_still_ahead=sum(r["with_nominal_tail"] > 1e-6 for r in s.late.values()),
        change_first_veto=sum(x["first_veto_only"] - x["F"] for x in late),
        change_later_vetoes=sum(x["G"] - x["first_veto_only"] for x in late),
        changed_starts=[dict(task=r["task"], start=r["start"], F=r["F"],
                             first_veto_only=r["first_veto_only"], G=r["G"])
                        for r in late if r["F"] != r["G"]],
    )
    return out, counts


def files(report, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return {"by_start.csv": buf.getvalue(),
            "summary.json": json.dumps(report, indent=2, allow_nan=False) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the two pilot results files")
    args = parser.parse_args()
    print("Prospective timing study")
    _, timing, returns = timing_check.recount()
    timing_check.display(timing, returns)
    print("\nDiagnostic pilot")
    check_hashes()
    report, counts = summarize(Study.load())
    for filename, text in files(report, counts).items():
        path = ROOT / "results" / filename
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(text.encode())
        require(path.read_bytes() == text.encode(), f"Mismatch in {filename}")
    for task in TASKS:
        x = report["pilot"][task]
        y = report["first_correction"][task]
        c = y["completions"]
        e = y["effects"]["stop_after_taking"]
        lo, hi = e["pilot_95_points"]
        flips = x["F_minus_B"]
        print(f"{task.capitalize()}  |  {x['starts']} starts, {flips['gain']} rescues, "
              f"{flips['loss']} disruptions")
        print(f"  Take the first correction and stop vs continue on {y['starts']} starts")
        print(f"  {c['CB']} vs {c['CF']} of {y['futures_per_condition']} continuations, "
              f"{e['difference_points']:+.2f} points (95% interval {lo:+.2f} to {hi:+.2f})")
    for group, a in report["skip_audit"].items():
        print(f"  {group.capitalize()}  |  {a['flips']}/{a['skips']} skips flipped the outcome "
              f"on {a['with_a_flip']}/{a['starts']} starts")
    print("Checksums, paired records, results and all example trace lengths match.")


if __name__ == "__main__":
    main()
