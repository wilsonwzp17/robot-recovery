# When recovery changes the outcome

The cabinet and rack tasks ask a simulated robot to pick up a wine bottle and put it in a particular place. If the arm starts to miss the bottle, a recovery controller can change the next part of the motion. It can also interrupt a grasp that would have worked.

The original experiment tested whether the planner’s own scores could identify interventions to skip. The follow-up analyses asked what happens if the robot takes a correction and then gets to finish on its own. All the results here come from the first **320 development starts**. The [prospective timing study](TIMING.md) uses separate draws.

## What happened with help?

Each start was run with the ordinary policy (B) and with the recovery controller (F). The two runs began from the same physical state. They shared random inputs at matching decision times, even after the arm moved to different places.

| Original outcome | Cabinet | Rack |
|---|---:|---:|
| Both succeeded | 122 | 69 |
| Only the policy succeeded, a disruption | 3 | 22 |
| Only the controller succeeded, a rescue | 2 | 18 |
| Both failed | 33 | 51 |
| Total | 160 | 160 |

The controller rescued 20 starts and disrupted 25. With equal weight for the two tasks, the difference was **−1.6 percentage points** (conservative 95% interval −11.2 to +8.2). Neither task had more rescues than disruptions. The pilot therefore stayed diagnostic, and the planned test on reserved starts did not run.

These labels describe the pair of runs we observed. On a second random draw for 100 starts per task, the unaided outcome changed on 40 of the 200 starts. The controller’s outcome also changed on 40. The same number need not mean the same starts.

## Could the planner spot a bad correction?

The policy proposes ten movements. The planner scores up to ten steps, limited by the remaining horizon. The robot executes up to five steps before the next decision. A replacement can score higher over ten steps while scoring no better over the first five.

The original rule (G) vetoed such replacements and left the controller available next time. It changed **two outcomes**. On rack 22 a success became a failure. On rack 147 a failure became a success, but skipping just the first flagged correction still failed. The net difference from F was zero (conservative 95% interval −3.8 to +3.8 points).

| Completions out of 160 | Cabinet | Rack |
|---|---:|---:|
| B · Policy alone | 125 | 91 |
| F · Ordinary recovery | 124 | 87 |
| G · Veto a late advantage | 124 | 87 |
| M · Require a larger ten-step gain | 124 | 87 |
| R · Try an alternative with gains over both horizons | 124 | 88 |

M’s cutoffs were chosen on these same pilot paths to match G’s rejection counts. R used the same pool of proposals and fell back to the policy if none qualified. Neither comparison selects a winner.

There is a reason the veto might fail. The first five movements can put the arm in a better position for what follows. For [31 of 32 flagged decisions](data/late.csv) on F’s paths, the replacement’s first five movements still scored higher over ten steps when both options ended with the policy’s original final five. This is a result about the model’s predictions. A real execution asks the policy for a new plan after five steps.

## Which corrections mattered in hindsight?

On the 45 starts where B and F disagreed, the simulator returned to each correction in turn. It replaced just that decision with the policy’s own command, then let the controller respond to the resulting observations. Every comparison here uses the original random draws.

| What changed when one correction was skipped? | Disruptions | Rescues |
|---|---:|---:|
| At least one skip changed the outcome | 17/25 | 12/20 |
| Individual skips that changed the outcome | 32/980 | 77/125 |
| Mean probability of a flip with one uniform skip per start | 5.4% | 36.0% |
| Skipping the first correction changed the outcome | 11/25 | 8/20 |

One stalled episode can contribute dozens of nearly identical decisions. Counting every skip gives that episode dozens of votes. The third row gives each start one vote by averaging its fraction of consequential skips.

On rack 36, skipping the second correction was the only way among 41 single skips to restore the placement. With eight fresh draws from that decision, skipping won eight times and keeping it won zero. On rack 13 the first correction showed the reverse. Both decisions were selected **because a skip had already flipped the outcome**. These retests measure how well a selected example repeats. They cannot tell a robot which decision to choose.

## What if the controller stepped back after one correction?

The next sample was chosen using the presence of a first correction, before looking at the outcomes of these new continuations. It included 32 of 44 corrected starts on the cabinet task and 32 of 132 on the rack. At that decision the simulator tried four combinations, each with eight matched future draws. This gave 2,048 continuations of 64 histories.

| First command | Afterward | Code | Cabinet | Rack |
|---|---|---|---:|---:|
| Policy’s own | Policy alone | AB | 86/256 | 107/256 |
| Correction | Policy alone | CB | 106/256 | 121/256 |
| Policy’s own | Help available | AF | 42/256 | 89/256 |
| Correction | Help available | CF | 50/256 | 107/256 |

**Does the first correction help?** With the policy finishing alone, CB minus AB was +7.8 points on the cabinet (−3.9 to +20.3) and +5.5 on the rack (−9.4 to +19.5). Both intervals include zero.

