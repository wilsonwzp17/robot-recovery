# One correction, a pause, or continued help?

Two cabinet starts used the same scene layout. On start 481, the controller made 45 corrections and the robot ran out of time. Allowing just the first correction led to a placement at step 284. On start 178, stopping after one correction failed. With 13 corrections, the robot finished at step 185.

| Start | Policy alone | Stop after one | Pause once | Next query only | Full controller |
|---|---:|---:|---:|---:|---:|
| Cabinet 481 | 155 | 284 | Timeout | Timeout | Timeout |
| Cabinet 178 | Timeout | Timeout | 279 | Timeout | 185 |

Numbers are the steps at which the native goal was reached. The limit was 300. These were the first examples in a fixed random order where stopping won and lost, respectively. Each comparison used one stream of randomness. Repeating the same start could give a different result.

## The query clock

![The first split controls the next query. The second sets permission for every later query. The four paths give S, P, T and F. A separate diagram shows how the fixed actor, alarm and conditional search select the next commands.](figures/method-controller-timing.png)

**Method.** The robot executes up to five steps of a ten-step plan. A search runs only if the alarm fires and the schedule allows it. The cross-entropy method (CEM) generates five batches of 256 candidate arm motions. A learned dynamics model forecasts future features, and the same critic that raised the alarm scores the plans. Each candidate keeps the original gripper commands. The replacement must reduce mean predicted cost by more than 10⁻⁶ and change at least one arm command in the executable prefix by more than 10⁻⁶. The actor and controller remain fixed throughout evaluation. [PDF](figures/method-controller-timing.pdf) · [SVG](figures/method-controller-timing.svg) · [PNG](figures/method-controller-timing.png)

## Five policies

