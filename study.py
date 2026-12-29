"""Read and cross-check the completed bottle-placement experiments. No simulator needed."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import csv
import math

ROOT = Path(__file__).resolve().parent
TASKS = ("cabinet", "rack")
ARMS = ("AB", "CB", "AF", "CF")
FILES = ("starts", "first", "skips", "retests", "repeats", "late", "height")
FLOATS = {"height_cm", "base_change_cm", "axis_z_change", "first_five", "all_ten", "with_nominal_tail"}
CONTRASTS = {
    "stop_after_taking": ("CB", "CF"),
    "stop_after_skipping": ("AB", "AF"),
    "take_then_stop": ("CB", "AB"),
    "take_then_continue": ("CF", "AF"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_hashes(folder=ROOT / "data"):
    expected = {}
    for line in (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ")
        require(name not in expected, f"Repeated digest for {name}")
        expected[name] = digest
    names = {f"{name}.csv" for name in FILES + ("bootstrap",)}
    names.add("validation.json")
    require(set(expected) == names, "Incomplete or unexpected checksum list")
    for name, digest in expected.items():
        require(sha256((folder / name).read_bytes()).hexdigest() == digest,
                f"Checksum mismatch for {name}")


def table(name, folder=ROOT / "data"):
    def parse(key, value):
        if key in {"task", "finish", "contrast"}:
            return value
        if value == "":
            return None
        return float(value) if key in FLOATS else int(value)

    with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        require(rows.fieldnames and len(set(rows.fieldnames)) == len(rows.fieldnames),
                f"Bad header in {name}")
        for i, row in enumerate(rows, 2):
            require(None not in row and None not in row.values(), f"Width in {name}:{i}")
            yield {key: parse(key, value) for key, value in row.items()}


def keyed(rows, *columns):
    result = {}
    for row in rows:
        key = tuple(row[col] for col in columns)
        require(key not in result, f"Repeated row {key}")
        result[key] = row
    return result


def by_start(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["task"], row["start"]].append(row)
    return dict(groups)


def binary(row, *fields):
    for key in fields:
        require(row[key] in (0, 1), f"Invalid {key} in {row}")


def endpoint(row, key):
    binary(row, key)
    end = row["end_" + key]
    require(1 <= end <= 300 and (row[key] or end == 300), f"Invalid endpoint in {row}")


@dataclass
class Study:
    starts: dict
    first: dict
    skips: dict
    retests: dict
    repeats: dict
    late: dict
    height: dict

    @classmethod
    def load(cls, folder=ROOT / "data"):
        starts = keyed(table("starts", folder), "task", "start")
        first, skips, retests = (by_start(table(k, folder)) for k in ("first", "skips", "retests"))
        repeats = keyed(table("repeats", folder), "task", "start")
        late = keyed(table("late", folder), "task", "start", "correction")
        height = keyed(table("height", folder), "start", "future", "finish", "step")
        study = cls(starts, first, skips, retests, repeats, late, height)
        study.validate()
        return study

    def validate(self):
        want = {(task, i) for task in TASKS for i in range(160)}
        require(set(self.starts) == want, "Expected both sets of 160 starts")
        for key, r in self.starts.items():
            binary(r, *"BFGMR")
            k = r["corrections"]
            require(0 <= k <= 60 and 0 <= r["late"] <= k, f"Correction count at {key}")
            if k:
                t = r["first_step"]
                require(t in range(0, 300, 5) and t + 5 * k <= 300, f"Clock at {key}")
                binary(r, "immediate")
                require(not r["immediate"] or k >= 2, f"Immediate repeat at {key}")
            else:
                require(r["first_step"] is None and r["immediate"] is None and r["B"] == r["F"],
                        f"Uncorrected path at {key}")
            require(bool(r["late"]) == bool(r["vetoes"]), f"Veto count at {key}")
            if r["late"]:
                binary(r, "first_veto_only")
                require(r["vetoes"] != 1 or r["first_veto_only"] == r["G"], f"One veto at {key}")
            else:
                require(r["first_veto_only"] is None and r["G"] == r["F"], f"Unchanged at {key}")
        for task in TASKS:
            require(len({r["layout"] for (t, _), r in self.starts.items() if task == t}) == 10,
                    f"Layout count for {task}")
            draws = sorted(group[0]["draw"] for (t, _), group in self.first.items() if task == t)
            require(draws == list(range(1, 33)), f"First-correction sample for {task}")
            require(sum(t == task for t, _ in self.repeats) == 100, f"Repeat sample for {task}")
        for key, group in self.first.items():
            require(self.starts[key]["corrections"] > 0, f"No first correction at {key}")
            require(len({x["draw"] for x in group}) == 1, f"Sample order at {key}")
            require(sorted(x["future"] for x in group) == list(range(1, 9)), f"Futures at {key}")
            for row in group:
                for cell in ARMS:
                    endpoint(row, cell)
                    require(row["end_" + cell] > self.starts[key]["first_step"], f"End at {key}")
                n = row["corrections_CF"]
                second = row["second_step_CF"]
                first = self.starts[key]["first_step"]
                require(1 <= n <= (row["end_CF"] - first + 4) // 5, f"Repeat count at {key}")
                require((n == 1 and second is None) or
                        (n > 1 and second in range(first + 5, row["end_CF"], 5)),
                        f"Timing of second correction at {key}")
        for key, row in self.repeats.items():
            require(key in self.starts, f"Repeat outside pilot at {key}")
            binary(row, "B", "F")
        self._check_skips()
        self._check_late()
        self._check_heights()

    def _check_skips(self):
        discordant = {key for key, r in self.starts.items() if r["B"] != r["F"]}
        require(set(self.skips) == discordant, "Every disagreement needs a skip audit")
        eligible = {}
        for key, group in self.skips.items():
            start = self.starts[key]
            ordered = sorted(group, key=lambda row: row["correction"])
            clock = [x["step"] for x in ordered]
            require(clock == sorted(set(clock)) and clock[0] == start["first_step"], f"Clock at {key}")
            require(len(ordered) == start["corrections"], f"Missing skip at {key}")
            for i, r in enumerate(ordered, 1):
                endpoint(r, "skip")
                require(r["correction"] == i and r["step"] in range(0, r["end_skip"], 5),
                        f"Bad skip index at {key}")
                require(r["late"] == int((*key, i) in self.late), f"Trigger mismatch at {key}")
                if r["skip"] != start["F"]:
                    eligible.setdefault(key, i)
        require(set(eligible) == set(self.retests), "Retest sample differs from first flips")
        for key, group in self.retests.items():
            require(sorted(r["future"] for r in group) == list(range(1, 9)), f"Retest futures at {key}")
            for row in group:
                binary(row, "skip", "keep")
                require(row["correction"] == eligible[key], f"Retest is not the earliest flip at {key}")

    def _check_late(self):
        counts = Counter(key[:2] for key in self.late)
        require(set(counts) <= set(self.starts), "Unmatched late trigger")
        for key, r in self.starts.items():
            require(counts[key] == r["late"], f"Late trigger count at {key}")
        for (task, start, j), row in self.late.items():
            require(1 <= j <= self.starts[task, start]["corrections"], "Bad trigger index")
            require(all(math.isfinite(row[k]) for k in ("first_five", "all_ten", "with_nominal_tail")),
                    "Non-finite score")
            require(row["first_five"] <= 1e-6 < row["all_ten"], "Trigger does not match rule G")

    def _check_heights(self):
        expected = set()
        for start in (39, 105):
            handoff = self.starts["rack", start]["first_step"] + 5
            for row in self.first["rack", start]:
                for finish in ("CB", "CF"):
                    key = start, row["future"], finish
                    require(self.height[(*key, handoff)]["height_cm"] == 0, f"Bad origin at {key}")
                    expected.update((*key, t) for t in range(handoff, row["end_" + finish] + 1))
        require(set(self.height) == expected, "Bottle trace incomplete or extends past endpoint")
        for key, row in self.height.items():
            # 7.9 cm from the body origin along the rotating bottle axis.
            delta = row["base_change_cm"] + 7.9 * row["axis_z_change"]
            require(math.isfinite(delta) and abs(row["axis_z_change"]) <= 2, f"Geometry at {key}")
            # The three columns are rounded to 8, 9 and 5 decimals, respectively.
            require(math.isclose(delta, row["height_cm"], rel_tol=0, abs_tol=5.02e-6),
                    f"Bottle center height at {key}")

    def first_counts(self):
        """Eight matched continuations of a history are one paired observation."""
        for (task, start), group in sorted(self.first.items()):
            counts = {c: sum(x[c] for x in group) for c in ARMS}
            yield dict(task=task, start=start, draw=group[0]["draw"], **counts,
                       **{name: counts[a] - counts[b] for name, (a, b) in CONTRASTS.items()})
