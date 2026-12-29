"""Create the two diagnostic figures and their vector versions from the checked tables."""
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from reproduce import bootstrap_histograms, first_effects
from study import ROOT, TASKS, Study, check_hashes

WIDTH = 7.1  # inches, about 180 mm at publication size
DPI = 320
INK = "#18232e"
RULE = "#a8b1b9"
GRID = "#e3e7eb"
STOP = "#006b9f"
KEEP = "#c45219"
TIE = "#84909b"
COLORS = {"CB": STOP, "CF": KEEP}
STYLES = {"CB": "solid", "CF": (0, (3.5, 2))}
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 8.5, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": .68, "axes.edgecolor": INK, "axes.labelcolor": INK,
    "axes.labelsize": 9, "axes.axisbelow": True,
    "xtick.color": INK, "ytick.color": INK, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "xtick.major.size": 3, "ytick.major.size": 3,
    "xtick.major.width": .65, "ytick.major.width": .65,
    "xtick.major.pad": 3, "ytick.major.pad": 3, "legend.frameon": False,
    "lines.solid_capstyle": "round", "lines.dash_capstyle": "butt",
    "pdf.fonttype": 42, "pdf.compression": 9,
    "figure.facecolor": "white", "savefig.facecolor": "white",
    "path.simplify": False,
}


def save(fig, name):
    directory = ROOT / "figures"
    directory.mkdir(exist_ok=True)
    fig.savefig(directory / f"{name}.png", dpi=DPI, metadata={"Software": "Matplotlib"})
    metadata = {"Creator": "Matplotlib", "CreationDate": None, "ModDate": None, "Producer": None}
    fig.savefig(directory / f"{name}.pdf", metadata=metadata)
    plt.close(fig)


def panel(ax, letter, name):
    ax.text(0, 1.05, letter, fontsize=10, weight="bold", va="baseline",
            ha="left", transform=ax.transAxes)
    ax.annotate(name, xy=(0, 1.05), xycoords="axes fraction", xytext=(14, 0),
                textcoords="offset points", fontsize=9.35, va="baseline",
                ha="left", annotation_clip=False)


def series(s, start, row, cell):
    """Step zero is the next query after the shared five-step correction."""
    zero = s.starts["rack", start]["first_step"] + 5
    steps = range(zero, row["end_" + cell] + 1)
    return [s.height[start, row["future"], cell, step]["height_cm"] for step in steps]


def trajectories(s):
    """Show every trajectory. The last point is the true endpoint in each run."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.83), sharex=True, sharey=True)
    fig.subplots_adjust(left=.089, right=.976, top=.774, bottom=.205, wspace=.125)
    for ax, letter, start in zip(axes, "ab", (105, 39)):
        rows = sorted(s.first["rack", start], key=lambda row: row["future"])
        panel(ax, letter, f"Rack {start}")
        ax.set(xlim=(-2, 260), ylim=(-11, 33), xticks=range(0, 251, 50), yticks=(-10, 0, 10, 20, 30))
        ax.grid(axis="y", color=GRID, lw=.52)
        for cell in ("CB", "CF"):
            placed = sum(r[cell] for r in rows)
            for row in rows:
                h = series(s, start, row, cell)
                ax.plot(range(len(h)), h, color=COLORS[cell], ls=STYLES[cell], lw=.87, alpha=.62)
                if row[cell]:
                    ax.scatter(len(h) - 1, h[-1], color=COLORS[cell], marker="o", ec="white",
                               lw=.45, s=13, zorder=4)
            # The two completion counts use the same line keys as the trajectories.
            left = .59 if cell == "CB" else .83
            ax.plot([left - .085, left - .01], [1.071]*2, color=COLORS[cell], lw=1.5,
                    ls=STYLES[cell], transform=ax.transAxes, clip_on=False)
            ax.text(left + .006, 1.05, f"{placed}/{len(rows)}", fontsize=8.6, va="baseline",
                    transform=ax.transAxes)
    axes[0].set_ylabel("Center height change (cm)")
    fig.text(.53, .027, "Simulation steps after the first correction", ha="center", va="bottom", size=9)
    handles = [Line2D([], [], color=COLORS[c], ls=STYLES[c], lw=1.55) for c in ("CB", "CF")]
    handles.append(Line2D([], [], color=INK, ls="", marker="o", markersize=4.0))
    fig.legend(handles, ["Hand back control", "Allow further corrections", "Goal reached"],
               loc="upper center", bbox_to_anchor=(.53, 1.0), ncol=3, columnspacing=2,
               handlelength=2.5, handletextpad=.55, borderpad=.25)
    save(fig, "figure-1-rack-bottle-height")


def distribution(s):
    """Keep each dot at its exact integer difference. Stack ties perpendicular to that axis."""
    counts = list(s.first_counts())
    histograms = bootstrap_histograms()
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(WIDTH, 2.91), gridspec_kw={"width_ratios": (1.39, 1)}
    )
    fig.subplots_adjust(left=.112, right=.956, top=.856, bottom=.196, wspace=.165)
    panel(left, "a", "Individual starts")
    panel(right, "b", "Mean difference (95% CI)")
    for ax in (left, right):
        ax.set(ylim=(-.555, 1.555))
        ax.spines["left"].set_visible(False)
        ax.axvline(0, color=RULE, lw=.65, ls=(0, (3, 3)), zorder=0)
        ax.axhline(.5, lw=.5, color=GRID)
    left.set(xlim=(-8.62, 8.62), yticks=(1, 0), yticklabels=("Cabinet", "Rack"),
             xticks=range(-8, 9, 2), xlabel="Difference in placements (out of 8)")
    left.tick_params(axis="y", length=0, labelsize=9, pad=7)
    right.set(xlim=(-13, 43), yticks=[], xticks=range(-10, 41, 10),
              xlabel="Difference in success (percentage points)")
    for task, y in zip(TASKS, (1, 0)):
        data = [r for r in counts if r["task"] == task]
        hist = Counter(r["stop_after_taking"] for r in data)
        for delta, n in sorted(hist.items()):
            fill = STOP if delta > 0 else KEEP if delta < 0 else TIE
            ys = [y + (j - (n - 1) / 2) * .058 for j in range(n)]
            left.scatter([delta] * n, ys, color=fill, s=10, edgecolors="none", zorder=2)
        # The interval is the original whole-start bootstrap, not a CI over 256 independent draws.
        effect = first_effects(counts, task, histograms)["effects"]["stop_after_taking"]
        lo, hi = effect["pilot_95_points"]
        avg = effect["difference_points"]
        right.plot([lo, hi], [y, y], color=INK, marker="|", lw=1, ms=5)
        right.plot(avg, y, "D", color=INK, ms=4)
        label = f"{avg:+.1f}  [{lo:.1f}, {hi:.1f}]".replace("-", "−")
        right.text(15, y + .16, label, ha="center", va="bottom", color=INK, size=8.5,
                   bbox=dict(boxstyle="square,pad=.12", fc="white", ec="none"))

    rack = {x["start"]: x["stop_after_taking"] for x in counts if x["task"] == "rack"}
    for start in (39, 105):
        x = rack[start]
        left.annotate(f"Rack {start}", xy=(x, 0), xytext=(x * .735, .24), fontsize=8,
                      va="center", ha="center", arrowprops=dict(arrowstyle="-", color=RULE, lw=.6))
    save(fig, "figure-2-handoff-effect-on-success")


if __name__ == "__main__":
    check_hashes()
    study = Study.load()
    with plt.rc_context(STYLE):
        trajectories(study)
        distribution(study)
