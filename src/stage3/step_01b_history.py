"""Stage 3, step 1b: hourly canonical net position changes (token1 frame) for candidate wallet x market pairs, for the 'open' variant.
Usage: step_01b_history.py <shard> <n_shards>. Output: data/interim/stage3/hist/<day>.parquet"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
from common import ROOT, cfg, con, logger
c = cfg(); db = con(c); log = logger("stage3_step01b"); K, N = int(sys.argv[1]), int(sys.argv[2])
D = ROOT / "data/interim/stage3"; OUT = D / "hist"; OUT.mkdir(exist_ok=True)
db.execute(f"create temp table tm as select market_id, token1 from '{ROOT / c['paths']['interim']}/markets_all.parquet'")
db.execute(f"create temp table pr as select distinct wallet, market_id from '{D}/cand/*.parquet'")
for d in sorted((ROOT / c["paths"]["trades_glob"].split("*")[0]).glob("*/*/*"))[K::N]:
    f = OUT / ("_".join(x.split("=")[-1] for x in d.parts[-3:]) + ".parquet")
    if f.exists(): continue
    tmp = f.with_suffix(".tmp"); s = f"read_parquet('{d}/*.parquet')"
    db.execute(f"""copy (with l as (
        select t.taker_address wallet, t.market_id, t.timestamp ts, t.quantity * case when t.taker_bought = (t.prediction_id = tm.token1) then 1 else -1 end dq
          from {s} t join tm using(market_id) semi join pr on pr.wallet = t.taker_address and pr.market_id = t.market_id
        union all
        select t.maker_address, t.market_id, t.timestamp, t.quantity * case when t.taker_bought = (t.prediction_id = tm.token1) then -1 else 1 end
          from {s} t join tm using(market_id) semi join pr on pr.wallet = t.maker_address and pr.market_id = t.market_id)
      select wallet, market_id, date_trunc('hour', ts) hr, sum(dq) dq from l group by all) to '{tmp}' (format parquet)""")
    tmp.replace(f)
log.info("shard %d done", K)
