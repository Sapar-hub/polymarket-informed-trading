"""Stage 1, step 4c: event-level robustness of the calibration conclusions.

Trades within one event are not independent (one surprise outcome moves thousands of trades),
so for slice-level conclusions the FLB logit regression y ~ a + b*logit(p) gets
  * a Poisson bootstrap over EVENTS (event_id) for the CI of intercept and slope;
  * a leave-top-10-events-out refit: the 10 events with the largest positive excess
    sum(y - p) (count- or USDC-weighted) are dropped.
Verdict per slice: "systematic" if the slope CI excludes 1 both with and without the top-10 events,
"concentrated in a few events" if it excludes 1 only with them, else "not significant".
Also writes the top-10 events of us_politics and macro_tariffs as stage-2 event-study candidates.
Outputs: reports/tables/calibration_event_robustness.csv, data/interim/stage2_event_candidates.csv (outside stage1/)
"""
from __future__ import annotations
import numpy as np, pandas as pd
from common import ROOT, cfg, con, logger

c = cfg(); db = con(c); log = logger("stage1_step04c")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
REPS = c["calibration"]["bootstrap_reps"]; TOPK = c["calibration"].get("leave_out_top_events", 10)
rng = np.random.default_rng(c["seed"])

# event x price-bin x outcome cells (sums are exact; x = mean logit inside the cell)
# lean: event_id -> int code in DuckDB, strings only in a small lookup (the string frame took 15 GB)
db.execute(f"""create temp table evk as select event_id, (row_number() over (order by event_id) - 1)::int32 eid
  from (select distinct event_id from '{PROC}/markets_universe.parquet')""")
ev = db.sql(f"""select k.eid, u.category, u.market_type, u.yes_no, c.pb::int16 pb, c.y::int8 y,
    sum(c.n)::double n, sum(c.slg) slg, sum(c.sp) sp, sum(c.w) w, sum(c.wlg) wlg, sum(c.wp) wp
  from '{OUT}/calib_cells.parquet' c join '{PROC}/markets_universe.parquet' u using(market_id) join evk k using(event_id)
  group by all""").df()
for c_ in ("category", "market_type"): ev[c_] = ev[c_].astype("category")
evk = db.sql("select * from evk").df().set_index("eid").event_id
log.info("event cells: %d rows, %d events", len(ev), ev.eid.nunique())

def fit(x, y, w, beta0=None, it=50):
    X0 = np.ones_like(x); beta = np.array([0.0, 1.0]) if beta0 is None else beta0.copy()
    for _ in range(it):
        eta = beta[0] + beta[1] * x; mu = 1 / (1 + np.exp(-eta)); v = w * mu * (1 - mu)
        H = np.array([[v.sum(), (v * x).sum()], [(v * x).sum(), (v * x * x).sum()]]) + 1e-12 * np.eye(2)
        r = w * (y - mu); step = np.linalg.solve(H, np.array([r.sum(), (r * x).sum()])); beta = beta + step
        if np.abs(step).max() < 1e-9: break
    return beta

def flb_event(d: pd.DataFrame, wt: str) -> dict:
    sw, sl = ("n", "slg") if wt == "n" else ("w", "wlg")
    d = d[d[sw] > 0]
    x = (d[sl] / d[sw]).values; y = d.y.values.astype(float); w = d[sw].values / d[sw].values.mean()
    codes = np.unique(d.eid.values, return_inverse=True)[1]; ne = codes.max() + 1
    b = fit(x, y, w)
    reps = np.empty((REPS, 2))
    for r in range(REPS):
        pw = rng.poisson(1.0, ne)[codes]
        reps[r] = fit(x, y, w * pw, beta0=b, it=2)  # two Newton steps from the full estimate (asymptotically equivalent)
    lo, hi = np.percentile(reps, [2.5, 97.5], axis=0)
    return {"n_events": int(ne), "intercept": b[0], "int_lo": lo[0], "int_hi": hi[0], "slope": b[1], "slope_lo": lo[1], "slope_hi": hi[1]}

