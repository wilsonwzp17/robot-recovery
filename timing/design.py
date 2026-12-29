"""Fixed design of the recovery-timing study. Pure data, no imports beyond the standard library. The manifest binds this file before
any study start is drawn. Signs: "X-Y" is success of X minus success of Y on the same root, so positive favours X."""

VERSION = 1
PHASE = "timing"                              # directory under data/authentic (or data/mock)
SPLIT = "pilot-timing-20261227"               # keys layout, jitter, actor and search draws. The prefix selects the ten pilot layouts per task
CATALOG = "pilot"
KIND, SPACE = "authentic", ""                  # the only tree the collector writes to; a rehearsal must change this openly
REPLICATE = "main"                            # one stream per root, shared by every arm at the same absolute query
N = {2: 1280, 9: 160}                         # ALL screened starts, activated or not. Cabinet (t2) is primary, rack (t9) is secondary
TASK_NAME = {2: "cabinet", 9: "rack"}
MAX_T, REPLAN = 300, 5

ARMS = "BSPTF"
ARM_TEXT = {
    "B": "ordinary actor throughout, no correction",
    "S": "take the first correction, then withdraw help for the rest of the episode",
    "P": "take the first correction, protect only the next query (nominal chunk), then ordinary eligibility",
    "T": "take the first correction, allow ordinary help at the next query only, then withdraw it",
    "F": "unchanged full controller",
}

# ---- fixed comparisons
ALPHA = 0.05
PRIMARY = dict(task=2, contrast="S-F", population="all screened starts", test="two-sided exact McNemar: twice the smaller binomial tail, capped at 1; p=1 with no discordant pair")
GATED = dict(task=2, contrast="S-B", population="all screened starts", condition="tested only if S-F is significant AND positive", test=PRIMARY["test"])
COMPONENTS = ("P-F", "S-P", "T-S")            # three paired differences; six directional flip probabilities
INTERACTION = "(F-P)-(T-S)"                   # equals -(P-F)-(T-S); values -2..2 per root
MECHANISM = COMPONENTS + (INTERACTION,)
IDENTITY = "S-F = (P-F) + (S-P) on every root"
REPORTED = ("S-F", "S-B", "F-B", "P-B", "T-B") + COMPONENTS          # simple pairs shown with both flip directions
POPULATIONS = ("all", "activated", "immediate")                      # immediate: F's ordinary rule would correct again at u on the shared prefix
FAMILY_ALPHA = 0.05                           # simultaneous over the four mechanism contrasts, within one task and one population
SPARSE = 30                                   # fewer discordant roots than this: the conservative interval is the primary interval (V4 section 11)
BOOTSTRAP = 10000                             # whole paired roots within task

# ---- benchmarks fixed before results, in percentage points
BENCHMARKS = {
    "all_starts_practical": dict(points=1.5, why="V4's practical target: 1.5 extra completions per 100 starts"),
    "activated_planning": dict(points=10.0, why="planning reference among starts with a correction; the adviser's power calculation used it"),
}

# ---- forecast diagnostic: the critic's own forecast of the next alarm, made before the next action is known
FORECAST_OFFSETS = (3, 4, 5)                  # cost_C at these offsets after the first correction, i.e. the monitor's three frames at u = t + 5
ALARM_RULE = "mean cost of the three frames > 1/(1+exp((u-60)/10)); cost is the critic's native sign, higher is worse"

# ---- replay checks
REPLAY_FRACTION = 0.05                        # of screened roots per task, from an independent keyed order
COVERAGE = {                                  # then further roots in the same order until each branch type has this many, or is exhausted
    2: dict(immediate=16, gap=6, delayed_second=4, none=8, terminal=1),
    9: dict(immediate=8, gap=6, delayed_second=4, none=1, terminal=1),
}

# ---- operations
SHARDS = 2
ROOT_RETRIES = 3                              # technical failures only; same root, same keys, fresh process
MIN_FREE_GB, RESUME_FREE_GB = 5.0, 6.5        # collection pauses below the first and resumes above the second


def as_dict():
    return {k: (list(v) if isinstance(v, tuple) else {str(a): b for a, b in v.items()} if isinstance(v, dict) else v)
            for k, v in globals().items() if k.isupper()}
