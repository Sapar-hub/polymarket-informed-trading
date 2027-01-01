"""Stage 1, step 3: positions = wallet x market (net exposure + entry bet), variants A and B.

Entry bet (main unit of step 5, decision #37): side of the first canonical buy, entry_p = VWAP of that side's buys,
entry_usdc = stake, entry_y = outcome; exits are ignored, so selection on the price path cannot enter.

From wm_{var} (canonical buys of token1 / token2 per wallet x market):
  long token = side with more shares; net_sh = |b1_sh - b2_sh|; complement buys = exits (or hedges).
  pnl_total = b1_sh*y1 + b2_sh*(1-y1) - b1_usdc - b2_usdc  (= sell_usdc + net*y - buy_usdc)
  matched pairs X+X' (= min(b1_sh,b2_sh)) pay exactly 1 USDC each; not a bet, excluded from tests.
Wallet features use only the past (strictly before the position's first trade).
Output: data/processed/positions_{var}.parquet, data/interim/stage1/wallets_{var}.parquet,
reports/tables/mm_like_distributions_{var}.csv
"""
from __future__ import annotations
import sys, shutil
import pandas as pd
from common import ROOT, cfg, con, logger

c = cfg(); db = con(c); log = logger("stage1_step03")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
P = c["positions"]
variants = sys.argv[1:] or ["A", "B"]
NB = int(c["positions"].get("n_wallet_buckets", 16))
import os  # decision #63: universe v3 additions -> STAGE1_MARKETS=markets_all_v3add.parquet STAGE1_POS_SUFFIX=_v3add
MKF = os.environ.get("STAGE1_MARKETS", "markets_all.parquet"); PSUF = os.environ.get("STAGE1_POS_SUFFIX", "")  # all features are per wallet -> process wallet hash buckets

