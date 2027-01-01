"""Stage 1, step 1: column mapping and semantic checks on vgregoire trades/markets.

Writes data/interim/stage1/step01_*.csv and step01_summary.json. docs/column_map.md is
written by hand from these outputs.
"""
from __future__ import annotations
import json
from common import ROOT, cfg, con, trades_sql, logger

c = cfg(); db = con(c); log = logger("stage1_step01")
OUT = ROOT / c["paths"]["interim"]; OUT.mkdir(parents=True, exist_ok=True)
T = trades_sql(c)
SII = f"'{ROOT / c['paths']['sii_markets']}'"
VGM = f"'{ROOT / c['paths']['vg_markets']}'"
VGE = f"'{ROOT / c['paths']['vg_events']}'"
UF = f"'{ROOT / c['paths']['vg_user_features']}'"
CONTRACTS = "(" + ",".join(f"'{a}'" for a in c["contract_addresses"]) + ")"
summary: dict = {}

def q(sql: str):
    return db.sql(sql).df()

def save(df, name):
    df.to_csv(OUT / f"step01_{name}.csv", index=False)
    log.info("%s:\n%s", name, df.to_string(max_rows=80))
    return df

import pandas as pd

def cached(name, fn):
    """Re-use a saved section so a crashed run resumes where it stopped."""
    f = OUT / f"step01_{name}.csv"
    if f.exists():
        log.info("%s: cached", name); return pd.read_csv(f)
    return save(fn(), name)

YM = q(f"select distinct year, month from {T} order by all").itertuples(index=False)
YM = [(int(y), m) for y, m in YM]

def per_month(sql_tpl: str) -> pd.DataFrame:
    """Run a query month by month (partition-pruned) and stack results; bounds memory/temp disk."""
    out = []
    for y, m in YM:
        Tm = f"(select * from {T} where year={y} and month='{m}')"
        d = q(sql_tpl.format(Tm=Tm)); d.insert(0, "month", int(m)); d.insert(0, "year", y); out.append(d)
        log.info("  %d-%s done", y, m)
    return pd.concat(out, ignore_index=True)

def per_day_cached(name: str, sql_tpl: str) -> pd.DataFrame:
    """Day-by-day query with an incremental cache: each finished day is appended, a rerun skips it."""
    f = OUT / f"step01_{name}.csv"
    done = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["year", "month", "day"])
    seen = set(map(tuple, done[["year", "month", "day"]].astype(int).values.tolist()))
    days = q(f"select distinct year, month, day from {T} order by all")
    for y, m, d in days.itertuples(index=False):
        if (int(y), int(m), int(d)) in seen: continue
        Tm = f"(select * from {T} where year={y} and month='{m}' and day='{d}')"
        r = q(sql_tpl.format(Tm=Tm)); r.insert(0, "day", int(d)); r.insert(0, "month", int(m)); r.insert(0, "year", int(y))
        r.to_csv(f, mode="a", header=not f.exists(), index=False)
        if int(d) == 1: log.info("  %s: %d-%s started", name, y, m)
    out = pd.read_csv(f); log.info("%s: %d days, totals:\n%s", name, len(out), out.drop(columns=["year","month","day"]).sum().to_string())
    return out

# --- volume estimate before heavy work
n = q(f"select count(*) n from {T}")["n"][0]
log.info("trades rows: %d", n); summary["trades_rows"] = int(n)

# --- Q7 coverage by month
cov = cached("coverage_monthly_trades", lambda: per_month("""select count(*) n_trades, count(distinct trade_id) n_trade_ids,
  count(distinct market_id) n_markets, sum(price*quantity) usdc_volume, min(timestamp) first_ts, max(timestamp) last_ts from {Tm}"""))
cached("coverage_monthly_wallets", lambda: per_month("""select count(distinct a) n_wallets from (
  select maker_address a from {Tm} union all select taker_address from {Tm})"""))
summary["totals"] = q(f"""select count(distinct market_id) n_markets, count(distinct prediction_id) n_tokens,
  min(timestamp)::varchar first_ts, max(timestamp)::varchar last_ts from {T}""").iloc[0].to_dict()
summary["totals"]["n_trade_ids_sum_of_months"] = int(cov["n_trade_ids"].sum())
summary["n_wallets_total"] = int(q(f"select count(distinct a) n from (select maker_address a from {T} union all select taker_address from {T})")["n"][0])

