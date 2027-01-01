"""Stage 1, step 2a: one heavy pass over trades -> wallet x market aggregates (variants A and B).

Each trades row = one maker fill with both counterparties -> two legs (maker, taker).
Every leg is rewritten as a BUY in the market's token frame (token index 0 = sii.token1):
  leg buys row token & row token is token1  -> buy token1 at price
  leg sells row token                        -> buy the complement at 1 - price
So split/merge/mint are handled implicitly: holding token1 + token2 = 1 USDC for sure.

Variant A: all rows (duplicates are real fills, RPC-verified). Variant B: exact-duplicate rows dropped.
Day-level partial files -> month files -> final data/interim/stage1/wm_{A,B}.parquet and
wallet_day_{A,B}.parquet (wallet x day usdc / legs, for prior-only wallet features).
Resumable: finished day/month files are skipped.
"""
from __future__ import annotations
import shutil
from common import ROOT, cfg, con, trades_sql, logger

c = cfg(); db = con(c); log = logger("stage1_step02a"); T = trades_sql(c)
OUT = ROOT / c["paths"]["interim"]
SII = f"'{ROOT / c['paths']['sii_markets']}'"
VGM = f"'{ROOT / c['paths']['vg_markets']}'"

db.execute(f"""create temp table tokmap as select s.id market_id, s.token1 from {SII} s semi join {VGM} v on v.market_id::varchar = s.id""")

def legs_sql(src: str) -> str:
    # canonical legs: c1 = leg ends up buying token1; cp = price paid per share of that token
    return f"""
with r as (select t.*, (t.prediction_id = m.token1) t1 from {src} t join tokmap m using(market_id)),
l as (
  select taker_address wallet, market_id, timestamp ts, quantity q, true is_taker,
         (t1 = taker_bought) c1, case when taker_bought then price else 1-price end cp from r
  union all
  select maker_address, market_id, timestamp, quantity, false,
         (t1 = (not taker_bought)), case when not taker_bought then price else 1-price end from r)
select wallet, market_id,
  sum(case when c1 then q else 0 end) b1_sh, sum(case when c1 then q*cp else 0 end) b1_usdc,
  sum(case when not c1 then q else 0 end) b2_sh, sum(case when not c1 then q*cp else 0 end) b2_usdc,
  sum(case when is_taker then q else 0 end) taker_sh, sum(case when is_taker then q*cp else 0 end) taker_usdc,
  count(*) n_legs, min(ts) first_ts, max(ts) last_ts,
  min(case when c1 then ts end) first_b1_ts, min(case when not c1 then ts end) first_b2_ts,
  max(case when c1 then ts end) last_b1_ts, max(case when not c1 then ts end) last_b2_ts
from l group by all"""

AGG = """sum(b1_sh) b1_sh, sum(b1_usdc) b1_usdc, sum(b2_sh) b2_sh, sum(b2_usdc) b2_usdc, sum(taker_sh) taker_sh,
  sum(taker_usdc) taker_usdc, sum(n_legs) n_legs, min(first_ts) first_ts, max(last_ts) last_ts,
  min(first_b1_ts) first_b1_ts, min(first_b2_ts) first_b2_ts, max(last_b1_ts) last_b1_ts, max(last_b2_ts) last_b2_ts"""

days = db.sql(f"select distinct year, month, day from {T} order by all").df().values.tolist()
months = sorted({(int(y), m) for y, m, _ in days})
for var in ("A", "B"):
    final = OUT / f"wm_{var}.parquet"
    if final.exists():
        log.info("%s: final exists, skip", var); continue
    ddir, mdir = OUT / f"wm_day_{var}", OUT / f"wm_month_{var}"
    ddir.mkdir(exist_ok=True); mdir.mkdir(exist_ok=True)
    for y, m in months:
        mf = mdir / f"{y}-{m}.parquet"
        if mf.exists(): continue
        for yy, mm, d in [x for x in days if int(x[0]) == y and x[1] == m]:
            df = ddir / f"{y}-{m}-{d}.parquet"
            if df.exists(): continue
            src = f"(select * from {T} where year={y} and month='{m}' and day='{d}')"
            if var == "B":
                src = f"(select distinct trade_id, timestamp, market_id, prediction_id, price, quantity, maker_address, taker_address, taker_bought from {src})"
            db.execute(f"copy ({legs_sql(src)}) to '{df}' (format parquet)")
        db.execute(f"copy (select wallet, market_id, {AGG} from read_parquet('{ddir}/{y}-{m}-*.parquet') group by all) to '{mf}' (format parquet)")
        # wallet x day table from the day files (usdc = sum of canonical buy cost, both sides)
        wdd = OUT / f"wallet_day_{var}"; wdd.mkdir(exist_ok=True)
        db.execute(f"""copy (select wallet, first_ts::date d, sum(b1_usdc+b2_usdc) usdc, sum(n_legs) n_legs
            from read_parquet('{ddir}/{y}-{m}-*.parquet') group by all) to '{wdd}/{y}-{m}.parquet' (format parquet)""")
        for f in ddir.glob(f"{y}-{m}-*.parquet"): f.unlink()
        n = db.sql(f"select count(*) from '{mf}'").fetchall()[0][0]
        log.info("%s %d-%s: %d wallet-market rows", var, y, m, n)
    log.info("%s: combining months", var)
    db.execute(f"copy (select wallet, market_id, {AGG} from read_parquet('{mdir}/*.parquet') group by all) to '{final}' (format parquet)")
    db.execute(f"""copy (select wallet, d, sum(usdc) usdc, sum(n_legs) n_legs from read_parquet('{OUT}/wallet_day_{var}/*.parquet') group by all)
        to '{OUT}/wallet_day_{var}.parquet' (format parquet)""")
    n = db.sql(f"select count(*), count(distinct wallet), count(distinct market_id) from '{final}'").fetchall()[0]
    log.info("%s final: %s rows, wallets, markets", var, n)
    for d_ in (ddir, mdir, OUT / f"wallet_day_{var}"): shutil.rmtree(d_, ignore_errors=True)
