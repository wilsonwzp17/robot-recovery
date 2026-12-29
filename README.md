# When should a robot recovery controller step back?

In 1,280 simulated attempts to put a bottle on a cabinet, a robot succeeded **989 times on its own**. Giving a learned controller permission to correct the robot throughout each attempt cut that to **891**.

I tested two ways of handing control back. A pause for just the next decision recovered two successes on balance. Letting the robot finish on its own after one correction recovered **92**. That still left it six behind the unaided policy.

[Five-policy results](TIMING.md) · [Original study](STUDY.md) · [Reproduce the numbers](REPRODUCING.md)

## Two starts that led to the question

In the earlier pilot, a robot arm had 300 steps to put a wine bottle on a rack. On start 105, it ran out of time both on its own and with help. Those matching outcomes hid something interesting.

I kept the first correction fixed and compared the two ways of finishing with eight paired draws of future randomness. On start 105, the robot placed the bottle eight times when help stopped and zero times when help stayed available. On start 39, keeping help available won all eight pairs.

![Bottle height during eight paired runs per start. Returning control won 8–0 on rack 105 and lost 0–8 on rack 39. Dots mark placements.](figures/figure-1-rack-bottle-height.png)

**Figure 1. Bottle height on the rack task.** Height tracks the bottle’s center as it tilts. Time zero is the end of the first correction, at step 45 on start 105 and step 50 on start 39. Dots mark successful placements. On start 39, the bottle’s center rose 20.1 cm in one run that still timed out. [Full-size PNG](figures/figure-1-rack-bottle-height.png) · [Vector PDF](figures/figure-1-rack-bottle-height.pdf)

These were the two most extreme rack cases. Across both tasks, the [pilot](STUDY.md) sampled 32 corrected starts per task without using their outcomes, then replayed eight matched continuations per condition. Handing back control improved the observed success rate by 21.9 points on the cabinet and 5.5 on the rack. The cabinet result was exploratory.

![Handoff increased the number of successful placements on 16 cabinet starts and decreased it on two. For the rack those counts were nine and seven. Only the cabinet interval excludes zero.](figures/figure-2-handoff-effect-on-success.png)

**Figure 2. Effect of handing back control.** Each dot shows the difference in successful placements out of eight paired trials. Positive values favor handing back control. Diamonds show task means and bars show 95% intervals from resampling whole starts. [Full-size PNG](figures/figure-2-handoff-effect-on-success.png) · [Vector PDF](figures/figure-2-handoff-effect-on-success.pdf)

## Would pausing for one decision be enough?

On rack 105 the controller intervened again immediately in all eight continuations with help. On rack 39 it waited another turn. To separate a single pause from stopping for good, I compared five policies on fresh [LIBERO-Goal](https://arxiv.org/abs/2306.03310) starts. The underlying [π₀.₅ policy](https://arxiv.org/abs/2504.16054) and recovery models stayed fixed.

![The permission schedule for each policy and the success rates on the cabinet and rack tasks. Stopping after one correction and allowing only the next opportunity both finished ahead of unrestricted recovery.](figures/figure-3-recovery-schedules.png)

**Figure 3. When each policy could intervene.** Filled squares permit help. Each query comes five simulation steps after the last. The bars are 95% intervals for individual success rates. The [paired comparisons](TIMING.md#what-changed-on-the-cabinet) account for the shared starts. [Full-size PNG](figures/figure-3-recovery-schedules.png) · [Vector PDF](figures/figure-3-recovery-schedules.pdf)

Stopping after one correction gained 103 cabinet placements and lost 11 versus unrestricted recovery, an increase of **7.19 percentage points** (95% interval +5.63 to +8.75). Against the unaided policy, it gained 63 and lost 69. The experiment establishes a cost of continued intervention by this controller. It leaves open whether recovery helps over an already capable policy.

## Try it

Python 3.11 or later is enough for the offline recount. Cabinet starts 481 and 178 begin on the same layout and illustrate opposite outcomes.

```sh
python3 timing_check.py 481
python3 timing_check.py 178
python3 reproduce.py
```

[Results for all 1,440 starts](data/timing.csv) · [Methods and limits](TIMING.md) · [Reproduction guide](REPRODUCING.md)
