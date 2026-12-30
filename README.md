# When should a robot recovery controller step back?

In 1,280 simulated attempts to put a bottle on a cabinet, a robot succeeded **989 times on its own**. Giving a learned controller permission to correct the robot throughout each attempt cut that to **891**.

A pause lasting just one decision recovered **two placements on balance**. Stopping after the first correction recovered **92**, for a total of 983. That still left it six behind the unaided policy.

[Five-policy results](TIMING.md) · [Controller diagram](TIMING.md#the-query-clock) · [Original study](STUDY.md) · [Reproduce the numbers](REPRODUCING.md)

## Two starts that led to the question

In the earlier pilot, a robot arm had 300 steps to put a wine bottle on a rack. On start 105, it ran out of time both on its own and with help. A replay from the first correction told a different story.

I kept the first correction fixed and compared the two ways of finishing with eight paired draws of future randomness. On start 105, the robot placed the bottle eight times when help stopped and zero times when help stayed available. On start 39, keeping help available won all eight pairs.

![After the first correction, returning control wins 8–0 on rack 105 and loses 0–8 on rack 39. The latter includes a lift of 20.1 cm that still ends in timeout.](figures/figure-1-rack-bottle-height.png)

**Figure 1. The same handoff can help or hurt.** Time zero is the end of the first correction at step 45 on rack 105 and step 50 on rack 39. Each line tracks the change in height of a point 7.9 cm along the bottle axis, accounting for tilt. Circles mark placements and crosses mark timeouts at absolute step 300. Some traces coincide. One lift on rack 39 reached 20.1 cm above the starting point but still timed out. These two extreme cases were selected after inspection. [PDF](figures/figure-1-rack-bottle-height.pdf) · [SVG](figures/figure-1-rack-bottle-height.svg) · [PNG](figures/figure-1-rack-bottle-height.png)

How often did this happen? The [pilot](STUDY.md) sampled 32 corrected starts per task without using their outcomes. The larger handoff effect appeared on the cabinet, so that task became the primary comparison in a separate timing experiment.

![Handoff improved the count on 16 cabinet starts, tied on 14 and reduced it on two. Rack had nine increases, 16 ties and seven decreases. The rack interval includes zero.](figures/figure-2-handoff-effect-on-success.png)

**Figure 2. Handoff across the pilot sample.** After a shared first correction, each start had eight paired futures with and without further help. Bars count starts by the difference in placements, handoff minus continued help. Ties refer to equal totals. Diamonds show the mean change in success, +21.88 percentage points on cabinet and +5.47 on rack. Whiskers are pointwise 95% percentile intervals from 10,000 resamples of 32 whole starts per task. The pilot was exploratory. [PDF](figures/figure-2-handoff-effect-on-success.pdf) · [SVG](figures/figure-2-handoff-effect-on-success.svg) · [PNG](figures/figure-2-handoff-effect-on-success.png)

## Would pausing for one decision be enough?

On rack 105 the controller intervened again immediately in all eight continuations with help. On rack 39 it waited another turn. To separate a single pause from stopping for good, I compared five policies on fresh [LIBERO-Goal](https://arxiv.org/abs/2306.03310) starts drawn from the same ten layouts per task as the pilot. The underlying [π₀.₅ policy](https://arxiv.org/abs/2504.16054) and recovery models stayed fixed.

![Unaided B finished 989 cabinet placements, S stopped after one and finished 983, T allowed the next query only and finished 980, P paused once and finished 893, and full recovery F finished 891.](figures/figure-3-recovery-schedules.png)

**Figure 3. Who could intervene, and when.** The schedule determines whether help is allowed. A square in panel a permits a qualifying correction. A dash disables it. All assisted policies share the first correction when one occurs. The next query follows five steps later. A pause expires at that query even if the controller would have done nothing. Points and exact 95% binomial intervals show marginal placement rates on 1,280 fresh cabinet starts and 160 fresh rack starts. Each start contributes to all five policies. [PDF](figures/figure-3-recovery-schedules.pdf) · [SVG](figures/figure-3-recovery-schedules.svg) · [PNG](figures/figure-3-recovery-schedules.png)

Stopping after one correction gained 103 cabinet placements and lost 11 versus unrestricted recovery, an increase of **7.19 percentage points** (95% interval +5.63 to +8.75). Against the unaided policy, it gained 63 and lost 69. The result supports withdrawing help from this controller on the tested cabinet starts. It establishes neither a gain over the unaided policy nor equivalence to it. [Paired effects](TIMING.md#what-changed-on-the-cabinet) · [Gains and losses](TIMING.md#where-the-two-net-gains-come-from)

## Try it

Python 3.11 or later is enough for the offline recount. Cabinet starts 481 and 178 begin on the same layout and illustrate opposite outcomes.

```sh
python3 timing_check.py 481
python3 timing_check.py 178
python3 reproduce.py
```

[Results for all 1,440 starts](data/timing.csv) · [Methods and limits](TIMING.md) · [Reproduction guide](REPRODUCING.md)
