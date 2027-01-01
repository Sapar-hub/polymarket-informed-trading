"""Stage 1, step 2: market universe, categories, market type, crypto_short, close_time tails.

Inputs: vgregoire markets, SII markets (token1, neg_risk, payout), vg_tokens (winner per token),
wm_A (wallet x market, for unique wallets), trades (rows per market-month, tails after close_time).
Output: data/processed/markets_universe.parquet (+ all markets with status in data/interim/stage1/markets_all.parquet),
reports/tables/{universe_exclusions,category_check,type_check,crypto_short_share_q1_2026,close_time_tails}.csv
"""
from __future__ import annotations
import re
import numpy as np, pandas as pd
from common import ROOT, cfg, con, trades_sql, logger

c = cfg(); db = con(c); log = logger("stage1_step02"); T = trades_sql(c)
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
for p in (PROC, TAB): p.mkdir(parents=True, exist_ok=True)
U = c["universe"]

from rules import categorize, mtype

# ---------------- market table
SII = f"'{ROOT / c['paths']['sii_markets']}'"; VGM = f"'{ROOT / c['paths']['vg_markets']}'"; VGE = f"'{ROOT / c['paths']['vg_events']}'"
wm = OUT / "wm_A.parquet"
db.execute(f"create temp table nw as select market_id, count(*) n_wallets, sum(b1_usdc+b2_usdc) usdc_legs from '{wm}' group by 1")
m = db.sql(f"""
with tok as (select market_id, prediction_id, w_any winner, n_rows, first_ts, last_ts from '{OUT}/vg_tokens.parquet' where market_id is not null),
mk as (select s.id market_id, s.condition_id, s.token1, s.token2, s.answer1, s.answer2, s.neg_risk::int neg_risk, s.closed::int sii_closed, s.outcome_prices,
  s.end_date planned_end_sii,
  sum(t.n_rows) n_rows, min(t.first_ts) first_trade_ts, max(t.last_ts) last_trade_ts, count(t.prediction_id) n_tok_traded,
  max(case when t.prediction_id=s.token1 then t.winner::int end) w1, max(case when t.prediction_id=s.token2 then t.winner::int end) w2
  from tok t join {SII} s on s.id=t.market_id group by all)
select v.market_id::varchar market_id, v.question, v.category base_category, v.event_id, e.category event_category, e.title event_title,
  v.market_start_time::timestamptz start_ts, v.expiration_time::timestamptz end_ts, v.close_time::timestamptz close_ts,
  (epoch(v.expiration_time::timestamptz)-epoch(v.market_start_time::timestamptz))/3600 dur_h, v.has_fee,
  mk.* exclude (market_id), coalesce(nw.n_wallets,0) n_wallets
from {VGM} v join mk on mk.market_id=v.market_id::varchar left join {VGE} e on e.event_id=v.event_id left join nw on nw.market_id=v.market_id::varchar
""").df()
log.info("markets with trades: %d", len(m))
# y = outcome of token1 (index 0); single-token markets: complement of the traded token's flag
m["y1"] = np.where(m.w1.notna(), m.w1, np.where(m.w2.notna(), 1 - m.w2, np.nan))
half = m.outcome_prices.eq("['0.5', '0.5']"); clean = m.outcome_prices.isin(["['1', '0']", "['0', '1']"])
m["status"] = np.select(
    [m.y1.notna() & ~(m.w1.notna() & m.w2.notna() & (m.w1 == m.w2)),
     m.y1.isna() & half & (m.sii_closed == 1),
     m.y1.isna() & clean & (m.sii_closed == 1),
     m.y1.isna() & (m.sii_closed == 1),
     m.y1.isna()],
    ["resolved_1_0", "fifty_fifty", "resolved_after_sample", "closed_other_or_cancelled", "open"], "inconsistent")
