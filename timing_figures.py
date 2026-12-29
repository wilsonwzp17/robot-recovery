"""Plot the frozen five-policy study. Inputs are paired starts and their checked estimates."""

from figures import INK, GRID, RULE, STOP, KEEP, STYLE, WIDTH, panel, plt, save
from timing_check import recount

# Monitor permission at the first correction opportunity, the next query, and later.
SCHEDULE = {"B": "000", "S": "100", "P": "101", "T": "110", "F": "111"}
NAMES = {"B": "Policy alone", "S": "Stop after one", "P": "Pause once",
         "T": "Next query only", "F": "Full controller"}
COLORS = {"B": INK, "S": STOP, "P": KEEP, "T": STOP, "F": KEEP}
SHAPES = {"B": "s", "S": "o", "P": "D", "T": "D", "F": "o"}
TASKS = ("2", "9")


def schedule(report):
    """Two-sided marginal intervals for a rate. See Figure 4 for paired comparisons."""
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.48),
                             gridspec_kw={"width_ratios": (.92, 1, 1)})
    fig.subplots_adjust(left=.202, right=.973, bottom=.212, top=.802, wspace=.25)
    rules = axes[0]
    for ax in axes:
        ax.set_ylim(-.55, 4.55)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        for i in range(4):
            ax.axhline(i+.5, color=GRID, lw=.52, zorder=0)
    rules.set_xlim(-.52, 2.52)
    rules.set_xticks([0, 1, 2], ["First", "Next", "Later"])
    rules.tick_params(axis="x", length=0, pad=6)
    rules.spines["bottom"].set_visible(False)
    rules.set_yticks(range(5), [f"{a}   {NAMES[a]}" for a in reversed(SCHEDULE)])
    rules.tick_params(axis="y", labelsize=8, pad=6)
    panel(rules, "a", "Help allowed")
    for y, arm in enumerate(reversed(SCHEDULE)):
        for step, permission in enumerate(SCHEDULE[arm]):
            allowed = permission == "1"
            rules.scatter(step, y, s=31, marker="s", lw=.85, facecolor=INK if allowed else "white",
                          edgecolor=INK if allowed else RULE)
    for ax, task, letter, label in zip(axes[1:], TASKS, "bc", ("Cabinet", "Rack")):
        group = report["contrasts"][task]["all"]
        panel(ax, letter, f"{label} (n = {group['starts']:,})")
        for y, arm in enumerate(reversed(SCHEDULE)):
            data = group["success"][arm]
            lo, hi = (x * 100 for x in data["exact95"])
            center = data["rate"] * 100
            ax.plot([lo, hi], [y, y], lw=1.25, color=COLORS[arm], marker="|", ms=4)
            ax.plot(center, y, marker=SHAPES[arm], color=COLORS[arm], ms=4.4)
        ax.set_xlim(39, 83)
        ax.set_xticks((40, 50, 60, 70, 80))
        ax.set_xlabel("Success (%)")
        ax.grid(axis="x", color=GRID, lw=.46)
    save(fig, "figure-3-recovery-schedules")


COMPARISONS = [
    ("S-F", "Stop vs full"),
    ("S-B", "Stop vs unaided"),
    ("P-F", "Pause vs full"),
    ("S-P", "Stop vs pause"),
    ("T-S", "Next only vs stop"),
    ("(F-P)-(T-S)", "Interaction"),
]


def effects(report):
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.83))
    fig.subplots_adjust(left=.24, right=.964, top=.819, bottom=.226, wspace=.207)
    levels = (5.5, 4.5, 3, 2, 1, 0)
    for ax, task, letter, name in zip(axes, TASKS, "ab", ("Cabinet", "Rack")):
        data = report["contrasts"][task]["all"]
        panel(ax, letter, name)
        ax.set_ylim(-.57, 6.11)
        ax.set_xlim(-20, 34)
        ax.set_xticks((-20, -10, 0, 10, 20, 30))
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.axvline(0, color=RULE, lw=.75, ls=(0, (3, 2)), zorder=0)
        ax.axhline(3.75, color=GRID, lw=.8, zorder=0)
        for y, (key, _) in zip(levels, COMPARISONS):
            pair = key in ("S-F", "S-B")
            if pair:
                c = data["contrasts"][key]
                mean, interval = c["difference"], c["interval"]
            else:
                c = data["mechanism"][key]
                mean, interval = c["estimate"], c["simultaneous95"]
            color = STOP if pair else INK
            ax.plot([x * 100 for x in interval], [y, y], lw=1.15, color=color, marker="|", ms=4.2)
            ax.plot(mean * 100, y, marker="D" if pair else "o", color=color, ms=4.25)
    axes[0].set_yticks(levels, [s for _,s in COMPARISONS])
    axes[0].tick_params(axis="y", length=0, pad=8, labelsize=8.5)
    fig.text(.6, .025, "Paired difference in success (percentage points)", ha="center", va="bottom", size=9)
    save(fig, "figure-4-paired-policy-effects")


if __name__ == "__main__":
    _, estimates, _ = recount()
    with plt.rc_context(STYLE):
        schedule(estimates)
        effects(estimates)
