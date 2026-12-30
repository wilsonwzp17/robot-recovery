"""Recount the five-policy study and display an example. The default uses only Python."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import csv
import json
import math

from study import require

ROOT = Path(__file__).resolve().parent
N = {2: 1280, 9: 160}
TASK = {2: "cabinet", 9: "rack"}
ARMS = "BSPTF"
FILES = {"data/after_pause.csv", "data/timing.csv", "results/timing.json",
         "timing/analysis.py", "timing/design.py"}
ALIASES = {
    "none": {"S": "B", "P": "B", "T": "B", "F": "B"},
    "terminal": {"S": "F", "P": "F", "T": "F"},
    "gap": {"P": "F", "T": "S"},
    "immediate": {},
}


def verified_files():
    checks = (ROOT / "results/TIMING_SHA256SUMS").read_text().splitlines()
    pairs = [x.split("  ") for x in checks]
    require(len(pairs) == len(FILES) and {p for _, p in pairs} == FILES, "Invalid timing file list")
    for digest, name in pairs:
        require(sha256((ROOT / name).read_bytes()).hexdigest() == digest, f"Changed file {name}")


def records(name):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        cols = reader.fieldnames
        require(cols and len(cols) == len(set(cols)), f"Header in {name}")
        out = {}
        for r in reader:
            require(None not in r and None not in r.values(), f"Ragged row in {name}")
            key = int(r["task"]), int(r["root"])
            require(key not in out, f"Repeated task and root {key}")
            out[key] = r
        return out


def check_start(key, row):
    case = row["case"]
    require(case in ALIASES, f"Unknown case {key}")
    require(row["stream"] == "pilot-timing-20261227/main", f"Stream at {key}")
    allowed = {2: {4, 5, 9, 28, 30, 34, 38, 41, 42, 46}, 9: {0, 1, 10, 16, 19, 22, 23, 37, 38, 39}}
    require(int(row["layout"]) in allowed[key[0]], f"Unexpected layout at {key}")
    active = case != "none"
    reached = case in ("gap", "immediate")
    require(row["activated"] == str(int(active)), f"Activation at {key}")
    require(row["next_reached"] == (str(int(reached)) if active else ""), f"Next query at {key}")
    if active:
        t = int(row["first_step"])
        require(t in range(0, 300, 5) and int(row["next_step"]) == t + 5, f"Clock at {key}")
        require(all(math.isfinite(float(row[col])) for col in ("monitor_cost_first", "monitor_limit_first",
                    "advantage_executed", "advantage_full")), f"Nonfinite input at {key}")
        require(float(row["monitor_cost_first"]) > float(row["monitor_limit_first"]), f"Alarm at {key}")
        require(float(row["advantage_full"]) > 1.e-6, f"Qualification at {key}")
        require(reached == (int(row["steps_F"]) > t + 5), f"Terminal step at {key}")
    if reached:
        require(row["correction_next"] == str(int(case == "immediate")), f"Next decision at {key}")
        for col in ("monitor_cost_next", "monitor_limit_next", "forecast_cost_next"):
            require(math.isfinite(float(row[col])), f"Invalid {col} at {key}")
        alarm = float(row["monitor_cost_next"]) > float(row["monitor_limit_next"])
        require(row["alarm_next"] == str(int(alarm)), f"Alarm at {key}")

    sources = dict(B="B.main", F="F.main", S="F.main", P="F.main", T="F.main")
    if reached:
        sources["S"] = "Y001.main"
        sources["T"] = "Y002.main" if case == "immediate" else "Y001.main"
    if case == "immediate":
        sources["P"] = "D002.main"
    for a in ARMS:
        require(row["source_" + a] == sources[a], f"Wrong stored path at {key}/{a}")
        parent = ALIASES[case].get(a, "")
        require(row["alias_of_" + a] == parent, f"Wrong alias at {key}/{a}")
        if parent:
            for prefix in ("success_", "steps_", "corrections_"):
                require(row[prefix + a] == row[prefix + parent], f"Inconsistent copy at {key}/{a}")
        y, timeout = int(row["success_" + a]), int(row["timeout_" + a])
        end = int(row["steps_" + a])
        changes = int(row["corrections_" + a])
        calls = int(row["searches_" + a])
        require(y in (0, 1) and timeout == 1-y, f"Missing outcome at {key}/{a}")
        require(1 <= end <= 300 and (y or end == 300), f"Endpoint at {key}/{a}")
        require(0 <= changes <= calls <= (end+4)//5, f"Search count at {key}/{a}")
        if a == "B":
            require(calls == 0, f"Search by the unaided policy at {key}")
        if a == "B" or not active:
            require(changes == 0, f"Unexpected correction at {key}/{a}")
        else:
            available = (end-t+4)//5
            if a == "P" and reached:
                available -= 1
            require(1 <= changes <= available, f"Too many corrections at {key}/{a}")
            if a in "ST":
                want = 1 + int(a == "T" and case == "immediate")
                require(changes == want, f"Schedule at {key}/{a}")


def repeated_help(rows, follow):
    eligible = {k for k, v in rows.items() if v["activated"] == "1"}
    require(set(follow) == eligible, "Unmatched continuation histories")
    result = Counter()
    for key, r in follow.items():
        source = rows[key]
        first = int(source["first_step"])
        allowed = first + 10  # P suppresses the decision at first + 5.
        require(int(r["first_step"]) == first and int(r["first_permitted"]) == allowed,
                f"Wrong post-pause clock at {key}")
        require(int(source["steps_P"]) > allowed, f"No next opportunity at {key}")
        changed = r["next_change_P"]
        require(bool(changed) == (int(source["corrections_P"]) > 1), f"Re-entry at {key}")
        if changed:
            require(int(changed) in range(allowed, int(source["steps_P"]), 5), f"Re-entry step at {key}")
        at_return = r["P_alarm_at_return"]
        require(at_return in ("0", "1") and (changed != str(allowed) or at_return == "1"),
                f"Correction without a measured alarm at {key}")
        if source["case"] == "immediate":
            category = "first" if changed == str(allowed) else "later" if changed else "none"
            result[key[0], category] += 1
    return {q: [result[q, tag] for tag in ("first", "later", "none")] for q in TASK}


def pair(group, a, b):
    d = Counter(int(r["success_"+a]) - int(r["success_"+b]) for r in group)
    return d[1], d[-1]


def mcnemar(g, l):
    """Two-sided conditional binomial test on the discordant starts."""
    n = g + l
    return min(1., 2 * sum(math.comb(n, j) for j in range(min(g, l) + 1)) / (2**n))


def verify_contrasts(rows, results):
    for q in TASK:
        task = [r for (t, _), r in rows.items() if t == q]
        selected = [r for r in task if r["activated"] == "1"]
        immediate = [r for r in task if r["case"] == "immediate"]
        for pop, group in (("all", task), ("activated", selected), ("immediate", immediate)):
            expected = results["contrasts"][str(q)][pop]
            n = len(group)
            require(expected["starts"] == n, f"Denominator at {q}/{pop}")
            for a in ARMS:
                count = sum(int(r["success_"+a]) for r in group)
                require(expected["success"][a]["count"] == count, f"Success count {q}/{pop}/{a}")
            for name, result in expected["contrasts"].items():
                if name == "(F-P)-(T-S)":
                    v = [sum(int(r["success_"+a]) * sign for a, sign in zip("FPTS", (1,-1,-1,1)))
                         for r in group]
                else:
                    a, b = name.split("-")
                    v = [int(r["success_"+a]) - int(r["success_"+b]) for r in group]
                require(result["gain"] == sum(d > 0 for d in v), f"Gains on {name}")
                require(result["loss"] == sum(d < 0 for d in v), f"Losses on {name}")
                require(abs(sum(v)/n - result["difference"]) < 1.e-12, f"Estimate on {name}")


def gate(group, decision):
    """Test S vs B only after a significant S vs F result that favors S."""
    go = True
    for name, comparator in (("primary", "F"), ("second", "B")):
        result = decision[name]
        require(result["tested"] == go and result["contrast"] == "S-"+comparator, name)
        if not go:
            require("p" not in result, "Unexpected second test")
            break
        g, l = pair(group, "S", comparator)
        p = mcnemar(g, l)
        require((result["gain"], result["loss"]) == (g, l), name)
        require(math.isclose(result["p"], p, rel_tol=1.e-12), f"p-value for {name}")
        go = (g > l and p <= .05)


def recount():
    verified_files()
    rows = records("timing.csv")
    require(set(rows) == {(q, i) for q, n in N.items() for i in range(n)}, "Incomplete roster")
    for key, row in rows.items():
        check_start(key, row)
    results = json.loads((ROOT / "results" / "timing.json").read_text(encoding="utf-8"))
    require(results["input_sha256"] == sha256((ROOT/"data"/"timing.csv").read_bytes()).hexdigest(),
            "Timing results and input differ")
    verify_contrasts(rows, results)
    gate([r for (t, _), r in rows.items() if t == 2], results["decision"])
    returns = repeated_help(rows, records("after_pause.csv"))
    return rows, results, returns


def rerun(stats):
    """Regenerate the frozen output, comparing the entire nested result, not just its p-values."""
    from timing import analysis

    def compare(a, b, name):
        if isinstance(a, dict):
            require(isinstance(b, dict) and set(a) == set(b), f"Keys at {name}")
            for k in a:
                compare(a[k], b[k], f"{name}/{k}")
        elif isinstance(a, list):
            require(isinstance(b, list) and len(a) == len(b), f"List at {name}")
            for i, (v, w) in enumerate(zip(a, b)):
                compare(v, w, f"{name}/{i}")
        elif type(a) is float:
            require(type(b) in (float, int) and math.isfinite(b), f"Numeric type at {name}")
            require(math.isclose(a, b, rel_tol=1.e-8, abs_tol=1.e-9), f"Value at {name}")
        else:
            require(type(a) is type(b) and a == b, f"Value at {name}")

    path = ROOT / "data" / "timing.csv"
    result = analysis.analyse(analysis.read(path))
    result["input_sha256"] = sha256(path.read_bytes()).hexdigest()
    compare(stats, result, "timing")
    print("Frozen analysis matches, including paired and layout resampling.")


def signed_points(value):
    """Round ties away from zero for agreement with the printed tables."""
    from decimal import Decimal, ROUND_HALF_UP
    points = Decimal(str(round(value, 12))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(points, "+.2f")


def display(results, returns):
    for q, name in TASK.items():
        table = results["contrasts"][str(q)]["all"]
        counts = "  ".join(f"{a} {table['success'][a]['count']}" for a in ARMS)
        print(f"{name.capitalize()} | {N[q]} starts | {counts}")
        for comp in ("S-F", "S-B", "P-F", "S-P"):
            c = table["contrasts"][comp]
            print(f"  {comp}: {c['gain']} gains, {c['loss']} losses ({signed_points(c['extra_per_100'])} points)")
        i, l, z = returns[q]
        print(f"  After pausing an immediate correction: {i} returned at first opportunity, "
              f"{l} later, {z} never")
    for key in ("primary", "second"):
        test = results["decision"][key]
        if test["tested"]:
            print(f"Cabinet {test['contrast']} exact p = {test['p']:.6g}")


def example(row):
    display_task = TASK[int(row["task"])]
    print(f"{display_task.capitalize()} {row['root']} | layout {row['layout']}")
    if row["activated"] == "1":
        print(f"First correction {row['first_step']}, next query {row['next_step']}, case {row['case']}")
    else:
        print("No correction. All policies follow the same trajectory.")
    for a in ARMS:
        goal = "placed" if row["success_"+a] == "1" else "timed out"
        print(f"  {a} | {goal:>9} at step {row['steps_'+a]:>3} | "
              f"{row['corrections_'+a]:>2} corrections | recorded path {row['source_'+a]}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("start", type=int, nargs="?")
    p.add_argument("--task", choices=TASK.values(), default="cabinet")
    p.add_argument("--resample", action="store_true", help="check the full frozen analysis (NumPy)")
    args = p.parse_args()
    inputs, stats, posthoc = recount()
    if args.resample:
        rerun(stats)
    if args.start is None:
        display(stats, posthoc)
    else:
        number = next(q for q in TASK if TASK[q] == args.task)
        if (number, args.start) not in inputs:
            p.error(f"Choose a {args.task} start in 0–{N[number]-1}.")
        example(inputs[number, args.start])