for var in variants:
    WM = f"'{OUT}/wm_{var}.parquet'"; WD = f"'{OUT}/wallet_day_{var}.parquet'"
    log.info("variant %s: wm rows %s", var, db.sql(f"select count(*) from {WM}").fetchall()[0][0])
    # global threshold for "top trades" wallets (needs all wallets; light: one row per wallet)
    q_top = db.sql(f"select quantile_cont(n, {P['mm_top_trade_quantile']}) from (select sum(n_legs) n from {WM} group by wallet)").fetchall()[0][0]
    pdir, wdir = PROC / f"positions_{var}{PSUF}", OUT / f"wallets_parts_{var}{PSUF}"  # positions_{var}/ = final, one file per wallet bucket
    pdir.mkdir(exist_ok=True); wdir.mkdir(exist_ok=True)
    db.execute(f"""create or replace temp table mk as select market_id, category, market_type, close_ts, y1, in_universe, neg_risk, event_id,
        crypto_short, question from '{OUT}/{MKF}'""")

    for b in range(NB):
        if (pdir / f"{b}.parquet").exists() and (wdir / f"{b}.parquet").exists(): continue
        # ---- per wallet x market base (all markets with known close), long side and hold time
        db.execute(f"""create or replace temp table wmx as
        select w.*, mk.category, mk.close_ts, mk.in_universe, mk.y1, coalesce(mk.crypto_short, false) cshort,
          (w.b1_sh >= w.b2_sh) long1,
          greatest(w.b1_sh, w.b2_sh) bl_sh, case when w.b1_sh >= w.b2_sh then w.b1_usdc else w.b2_usdc end bl_usdc,
          least(w.b1_sh, w.b2_sh) bs_sh, case when w.b1_sh >= w.b2_sh then w.b2_usdc else w.b1_usdc end bs_usdc,
          abs(w.b1_sh - w.b2_sh) net_sh,
          (w.first_b1_ts is not null and w.first_b2_ts is not null
             and abs(epoch(w.first_b1_ts::timestamptz) - epoch(w.first_b2_ts::timestamptz)) < {P['mm_roundtrip_hours']}*3600) roundtrip_1h
        from (select * from {WM} where hash(wallet) % {NB} = {b}) w join mk using(market_id)""")
        db.execute(f"""create or replace temp table wmx2 as select *,
          (net_sh >= {P['held_frac_min']} * bl_sh and net_sh > 0) held,
          -- entry bet (main unit for step 5): side bought first; ties (same-second both sides) -> long side
          case when first_b2_ts is null then 1 when first_b1_ts is null then 2 when first_b1_ts < first_b2_ts then 1
               when first_b2_ts < first_b1_ts then 2 when long1 then 1 else 2 end entry_token,
          case when net_sh >= {P['held_frac_min']} * bl_sh and close_ts is not null then (epoch(close_ts) - epoch(first_ts::timestamptz))/60
               else (epoch(last_ts::timestamptz) - epoch(first_ts::timestamptz))/60 end hold_min
        from wmx""")

        # ---- wallet-level flags (full history; used as a pre-test filter, not as a test feature)
        db.execute(f"""create or replace temp table wal as
        select wallet, count(*) n_markets, sum(n_legs) n_legs, sum(b1_sh+b2_sh) shares, sum(taker_sh) taker_sh, sum(b1_usdc+b2_usdc) usdc, sum(b1_usdc+b2_usdc) filter (where not cshort) usdc_ex_cshort,
          -- roundtrip / hold criteria exclude crypto_short: 5-15 min markets make any held position look "short"
          count(*) filter (where not cshort) n_markets_long, avg(roundtrip_1h::int) filter (where not cshort) frac_roundtrip_1h,
          median(hold_min) filter (where not cshort) median_hold_min, min(first_ts) wallet_first_ts
        from wmx2 group by 1""")
        db.execute(f"""create or replace temp table wal2 as select *, taker_sh/nullif(shares,0) taker_share_wallet,
          (n_legs >= {q_top}) mm_top_trades,
          coalesce(n_markets_long >= {P['mm_min_markets']} and frac_roundtrip_1h >= {P['mm_roundtrip_frac']}, false) mm_roundtrip,
          coalesce(n_markets_long >= {P['mm_min_markets']} and median_hold_min < {P['mm_median_hold_minutes']}, false) mm_short_hold
        from wal""")
        db.execute("create or replace temp table wal2 as select *, (mm_top_trades or mm_roundtrip or mm_short_hold) is_mm_like from wal2")
        db.execute(f"copy wal2 to '{wdir}/{b}.parquet' (format parquet)")
        # ---- prior-only features over ALL wallet markets, ordered by first_ts (strictly earlier rows)
        db.execute("""create or replace temp table seq as select wallet, market_id, first_ts,
          count(*) over w_prior n_prior_markets,
          sum(2*rn_wc - 1) over w_prior s2_prior
        from (select wallet, market_id, first_ts, category,
                row_number() over (partition by wallet, category order by first_ts, market_id) rn_wc from wmx2)
        window w_prior as (partition by wallet order by first_ts, market_id rows between unbounded preceding and 1 preceding)""")
        # resolution events of universe positions -> cumulative wins, for prior_win_rate (only positions resolved before entry)
        db.execute("""create or replace temp table res_ev as select wallet, close_ts,
          sum(1) over w n_res, sum(win) over w n_win from (
            select wallet, close_ts, ((b1_sh*y1 + b2_sh*(1-y1) - b1_usdc - b2_usdc) > 0)::int win from wmx2 where in_universe and close_ts is not null)
          window w as (partition by wallet order by close_ts rows between unbounded preceding and current row)""")
        db.execute(f"""create or replace temp table cum_usdc as select wallet, d, sum(usdc) over (partition by wallet order by d rows between unbounded preceding and current row) cum_usdc
          from {WD} where hash(wallet) % {NB} = {b}""")

        # ---- positions in the universe
        ls = ", ".join(f"(entry_usdc >= {u} and entry_p <= {p}) ls_{u}_{str(p).replace('.', '')}" for u in P["longshot_grid_usdc"] for p in P["longshot_grid_p"])
        db.execute(f"""create or replace temp table pos as
        select x.wallet, x.market_id, mk.event_id, mk.category, mk.market_type, mk.neg_risk, mk.crypto_short, x.close_ts resolved_ts,
          case when x.long1 then 1 else 2 end long_token, case when x.long1 then x.y1 else 1 - x.y1 end y,
          x.bl_sh buy_shares, x.bl_usdc buy_usdc, x.bl_usdc / nullif(x.bl_sh, 0) p_entry,
          x.bs_sh sell_shares, x.bs_sh - x.bs_usdc sell_usdc, 1 - x.bs_usdc / nullif(x.bs_sh, 0) sell_vwap,
          x.net_sh net_shares_at_resolution, x.bs_sh matched_pairs,
          x.b1_sh*x.y1 + x.b2_sh*(1-x.y1) - x.b1_usdc - x.b2_usdc pnl_total,
          x.net_sh * ((case when x.long1 then x.y1 else 1 - x.y1 end) - x.bl_usdc / nullif(x.bl_sh, 0)) pnl_net_bet,
          x.entry_token, case when x.entry_token = 1 then x.b1_sh else x.b2_sh end entry_shares,
          case when x.entry_token = 1 then x.b1_usdc else x.b2_usdc end entry_usdc,
          case when x.entry_token = 1 then x.b1_usdc / nullif(x.b1_sh, 0) else x.b2_usdc / nullif(x.b2_sh, 0) end entry_p,
          case when x.entry_token = 1 then x.y1 else 1 - x.y1 end entry_y,
          case when x.entry_token = 1 then x.first_b1_ts else x.first_b2_ts end entry_first_ts,
      x.held held_to_resolution, (x.bs_sh > 0) hedged, x.bs_sh / nullif(x.bl_sh, 0) pair_frac,
          x.taker_sh / nullif(x.b1_sh + x.b2_sh, 0) taker_share, x.n_legs, x.first_ts, x.last_ts, x.hold_min,
          (epoch(x.close_ts) - epoch(x.first_ts::timestamptz))/3600 t_entry_to_resolution_h,
          (epoch(x.first_ts::timestamptz) - epoch(wl.wallet_first_ts::timestamptz))/86400 wallet_age_days,
          s.n_prior_markets, s.s2_prior / nullif(s.n_prior_markets * s.n_prior_markets, 0) category_hhi_prior,
          wl.is_mm_like, wl.taker_share_wallet
        from wmx2 x join mk using(market_id) join seq s using(wallet, market_id) join wal2 wl using(wallet)
        where x.in_universe""")
        db.execute(f"""create or replace temp table pos2 as
        select p.*, coalesce(r.n_res, 0) n_prior_resolved, r.n_win / nullif(r.n_res, 0) prior_win_rate,
          coalesce(cu.cum_usdc, 0) prior_total_usdc
        from pos p
        asof left join res_ev r on p.wallet = r.wallet and p.first_ts::timestamptz > r.close_ts
        asof left join cum_usdc cu on p.wallet = cu.wallet and p.first_ts::date > cu.d""")
        db.execute(f"""copy (select *,
            row_number() over (partition by wallet order by first_ts, market_id) - 1 n_prior_positions,
            (wallet_age_days < {P['fresh_age_days']} and n_prior_markets <= {P['fresh_max_markets']}) is_fresh,
            buy_usdc / nullif(prior_total_usdc, 0) stake_share,
            (buy_usdc >= {P['longshot_usdc']} and p_entry <= {P['longshot_p']}) is_longshot,
            (entry_usdc >= {P['longshot_usdc']} and entry_p <= {P['longshot_p']}) is_longshot_entry, {ls}
          from pos2) to '{pdir}/{b}.parquet' (format parquet)""")
        log.info("%s bucket %d/%d done", var, b + 1, NB)
        for t in ("wmx", "wmx2", "wal", "wal2", "seq", "res_ev", "cum_usdc", "pos", "pos2"): db.execute(f"drop table if exists {t}")
    db.execute(f"copy (select * from read_parquet('{wdir}/*.parquet')) to '{OUT}/wallets_{var}{PSUF}.parquet' (format parquet)")
    db.execute(f"create or replace temp table wal2 as select * from '{OUT}/wallets_{var}{PSUF}.parquet'")
    dist = db.sql(f"""select '{var}' variant, {q_top} n_legs_top_threshold, count(*) n_wallets,
        avg(mm_top_trades::int) f_top_trades, avg(mm_roundtrip::int) f_roundtrip, avg(mm_short_hold::int) f_short_hold, avg(is_mm_like::int) f_mm_like,
        sum(case when is_mm_like then usdc end)/sum(usdc) usdc_share_mm_like,
        sum(case when is_mm_like then usdc_ex_cshort end)/sum(usdc_ex_cshort) usdc_ex_cshort_share_mm_like,
        avg(is_mm_like::int) filter (where n_markets_long > 0) f_mm_like_among_non_cshort_traders,
        sum(case when mm_top_trades then usdc end)/sum(usdc) usdc_share_top, sum(case when mm_roundtrip then usdc end)/sum(usdc) usdc_share_roundtrip,
        sum(case when mm_short_hold then usdc end)/sum(usdc) usdc_share_short_hold,
        quantile_cont(n_legs, [0.5,0.9,0.99,0.999]) n_legs_q, quantile_cont(frac_roundtrip_1h, [0.5,0.9,0.99]) roundtrip_q,
        quantile_cont(median_hold_min, [0.01,0.1,0.5,0.9]) median_hold_min_q from wal2""").df()
    dist.to_csv(TAB / f"mm_like_distributions_{var}{PSUF}.csv", index=False); log.info("mm-like:\n%s", dist.T.to_string())

    s = db.sql(f"""select count(*) n_pos, count(distinct wallet) n_wallets, count(distinct market_id) n_markets,
        avg(held_to_resolution::int) f_held, avg(hedged::int) f_hedged, sum(pnl_total) pnl_sum, avg(is_longshot::int) f_longshot,
        sum(entry_usdc) entry_stake, sum(entry_shares*entry_y - entry_usdc) entry_pnl_sum, avg(entry_y - entry_p) entry_edge_mean,
        sum(entry_shares*(entry_y - entry_p))/sum(entry_shares) entry_edge_shw, avg((entry_token = long_token)::int) f_entry_eq_long,
        avg(is_fresh::int) f_fresh, avg(crypto_short::int) f_crypto_short from read_parquet('{pdir}/*.parquet')""").df()
    log.info("positions %s:\n%s", var, s.T.to_string())
    shutil.rmtree(wdir, ignore_errors=True)
