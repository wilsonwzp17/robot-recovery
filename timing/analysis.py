"""Analysis of the recovery-timing study from its compact per-root table. NumPy and the standard library only, no simulator, no rr.
  python -m timing.analysis OUTCOMES.csv RESULTS.json [--fixture]
Fixed before any study start was drawn; the manifest binds this file. Signs: "X-Y" is success of X minus success of Y on the same root."""
import argparse, csv, hashlib, json, math
from functools import lru_cache
import numpy as np
from . import design as D

CELLS = ("both", "gain", "loss", "neither")

# ---------------------------------------------------------------- input
BOOL = {"activated", "next_reached", "alarm_next", "correction_next", "delayed_second", "first_truncated", "next_truncated", "forecast_available"} | {f"{k}_{a}" for a in D.ARMS for k in ("success", "timeout")}
INT = {"task", "root", "layout", "first_step", "next_step", "start_attempts"} | {f"{k}_{a}" for a in D.ARMS for k in ("steps", "corrections", "searches")}
FLOAT = {"monitor_cost_first", "monitor_limit_first", "monitor_cost_next", "monitor_limit_next", "forecast_cost_next", "advantage_executed", "advantage_full"}
TEXT = {"stream", "case"} | {f"{k}_{a}" for a in D.ARMS for k in ("source", "alias_of")}

def read(path):
    out = []
    with open(path, newline="") as f:
        for x in csv.DictReader(f):
            if set(x) != BOOL | INT | FLOAT | TEXT: raise ValueError(f"columns differ: {sorted(set(x) ^ (BOOL | INT | FLOAT | TEXT))}")
            r = {}
            for k, v in x.items():
                if v == "" and k not in TEXT: r[k] = None
                elif k in BOOL:
                    if v not in ("0", "1"): raise ValueError(f"{k}={v!r} is not 0 or 1")
                    r[k] = int(v)
                else: r[k] = int(v) if k in INT else float(v) if k in FLOAT else v
            out.append(r)
    return out

def validate(rows, n=None):
    """Completeness and the identities that the design guarantees. Any problem stops the analysis."""
    n = n or D.N; bad = []; seen = {(r["task"], r["root"]) for r in rows}
    if len(seen) != len(rows): bad.append("a root appears twice")
    want = {(q, i) for q in n for i in range(n[q])}
    if seen != want: bad.append(f"{len(want - seen)} roots missing, {len(seen - want)} unexpected")
    for r in rows:
        w = f"t{r['task']}/r{r['root']}"; s = {a: r[f"success_{a}"] for a in D.ARMS}
        if None in s.values(): bad.append(f"{w}: an outcome is missing"); continue
        if any(r[f"timeout_{a}"] != 1 - s[a] or not 1 <= r[f"steps_{a}"] <= D.MAX_T or (not s[a] and r[f"steps_{a}"] != D.MAX_T) for a in D.ARMS): bad.append(f"{w}: outcome, timeout and steps disagree")
        case = r["case"]
        if (case == "none") != (not r["activated"]) or (case in ("gap", "immediate")) != bool(r["next_reached"]) or (case == "immediate") != bool(r["correction_next"]): bad.append(f"{w}: case {case} contradicts its flags")
        same = dict(none=["BSPTF"], terminal=["SPTF"], gap=["PF", "TS"], immediate=[]).get(case)
        if same is None: bad.append(f"{w}: unknown case"); continue
        if any(len({(s[a], r[f"steps_{a}"], r[f"corrections_{a}"]) for a in g}) > 1 for g in same): bad.append(f"{w}: arms that share a path differ")
        if r["activated"] and (r["first_step"] is None or r["next_step"] != r["first_step"] + D.REPLAN or r["corrections_S"] != 1): bad.append(f"{w}: timing of the first correction")
        if r["corrections_B"]: bad.append(f"{w}: B corrected")
        if r["correction_next"] and not r["alarm_next"]: bad.append(f"{w}: a correction without an alarm")
        if s["S"] - s["F"] != (s["P"] - s["F"]) + (s["S"] - s["P"]): bad.append(f"{w}: decomposition")
    if bad: raise SystemExit(f"{len(bad)} problems in the outcome table: {bad[:8]}")
    return True

# ---------------------------------------------------------------- exact tools
def mcnemar(gain, loss):
    """Two-sided exact test given the discordant pairs: twice the smaller binomial(1/2) tail, capped at one; 1 without discordant pairs."""
    for v in (gain, loss):
        if isinstance(v, bool) or not isinstance(v, (int, np.integer)) or v < 0: raise TypeError("discordant counts must be nonnegative integers")
    n, k = int(gain + loss), int(min(gain, loss))
    if n == 0: return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

