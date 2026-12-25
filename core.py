"""Work orders (made-up), late-job model, dispatch list and repeat failures."""
import heapq
import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# priority: (hours allowed to fix, share of jobs, weight when ranking)
PRIORITY = {"P1 Emergency": (4, .07, 8), "P2 Urgent": (24, .23, 4),
            "P3 Routine": (72, .45, 2), "P4 Planned": (168, .25, 1)}
# asset type: (trade, share of jobs, typical hands-on hours)
ASSETS = {"AC unit": ("HVAC", .40, 3.0), "Water pump": ("Plumbing", .12, 2.5),
          "Plumbing line": ("Plumbing", .16, 2.0), "Electrical panel": ("Electrical", .12, 2.0),
          "Lighting": ("Electrical", .12, 1.0), "Lift": ("Lifts", .08, 4.0)}
CREWS = {"HVAC": 5, "Plumbing": 2, "Electrical": 2, "Lifts": 2}
CATS = ["asset_type", "priority"]
NUMS = ["team_queue", "needs_part", "repeats_90d", "off_hours"]


def make_orders(seed=7, n=22000, crews=None):
    """One year of jobs. Each trade has a few crews, so a queue builds and jobs run late."""
    rng = np.random.default_rng(seed)
    end = pd.Timestamp("2026-12-15 09:00")
    start = end - pd.Timedelta(days=365)
    created = start + pd.to_timedelta(np.sort(rng.uniform(0, 365 * 24, n)), unit="h")
    kinds = rng.choice(list(ASSETS), n, p=[a[1] for a in ASSETS.values()])
    prios = rng.choice(list(PRIORITY), n, p=[p[1] for p in PRIORITY.values()])
    bad = [(f"Building {rng.integers(1, 13):02d}", k) for k in rng.choice(list(ASSETS), 30, p=[a[1] for a in ASSETS.values()])]
    free = {t: [0.0] * c for t, c in (crews or CREWS).items()}
    open_until = {t: [] for t in CREWS}  # same seed, so a what-if changes only the crew count
    seen, rows = {}, []
    for i in range(n):
        kind, prio, t0 = kinds[i], prios[i], (created[i] - start).total_seconds() / 3600
        trade, _, work = ASSETS[kind]
        building = f"Building {rng.integers(1, 13):02d}"
        asset = f"{building} / {kind} {rng.integers(100, 400)}"
        if rng.random() < .08:  # a few bad assets keep coming back
            hits = [b for b, k in bad if k == kind]
            if hits:
                building = hits[rng.integers(len(hits))]
                asset = f"{building} / {kind} {11 + bad.index((building, kind))}"
        past = [x for x in seen.get(asset, []) if t0 - x <= 90 * 24]
        seen[asset] = past + [t0]
        while open_until[trade] and open_until[trade][0] <= t0:
            heapq.heappop(open_until[trade])
        queue = len(open_until[trade])
        part = int(rng.random() < .10 + .06 * min(len(past), 3))
        off = int(created[i].hour < 7 or created[i].hour >= 18 or created[i].dayofweek >= 5)
        hands = work * rng.lognormal(0, .5) * (1 + .15 * min(len(past), 4))
        begin = max(t0, heapq.heappop(free[trade]))
        if prio == "P1 Emergency":  # emergencies jump the queue: the next technician leaves what they are doing
            heapq.heappush(free[trade], begin)
            begin = t0 + rng.exponential(1.0)
            heapq.heappush(free[trade], max(heapq.heappop(free[trade]), begin) + hands)
        else:
            heapq.heappush(free[trade], begin + hands)
        done = begin + hands + rng.exponential(1.0) * (1 + 1.5 * off)
        if part:
            done += rng.gamma(2, 18)  # waiting for the spare
        if rng.random() < .2:
            done += rng.exponential(30)  # no access, wrong diagnosis: unknown when the job is logged
        logged_part = part if rng.random() < .7 else int(rng.random() < .08)  # often only known on site
        heapq.heappush(open_until[trade], done)
        rows.append((f"WO-{i + 1:05d}", created[i], building, asset, kind, trade, prio,
                     queue, logged_part, len(past), off, created[i] + pd.Timedelta(hours=done - t0)))
    df = pd.DataFrame(rows, columns=["order", "created", "building", "asset", "asset_type", "team",
                                     "priority", "team_queue", "needs_part", "repeats_90d",
                                     "off_hours", "closed"])
    df["due"] = df.created + pd.to_timedelta(df.priority.map(lambda p: PRIORITY[p][0]), unit="h")
    df["late"] = (df.closed > df.due).astype(int)
    return df


