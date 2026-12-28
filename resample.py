"""Recreate the pilot sampling order and bootstrap histograms. Requires NumPy."""
from collections import Counter
import argparse
import csv
import hashlib
import io
import json

import numpy as np

from study import ROOT, Study, require


# Keep the original stream names. Signs follow CONTRASTS in study.py.
KEYS = {
    "stop_after_taking": "F_minus_B_after_C",
    "stop_after_skipping": "F_minus_B_after_A",
    "take_then_stop": "B_finish",
    "take_then_continue": "F_finish",
}


def generator(stream, **fields):
    info = dict(v=1, master=261019579, stream=stream, f={"phase": "pilot", **fields})
    key = json.dumps(info, sort_keys=True, separators=(",", ":")).encode()
    seed = int.from_bytes(hashlib.sha256(key).digest(), "big")
    return np.random.Generator(np.random.PCG64(seed))


def build(study):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["task", "contrast", "difference_total", "frequency"])
    for task, number in (("cabinet", 2), ("rack", 9)):
        order = generator("first_change_order", task=number).permutation(160)
        selected = [int(i) for i in order if study.starts[task, i]["corrections"]][:32]
        expected = sorted((r for r in study.first_counts() if r["task"] == task),
                          key=lambda r: r["draw"])
        require(selected == [r["start"] for r in expected], f"First sample for {task}")
        repeat = generator("repeat_pick", task=number).permutation(160)[:100]
        require(set(repeat) == {r for t, r in study.repeats if t == task}, f"Repeats for {task}")
        for contrast, key in KEYS.items():
            gen = generator("bootstrap", contrast=f"a20/first/1.0/{key}/{number}")
            contrasts = np.array([r[contrast] for r in expected])
            idx = gen.integers(0, 32, (10000, 32))
            totals = contrasts[idx].sum(axis=1)
            for total, frequency in sorted(Counter(totals.tolist()).items()):
                w.writerow([task, contrast, total, frequency])
    return out.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the saved histogram")
    args = parser.parse_args()
    result = build(Study.load())
    path = ROOT / "data" / "bootstrap.csv"
    if args.write:
        path.write_bytes(result)
    require(result == path.read_bytes(), "Resampling differs from the saved histogram")
    print("Both sampled cohorts and all eight sets of 10,000 paired resamples match.")


if __name__ == "__main__":
    main()