def _tail(k, n, p):
    """P(X >= k), X ~ Binomial(n, p)."""
    if k <= 0: return 1.0
    if p <= 0 or k > n: return 0.0
    if p >= 1: return 1.0
    c = math.lgamma(n + 1); lp, lq = math.log(p), math.log1p(-p)
    return min(1.0, math.fsum(math.exp(c - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq) for i in range(k, n + 1)))

@lru_cache(None)
def clopper_pearson(k, n, conf):
    """Two-sided exact interval for a binomial probability; [0, 1] with nothing observed."""
    if not (isinstance(k, int) and isinstance(n, int) and 0 <= k <= n): raise TypeError("counts must be integers with 0 <= k <= n")
    if n == 0: return 0.0, 1.0
    a = (1 - conf) / 2
    def root(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) else (lo, m)
        return (lo + hi) / 2
    return 0.0 if k == 0 else root(lambda p: _tail(k, n, p) < a), 1.0 if k == n else root(lambda p: 1 - _tail(k + 1, n, p) > a)

def flips(u):
    u = np.asarray(u); return int((u > 0).sum()), int((u < 0).sum())

def conservative(gain, loss, n, conf=0.95):
    """Bounds for a paired difference from two simultaneous exact intervals (each side at 1-(1-conf)/2), unfavourable ends subtracted."""
    if n == 0: return [-1.0, 1.0]
    c = 1 - (1 - conf) / 2; (a, b), (x, y) = clopper_pearson(gain, n, c), clopper_pearson(loss, n, c); return [a - y, b - x]

def simultaneous(pf, sp, ts, n, alpha=D.FAMILY_ALPHA):
    """Simultaneous bounds for P-F, S-P, T-S and (F-P)-(T-S). Each argument is (gain, loss). Six directional flip probabilities get exact
    intervals at 1-alpha/6 each (Bonferroni), so all six hold together with probability at least 1-alpha; the rest is arithmetic."""
    for v in (pf, sp, ts):
        if isinstance(v, dict) or len(v) != 2: raise TypeError("pass (gain, loss) counts in that order")
    c = 1 - alpha / 6; box = {}
    for name, (g, l) in zip(D.COMPONENTS, (pf, sp, ts)):
        (a, b), (x, y) = clopper_pearson(int(g), int(n), c), clopper_pearson(int(l), int(n), c); box[name] = [a - y, b - x]
    box[D.INTERACTION] = [-box["P-F"][1] - box["T-S"][1], -box["P-F"][0] - box["T-S"][0]]; return box

# ---------------------------------------------------------------- resampling
def rng(name):
    """Order-independent stream of the analysis, separate from every simulation key."""
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(int.from_bytes(hashlib.sha256(f"timing-analysis-v{D.VERSION}/{name}".encode()).digest(), "big"))))

def quantiles(x): return [float(v) for v in np.percentile(x, [2.5, 97.5])]

def resample(U, name, draws=D.BOOTSTRAP):
    """U: (roots, contrasts). Whole roots are redrawn, so every contrast sees the same roots. Returns (draws, contrasts) means."""
    g = rng(f"roots/{name}"); n = len(U); return np.concatenate([U[g.integers(0, n, (min(500, draws - i), n))].mean(1) for i in range(0, draws, 500)])

def resample_layouts(U, layouts, name, draws=D.BOOTSTRAP):
    """Whole layouts are redrawn with all their roots."""
    g = rng(f"layouts/{name}"); ids = sorted(set(layouts)); lay = np.asarray(layouts); S = np.stack([U[lay == i].sum(0) for i in ids]); m = np.array([(lay == i).sum() for i in ids]); pick = g.integers(0, len(ids), (draws, len(ids)))
    return S[pick].sum(1) / m[pick].sum(1)[:, None]

# ---------------------------------------------------------------- contrasts
def value(r, c):
    s = lambda a: r[f"success_{a}"]
    if c == D.INTERACTION: return (s("F") - s("P")) - (s("T") - s("S"))
    return s(c[0]) - s(c[2])

def subset(rows, q, pop): return [r for r in rows if r["task"] == q and (pop == "all" or (pop == "activated" and r["activated"]) or (pop == "immediate" and r["correction_next"]))]

