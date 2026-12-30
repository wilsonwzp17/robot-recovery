"""Rebuild all paper figures in one command. No network, training or simulation."""
from pathlib import Path

from plotting.common import style
from plotting.counts import accounting
from plotting.method import architecture
from plotting.paper import trajectories, pilot, schedules, contrasts

NAMES = {
    "01": "figure-1-rack-bottle-height",
    "02": "figure-2-handoff-effect-on-success",
    "03": "figure-3-recovery-schedules",
    "04": "figure-4-paired-policy-effects",
    "M1": "method-controller-timing",
    "S8": "paired-cabinet-counts"
}
BUILDERS = {"01": trajectories, "02": pilot, "03": schedules,
            "04": contrasts, "M1": architecture, "S8": accounting}


def build(ids=tuple(BUILDERS), folder=Path(__file__).parent / "figures"):
    with style():
        for label in ids:
            art = BUILDERS[label]()
            art.name = NAMES[label]
            art.render(folder)
            print(NAMES[label])


if __name__ == "__main__":
    build()
