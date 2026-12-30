# Reproducing the analysis

## Recount both studies

Use Python 3.11 or later from the repository root. The basic recount reads compact tables and requires no third-party packages, simulator or weights.

```sh
python3 reproduce.py
python3 -m unittest discover -s tests
python3 check_policies.py
```

The timing study should report 103 gains and 11 losses on the cabinet task when stopping after one correction is compared with continued assistance. The final command independently checks the policy shortcuts on small decision trees. It needs no experimental outcomes.

## Inspect a timing start

```sh
python3 timing_check.py 481
python3 timing_check.py 178
python3 timing_check.py --task rack 140
```

These commands show the paired outcomes, termination steps, number of corrections and source of each path. Start IDs are specific to their task **and study**. The same number in the pilot is a different start.

[The timing table](data/timing.csv) has 1,440 rows. Each row has five outcomes. The recount checks its [hashes](results/TIMING_SHA256SUMS), roster, decision times, source assignments, paired flips and gated exact tests. It also checks when the controller intervened again after a one-query pause against a [separate retrospective table](data/after_pause.csv). The [full estimates](results/timing.json) include the confidence intervals and secondary diagnostics. The optional NumPy step below recomputes them.

## Inspect the diagnostic pilot

```sh
python3 example.py 105
python3 example.py 39
python3 example.py --list
python3 example.py --task cabinet 89
```

Each column is one paired draw of the future. A 1 means the robot completed the task by step 300. On rack 105, the next correction under continued assistance comes at step 45. On rack 39, it comes at step 55. These are examples chosen after inspecting the results.

The diagnostic recount verifies [file hashes](data/SHA256SUMS), checks paired records, then compares the recomputed [summary](results/summary.json) and [start-level counts](results/by_start.csv) with the saved files. Use `python3 reproduce.py --write` to regenerate those two files.

In the pilot, expect 20 rescues and 25 disruptions. After taking the first correction, handing back control yielded 106 versus 50 successes on the cabinet task and 121 versus 107 on the rack. Each comparison has 32 starts and eight matched continuations per start.

## Rebuild the resampling and figures

The optional rebuild uses NumPy, Matplotlib, Pillow and lxml. In an isolated Python 3.11 environment, run

```sh
python3 -m pip install -r requirements-figures.txt
python3 timing_check.py --resample
python3 resample.py
python3 figures.py
python3 -m unittest discover -s tests
```

The timing command reruns the [analysis](timing/analysis.py) and [design](timing/design.py) fixed before collection. It compares every field with the reference, allowing only small floating-point differences. The pilot resampling script checks both sample selections and all eight histograms of 10,000 bootstrap draws.

Run `python3 figures.py` to regenerate all six illustrations. Each has a 600 dpi PNG, an editable SVG and a vector PDF. For the timing figures alone, run `python3 timing_figures.py`. The tests check the coordinates in the saved SVGs against the tables. With the optional plotting packages installed, they also redraw the entire set in a temporary directory.

