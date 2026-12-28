# Reproducing the analysis

## Inspect a decision

From the repository root, run these commands with Python 3.11 or later.

```sh
python3 example.py 105
python3 example.py 39
python3 example.py --list
python3 example.py --task cabinet 89
```

Each column is one paired draw of the future. A 1 means the robot completed the task by step 300. On rack 105, the next correction under continued assistance comes at step 45. On rack 39, it comes at step 55. These are examples chosen after inspecting the results.

## Recount the study offline

```sh
python3 reproduce.py
python3 -m unittest discover -s tests
python3 check_policies.py
```

These commands use the standard library. When Matplotlib is installed, two additional tests verify the trajectories, goal markers, per-start counts and interval endpoints against the tables. The recount verifies [file hashes](data/SHA256SUMS), checks paired records, then compares the recomputed [summary](results/summary.json) and [start-level counts](results/by_start.csv) with the saved files. Use `python3 reproduce.py --write` to regenerate those two files.

Expect 20 rescues and 25 disruptions. After taking the first correction, handing back control yielded 106 versus 50 successes on the cabinet task and 121 versus 107 on the rack. Each comparison has 32 starts and eight matched continuations per start.

The final command independently checks the policy shortcuts for the [timing study](TIMING.md) on small decision trees. It needs no study outcomes.

## Rebuild the resampling and figures

The optional rebuild uses NumPy and Matplotlib. In an isolated Python 3.11 environment, run

```sh
python3 -m pip install -r requirements-figures.txt
python3 resample.py
python3 figures.py
python3 -m unittest discover -s tests
```

The first script checks the two sample selections and each of the eight histograms of 10,000 paired bootstrap draws. The plotting script recreates the 320 dpi previews and vector PDFs from the checked tables.

| Figure | Files | Inputs |
|---|---|---|
| 1. Bottle height on the rack task | [PNG](figures/figure-1-rack-bottle-height.png) · [PDF](figures/figure-1-rack-bottle-height.pdf) | [32 trajectories](data/height.csv), [endpoints](data/first.csv), [decision times](data/starts.csv) |
| 2. Effect of handing back control | [PNG](figures/figure-2-handoff-effect-on-success.png) · [PDF](figures/figure-2-handoff-effect-on-success.pdf) | [64 sampled starts](data/first.csv), [resampling distributions](data/bootstrap.csv) |

The original figures were drawn with Matplotlib 3.11.2 and NumPy 1.26.4. Font rendering can vary across environments.

The pilot uncertainty for F − B and G − F treats the two tasks equally. Each comparison uses four 98.75% Clopper–Pearson intervals, one for each direction of a flip in each task. Subtracting opposite endpoints and averaging the task bounds gives a conservative 95% interval.

For the first-correction comparisons, each draw resamples 32 whole histories with replacement within task. The eight futures and all four decisions stay together. The reported pointwise limits are the 2.5th and 97.5th percentiles.

As a separate numerical check, `exact_bootstrap` convolves the observed distribution of paired differences 32 times. Each start contributes an integer from −8 through +8. This counts all possible ordered resamples without enumerating them one at a time. Small differences from the 10,000-draw limits reflect Monte Carlo variation and discrete quantiles. Exact arithmetic on the resampling distribution does not guarantee statistical coverage.

## Reading the files

A start is identified by **task and start together**. Start IDs begin at zero within each task. Time is in simulator steps. Success at step 300 and timeout at step 300 have the same end step, so read the outcome flag. Blank timing fields mean an event did not occur.

| File | Unit and contents |
|---|---|
| [starts.csv](data/starts.csv) | One row per original start. B, F, G, M and R are completion flags. Timing and correction counts refer to F. `immediate` indicates another correction at the very next query. `late` counts G’s trigger on F. `vetoes` counts actual vetoes on G. `first_veto_only` gives the outcome after just the first veto, where applicable. |
| [first.csv](data/first.csv) | 512 matched futures, eight per selected history. `draw` records the original selection order. A means take the policy command and C the correction. The second letter is B for the policy finishing alone or F for continued assistance. The four `end_` columns are terminal steps. Corrections on CF include the first one. |
| [height.csv](data/height.csv) | Vertical movement of the bottle center in centimeters relative to the first handoff decision, rounded to five decimal places. Two rack starts, both finishes after the correction, all eight paired draws. No padding past termination. |
| [skips.csv](data/skips.csv) | One single-skip run per correction on all 45 original disagreements. Correction indices begin at one. `late` flags a positive ten-step gain with no qualifying five-step gain. |
| [retests.csv](data/retests.csv) | Eight paired skip and keep draws at the first outcome-changing skip on each eligible start. Each pair uses fresh future randomness. |
| [repeats.csv](data/repeats.csv) | B and F under a second draw for 100 starts per task. These starts are already in the pilot. |
| [late.csv](data/late.csv) | Predicted advantages for the 32 flagged corrections on F. Positive favors the correction. `with_nominal_tail` pairs its first five steps with the policy’s original remaining five. |
| [validation.json](data/validation.json) | Training and validation counts, selected value epochs, value error by 20-step bin and motion-model error on observed branches. Dynamics error averages mean squared errors for the two image feature blocks and robot state, giving the three blocks equal weight. |
| [bootstrap.csv](data/bootstrap.csv) | Frequency of each signed total over 10,000 whole-start draws. Divide by 256 to get a rate difference. |

[results/by_start.csv](results/by_start.csv) gives success counts out of eight. Its final four columns are signed differences in counts. In order, they are CB − CF, AB − AF, CB − AB and CF − AF.

## Scope

The tables cover the completed diagnostic study. They support an offline recount, resampling and plotting. Model validation is reconstructed from saved aggregates. The analysis can check the recorded scores, but recreating those predictions requires the original trained models. The simulator, model weights, images and full trajectories remain outside this package.

[Study](STUDY.md) · [Five-policy follow-up](TIMING.md)
