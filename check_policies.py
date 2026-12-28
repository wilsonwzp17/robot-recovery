"""Independent finite branch check for the prospective recovery-timing comparison.

The model is a binary history tree. A node can end the trial, lack a qualifying
correction, or offer a correction and an ordinary action with different futures.
A path records 1 for an accepted correction and 0 for an ordinary action.
B is the base actor, F unrestricted recovery, S a one-correction cap.
P pauses recovery at the next query only, T allows it only at that query.
D skips correction j and leaves the controller enabled. Y accepts it and stops.
This is a logic check. It never loads a model or simulator.
"""
from collections import Counter
from functools import lru_cache
from itertools import product


@lru_cache(None)
def histories(depth):
    if depth == 0:
        return (None,)
    next_states = histories(depth - 1)
    ordinary_only = tuple((False, nxt, None) for nxt in next_states)
    both = tuple((True, a, b) for a, b in product(next_states, repeat=2))
    return (None,) + ordinary_only + both


def direct(tree, policy):
    accepted = []
    first = None
    while tree is not None:
        qualifies, ordinary, corrected = tree
        step = len(accepted)
        if first is None:
            allow = policy != "B"
        else:
            next_query = step == first + 1
            allow = {"B": False, "F": True, "S": False,
                     "P": not next_query, "T": next_query}[policy]
        change = bool(qualifies and allow)
        if change and first is None:
            first = step
        accepted.append(int(change))
        tree = corrected if change else ordinary
    return tuple(accepted)


def fork(tree, operation, j):
    full = direct(tree, "F")
    positions = [t for t, sent in enumerate(full) if sent]
    assert 1 <= j <= len(positions)
    t = positions[j - 1]
    # Copy only the factual prefix. The nominal or assisted tail runs live.
    prefix = full[:t]
    for decision in prefix:
        tree = tree[2 if decision else 1]
    assert tree[0]
    if operation == "D":
        return prefix + (0,) + direct(tree[1], "F")
    assert operation == "Y"
    return prefix + (1,) + direct(tree[2], "B")


def check():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    count = Counter()
    for tree in histories(4):
        paths = {p: direct(tree, p) for p in "BSPTF"}
        f = paths["F"]
        if not any(f):
            assert len(set(paths.values())) == 1
            count["never"] += 1
            continue
        assert paths["S"] == fork(tree, "Y", 1)
        u = f.index(1) + 1
        if u == len(f):
            assert paths["S"] == paths["P"] == paths["T"] == f
            count["terminal"] += 1
        elif f[u]:
            assert paths["P"] == fork(tree, "D", 2)
            assert paths["T"] == fork(tree, "Y", 2)
            count["immediate"] += 1
        else:
            assert paths["P"] == f and paths["T"] == paths["S"]
            count["gap"] += 1
            if sum(f) >= 2:
                assert paths["P"] != fork(tree, "D", 2)
                count["delayed_second"] += 1
    assert sum(count[k] for k in ("never", "terminal", "immediate", "gap")) == len(histories(4))
    return len(histories(4)), dict(count)


if __name__ == "__main__":
    n, counts = check()
    print(f"{n:,} finite trees agree through four queries.")
    print(f"{counts['delayed_second']:,} show why skipping correction 2 differs "
          "from pausing at the query immediately after the first correction.")