def fit(train):
    model = make_pipeline(
        make_column_transformer((OneHotEncoder(handle_unknown="ignore"), CATS), (StandardScaler(), NUMS)),
        LogisticRegression(max_iter=1000))
    return model.fit(train[CATS + NUMS], train.late)


def split(df, test_from="2026-09-15"):
    """Train only on jobs already closed before the test window, so nothing leaks."""
    cut = pd.Timestamp(test_from)
    return df[df.closed < cut], df[df.created >= cut]


def catch_rate(late, score, share=.2):
    """Of all late jobs, how many sit in the top `share` of the ranking."""
    top = np.argsort(-np.asarray(score), kind="stable")[: int(len(score) * share)]
    return np.asarray(late)[top].sum() / max(np.sum(late), 1)


def evaluate(df):
    train, test = split(df)
    p = fit(train).predict_proba(test[CATS + NUMS])[:, 1]
    hours = test.priority.map(lambda x: PRIORITY[x][0])
    rule = (1 + test.team_queue + 20 * test.needs_part) / hours  # a sharp coordinator: tight deadline, parts, busy team
    return {"jobs_tested": len(test), "late_share": test.late.mean(),
            "auc_model": roc_auc_score(test.late, p), "auc_rule": roc_auc_score(test.late, rule),
            "caught_model": catch_rate(test.late, p), "caught_rule": catch_rate(test.late, rule)}


def dispatch_list(df, now="2026-12-15 09:00"):
    now = pd.Timestamp(now)
    model = fit(df[df.closed < pd.Timestamp("2026-09-15")])
    live = df[(df.created <= now) & (df.closed > now)].copy()
    live["risk"] = model.predict_proba(live[CATS + NUMS])[:, 1]
    live["hours_left"] = (live.due - now).dt.total_seconds() / 3600
    weight = live.priority.map(lambda p: PRIORITY[p][2])
    live["urgency"] = weight * np.where(live.hours_left < 0, 1, live.risk) / (1 + live.hours_left.clip(lower=0) / 24)
    live["action"] = np.select(
        [live.hours_left < 0, live.needs_part == 1, (live.hours_left < 8) | (live.risk > .5)],
        ["Overdue: escalate", "Chase the part", "Send a technician"], "On track")
    return live.sort_values("urgency", ascending=False)


def repeat_assets(df, now="2026-12-15 09:00", days=90, minimum=6):
    now = pd.Timestamp(now)
    r = df[(df.created <= now) & (df.created > now - pd.Timedelta(days=days))]
    out = r.groupby(["asset", "asset_type"]).agg(jobs=("order", "size"), late=("late", "sum"),
                                                  last_job=("created", "max")).reset_index()
    # only closed jobs can count as late
    closed_late = r[(r.closed <= now) & (r.late == 1)].groupby("asset").size()
    out["late"] = out.asset.map(closed_late).fillna(0).astype(int)
    return out[out.jobs >= minimum].sort_values(["jobs", "late"], ascending=False)


def late_share(df, now="2026-12-15 09:00", days=90):
    """Share of finished jobs from the last `days` that missed their deadline, by team."""
    now = pd.Timestamp(now)
    r = df[(df.created > now - pd.Timedelta(days=days)) & (df.closed <= now)]
    return r.groupby("team").late.mean()


def weekly_late(df, now="2026-12-15 09:00", weeks=26):
    now = pd.Timestamp(now)
    # finished jobs, plus open ones already past deadline, so the latest weeks are not flattered
    r = df[(df.created > now - pd.Timedelta(weeks=weeks)) & ((df.closed <= now) | (df.due < now))]
    w = r.groupby([pd.Grouper(key="created", freq="W"), "team"]).late.agg(["sum", "size"]).reset_index()
    return w[w.created <= now]  # full weeks only
