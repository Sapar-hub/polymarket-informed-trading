"""Follow-up: where the PnL of the wallets flagged in stage 1, step 5 comes from (descriptive, no new tests).

Flagged = plain BH 0.05, H0 = p_cal, ACAT, families main and crypto_short. PnL is before fees.
Modes:
  positions      spread / net-bet split (non-negRisk), total PnL by event (negRisk), markets per wallet
  examples       spread formula on 5 positions rebuilt from raw fills
  fills <1..4>   raw fills of flagged wallets in exact-news-time markets and Axiom (one part of the period)
  skew           YES/NO skew in the 24 h before news vs the same wallet's earlier trades in the same market
Outputs: reports/tables/followup_*.csv; fills go to data/interim/followup/.
"""
from __future__ import annotations
import glob, sys
import duckdb, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TAB = ROOT / "reports/tables"; S1 = ROOT / "data/interim/stage1"; PROC = ROOT / "data/processed"; RAW = ROOT / "data/raw/vgregoire/trades"
TMP = ROOT / "data/interim/followup"; TMP.mkdir(exist_ok=True)
CONTROL = "8446132089"  # sha256 prefix of the address published by Lookonchain (Axiom), see reports/stage1_summary.md
AXIOM = "1419011"; AXIOM_NEWS = "2026-02-26 13:41:04+00"  # tweet id time, decision #63
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.float_format", lambda v: f"{v:,.4f}")

mode = sys.argv[1]
db = duckdb.connect()
db.execute(f"set memory_limit='4GB'; set threads=2; set TimeZone='UTC'; set temp_directory=''; set preserve_insertion_order=false")
db.execute(f"""create temp table fl as select wallet, fam, mm from '{S1}/step05/real_findings_with_addresses.parquet' where "f_cal_BH_0.05" """)
MK = f"'{S1}/markets_all.parquet'"
POS = f"""select p.*, fl.fam from '{PROC}/positions_A/*.parquet' p
  join fl on fl.wallet = p.wallet and fl.fam = case when coalesce(p.crypto_short, false) then 'cshort' else 'main' end"""


def save(sql: str, name: str):
    d = db.sql(sql).df(); d.to_csv(TAB / f"followup_{name}.csv", index=False); print(f"## {name}\n{d.head(30).to_string()}\n", flush=True)


def control_wallet() -> str:
    return db.sql(f"select wallet from '{S1}/wallets_A_v3add.parquet' where sha256(lower(wallet))[1:10] = '{CONTROL}'").fetchall()[0][0]


def positions():
    db.execute(f"""create temp table p as select wallet, market_id, event_id, fam, is_mm_like mm, coalesce(neg_risk, 0) nr, matched_pairs mp,
      net_shares_at_resolution net, buy_shares bs, pnl_total pt, pnl_net_bet pn, p_entry pe, sell_vwap sv from ({POS})""")
    # spread_pnl = pnl_total - pnl_net_bet = matched * (1 - vwap_yes - vwap_no) = matched * (sell_vwap - p_entry)
    save("select count(*) n_pos, max(abs((pt - pn) - coalesce(mp*(sv - pe), 0))) max_abs_diff from p", "spread_identity")
    save("""select fam, mm is_mm_like, count(*) n_pos, count(distinct wallet) wallets, sum(pt - pn) spread_pnl, sum(pn) pnl_net_bet, sum(pt) pnl_total,
      avg((pn > 0)::int) share_net_bet_pos from p where nr = 0 group by all order by fam desc, mm""", "pnl_split_non_negrisk")
    save("""select fam, mm is_mm_like, count(*) wallets, median(a) median_net_bet, median(s) median_spread, sum(a) filter (where r <= 10) top10_net_bet, sum(a) net_bet
      from (select *, row_number() over (partition by fam, mm order by a desc) r from (select fam, mm, wallet, sum(pn) a, sum(pt - pn) s from p where nr = 0 group by all))
      group by all order by fam desc, mm""", "pnl_by_wallet_non_negrisk")
    save("""select coalesce(fam, 'all') fam, count(*) entries, quantile_cont(n, 0.25) q1, median(n) median, quantile_cont(n, 0.75) q3
      from (select fam, wallet, count(*) n from p group by all) group by grouping sets ((fam), ()) order by 1""", "markets_per_wallet")
    # negRisk: conversions are not in the source -> only total PnL over all markets of the event
    db.execute("create temp table we as select distinct wallet, fam, mm, event_id from p where nr = 1")
    db.execute(f"""create temp table g as select we.wallet, we.fam, we.mm, we.event_id, any_value(k.event_title) title, count(*) n_markets,
        bool_and(k.status = 'resolved_1_0') complete, sum(w.b1_sh*k.y1 + w.b2_sh*(1 - k.y1) - w.b1_usdc - w.b2_usdc) pnl
      from (select wallet, market_id, b1_sh, b1_usdc, b2_sh, b2_usdc from '{S1}/wm_A.parquet' where wallet in (select wallet from we)) w
      join (select market_id, event_id, event_title, status, y1 from {MK} where neg_risk = 1) k using (market_id)
      join we on we.wallet = w.wallet and we.event_id = k.event_id group by all""")
    db.execute("create temp table e as select fam, mm, event_id, any_value(title) title, count(*) wallets, sum(n_markets) positions, sum(pnl) pnl from g where complete group by all")
    save("""select e.fam, e.mm is_mm_like, count(*) events, sum(pnl) pnl_total, avg((pnl > 0)::int) share_events_pos, median(pnl) median_pnl,
      any_value(x.n) wallet_events_excluded from e left join (select fam, mm, count(*) n from g where not complete group by all) x on x.fam = e.fam and x.mm = e.mm
      group by all order by 1 desc, 2""", "negrisk_summary")
    save("select * from e order by pnl desc", "negrisk_event_pnl")


