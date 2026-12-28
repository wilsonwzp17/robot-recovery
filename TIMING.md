# Is one decision enough?

The original pilot compared two ways to finish after a first correction. Stopping for the rest of the episode also lets the ordinary policy act at the next query. That comparison cannot separate the two changes.

This page summarizes the local protocol frozen on December 27, 2026, before the first new start. Collection has begun. **There are no outcomes from this study in this repository yet.**

## A small difference with real consequences

Suppose the controller changes the command at step 40. At step 45 it would leave the robot alone. At step 50 it would change the command again.

A one-query pause protects step 45. It leaves step 50 available. Skipping the second correction would instead suppress step 50. This distinction matters even if the robot ultimately reaches the same goal.

## Five policies

B runs the ordinary policy throughout. All four assisted policies use the same controller through the first correction. While the episode is live, let the next query be five steps later. Whenever assistance is available, the ordinary alarm and search still decide whether anything changes.

| Policy | At the next query | From the query after that onward |
|---|---|---|
| S · Stop | Policy alone | Policy alone |
| P · Pause once | Policy alone | Assistance available |
| T · Next opportunity only | Assistance available | Policy alone |
| F · Full controller | Assistance available | Assistance available |

If the controller never corrects, all five policies agree. If the episode ends during the first correction, the four assisted policies agree. If the next query sends the ordinary command, P shares F’s trajectory and T shares S’s. A search that changes nothing can still cost time. Shared trajectories count once for runtime.

If a second correction would happen immediately, the simulator returns to the common history to execute the alternatives. After a branch, the policy sees its own current observation. Random inputs are matched by absolute query time.

## What gets compared?

The primary sample is **1,280 new cabinet starts**, including those where the controller never acts. Another **160 rack starts** check the direction of the effect. Each task reuses its ten development layouts with replacement, with new perturbations and random streams. Each start contributes one outcome per policy. The native success check includes step 300.

1. Compare S with F on all cabinet starts using a two-sided exact McNemar test at 0.05. With no discordant pairs, the p-value is one.
2. Test S against B at the same level only if S beats F significantly. Always report both effect estimates and uncertainty. A win over F alone can reflect damage avoided from a weak controller.

The rack comparison is descriptive. The tasks and the earlier pilot stay separate. The practical benchmarks are 1.5 additional completions per 100 starts overall and 10 per 100 corrected starts.

## Where does the difference arise?

- **P − F** protects only the next query.
- **S − P** withdraws all later help after that pause.
- **T − S** permits just the next opportunity.
- **(F − P) − (T − S)** asks whether the effect of permitting that next opportunity changes when later help is available.

The first two differences add to S − F on each start. Report these contrasts on all starts, on starts with a first correction, and where a second correction would follow immediately. This last group is defined after B has already diverged, so comparisons with B there are descriptive.

The protocol uses 10,000 resamples of whole paired starts within each task, along with whole-layout and leave-one-layout-out checks. For a pair with fewer than 30 discordant starts, conservative bounds take precedence. The four mechanism estimates share a simultaneous 95% interval procedure within each task and population. It bounds the six directional flip rates for the three component contrasts, then combines their endpoints. Only the two fixed tests above determine the main inference.

A separate diagnostic asks whether the controller could have anticipated the next alarm. Average its predicted costs at offsets 3, 4 and 5 of the chosen correction and compare with the threshold five steps later. Check the actual alarm and actual change of command separately, account for unavailable observations, and examine timing, severity and layout. The forecast never controls an action.

## Verification

[check_policies.py](check_policies.py) enumerates all 33,673 abstract decision trees through four queries. It compares direct policy schedules with replay shortcuts. These are logical cases, separate from simulator runs.

The simulation protocol also calls for from-reset execution of all five policies on a presampled 64 cabinet and 8 rack starts, with extra cases for branch coverage. Two record checkers and the planned replays must pass before outcomes are opened. Technical failures must be retried under the original keys or resolved before analysis. There is no outcome-based stopping or sample extension.

The plan was frozen locally. This page is a later summary. The SHA-256 digest of the original protocol is `a99e76ca6af75e2daea9f8638fe5e8990b956a477134c8d0ffa5069f427d353f`.

[Earlier results](STUDY.md) · [Run the logic check](REPRODUCING.md)