def excess(d, wt):
    e = (d.n * d.y - d.sp) if wt == "n" else (d.w * d.y - d.wp)
    return e.groupby(d.eid.values).sum().sort_values(ascending=False)

def slices():  # lazy, one subset alive at a time
    yield "all", "all", ev
    yield "all_ex_crypto_short", "all", ev[ev.category != "crypto_short"]
    yield "yes_no_ex_crypto_short", "all", ev[ev.yes_no & (ev.category != "crypto_short")]
    for k in sorted(ev.category.cat.categories): yield "category", k, ev[ev.category == k]
    for k in sorted(ev.market_type.cat.categories): yield "market_type", k, ev[ev.market_type == k]
res_f = TAB / "calibration_event_robustness.csv"
done = set(map(tuple, pd.read_csv(res_f)[["slice", "value", "weight"]].values)) if res_f.exists() else set()
for dim, val, d in slices():
    for wt in ("n", "w"):
        if (dim, val, wt) in done: continue
        top = excess(d, wt).head(TOPK).index
        full = flb_event(d, wt); cut = flb_event(d[~d.eid.isin(top)], wt)
        sig_full = not (full["slope_lo"] <= 1 <= full["slope_hi"]); sig_cut = not (cut["slope_lo"] <= 1 <= cut["slope_hi"])
        verdict = "systematic" if sig_full and sig_cut else ("concentrated_in_top_events" if sig_full else ("only_without_top" if sig_cut else "not_significant"))
        row = pd.DataFrame([{"slice": dim, "value": val, "weight": wt, **{f"{k}": v for k, v in full.items()},
                     **{f"{k}_wo_top{TOPK}": v for k, v in cut.items()}, "verdict": verdict,
                     "top_events": ";".join(map(str, evk.loc[list(top)].values))}])
        row.to_csv(res_f, mode="a", header=not res_f.exists(), index=False)  # checkpoint per slice
        log.info("%s=%s %s: slope %.3f [%.3f, %.3f] | w/o top%d %.3f [%.3f, %.3f] -> %s", dim, val, wt, full["slope"], full["slope_lo"],
                 full["slope_hi"], TOPK, cut["slope"], cut["slope_lo"], cut["slope_hi"], verdict)

# ---------------- stage-2 candidates: top-10 excess-YES events in us_politics and macro_tariffs (count-weighted)
mk = db.sql(f"""select event_id, any_value(category) category, count(*) n_markets, min(start_ts) start_ts, max(planned_end_sii) planned_end,
    max(close_ts) last_close_ts, list(question order by n_rows desc)[1] top_question, sum(y1) n_markets_yes
  from '{PROC}/markets_universe.parquet' group by 1""").df()
cand = []
for cat in ("us_politics", "macro_tariffs"):
    d = ev[ev.category == cat].assign(event_id=lambda x: evk.loc[x.eid].values)
    g = d.assign(ex_n=d.n * d.y - d.sp, ex_w=d.w * d.y - d.wp).groupby("event_id").agg(
        n_trades=("n", "sum"), usdc=("w", "sum"), excess_trades=("ex_n", "sum"), excess_usdc=("ex_w", "sum")).reset_index()
    g["share_of_category_excess"] = g.excess_trades / g.excess_trades.sum()
    g["excess_per_trade"] = g.excess_trades / g.n_trades
    cand.append(g.sort_values("excess_trades", ascending=False).head(TOPK).assign(category=cat, rank=range(1, TOPK + 1)))
cand = pd.concat(cand).merge(mk.drop(columns="category"), on="event_id", how="left")
cand.to_csv(ROOT / "data/interim/stage2_event_candidates.csv", index=False)
log.info("stage-2 candidates:\n%s", cand[["category", "rank", "event_id", "top_question", "excess_per_trade", "share_of_category_excess"]].to_string())