| Illustration | Files | Sources |
|---|---|---|
| 1. Bottle height on the rack task | [PNG](figures/figure-1-rack-bottle-height.png) · [SVG](figures/figure-1-rack-bottle-height.svg) · [PDF](figures/figure-1-rack-bottle-height.pdf) | [32 traces](data/height.csv), [endpoints](data/first.csv), [decision times](data/starts.csv) |
| 2. Effect of handing back control | [PNG](figures/figure-2-handoff-effect-on-success.png) · [SVG](figures/figure-2-handoff-effect-on-success.svg) · [PDF](figures/figure-2-handoff-effect-on-success.pdf) | [64 starts](data/first.csv), [bootstrap counts](data/bootstrap.csv) |
| 3. Recovery schedules and success | [PNG](figures/figure-3-recovery-schedules.png) · [SVG](figures/figure-3-recovery-schedules.svg) · [PDF](figures/figure-3-recovery-schedules.pdf) | [Matched outcomes](data/timing.csv), [rate intervals](results/timing.json) |
| 4. Paired effects of timing | [PNG](figures/figure-4-paired-policy-effects.png) · [SVG](figures/figure-4-paired-policy-effects.svg) · [PDF](figures/figure-4-paired-policy-effects.pdf) | [Matched outcomes](data/timing.csv), [paired intervals](results/timing.json) |
| Method. When recovery can intervene | [PNG](figures/method-controller-timing.png) · [SVG](figures/method-controller-timing.svg) · [PDF](figures/method-controller-timing.pdf) | [Controller](STUDY.md#how-the-robot-was-controlled), [schedules](TIMING.md#five-policies), [diagram code](plotting/method.py) |
| Descriptive check. Gains and losses | [PNG](figures/paired-cabinet-counts.png) · [SVG](figures/paired-cabinet-counts.svg) · [PDF](figures/paired-cabinet-counts.pdf) | [Cabinet outcomes](data/timing.csv), [counting rule](plotting/counts.py) |

The plotting scripts always redraw each figure. They preserve an existing PNG when its RGB pixels, size and resolution still match, since compression libraries can encode identical images differently.

The reference figures use Matplotlib 3.11.2, NumPy 1.26.4 and Arial. Liberation Sans is a metric-compatible fallback. For another installed family, set `RR_FIGURE_FONT` and review the spacing. Timing point estimates use decimal half-up rounding. The two handoff intervals in Figure 2 retain two decimal places. The underlying estimates are unchanged.

The pilot uncertainty for F − B and G − F treats the two tasks equally. Each comparison uses four 98.75% Clopper–Pearson intervals, one for each direction of a flip in each task. Subtracting opposite endpoints and averaging the task bounds gives a conservative 95% interval.

For the pilot’s first-correction comparisons, each draw resamples 32 whole histories with replacement within task. The eight futures and all four decisions stay together. The reported pointwise limits are the 2.5th and 97.5th percentiles.

As a separate numerical check, `exact_bootstrap` convolves the observed distribution of paired differences 32 times. Each start contributes an integer from −8 through +8. This counts all possible ordered resamples without enumerating them one at a time. Small differences from the 10,000-draw limits reflect Monte Carlo variation and discrete quantiles. Exact arithmetic on the resampling distribution does not guarantee statistical coverage.

## Reading the timing files

Tasks 2 and 9 are the cabinet and the rack. A root is a start, including its layout, perturbation and shared random stream. B is the base policy, S stops after one correction, P pauses once, T only permits another correction at the next query and F keeps help available throughout. See [the study](TIMING.md) for the comparisons.

| Columns | Meaning |
|---|---|
| `first_step`, `next_step`, `next_reached` | Time of the first correction, next decision time and whether the episode reached it. Steps count from zero. |
| `case` | `none` means no correction, `terminal` means the episode ended with the first one, `gap` means the next decision used the ordinary command and `immediate` means a second correction at that decision. |
| `success_*`, `steps_*`, `timeout_*` | Binary native goal, last recorded simulation step and timeout indicator per policy. |
| `corrections_*`, `searches_*` | Number of commands replaced and number of planner calls. A search can leave the command unchanged. |
| `source_*`, `alias_of_*` | Physical path and any equivalent schedule. `Y001` keeps one correction then stops, `Y002` keeps two and `D002` skips the second and resumes help. The latter two are used only in immediate cases. |
| `monitor_cost_*`, `monitor_limit_*`, `forecast_cost_next` | Observed cost, alarm threshold and mean forecast at offsets 3–5. Higher cost means worse. An empty numerical field means the associated event was unavailable. |
| `advantage_executed`, `advantage_full` | Predicted cost reduction over the executed prefix and planned horizon. Positive favors the replacement. |

The post hoc `after_pause.csv` gives the first query when help can resume under P, the first subsequent correction if any, and indicators comparing the measured alarm input with three fixed thresholds. It contains only starts with an initial correction. All native outcome counts come from the main timing table.

## Reading the pilot files

A start is identified by **task and start together**. Start IDs begin at zero within each task. Time is in simulator steps. Success at step 300 and timeout at step 300 have the same end step, so read the outcome flag. Blank timing fields mean an event did not occur.

| File | Unit and contents |
|---|---|
| [starts.csv](data/starts.csv) | One row per original start. B, F, G, M and R are completion flags. Timing and correction counts refer to F. `immediate` indicates another correction at the very next query. `late` counts G’s trigger on F. `vetoes` counts actual vetoes on G. `first_veto_only` gives the outcome after just the first veto, where applicable. |
| [first.csv](data/first.csv) | 512 matched futures, eight per selected history. `draw` records the original selection order. A means take the policy command and C the correction. The second letter is B for the policy finishing alone or F for continued assistance. The four `end_` columns are terminal steps. Corrections on CF include the first one. |
| [height.csv](data/height.csv) | Vertical displacement since the handoff decision for both rack examples and all eight paired draws. Includes the change in base height (cm) and in the vertical component of the bottle’s unit axis. Traces end at success or timeout. |
| [skips.csv](data/skips.csv) | One single-skip run per correction on all 45 original disagreements. Correction indices begin at one. `late` flags a positive ten-step gain with no qualifying five-step gain. |
| [retests.csv](data/retests.csv) | Eight paired skip and keep draws at the first outcome-changing skip on each eligible start. Each pair uses fresh future randomness. |
| [repeats.csv](data/repeats.csv) | B and F under a second draw for 100 starts per task. These starts are already in the pilot. |
| [late.csv](data/late.csv) | Predicted advantages for the 32 flagged corrections on F. Positive favors the correction. `with_nominal_tail` pairs its first five steps with the policy’s original remaining five. |
| [validation.json](data/validation.json) | Training and validation counts, selected value epochs, value error by 20-step bin and motion-model error on observed branches. Dynamics error averages mean squared errors for the two image feature blocks and robot state, giving the three blocks equal weight. |
| [bootstrap.csv](data/bootstrap.csv) | Frequency of each signed total over 10,000 whole-start draws. Divide by 256 to get a rate difference. |

[results/by_start.csv](results/by_start.csv) gives success counts out of eight. Its final four columns are signed differences in counts. In order, they are CB − CF, AB − AF, CB − AB and CF − AF.

## How bottle height is measured

The simulator records the bottle’s position near its base. The study tracks a point 7.9 cm up the bottle’s axis, approximately halfway along its length. A bottle can tilt as it moves, so its center and its base can change height by different amounts. Relative to the frame at handoff, the recorded quantity is

```text
height_cm = base_change_cm + 7.9 × axis_z_change
```

The recount checks all 5,555 samples to rounding precision. A prior version of Figure 1 used the base alone and described it as the center. In the failed lift on rack 39, this gave a peak of 23.88 cm instead of 20.08 cm. The benchmark’s native placement condition determined success throughout.

## Scope

The tables cover the completed diagnostic pilot and the fresh timing experiment. They support an offline recount, resampling and plotting. Model validation is reconstructed from saved aggregates. The analysis can check the recorded scores, but recreating those predictions requires the original trained models. The simulator, model weights, images and full trajectories remain outside this package.

[Study](STUDY.md) · [Timing results](TIMING.md)