# --- Q1 one row = ? (100 random trade_ids, seeded)
def _samp():
    db.execute(f"create or replace temp table samp as select trade_id from (select distinct trade_id from {T} where year=2025 and month in ('03','09')) using sample {c['step01']['n_random_trade_ids']} rows (reservoir, {c['seed'] % 2**31})")
    return q(f"""select t.trade_id, count(*) n_rows, count(distinct taker_address) n_takers, count(distinct maker_address) n_makers,
  count(distinct prediction_id) n_tokens, count(distinct taker_bought) n_taker_sides,
  sum(quantity) shares_total, sum(case when taker_bought then quantity else 0 end) taker_buy_shares,
  sum(case when not taker_bought then quantity else 0 end) taker_sell_shares,
  sum(price*quantity) usdc, min(price) pmin, max(price) pmax
  from {T} t join samp using(trade_id) group by 1 order by n_rows desc""")
cached("q1_random_trade_ids", _samp)
# a trade_id is one tx -> same day; checks run per month
per_day_cached("q1_global_by_day", """select
  (select count(*) from (select trade_id from {Tm} group by 1 having count(distinct taker_address)>1)) trade_ids_gt1_taker,
  (select count(*) from (select trade_id, day from {Tm} group by all having count(distinct taker_bought)>1 and count(distinct prediction_id)=1)) trade_ids_both_sides_one_token,
  (select count(*) from {Tm} a semi join {Tm} b on a.trade_id=b.trade_id and a.maker_address=b.taker_address) taker_also_maker_same_id,
  (select coalesce(sum(k-1),0) from (select count(*) k from {Tm} group by trade_id, prediction_id, maker_address, taker_address, price, quantity, taker_bought having count(*)>1)) exact_duplicate_rows,
  (select sum((maker_address=taker_address)::int) from {Tm}) self_trades,
  (select sum((lower(maker_address) in """+CONTRACTS+""" or lower(taker_address) in """+CONTRACTS+""")::int) from {Tm}) contract_address_rows""")

# --- Q2 price belongs to the row token: complement test token1/token2 same market, same second
per_day_cached("q2_complement_same_second", f"""with t as (select market_id, prediction_id, timestamp, sum(price*quantity)/sum(quantity) vw from {{Tm}} group by all),
s as (select id, token1, token2 from {SII}),
a as (select t1.vw p1, t2.vw p2 from t t1 join s on s.id=t1.market_id and t1.prediction_id=s.token1
      join t t2 on t2.market_id=t1.market_id and t2.prediction_id=s.token2 and t2.timestamp=t1.timestamp)
select count(*) n_pairs, median(p1+p2) med_sum, quantile_cont(p1+p2,0.05) q05, quantile_cont(p1+p2,0.95) q95,
  avg((abs(p1+p2-1)<={c['step01']['complement_tolerance']})::int) frac_sum_within_tol,
  avg((abs(p1-p2)<=0.005 and abs(p1-0.5)>0.05)::int) frac_same_price_not_mid from a""")
per_day_cached("q2_two_token_trade_ids", """with g as (select trade_id, prediction_id, taker_bought, sum(price*quantity)/sum(quantity) vw from {Tm} group by all),
p as (select a.vw pa, b.vw pb, a.taker_bought sa, b.taker_bought sb from g a join g b on a.trade_id=b.trade_id and a.prediction_id<b.prediction_id)
select count(*) n_trade_ids, sum((sa=sb)::int) n_same_taker_side, median(pa+pb) med_sum, avg((abs(pa+pb-1)<=0.01)::int) frac_sum_within_1c from p""")
summary["q2_token_mapping"] = q(f"""with t as (select distinct market_id, prediction_id from '{OUT}/vg_tokens.parquet' where market_id is not null)
select count(*) n_tokens, sum((t.prediction_id=s.token1)::int) is_token1, sum((t.prediction_id=s.token2)::int) is_token2, sum((s.id is null)::int) no_sii
from t left join {SII} s on s.id=t.market_id""").iloc[0].to_dict()
summary["q2_null_market_rows"] = int(q(f"select count(*) n from {T} where market_id is null")["n"][0])

# --- Q3 resolution encoding (token winner flag) vs SII payout vector
db.execute(f"""create temp table tok as select market_id, prediction_id, bool_or(winner) w_any, bool_and(winner) w_all,
  sum((winner is null)::int) n_null, count(*) n_rows,
  max(timestamp) last_ts from {T} where market_id is not null group by 1,2""")