# outcome from SII payout (for markets resolved after the vgregoire window); validated against in-sample winners below
m["y1_sii"] = np.where(m.outcome_prices.eq("['1', '0']"), 1.0, np.where(m.outcome_prices.eq("['0', '1']"), 0.0, np.nan))
chk = m[m.status.eq("resolved_1_0") & m.y1_sii.notna()]
log.info("SII payout vs in-sample winner: %d markets, agreement %.5f", len(chk), (chk.y1 == chk.y1_sii).mean())
m["yes_no"] = m.answer1.eq("Yes") & m.answer2.eq("No")  # index 0 = Yes (No/Yes order never occurs)
END = pd.Timestamp(U["sample_end"])
m["planned_in_sample"] = (m.planned_end_sii <= END) & (m.end_ts <= END)  # NaT -> False
m["y1"] = np.where(m.status.eq("resolved_after_sample"), m.y1_sii, m.y1)
m["category"] = [categorize(q, b, d) for q, b, d in zip(m.question, m.base_category, m.dur_h)]
m["market_type"] = [mtype(q) for q in m.question]
m["crypto_short"] = m.category.eq("crypto_short")
m["in_universe_v1"] = m.status.eq("resolved_1_0") & (m.n_wallets >= U["min_unique_wallets"])  # old rule: resolved inside the window
# v2: inclusion must not depend on the outcome -> planned end inside the window; outcome from the sample or, if later, from SII
m["in_universe"] = (m.status.isin(["resolved_1_0", "resolved_after_sample"]) & m.y1.notna() & m.planned_in_sample
                    & (m.n_wallets >= U["min_unique_wallets"]))
m.to_parquet(OUT / "markets_all.parquet", index=False)

# ---------------- exclusions table
ex = (m.assign(lt20=lambda d: d.status.eq("resolved_1_0") & (d.n_wallets < U["min_unique_wallets"]))
        .groupby("status").agg(n_markets=("market_id", "size"), n_rows=("n_rows", "sum"), n_neg_risk=("neg_risk", "sum"),
                               lt20_wallets=("lt20", "sum")).reset_index())
ex.loc[len(ex)] = ["IN_UNIVERSE", int(m.in_universe.sum()), int(m.loc[m.in_universe, "n_rows"].sum()), int(m.loc[m.in_universe, "neg_risk"].sum()), 0]
ex.loc[len(ex)] = ["(planned end after sample, dropped from v1)", int((m.in_universe_v1 & ~m.in_universe).sum()), int(m.loc[m.in_universe_v1 & ~m.in_universe, "n_rows"].sum()), 0, 0]
ex.loc[len(ex)] = ["(resolved after sample, added)", int((~m.in_universe_v1 & m.in_universe).sum()), int(m.loc[~m.in_universe_v1 & m.in_universe, "n_rows"].sum()), 0, 0]
ex.to_csv(TAB / "universe_exclusions.csv", index=False)
vv = (m[m.in_universe_v1 | m.in_universe].assign(dropped=lambda d: d.in_universe_v1 & ~d.in_universe, added=lambda d: ~d.in_universe_v1 & d.in_universe)
      .groupby(["category", "market_type"]).apply(lambda d: pd.Series({
          "n_v1": int(d.in_universe_v1.sum()), "dropped": int(d.dropped.sum()), "added": int(d.added.sum()), "n_v2": int(d.in_universe.sum()),
          "yes_rate_v1": d.loc[d.in_universe_v1, "y1"].mean(), "yes_rate_dropped": d.loc[d.dropped, "y1"].mean(),
          "yes_rate_v2": d.loc[d.in_universe, "y1"].mean(), "non_yes_no_v2": int((d.in_universe & ~d.yes_no).sum())}), include_groups=False).reset_index())
vv.to_csv(TAB / "universe_v1_vs_v2.csv", index=False); log.info("v1 vs v2:\n%s", vv.round(3).to_string()); log.info("exclusions:\n%s", ex.to_string())
uni = m[m.in_universe].copy()
uni.to_parquet(PROC / "markets_universe.parquet", index=False)
log.info("universe by category:\n%s", uni.groupby("category").agg(n=("market_id", "size"), rows=("n_rows", "sum")).to_string())

# ---------------- manual-check samples (filled in by hand -> *_checked.csv)
rng = np.random.default_rng(c["seed"])
s1 = uni.sample(U["category_check_n"], random_state=c["seed"]).assign(sample="random_universe")
pol = uni[uni.base_category.isin(["Politics", "Finance", "Culture", "Tech"])]
s2 = pol.sample(U["category_check_n"], random_state=c["seed"] + 1).assign(sample="politics_finance_culture_tech")
# never overwrite the hand-labelled checks (they hold manual_* columns); samples were drawn from the v1 universe
if not (TAB / "category_check.csv").exists():
    pd.concat([s1, s2])[["sample", "market_id", "base_category", "category", "question"]].to_csv(TAB / "category_check.csv", index=False)
