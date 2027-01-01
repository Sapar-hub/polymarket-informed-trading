"""Stage 3, step 5 (decision #82): literal BUY fills behind possible longshots, with role, for per-trade, taker-only and rolling-hour units.
Day d plus the first hour of d+1 is read, so every 60-minute window starting in d is complete; pairs need >= $2500 and a fill at <= 0.35.
Usage: step_05_fills.py <shard> <n_shards>. Output: data/interim/stage3/fills/<day>.parquet (overlap hours are deduplicated by the reader)."""
from __future__ import annotations
import datetime as dt, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
from common import ROOT, cfg, con, logger
from lib import thresholds
c = cfg(); db = con(c); log = logger("stage3_step05"); K, N = int(sys.argv[1]), int(sys.argv[2])
OUT = ROOT / "data/interim/stage3/fills"; OUT.mkdir(parents=True, exist_ok=True)
PL, US = thresholds(c)
db.execute(f"create temp table tm as select market_id, token1 from '{ROOT / c['paths']['interim']}/markets_all.parquet'")
days = {dt.date(*(int(x.split("=")[-1]) for x in d.parts[-3:])): d for d in (ROOT / c["paths"]["trades_glob"].split("*")[0]).glob("*/*/*")}
for d in sorted(days)[K::N]:
    f = OUT / f"{d}.parquet"
    if f.exists(): continue
    nx = d + dt.timedelta(days=1); cols = "trade_id, timestamp ts, market_id, prediction_id, price, quantity q, maker_address, taker_address, taker_bought"
    src = f"select {cols} from read_parquet('{days[d]}/*.parquet')"
    if nx in days: src += f" union all select {cols} from read_parquet('{days[nx]}/*.parquet') where timestamp < timestamptz '{nx} 01:00:00+00'"
    tmp = f.with_suffix(".tmp")
    db.execute(f"""copy (with l as (select case when taker_bought then taker_address else maker_address end wallet, r.market_id,
          case when prediction_id = token1 then 1 else 2 end::tinyint tok, ts, trade_id, taker_bought is_taker, q, price from ({src}) r join tm using(market_id)),
        x as (select wallet, market_id, tok from l group by all having sum(q*price) >= {US} and min(price) <= {PL})
      select wallet, market_id, tok, ts, trade_id, is_taker, sum(q) sh, sum(q*price) usd from l semi join x using(wallet, market_id, tok) group by all)
      to '{tmp}' (format parquet)"""); tmp.replace(f)
log.info("shard %d done", K)
