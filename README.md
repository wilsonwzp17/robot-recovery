# When should a robot recovery controller step back?

A robot arm had 300 steps to put a wine bottle on a rack. On start 105, it ran out of time on its own. It also ran out of time with a learned controller helping it.

At step 40, the controller replaced a five-step command from the policy. I wanted to know what would happen if it made that one correction and then gave control back.

Starting from that decision, the simulator replayed eight pairs of possible futures. In each pair, the first correction was identical. **The robot placed the bottle eight times when help stopped and zero times when help stayed available.**

On start 39, keeping help available won all eight pairs.

![Bottle height during eight paired runs per start. Returning control won 8–0 on rack 105 and lost 0–8 on rack 39. Dots mark placements.](figures/figure-1-rack-bottle-height.png)

**Figure 1. Bottle height on the rack task.** Time zero is the end of the first correction, at step 45 on start 105 and step 50 on start 39. Dots mark successful placements. On start 39, one run lifted the bottle almost 24 cm and still timed out. [Full-size PNG](figures/figure-1-rack-bottle-height.png) · [Vector PDF](figures/figure-1-rack-bottle-height.pdf)

These are the two most extreme rack examples. Checking only the runs where assistance changed the outcome would have missed both. The original runs tied on each start, with two failures on 105 and two successes on 39.

## How common was this?

Across 320 simulated starts in [LIBERO-Goal](https://arxiv.org/abs/2306.03310), a frozen [π₀.₅ policy](https://arxiv.org/abs/2504.16054) got help on 44 cabinet starts and 132 rack starts. From those, 32 per task were sampled without using the outcomes. Each was replayed with eight paired draws of future randomness.

| After taking the first correction | Hand control back | Keep help available | Difference in success, 95% interval |
|---|---:|---:|---:|
| Cabinet | 106/256 | 50/256 | **+21.9 points** (+10.2 to +34.4) |
| Rack | 121/256 | 107/256 | **+5.5 points** (−6.2 to +17.6) |

![Handoff increased the number of successful placements on 16 cabinet starts and decreased it on two. For the rack those counts were nine and seven. Only the cabinet interval excludes zero.](figures/figure-2-handoff-effect-on-success.png)

**Figure 2. Effect of handing back control.** Each dot shows the difference in successful placements out of eight paired trials. Positive values favor handing back control. Diamonds show task means and bars show 95% intervals from resampling whole starts. [Full-size PNG](figures/figure-2-handoff-effect-on-success.png) · [Vector PDF](figures/figure-2-handoff-effect-on-success.pdf)

The cabinet result is exploratory. [The four-way comparison](STUDY.md#what-if-the-controller-stepped-back-after-one-correction) leaves open whether a single correction helps compared with no assistance at all.

In my [original experiment](STUDY.md#could-the-planner-spot-a-bad-correction), I tested whether the planner’s own scores could flag harmful corrections. Across 320 starts, the veto gained one success and lost one.

## Was the next move the problem?

On start 105 the controller intervened again immediately in all eight replays. On start 39 it waited one more turn. Would a pause for just one decision be enough? A [separate five-policy study](TIMING.md) tests that question on fresh starts. Its results are pending.

[Study and limitations](STUDY.md) · [Results by start](results/by_start.csv) · [Reproduction guide](REPRODUCING.md)

## Try it

Python 3.11 or later is enough to inspect either case and check the numbers offline after cloning.

```sh
python3 example.py 105
python3 example.py 39
python3 reproduce.py
```
