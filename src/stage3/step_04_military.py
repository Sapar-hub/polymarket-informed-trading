"""Stage 3, step 5 (decision #80): military longshot win rate vs prices; bootstrap by event and by story; without top 1/3/5 clusters.
Output: reports/tables/orca_military_winrate.csv, orca_military_top_events.csv"""
from __future__ import annotations
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
import numpy as np, pandas as pd
from common import ROOT, cfg, logger
c = cfg(); log = logger("stage3_step04"); D = ROOT / "data/interim/stage3"; TAB = ROOT / c["paths"]["tables"]
B = pd.read_parquet(D / "bets.parquet"); B = B[(B["var"] == (D / "main_variant.txt").read_text()) & B.mil]
CN = ["iran", "khamenei", "israel", "gaza", "hamas", "hezbollah", "lebanon", "venezuel", "maduro", "ukrain", "russia", "putin", "zelensk", "syria", "houthi", "yemen", "taiwan", "china", "korea", "greenland", "india", "pakistan", "cuba", "mexico", "colombia"]
AL = {"khamenei": "iran", "maduro": "venezuel", "putin": "russia", "zelensk": "ukrain", "hamas": "gaza", "hezbollah": "lebanon", "houthi": "yemen"}
def story(q, d, m):
    hit = next((k for k in CN if k in q.lower()), None)
    return f"{AL.get(hit, hit) if hit else 'm' + m}|{d}"
B["story"] = [story(q, d, m) for q, d, m in zip(B.question, B.close_ts.dt.tz_convert("UTC").dt.date, B.market_id)]
rng = np.random.default_rng(c["seed"] + 850); rows = []; tops = []
def ci(x, cl):
    g = x.groupby(cl).agg(n=("win", "size"), w=("win", "sum"), p=("p", "sum"), pc=("p_cal", "sum")).values.astype(float); G = len(g)
    s = np.stack([rng.multinomial(G, np.full(G, 1 / G)) for _ in range(10000)]) @ g
    f = lambda v: np.percentile(v, [2.5, 97.5]).round(4)
    return G, f(s[:, 1] / s[:, 0]), f((s[:, 1] - s[:, 2]) / s[:, 0]), f((s[:, 1] - s[:, 3]) / s[:, 0])
for u in ("u1", "u2"):
    d = B[B[u]]
    for cl in ("event_id", "story"):
        a = d.assign(ex=d.win - d.p).groupby(cl).agg(question=("question", "first"), n=("win", "size"), wins=("win", "sum"), exp=("p", "sum"), excess=("ex", "sum"), wallets=("wallet", "nunique"))
        for by in ("excess", "n"):
            o = a.sort_values(by, ascending=False)
            tops.append(o.head(5).reset_index(names="cluster").assign(universe=u, cluster_type=cl, by=by, rank=range(1, 6)))
            for k in (0, 1, 3, 5):
                if k == 0 and by == "n": continue
                x = d[~d[cl].isin(o.index[:k])]; G, w, e, ec = ci(x, cl)
                rows.append({"universe": u, "cluster": cl, "dropped_top": k, "ranked_by": by if k else "-", "n_bets": len(x), "n_clusters": G, "win_rate": x.win.mean(), "win_lo": w[0], "win_hi": w[1],
                             "mean_p": x.p.mean(), "mean_p_cal": x.p_cal.mean(), "excess": (x.win - x.p).mean(), "ex_lo": e[0], "ex_hi": e[1], "excess_cal": (x.win - x.p_cal).mean(), "exc_lo": ec[0], "exc_hi": ec[1]})
r = pd.DataFrame(rows); r.to_csv(TAB / "orca_military_winrate.csv", index=False); t = pd.concat(tops); t.to_csv(TAB / "orca_military_top_events.csv", index=False)
log.info("military:\n%s", r.round(3).to_string()); log.info("top:\n%s", t[(t.by == "excess")].round(1).to_string())