def contrasts(rows, q, pop):
    """Every reported contrast of one task and population, with its denominators and uncertainty."""
    R = subset(rows, q, pop); names = list(D.REPORTED) + [D.INTERACTION]; n = len(R); out = dict(task=q, population=pop, starts=n, layouts=len({r["layout"] for r in R}))
    out["success"] = {a: dict(count=sum(r[f"success_{a}"] for r in R), of=n, rate=sum(r[f"success_{a}"] for r in R) / n if n else None, exact95=list(clopper_pearson(sum(r[f"success_{a}"] for r in R), n, .95))) for a in D.ARMS}
    out["contrasts"] = {}
    if not n: return out
    U = np.array([[value(r, c) for c in names] for r in R], float); B = resample(U, f"t{q}/{pop}"); lay = [r["layout"] for r in R]; L = resample_layouts(U, lay, f"t{q}/{pop}"); tot = np.array([len([x for x in lay if x != i]) for i in sorted(set(lay))])
    for j, c in enumerate(names):
        u = U[:, j]; g, l = flips(u); e = dict(starts=n, difference=float(u.mean()), extra_per_100=float(100 * u.mean()), gain=g, loss=l, bootstrap95=quantiles(B[:, j]), layout_bootstrap95=quantiles(L[:, j]))
        loo = [float(u[np.asarray(lay) != i].mean()) for i, m in zip(sorted(set(lay)), tot) if m]; e["leave_one_layout_out"] = [min(loo), max(loo)] if loo else None
        if c == D.INTERACTION: e["values"] = {str(int(v)): int((u == v).sum()) for v in (-2, -1, 0, 1, 2)}
        else:
            x, y = np.array([r[f"success_{c[0]}"] for r in R]), np.array([r[f"success_{c[2]}"] for r in R]); e["table"] = dict(both=int((x * y).sum()), gain=g, loss=l, neither=int(((1 - x) * (1 - y)).sum()))
            e["conservative95"] = conservative(g, l, n); e["sparse"] = g + l < D.SPARSE; e["interval"] = e["conservative95"] if e["sparse"] else e["bootstrap95"]; e["interval_method"] = "conservative" if e["sparse"] else "bootstrap"
        out["contrasts"][c] = e
    k = [names.index(c) for c in D.MECHANISM]; pair = [(out["contrasts"][c]["gain"], out["contrasts"][c]["loss"]) for c in D.COMPONENTS]; box = simultaneous(*pair, n); se = B[:, k].std(0, ddof=1); ok = se > 0; z = np.zeros((len(B), len(k)))
    z[:, ok] = np.abs(B[:, k][:, ok] - U[:, k].mean(0)[ok]) / se[ok]; crit = float(np.percentile(z.max(1), 95))
    out["mechanism"] = {c: dict(estimate=float(U[:, i].mean()), simultaneous95=box[c], bootstrap_max_t95=[float(U[:, i].mean() - crit * s), float(U[:, i].mean() + crit * s)] if s > 0 else None) for c, i, s in zip(D.MECHANISM, k, se)}
    out["identity_holds"] = bool((U[:, names.index("S-F")] == U[:, names.index("P-F")] + U[:, names.index("S-P")]).all()); return out

def decide(rows):
    """The fixed test order. mcnemar is called for the second contrast only after the first came out significant and favourable."""
    def counts(c):
        u = [value(r, c) for r in subset(rows, D.PRIMARY["task"], "all")]; g, l = flips(u); return dict(contrast=c, starts=len(u), gain=g, loss=l, discordant=g + l, difference=float(np.mean(u)))
    def test(c): e = counts(c); p = mcnemar(e["gain"], e["loss"]); return dict(e, tested=True, p=p, significant=p <= D.ALPHA, favourable=e["gain"] > e["loss"])
    a = test(D.PRIMARY["contrast"]); go = a["significant"] and a["favourable"]
    b = test(D.GATED["contrast"]) if go else dict(counts(D.GATED["contrast"]), tested=False, reason="not tested: the primary result was not significant in favour of S")
    if go and b["significant"] and b["favourable"]: t = "One correction followed by withdrawal beat both the full controller and the unaided policy on fresh cabinet starts."
    elif go and b["significant"]: t = "Withdrawal after one correction beat the full controller but did worse than the unaided policy: it only reduces the harm of a weak controller."
    elif go: t = "Withdrawal after one correction beat the full controller. It was not shown to beat the unaided policy, so this supports only a repair of a weak controller."
    elif a["significant"]: t = "Withdrawal after one correction did worse than the full controller on fresh cabinet starts."
    else: t = "The primary comparison is inconclusive. This is not evidence that the two policies are equivalent."
    return dict(alpha=D.ALPHA, primary=a, second=b, reading=t, rule="the exact tests alone decide; intervals describe size and never open, replace or overturn a test")