summary["q3_winner_inconsistent_tokens"] = int(q("select count(*) n from tok where w_any<>w_all or (n_null>0 and n_null<n_rows)")["n"][0])
save(q(f"""with m as (select market_id, count(*) n_tok_traded, sum(w_any::int) n_win, max(last_ts) last_ts from tok group by 1),
j as (select m.*, s.closed, s.outcome_prices op, s.neg_risk, v.close_time, v.outcome_yes from m left join {SII} s on s.id=m.market_id left join {VGM} v on v.market_id::varchar=m.market_id)
select case when n_win is null and op='[''0.5'', ''0.5'']' and closed=1 then 'winner_null__sii_closed_50_50'
            when n_win is null and closed=1 then 'winner_null__sii_closed_other'
            when n_win is null then 'winner_null__sii_open'
            when n_tok_traded=2 and n_win=1 then 'resolved_1_0__both_tokens_traded'
            when n_tok_traded=1 then 'resolved__single_token_traded_win'||n_win::int
            else 'other_n_tok'||n_tok_traded||'_win'||n_win end status,
  count(*) n_markets, sum((neg_risk=1)::int) n_neg_risk, min(close_time)::varchar min_close, max(close_time)::varchar max_close
from j group by 1 order by 2 desc"""), "q3_resolution_status")
save(q(f"""with j as (select t.*, s.token1, s.outcome_prices op from tok t join {SII} s on s.id=t.market_id where t.w_any is not null)
select (prediction_id=token1) is_token1, w_any winner, op, count(*) n from j where op in ('[''1'', ''0'']','[''0'', ''1'']') group by all order by all"""), "q3_winner_vs_sii_payout")
save(q(f"""select op, count(*) n from (select s.outcome_prices op from (select distinct market_id from tok where w_any is null) t join {SII} s on s.id=t.market_id) group by 1 order by 2 desc limit 15"""), "q3_unresolved_sii_prices")
# timing: does trading stop at close_time? (proxy for resolved_ts, which is MISSING)
save(q(f"""with m as (select market_id, max(last_ts) last_ts from tok where w_any is not null group by 1)
select count(*) n, median(epoch(v.close_time)-epoch(m.last_ts))/3600 med_close_minus_last_trade_h,
  avg((m.last_ts > v.close_time + interval 1 hour)::int) frac_trades_gt1h_after_close,
  avg((v.close_time is null)::int) frac_close_null
from m join {VGM} v on v.market_id::varchar=m.market_id"""), "q3_close_time_vs_last_trade")
summary["q3_trades_rows_winner_null"] = int(q(f"select count(*) n from {T} where winner is null")["n"][0])

# --- Q4 split/merge/redeem presence
summary["q4"] = q(f"""select sum((price<=0 or price>=1)::int) price_out_of_0_1, sum((quantity<=0)::int) qty_nonpos,
  sum((lower(maker_address) in {CONTRACTS} or lower(taker_address) in {CONTRACTS})::int) contract_rows,
  min(price) pmin, max(price) pmax from {T}""").iloc[0].to_dict()

# --- Q5 categories
save(q(f"select category, count(*) n from {VGM} group by 1 order by 2 desc"), "q5_market_category")
save(q(f"select category, count(*) n from {VGE} group by 1 order by 2 desc"), "q5_event_category")
save(q(f"select category_original, count(*) n from {VGM} group by 1 order by 2 desc limit 30"), "q5_market_category_original")
summary["q5_market_event_join"] = q(f"select count(*) n, count(e.event_id) with_event from {VGM} m left join {VGE} e on e.event_id=m.event_id").iloc[0].to_dict()
summary["q5_trade_vs_market_category_mismatch_rows"] = int(q(f"""select count(*) n from {T} t join {VGM} m on m.market_id::varchar=t.market_id where t.year=2025 and t.month='06' and t.category is distinct from m.category""")["n"][0])

# --- Q6 user_features leakage: compare with full-history aggregates from trades for 500 random users
cols = q(f"describe select * from {UF}")[["column_name", "column_type"]]
save(cols, "q6_user_features_columns")
db.execute(f"create temp table us as select user_address, n_trades, first_trade, last_trade, n_markets from {UF} using sample 500 rows (reservoir, {c['seed'] % 2**31})")
save(q(f"""with legs as (select maker_address a, timestamp, market_id from {T} union all select taker_address, timestamp, market_id from {T}),
agg as (select a, count(*) n_legs, min(timestamp) f, max(timestamp) l, count(distinct market_id) nm from legs join us on us.user_address=legs.a group by 1)
select count(*) n_users, avg((us.first_trade=agg.f)::int) frac_first_eq_min_ts, avg((us.last_trade=agg.l)::int) frac_last_eq_max_ts,
  avg((us.n_trades=agg.n_legs)::int) frac_ntrades_eq_legs, avg((us.n_markets=agg.nm)::int) frac_nmarkets_eq
from us join agg on agg.a=us.user_address"""), "q6_leak_check")

(OUT / "step01_summary.json").write_text(json.dumps(summary, indent=2, default=str))
log.info("summary: %s", json.dumps(summary, indent=2, default=str))