**What does later help do?** After the same first correction, returning control increased the observed success rate by 21.88 points on the cabinet (+10.16 to +34.38) and 5.47 on the rack (−6.25 to +17.58). The cabinet difference also appeared after skipping the first correction, at +17.2 points (+5.5 to +28.9). Several contrasts were explored, and the intervals are pointwise.

![Handoff improved the count on 16 cabinet starts, tied on 14 and reduced it on two. Rack had nine increases, 16 ties and seven decreases. The rack interval includes zero.](figures/figure-2-handoff-effect-on-success.png)

**Figure 2. Handoff across the pilot sample.** After a shared first correction, each start had eight paired futures with and without further help. Bars count starts by the difference in placements, handoff minus continued help. Ties refer to equal totals. Diamonds show the mean change in success, +21.88 percentage points on cabinet and +5.47 on rack. Whiskers are pointwise 95% percentile intervals from 10,000 resamples of 32 whole starts per task. The pilot was exploratory. [PDF](figures/figure-2-handoff-effect-on-success.pdf) · [SVG](figures/figure-2-handoff-effect-on-success.svg) · [PNG](figures/figure-2-handoff-effect-on-success.png)

The two [rack examples in Figure 1](figures/figure-1-rack-bottle-height.png) were chosen to show the extremes. In a retrospective count, the original runs tied on 27 of the 32 sampled starts in each task. Even within those ties, CB and CF produced different completion counts on 15 cabinet and 13 rack starts. A difference of one out of eight can arise by chance. The point is that restricting the audit to the original 45 disagreements leaves out informative histories.

## How the robot was controlled

[Controller diagram and timing rules](TIMING.md#the-query-clock)

The [π₀.₅](https://arxiv.org/abs/2504.16054) policy uses the [openpi](https://github.com/Physical-Intelligence/openpi) `pi05_libero` checkpoint. Its weights stayed fixed. The experiments used an MLX port whose actions can differ slightly from the original JAX implementation. The results apply to this version.

The simulator used [LIBERO-Goal](https://arxiv.org/abs/2306.03310) tasks 2 and 9. Each task had ten development layouts. The robot’s joints and the objects’ positions were perturbed before each run. Invalid starts were rejected before the policy acted. The native placement check determined success through step 300, including the last step. Bottle height in the figure illustrates movement. A lift alone does not earn a success.

**Predicting trouble.** Five value networks per task learned from 256 unaided episodes per task. The cost target for a successful episode ending at step $T$ was $1-2(0.993)^{T-t}$ at step $t$. A timeout cost 1. When assistance was permitted, the average cost over the most recent three frames (or fewer at the start) triggered a search when it exceeded $1/(1+\exp((t-60)/10))$. Higher cost means a worse forecast.

**Choosing a correction.** A learned dynamics model predicted future features. At each alarm the cross-entropy method searched five batches of 256 proposed changes to the arm commands. The gripper command stayed fixed. A correction needed to reduce predicted average cost by more than $10^{-6}$ and change the executable arm prefix by more than the same tolerance in at least one coordinate. The policy saw the new observation at the next query.

**Checking the models.** The elapsed-time baseline used the mean fit cost in each 20-step bin. The dynamics baseline repeated the most recent feature vector. Lower errors are better.

| Validation error | Cabinet | Rack |
|---|---:|---:|
| Value ensemble vs elapsed time, all frames | 0.152 vs 0.374 | 0.237 vs 0.323 |
| Dynamics vs persistence, five steps ahead | 0.329 vs 0.441 | 0.282 vs 0.375 |

The [validation breakdown](data/validation.json) matters. Nine of ten selected value checkpoints came from the five initial epochs before temporal-difference training. Elapsed time alone did better in every bin from step 200 on the cabinet and 180 on the rack. Most easy successes had already ended. The cabinet dynamics model also lost narrowly to persistence at one step. Validation was used for checkpoint selection. These checks cannot establish that the planner ranks interventions correctly.

## What remains open

[Crosby et al.](https://arxiv.org/abs/2610.19579) study recovery through world-model planning. [RESCUE](https://arxiv.org/abs/2610.13516) evaluates interventions by returning to the same robot state. [Landeg and Tambe](https://arxiv.org/pdf/2610.32941#page=16) already compare limits on scripted retreats. The question here is narrower. After the same learned correction, how much depends on letting the ordinary policy take the **very next turn**, and how much depends on withdrawing assistance beyond that turn?

One controller fit, two simulated tasks and ten layouts per task leave substantial uncertainty about other robots, policies and scenes. The original controller was weak on these starts. A better result against that controller could still fall short of the unaided policy. The study also lacks the [simple retreat comparison](https://arxiv.org/abs/2610.06921) needed to justify a learned controller’s extra complexity.

[Reproduction guide](REPRODUCING.md) · [Timing study](TIMING.md) · [Machine-readable results](results/summary.json)

## AI use

I used AI tools for implementation and literature review.