# ---------------------------------------------------------------- burden and timing
def burden(rows, q, pop="all"):
    R = subset(rows, q, pop); n = len(R); per = lambda k, a: 100 * sum(r[f"{k}_{a}"] for r in R) / n if n else None
    return {a: dict(corrections_per_100=per("corrections", a), searches_per_100=per("searches", a), starts_with_a_correction=sum(r[f"corrections_{a}"] > 0 for r in R), steps_per_start=per("steps", a) / 100 if n else None) for a in D.ARMS}

def timing(rows, q):
    R = subset(rows, q, "all"); A = [r for r in R if r["activated"]]; c = lambda k: sum(r["case"] == k for r in R)
    return dict(starts=len(R), activated=len(A), activation_rate=len(A) / len(R) if R else None, cases={k: c(k) for k in ("none", "terminal", "gap", "immediate")}, delayed_second=sum(r["delayed_second"] for r in A), first_correction_truncated=sum(r["first_truncated"] for r in A), next_correction_truncated=sum(bool(r["next_truncated"]) for r in A),
                alarm_next=sum(bool(r["alarm_next"]) for r in A), correction_next=sum(bool(r["correction_next"]) for r in A), first_step_quartiles=[float(v) for v in np.percentile([r["first_step"] for r in A], [25, 50, 75])] if A else None)

# ---------------------------------------------------------------- forecast diagnostic
GROUPS = dict(anticipated=(1, 1), unexpected=(0, 1), false_warning=(1, 0), quiet=(0, 0))       # (forecast alarm, observed alarm)

def forecast(rows, q):
    """The critic's forecast of the next alarm, made at the first correction, against what the simulator then showed. A diagnostic, never a gate."""
    A = [r for r in rows if r["task"] == q and r["activated"]]; X = [dict(r, f=int(r["forecast_cost_next"] > r["monitor_limit_next"])) for r in A if r["forecast_available"] and r["next_reached"]]; out = dict(task=q, activated=len(A), checked=len(X), unavailable=len(A) - len(X), unavailable_because_the_episode_ended=sum(not r["next_reached"] for r in A))
    out["table"] = [dict(forecast_alarm=f, observed_alarm=o, corrected=c, starts=sum((r["f"], r["alarm_next"], r["correction_next"]) == (f, o, c) for r in X)) for f in (0, 1) for o in (0, 1) for c in (0, 1)]
    out["rates"] = dict(forecast_alarm=sum(r["f"] for r in X), observed_alarm=sum(r["alarm_next"] for r in X), corrected=sum(r["correction_next"] for r in X), of=len(X))
    out["limit_held_at_first_step"] = dict(forecast_alarm=sum(r["forecast_cost_next"] > r["monitor_limit_first"] for r in X), observed_alarm=sum(r["monitor_cost_next"] > r["monitor_limit_first"] for r in X), note="same histories, limit not allowed to fall between t and u; says nothing about later behaviour")
    err = np.array([r["monitor_cost_next"] - r["forecast_cost_next"] for r in X], float); h = out["limit_held_at_first_step"]; h["fewer_forecast_alarms"] = out["rates"]["forecast_alarm"] - h["forecast_alarm"]; h["fewer_observed_alarms"] = out["rates"]["observed_alarm"] - h["observed_alarm"]; h["corrections_that_needed_the_lower_limit"] = sum(r["correction_next"] and not r["monitor_cost_next"] > r["monitor_limit_first"] for r in X)
    out["main_comparison"] = "groups: roots whose alarm at u fired, split by whether it was forecast; unexpected minus anticipated. groups_by_correction is secondary"
    out["cost_observed_minus_forecast"] = dict(mean=float(err.mean()), bootstrap95=quantiles(resample(err[:, None], f"t{q}/forecast_error")[:, 0]), rmse=float(np.sqrt((err ** 2).mean()))) if len(X) else None
    def effects(G, key):
        e = dict(starts=len(G), layouts=len({r["layout"] for r in G}))
        for c in ("S-F", "P-F", "S-B", "F-B"):
            if G: u = np.array([value(r, c) for r in G], float); g, l = flips(u); e[c] = dict(difference=float(u.mean()), gain=g, loss=l, bootstrap95=quantiles(resample(u[:, None], f"t{q}/forecast/{key}/{c}")[:, 0]), conservative95=conservative(g, l, len(G)))
        if G: e["balance"] = {k: float(np.mean([r[k] for r in G])) for k in ("monitor_cost_first", "first_step", "advantage_full")} | dict(cost_error=float(np.mean([r["monitor_cost_next"] - r["forecast_cost_next"] for r in G])), per_layout={str(i): sum(r["layout"] == i for r in G) for i in sorted({r["layout"] for r in G})})
        return e
    pick = {k: [r for r in X if (r["f"], r["alarm_next"]) == v] for k, v in GROUPS.items()}; out["groups"] = {k: effects(G, k) for k, G in pick.items()}
    out["groups_by_correction"] = {k: effects([r for r in X if (r["f"], r["correction_next"]) == v], f"correction/{k}") for k, v in GROUPS.items()}
    a, b = pick["unexpected"], pick["anticipated"]; out["unexpected_minus_anticipated"] = {}
    for c in ("S-F", "P-F"):
        if len(a) < 2 or len(b) < 2: out["unexpected_minus_anticipated"][c] = None; continue
        x, y = (np.array([value(r, c) for r in G], float) for G in (a, b)); d = resample(x[:, None], f"t{q}/moderation/{c}/a")[:, 0] - resample(y[:, None], f"t{q}/moderation/{c}/b")[:, 0]; (p1, p2), (q1, q2) = (conservative(*flips(v), len(v), .975) for v in (x, y)); e = dict(difference=float(x.mean() - y.mean()), bootstrap95=quantiles(d), conservative95=[p1 - q2, p2 - q1])
        G = a + b; lay = sorted({r["layout"] for r in G}); Z = np.array([[1, r["f"] == 0, r["monitor_cost_first"], r["first_step"] / 100] + [r["layout"] == i for i in lay[1:]] for r in G], float); u = np.array([value(r, c) for r in G], float); fit = lambda i: np.linalg.lstsq(Z[i], u[i], rcond=None)[0][1]
        g = rng(f"t{q}/moderation/{c}/adjusted"); full = np.linalg.matrix_rank(Z) == Z.shape[1]; e["adjusted_for_severity_time_layout"] = None if not full else dict(difference=float(fit(np.arange(len(G)))), bootstrap95=quantiles([fit(g.integers(0, len(G), len(G))) for _ in range(D.BOOTSTRAP)]), method="least squares with monitor cost and step at the first correction and layout indicators")
        res = {"group": [], "single": []}
        for i, r in enumerate(G):
            o = [j for j, s in enumerate(G) if s["layout"] != r["layout"]]; same = [j for j in o if G[j]["f"] == r["f"]]
            if same: res["group"].append((u[i] - u[same].mean()) ** 2); res["single"].append((u[i] - u[o].mean()) ** 2)
        e["held_out_layout_rmse"] = {k: float(np.sqrt(np.mean(v))) for k, v in res.items()} if res["group"] else None; out["unexpected_minus_anticipated"][c] = e
    return out