if not (TAB / "type_check.csv").exists():
    uni.sample(U["type_check_n"], random_state=c["seed"] + 2)[["market_id", "category", "market_type", "question"]].to_csv(TAB / "type_check.csv", index=False)

# ---------------- rows per market-month + tails after close_time (one pass, month by month)
db.register("mk", m[["market_id", "close_ts", "category", "in_universe", "base_category", "question"]].assign(
    updown=m.question.str.lower().str.contains("up or down")))
ym = db.sql(f"select distinct year, month from {T} order by all").fetchall()
parts = []
mm_f = OUT / "market_month_rows.parquet"
for y, mo in ([] if mm_f.exists() else ym):
    parts.append(db.sql(f"""select t.market_id, {y} y, {int(mo)} mo, count(*) n_rows,
        count(*) filter (where t.timestamp > mk.close_ts) n_after_close, count(*) filter (where t.timestamp > mk.close_ts + interval 1 hour) n_after_close_1h,
        count(*) filter (where t.timestamp > mk.close_ts + interval 1 day) n_after_close_1d
        from (select market_id, timestamp from {T} where year={y} and month='{mo}') t join mk using(market_id) group by 1""").df())
mm = pd.read_parquet(mm_f) if mm_f.exists() else pd.concat(parts, ignore_index=True)
mm.to_parquet(mm_f, index=False)
q1 = mm[(mm.y == 2026) & (mm.mo <= 3)].merge(m[["market_id", "category", "base_category", "in_universe", "question"]], on="market_id")
q1["updown"] = q1.question.str.lower().str.contains("up or down")
tot = q1.n_rows.sum()
sh = q1.groupby(["category"]).agg(n_markets=("market_id", "nunique"), n_rows=("n_rows", "sum")).reset_index()
sh["share_rows_q1_2026"] = sh.n_rows / tot
sh_u = q1[q1.in_universe].groupby("category").n_rows.sum() / q1[q1.in_universe].n_rows.sum()
sh["share_rows_q1_2026_in_universe"] = sh.category.map(sh_u)
sh.loc[len(sh)] = ["(finance up-or-down)", q1[(q1.base_category == "Finance") & q1.updown].market_id.nunique(),
                   q1[(q1.base_category == "Finance") & q1.updown].n_rows.sum(), q1[(q1.base_category == "Finance") & q1.updown].n_rows.sum() / tot, np.nan]
sh.sort_values("n_rows", ascending=False).to_csv(TAB / "crypto_short_share_q1_2026.csv", index=False)
log.info("Q1 2026 row shares:\n%s", sh.to_string())

# ---------------- close_time tails
res = m[m.status.eq("resolved_1_0")].merge(mm.groupby("market_id")[["n_rows", "n_after_close", "n_after_close_1h", "n_after_close_1d"]].sum()
                                           .rename(columns={"n_rows": "rows_chk"}), on="market_id", how="left")
res["gap_close_last_h"] = (res.close_ts - pd.to_datetime(res.last_trade_ts).dt.tz_localize("UTC")).dt.total_seconds() / 3600
def tails(d, label):
    return {"set": label, "n_markets": len(d), "n_rows": int(d.n_rows.sum()),
            "rows_after_close": int(d.n_after_close.sum()), "rows_after_close_1h": int(d.n_after_close_1h.sum()), "rows_after_close_1d": int(d.n_after_close_1d.sum()),
            "share_rows_after_close": d.n_after_close.sum() / d.n_rows.sum(),
            "markets_any_after_close_1h": int((d.n_after_close_1h > 0).sum()),
            "markets_close_gt_7d_after_last_trade": int((d.gap_close_last_h > 168).sum()),
            "markets_close_null": int(d.close_ts.isna().sum()),
            "gap_h_p50": d.gap_close_last_h.median(), "gap_h_p90": d.gap_close_last_h.quantile(.9), "gap_h_p99": d.gap_close_last_h.quantile(.99),
            "gap_h_min": d.gap_close_last_h.min()}
tl = pd.DataFrame([tails(res, "resolved_all"), tails(res[res.in_universe], "universe")] +
                  [tails(res[res.in_universe & res.category.eq(k)], f"universe:{k}") for k in sorted(uni.category.unique())])
tl.to_csv(TAB / "close_time_tails.csv", index=False); log.info("close_time tails:\n%s", tl.to_string())
