"""Stage 3, step 1 (decision #80): ACDC longshot bets = wallet x token x clock hour, >= $2500, VWAP <= 0.35.
Legs per trades row: maker and taker. kind 'b' = literal buy of the row token; 's' = literal sale rewritten as a buy of the complement.
canon: b + s; lit: b only; open: b + s where the wallet had no net position in the sold token before the hour.
Processed by UTC day (hours never cross a day). Usage: step_01_longshots.py <shard> <n_shards>; resumable.
Output: data/interim/stage3/cand/<day>.parquet (no outcomes used)."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
from common import ROOT, cfg, con, logger
from lib import thresholds
c = cfg(); db = con(c); log = logger("stage3_step01")
OUT = ROOT / "data/interim/stage3/cand"; OUT.mkdir(parents=True, exist_ok=True)
MA = ROOT / c["paths"]["interim"] / "markets_all.parquet"
PL, US = thresholds(c)
db.execute(f"create temp table tm as select market_id, token1 from '{MA}'")
K, N = int(sys.argv[1]), int(sys.argv[2])
base = ROOT / c["paths"]["trades_glob"].split("*")[0]
dirs = sorted(base.glob("*/*/*"))[K::N]
for d in dirs:
    f = OUT / ("_".join(x.split("=")[-1] for x in d.parts[-3:]) + ".parquet")
    if f.exists(): continue
    tmp = f.with_suffix('.tmp')
    db.execute(f"""copy (
      with r as (select t.market_id, t.timestamp ts, t.quantity q, t.price, t.maker_address mk, t.taker_address tk, t.taker_bought tb,
                        (t.prediction_id = tm.token1) t1 from read_parquet('{d}/*.parquet') t join tm using(market_id)),
      l as (select tk w, market_id, ts, q, tb b, t1 rt, price from r union all select mk, market_id, ts, q, not tb, t1, price from r),
      k as (select w wallet, market_id, case when b = rt then 1 else 2 end::tinyint tok, date_trunc('hour', ts) hr, b,
                   q, case when b then price else 1 - price end p from l)
      select wallet, market_id, tok, hr,
        coalesce(sum(q) filter (where b), 0) b_sh, coalesce(sum(q*p) filter (where b), 0) b_usd,
        coalesce(sum(q) filter (where not b), 0) s_sh, coalesce(sum(q*p) filter (where not b), 0) s_usd
      from k group by all
      having (b_usd >= {US} and b_usd <= {PL} * b_sh) or (b_usd + s_usd >= {US} and b_usd + s_usd <= {PL} * (b_sh + s_sh))
    ) to '{tmp}' (format parquet)""")
    tmp.replace(f)
log.info("shard %d done, %d days", K, len(dirs))
