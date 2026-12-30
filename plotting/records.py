"""Reuse the checked tables and the analyses behind the printed results."""
from collections import defaultdict
from functools import lru_cache

import numpy as np

from study import Study, check_hashes
from timing_check import recount
from reproduce import summarize

TASK = {2: 'cabinet', 9: 'rack'}
N = {2: 1280, 9: 160}
ARMS = 'BSTPF'
PERMIT = {'B': (0, 0, 0), 'S': (1, 0, 0), 'P': (1, 0, 1), 'T': (1, 1, 0), 'F': (1, 1, 1)}
CONTRASTS = ['S-F', 'S-B', 'P-F', 'S-P', 'T-S', '(F-P)-(T-S)']


@lru_cache(None)
def original():
    check_hashes()
    experiment = Study.load()
    report, _ = summarize(experiment)
    return (experiment, report)


def stop(q):
    experiment, report = original()
    task = TASK[q]
    result = report['first_correction'][task]['effects']['stop_after_taking']
    values = {x['start']: x['stop_after_taking'] for x in experiment.first_counts() if x['task'] == task}
    return (result['difference_points'], result['pilot_95_points'], values)


@lru_cache(None)
def paths():
    experiment, _ = original()
    series = defaultdict(list)
    for (start, future, arm, _), record in sorted(experiment.height.items()):
        series[start, arm, future].append(record)
    outcomes = {(s, f['future']): f for (q, s), group in experiment.first.items() if q == 'rack' for f in group}
    return (series, outcomes)


@lru_cache(None)
def prospective():
    records, report, _ = recount()
    paired = [{"task": t, **{"success_"+k: int(row["success_"+k]) for k in ARMS}}
              for (t, _), row in records.items()]
    return (paired, report)


def rows(view):
    if view != 'timing':
        raise ValueError(view)
    return prospective()[0]


@lru_cache(None)
def timing(q):
    data = prospective()[1]['contrasts'][str(q)]['all']
    rates, effects = ({}, {})
    for arm in ARMS:
        rate = data['success'][arm]
        rates[arm] = {'rate': 100 * rate['rate'], 'bounds': 100 * np.array(rate['exact95'])}
    for k in CONTRASTS:
        stat = data['contrasts'][k]
        limits = stat['interval'] if k in ('S-F', 'S-B') else data['mechanism'][k]['simultaneous95']
        effects[k] = {"mean": 100*stat["difference"], "bounds": 100*np.array(limits),
                      "gain": stat["gain"], "loss": stat["loss"], "net": round(stat["difference"]*N[q])}
    return {'rates': rates, 'effects': effects}
