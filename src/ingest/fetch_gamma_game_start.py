"""Stage 1, step 5d input: Gamma gameStartTime / eventStartTime for universe sports markets (in-play flag, decision #56).

Gamma /markets accepts repeated condition_ids; closed markets only with closed=true. Resumable: one JSON per batch.
Output: data/interim/gamma_game_start.parquet (condition_id, game_start, event_start, end_date, sports_market_type, closed_time)
"""
import json, os, sys, time
from pathlib import Path
import duckdb, requests, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/gamma_game_start"; RAW.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "data/interim/gamma_game_start.parquet"
PX = {"https": os.environ.get("HTTPS_PROXY"), "http": os.environ.get("HTTP_PROXY")}
B = 50; PAUSE = 0.25
db = duckdb.connect()
ids = [r[0] for r in db.sql(f"""select distinct condition_id from '{ROOT}/data/processed/markets_universe.parquet'
                                 where in_universe and category = 'sports' and condition_id is not null order by 1""").fetchall()]
print(len(ids), "sports markets", flush=True)


def get(params):
    for a in range(4):
        try:
            r = requests.get("https://gamma-api.polymarket.com/markets", params=params, timeout=60, proxies=PX)
            r.raise_for_status(); return r.json()
        except Exception as e:
            print("retry", a, e, flush=True); time.sleep(2 * (a + 1))
    raise RuntimeError("GET failed")


for k in range(0, len(ids), B):
    f = RAW / f"b{k:07d}.json"
    if f.exists(): continue
    chunk = ids[k:k + B]
    js = get([("condition_ids", i) for i in chunk] + [("limit", 100), ("closed", "true")])
    got = {m.get("conditionId") for m in js}
    rest = [i for i in chunk if i not in got]
    if rest:
        js += get([("condition_ids", i) for i in rest] + [("limit", 100)])
    f.write_text(json.dumps([{c: m.get(c) for c in ("conditionId", "gameStartTime", "eventStartTime", "endDate", "sportsMarketType", "closedTime")} for m in js]))
    if (k // B) % 100 == 0: print(k, flush=True)
    time.sleep(PAUSE)

rows = [m for f in sorted(RAW.glob("b*.json")) for m in json.loads(f.read_text())]
d = pd.DataFrame(rows).rename(columns={"conditionId": "condition_id", "gameStartTime": "game_start", "eventStartTime": "event_start",
                                       "endDate": "end_date", "sportsMarketType": "sports_market_type", "closedTime": "closed_time"})
for c in ("game_start", "event_start", "end_date", "closed_time"):
    d[c] = pd.to_datetime(d[c], utc=True, errors="coerce", format="mixed")
d = d.drop_duplicates("condition_id")
d.to_parquet(OUT, index=False)
print("done", len(d), "of", len(ids), "found; game_start", d.game_start.notna().sum(), "event_start", d.event_start.notna().sum(), flush=True)