def examples():
    s = db.sql(f"""select * from (select wallet, market_id, fam, is_mm_like mm, first_ts, long_token, y, pnl_total, pnl_net_bet,
        row_number() over (partition by fam, is_mm_like order by hash(wallet||market_id)) r from ({POS})
        where coalesce(neg_risk, 0) = 0 and matched_pairs > 0 and n_legs between 4 and 10 and first_ts::date = last_ts::date) where r = 1
      union all select wallet, market_id, 'control', is_mm_like, first_ts, long_token, y, pnl_total, pnl_net_bet, 1
      from '{PROC}/positions_A_v3add/*.parquet' where wallet = '{control_wallet()}' and market_id = '1419026'""").df()
    out = []
    for r in s.itertuples():
        d, w = r.first_ts, r.wallet
        fs = [f for f in glob.glob(f"{RAW}/year={d.year}/*/*/*.parquet") if int(f.split("month=")[1].split("/")[0]) == d.month and int(f.split("day=")[1].split("/")[0]) == d.day]
        f = db.sql(f"""select t.prediction_id = m.token1 t1, (t.taker_address = '{w}') = t.taker_bought buy, t.price, t.quantity from read_parquet({fs}) t
          join (select market_id, token1 from {MK} where market_id = '{r.market_id}') m using (market_id) where t.taker_address = '{w}' or t.maker_address = '{w}'""").df()
        y1 = r.y if r.long_token == 1 else 1 - r.y
        cash, inv, sh, cost = 0.0, {1: 0.0, 0: 0.0}, {1: 0.0, 0: 0.0}, {1: 0.0, 0: 0.0}
        for z in f.itertuples():
            cash += (-1 if z.buy else 1) * z.price * z.quantity; inv[int(z.t1)] += (1 if z.buy else -1) * z.quantity
            k = int(z.t1 == z.buy); sh[k] += z.quantity; cost[k] += z.quantity * (z.price if z.buy else 1 - z.price)
        vy, vn = cost[1] / sh[1], cost[0] / sh[0]
        out.append({"fam": r.fam, "is_mm_like": r.mm, "market_id": r.market_id, "fills": len(f), "yes_sh": sh[1], "no_sh": sh[0], "vwap_yes": vy, "vwap_no": vn,
                    "literal_cash_pnl": cash + inv[1] * y1 + inv[0] * (1 - y1), "pnl_total": r.pnl_total, "pnl_net_bet": r.pnl_net_bet,
                    "spread_pnl": r.pnl_total - r.pnl_net_bet, "formula": min(sh.values()) * (1 - vy - vn)})
    d = pd.DataFrame(out); d.to_csv(TAB / "followup_spread_examples.csv", index=False); print(d.T.to_string())