# ---------------------------------------------------------------- everything
def analyse(rows, n=None):
    validate(rows, n); tasks = sorted({r["task"] for r in rows}); out = dict(study="recovery timing", design_version=D.VERSION, starts={str(q): sum(r["task"] == q for r in rows) for q in tasks}, signs="X-Y is success of X minus success of Y", decision=decide(rows))
    out["contrasts"] = {str(q): {p: contrasts(rows, q, p) for p in D.POPULATIONS} for q in tasks}; out["burden"] = {str(q): {p: burden(rows, q, p) for p in D.POPULATIONS} for q in tasks}; out["timing"] = {str(q): timing(rows, q) for q in tasks}; out["forecast"] = {str(q): forecast(rows, q) for q in tasks}
    c = out["contrasts"][str(D.PRIMARY["task"])]; out["benchmarks"] = {k: dict(b, **{x: dict(estimate_points=100 * c[p]["contrasts"][x]["difference"], interval_points=[100 * v for v in c[p]["contrasts"][x]["interval"]]) for x in ("S-F", "S-B") if c[p]["contrasts"]}) for k, b, p in ((k, D.BENCHMARKS[k], p) for k, p in (("all_starts_practical", "all"), ("activated_planning", "activated")))}
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("table"); ap.add_argument("out"); ap.add_argument("--fixture", action="store_true", help="a small synthetic table, never evidence"); a = ap.parse_args(); rows = read(a.table)
    n = {q: sum(r["task"] == q for r in rows) for q in sorted({r["task"] for r in rows})} if a.fixture else None; r = analyse(rows, n)
    if a.fixture: r["study"] = "SYNTHETIC FIXTURE, not evidence"
    r["input_sha256"] = hashlib.sha256(open(a.table, "rb").read()).hexdigest(); open(a.out, "w").write(json.dumps(r, indent=1, sort_keys=True) + "\n"); print(r["study"], "|", sum(r["starts"].values()), "starts | written", a.out)

if __name__ == "__main__": main()