All assisted policies accept the same first correction when one qualifies. They differ in whether the controller may act again. Permission leaves the usual alarm and planning rules in place. The [pilot methods](STUDY.md#how-the-robot-was-controlled) describe the controller and the simulation.

| Policy | First correction | Next query | Later queries | Cabinet | Rack |
|---|---|---|---|---:|---:|
| B · Policy alone | No | No | No | 989/1,280 | 96/160 |
| S · Stop after one | Yes | No | No | 983/1,280 | 111/160 |
| P · Pause once | Yes | No | Yes | 893/1,280 | 86/160 |
| T · Next query only | Yes | Yes | No | 980/1,280 | 107/160 |
| F · Full controller | Yes | Yes | Yes | 891/1,280 | 82/160 |

For example, suppose the first correction comes at step 40. The controller would leave the robot alone at step 45 and intervene at step 50. P spends its pause at step 45. It still permits the correction at step 50. Skipping correction number two would implement a different policy.

## What changed on the cabinet?

The primary comparison includes every cabinet start. Of 1,280 starts, 472 received at least one correction. The remaining 808 followed the same path under all five policies. A positive difference favors the first policy in each comparison.

| Paired comparison | Gained | Lost | Difference, percentage points | 95% interval |
|---|---:|---:|---:|---:|
| S − F · Stop vs full controller | 103 | 11 | +7.19 | +5.63 to +8.75 |
| S − B · Stop vs unaided | 63 | 69 | −0.47 | −2.19 to +1.33 |
| P − F · Pause once | 14 | 12 | +0.16 | −1.43 to +1.74 |
| S − P · Withdraw later help after the pause | 102 | 12 | +7.03 | +4.20 to +9.79 |
| T − S · Permit just the next opportunity | 29 | 32 | −0.23 | −2.57 to +2.11 |
| (F − P) − (T − S) · Interaction | | | +0.08 | −3.84 to +4.00 |

**Stopping beat continued assistance.** The two-sided exact McNemar test gave p = 6.92 × 10⁻²⁰. Stopping gained more successes than it lost within each of the ten cabinet layouts. Leaving one layout out at a time gave gains of 6.46 to 7.57 points.

**Stopping did not establish a benefit over the unaided policy.** The favorable first test opened the second test, which gave p = 0.664. The 132 changed outcomes nearly canceled. In 63 runs the single correction mattered enough to turn a failure into a success. In 69 it did the reverse. A conservative interval spans −3.3 to +2.4 points, so the data do not establish equivalence either.

![On cabinet, stopping gained 103 and lost 11 placements against the full controller. Against the unaided policy it gained 63 and lost 69. A single pause recovered 0.16 percentage points. Rack results are descriptive.](figures/figure-4-paired-policy-effects.png)

**Figure 4. Stopping recovered a loss on the cabinet task.** Points show paired differences in placement rate, first policy minus second. S stops after one correction, P pauses once, T permits only the next query, F allows continuing assistance and B is unaided. Diamonds have pointwise 95% intervals from 10,000 whole-start resamples. Circles have simultaneous 95% bounds within each task. The interaction is (F − P) − (T − S). Only cabinet had prespecified tests, first S versus F and then S versus B. S outperformed F by 7.19 percentage points. Its −0.47-point difference from B established neither superiority nor equivalence. [PDF](figures/figure-4-paired-policy-effects.pdf) · [SVG](figures/figure-4-paired-policy-effects.svg) · [PNG](figures/figure-4-paired-policy-effects.png)

## Why the pause mattered so little on average

On each start, **S − F = (P − F) + (S − P)**. The first term changes just the next decision. The second removes all help after that query. On the cabinet task the two components contributed 2 and 90 net successes. This is an accounting of policies. It does not isolate any particular later movement.

The full controller would have corrected again at the very next query on 314 cabinet starts. In a [retrospective check](data/after_pause.csv) of those same starts, P intervened on the first query after the pause in 277 cases, later in 31 and never again in six. This is one reason a five-step pause could have little effect. A longer pause was never tested. The simultaneous interval for the one-query pause includes the 1.5-point practical benchmark, so a smaller but useful benefit remains possible.

Allowing just the next opportunity (T) changed 61 outcomes relative to S, even though the net difference was only three. The interaction asks whether permitting that opportunity matters more when later help remains available.

## Where the two net gains come from

![A two-placement net gain hides 26 changed outcomes after one pause. Comparing stopping to full recovery gives 103 gains and 11 losses.](figures/paired-cabinet-counts.png)

**Descriptive check.** All 1,280 cabinet starts are classified by the three outcomes under full recovery (F), a pause (P) and stopping (S). Filled circles indicate placement. Open circles indicate timeout. The pause changes 14 failures to placements and 12 placements to failures. Stopping instead of pausing gains 102 placements and loses 12. The corresponding net counts, 2 and 90, add to 92. Thirteen starts change twice when read in this order. Each comparison uses the same starts. These counts describe different policies, not the effects of individual commands. [PDF](figures/paired-cabinet-counts.pdf) · [SVG](figures/paired-cabinet-counts.svg) · [PNG](figures/paired-cabinet-counts.png)

## Two checks on interpretation

**Another task.** The rack result agreed in direction. Stopping after one correction gained 33 placements and lost four against the full controller (+18.13 points). It also finished 15 placements ahead of the unaided policy. The smaller rack sample was a directional check only. The study cannot establish a general improvement over unaided policies.

**Forecasting another alarm.** When the planner selected its first correction, its predicted costs at offsets three through five gave a forecast of the next alarm. On 472 corrected cabinet starts, it forecast 115 alarms. The monitor actually raised 314, and only 96 were forecast. The falling threshold contributed, but 260 of the 314 would still have fired under the earlier threshold on the same recorded histories. The forecast missed most of the repeats. Among cases with a repeat alarm, the forecast groups did not predict the S − F difference more accurately than a single mean in a leave-one-layout-out check across the ten familiar cabinet layouts (root mean squared errors 0.443 and 0.442, respectively). These observations do not justify a new stopping rule.

## What was fixed in advance

On December 27, 2026, the protocol and analysis were committed locally before collection. Each task used the ten layouts from the pilot with new perturbations and model draws. The same absolute decision time used the same random inputs across policies. After a branch, the robot acted on its own current observations.

The two prespecified tests used the cabinet starts and a 0.05 fixed sequence. Only a significant advantage of S over F allowed testing S against B. Results across tasks and the earlier pilot stayed separate. The practical reference was 1.5 additional placements per 100 starts overall and 10 per 100 corrected starts. S − F was +19.5 points among corrected cabinet starts. The all-start effect remains the primary estimate.

Whole starts were resampled in 10,000 draws per task, with paired outcomes kept together. For pairs with fewer than 30 discordant starts, conservative intervals took precedence. The four timing contrasts use simultaneous 95% bounds obtained by protecting the six directional flip probabilities for P − F, S − P and T − S together. The interaction follows by interval arithmetic. These intervals describe size and uncertainty. The sequence of exact tests determined which claims could be made.

The original analysis also recorded the immediate-eligible subset, defined on the shared assisted history just before the next decision. The unaided policy may have diverged already, so its comparisons within this subset are descriptive. Separate cross-study checks after opening compared disruption frequencies with the pilot, including exploratory Fisher calculations on both tasks. They played no part in either prespecified test.

## What was verified

The controller, critic, dynamics model and MLX policy port were held fixed. Benchmarked placement, including success at step 300, determined the outcome. Nothing was re-fit. The earlier pilot’s reserved test starts stayed unused.

The simulator reused paths when the policies had to agree. This produced 7,200 policy outcomes on 1,440 paired starts from 4,212 stored records. A separate implementation ran all five policies from reset on 72 randomly presampled starts and ten more selected under a fixed coverage rule. All 410 comparisons matched the stored trajectories. The 410 replays covered 202 distinct command paths. A separate check reconstructed all endpoints from the simulator’s goal flags. The case in which an episode ended before the next query after the first correction occurred only in synthetic tests.

A reader can repeat the outcome counts and the full numerical analysis using the [checked tables and scripts](REPRODUCING.md). Code and data include both the prespecified policies and a clearly labeled retrospective analysis of the first action after a pause.

The local protocol digest is `a99e76ca6af75e2daea9f8638fe5e8990b956a477134c8d0ffa5069f427d353f`. The sealed record digest is `90a49720fb8160bd40224ca79fe428b18a8888222b6b1c3641d61a598007a326`. The checkers establish consistency with those records. Recreating the underlying trajectories requires the original models and simulator.

## Limits

One controller fit, two simulated tasks, familiar layouts and one stream per start are a narrow basis for generalization. Repeated correction is also easier to observe on trajectories that take longer. A correlation between the number of corrections and failure cannot tell us what one more correction costs. Only the specified policy comparisons isolate changes in permission.

[Landeg and Tambe](https://arxiv.org/pdf/2610.32941#page=16) previously compared caps on scripted retreats. This experiment separates the first opportunity to intervene again from later access to the same learned controller. It does not locate the optimal waiting time, separate a bad alarm from a bad correction, or compare the planner with a simple retreat.

[Reproduction guide](REPRODUCING.md) · [All starts](data/timing.csv) · [Full estimates](results/timing.json) · [Original pilot](STUDY.md)
