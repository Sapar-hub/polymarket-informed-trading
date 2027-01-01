"""Stage 1, step 2b: taker / maker role per wallet x market x side (decision #56, role decomposition of step 5).

Same canonical legs as step 2a (variant A, all rows), universe markets only. Per wallet x market:
  tk1_sh / tk2_sh   taker shares among the canonical buys of token1 / token2
  first1_taker / first2_taker   role at the FIRST canonical buy of that side (same-second tie: maker wins -> taker-only is strict)
Output: data/interim/stage1/wm_roles_A.parquet. Resumable per month.
"""
from __future__ import annotations
import shutil
from common import ROOT, cfg, con, trades_sql, logger

c = cfg(); db = con(c); log = logger("stage1_step02b"); T = trades_sql(c)
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]
SII = f"'{ROOT / c['paths']['sii_markets']}'"
import os  # decision #63: STAGE1_ROLES_SRC = markets parquet with in_universe flag (default: v2 universe), STAGE1_ROLES_SUFFIX = output suffix
RSRC = os.environ.get("STAGE1_ROLES_SRC", f"{PROC}/markets_universe.parquet"); RSUF = os.environ.get("STAGE1_ROLES_SUFFIX", "")
db.execute(f"""create temp table tokmap as select s.id market_id, s.token1 from {SII} s
  semi join (select market_id from '{RSRC}' where in_universe) u on u.market_id = s.id""")

# key: earliest timestamp, maker before taker within the same timestamp
KEY = "(epoch_us(ts::timestamptz) * 2 + is_taker::int)"
def legs_sql(src: str) -> str:
    return f"""
with r as (select t.*, (t.prediction_id = m.token1) t1 from {src} t join tokmap m using(market_id)),
l as (
  select taker_address wallet, market_id, timestamp ts, quantity q, true is_taker, (t1 = taker_bought) c1 from r
  union all
  select maker_address, market_id, timestamp, quantity, false, (t1 = (not taker_bought)) from r)
select wallet, market_id,
  sum(case when c1 and is_taker then q else 0 end) tk1_sh, sum(case when not c1 and is_taker then q else 0 end) tk2_sh,
  min(case when c1 then {KEY} end) k1, min(case when not c1 then {KEY} end) k2
from l group by all"""

AGG = "sum(tk1_sh) tk1_sh, sum(tk2_sh) tk2_sh, min(k1) k1, min(k2) k2"
days = db.sql(f"select distinct year, month, day from {T} order by all").df().values.tolist()
months = sorted({(int(y), m) for y, m, _ in days})
final = OUT / f"wm_roles_A{RSUF}.parquet"
ddir, mdir = OUT / f"wm_roles_day{RSUF}", OUT / f"wm_roles_month{RSUF}"
ddir.mkdir(exist_ok=True); mdir.mkdir(exist_ok=True)
for y, m in months:
    mf = mdir / f"{y}-{m}.parquet"
    if mf.exists(): continue
    for yy, mm, d in [x for x in days if int(x[0]) == y and x[1] == m]:
        df = ddir / f"{y}-{m}-{d}.parquet"
        if df.exists(): continue
        db.execute(f"copy ({legs_sql(f'(select * from {T} where year={y} and month={chr(39)}{m}{chr(39)} and day={chr(39)}{d}{chr(39)})')}) to '{df}' (format parquet)")
    db.execute(f"copy (select wallet, market_id, {AGG} from read_parquet('{ddir}/{y}-{m}-*.parquet') group by all) to '{mf}' (format parquet)")
    for f in ddir.glob(f"{y}-{m}-*.parquet"): f.unlink()
    log.info("%d-%s done", y, m)
db.execute(f"""copy (select wallet, market_id, tk1_sh, tk2_sh, (k1 % 2 = 1) first1_taker, (k2 % 2 = 1) first2_taker
  from (select wallet, market_id, {AGG} from read_parquet('{mdir}/*.parquet') group by all)) to '{final}' (format parquet)""")
log.info("final: %s rows", db.sql(f"select count(*) from '{final}'").fetchall()[0][0])
shutil.rmtree(ddir, ignore_errors=True); shutil.rmtree(mdir, ignore_errors=True)