EV = f"""select e.market_id::varchar market_id, e.question, e.t_news_utc tn from '{PROC}/stage2_events_verified.parquet' e where e.quality = 'exact'
  and e.market_id::varchar in (select market_id from '{PROC}/positions_A/*.parquet' where wallet in (select wallet from fl where fam = 'main'))
  union all select '{AXIOM}', 'Axiom (separate)', timestamptz '{AXIOM_NEWS}'"""


def fills(part: str):
    when = {"1": "year < 2025", "2": "year = 2025 and month::int <= 10", "3": "(year = 2025 and month::int > 10) or (year = 2026 and month::int = 1)",
            "4": "year = 2026 and month::int = 2"}[part]  # all news times are before March 2026
    ids = ",".join(f"'{r[0]}'" for r in db.sql(f"select market_id from ({EV})").fetchall())
    db.execute(f"create temp table ws as select wallet from fl where fam = 'main' union select '{control_wallet()}'")
    db.execute(f"""copy (select timestamp ts, market_id, prediction_id, quantity, maker_address, taker_address, taker_bought
      from read_parquet('{RAW}/*/*/*/*.parquet', hive_partitioning = true) where ({when}) and market_id in ({ids})
        and (maker_address in (select wallet from ws) or taker_address in (select wallet from ws))) to '{TMP}/fills_{part}.parquet' (format parquet)""")


def skew():
    cw = control_wallet()
    db.execute(f"create temp table ev as {EV}")
    db.execute(f"create temp table r as select t.*, t.prediction_id = m.token1 t1 from '{TMP}/fills_*.parquet' t join (select market_id, token1 from {MK}) m using (market_id)")
    db.execute(f"""create temp table l as select * from (select taker_address wallet, market_id, ts, quantity q, (t1 = taker_bought) yes from r
      union all select maker_address, market_id, ts, quantity, (t1 = (not taker_bought)) from r) where wallet in (select wallet from fl where fam = 'main') or wallet = '{cw}'""")
    w24, prior = "ts < tn and ts >= tn - interval 24 hour", "ts < tn - interval 24 hour"
    db.execute(f"""create temp table a as select l.wallet, l.market_id, any_value(question) question, any_value(tn) news_utc,
      coalesce(sum(q) filter (where {w24}), 0) sh_24h, coalesce(sum(q*(case when yes then 1 else -1 end)) filter (where {w24}), 0) net_24h,
      coalesce(sum(q) filter (where {prior}), 0) sh_prior, coalesce(sum(q*(case when yes then 1 else -1 end)) filter (where {prior}), 0) net_prior
      from l join ev using (market_id) group by 1, 2""")
    db.execute(f"create temp table b as select *, net_24h/nullif(sh_24h, 0) skew_24h, net_prior/nullif(sh_prior, 0) skew_prior from a")
    both = "sh_24h > 0 and sh_prior > 0"
    agg = f"""count(*) positions, count(*) filter (where sh_24h > 0) traded_24h, count(*) filter (where {both}) traded_both,
      sum(net_24h) filter (where {both}) / sum(sh_24h) filter (where {both}) pooled_24h, sum(net_prior) filter (where {both}) / sum(sh_prior) filter (where {both}) pooled_prior,
      median(skew_24h) filter (where {both}) median_24h, median(skew_prior) filter (where {both}) median_prior,
      count(*) filter (where skew_24h > skew_prior) n_up, count(*) filter (where skew_24h < skew_prior) n_down"""
    x = f"b where market_id <> '{AXIOM}' and wallet <> '{cw}'"
    save(f"""select * from (select market_id, any_value(question) question, any_value(news_utc) news_utc, {agg} from {x} group by market_id)
      union all select 'ALL', null, null, {agg} from {x}""", "skew_by_market")
    save(f"select * from b where market_id = '{AXIOM}' and wallet = '{cw}'".replace("select *", "select * exclude (wallet)"), "skew_axiom_control")
    save(f"select sha256(lower(wallet))[1:10] addr_hash, * exclude (wallet) from {x} order by news_utc, market_id, 1", "skew_wallets")


{"positions": positions, "examples": examples, "fills": lambda: fills(sys.argv[2]), "skew": skew}[mode]()
