"""Stage 2, step 2a (decision #73): flow aggregates. No statistic is computed or printed here.
Outputs: data/interim/stage2/flows/{fresh_until,min/*,legs/*}.parquet, reports/tables/stage2_audit_blind.csv, data/interim/stage2/audit_key.csv"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import step_01_events as S
from step_01_events import INT, PROC, TAB, ROOT, CASES, c, con, log

O = INT / "flows"; [(O / k).mkdir(parents=True, exist_ok=True) for k in ("min", "legs")]


def audit():
    f = TAB / "stage2_audit_blind.csv"
    if f.exists(): return
    y = pd.read_parquet(PROC / "stage2_events_verified.parquet"); x = y[y.quality == "first_publication"].sample(frac=1, random_state=c["seed"]).drop_duplicates("jcluster").head(20).reset_index(drop=True)
    x["id"] = range(1, 21); x["deadline_date"] = (x.deadline - pd.Timedelta(hours=5, seconds=1)).dt.date
    x[["id", "question", "deadline_date"]].to_csv(f, index=False); x[["id", "market_id", "t0_jump", "t_news_utc", "source_url"]].to_csv(INT / "audit_key.csv", index=False)


def main():
    audit(); db = con(c); m = pd.read_parquet(PROC / "markets_universe_v3.parquet", columns=["market_id", "event_id", "token1", "yes_no", "market_type", "n_wallets"])
    E = pd.read_parquet(PROC / "stage2_events_jump.parquet"); ev = E[(E.set != "B") | ((E.cls == "core") & (E.n6 >= S.MINPL))]
    legs = set(ev.market_id) | set(m[m.event_id == CASES["zachxbt_2026_02_26"]].market_id)
    m = m[(m.yes_no & (m.market_type == "deadline_resolved") & (m.n_wallets >= 50)) | m.market_id.isin(legs)][["market_id", "token1"]]; m["ev"] = m.market_id.isin(legs); db.register("mk", m)
    log.info("flow markets %d, with legs %d", len(m), m.ev.sum()); f = O / "fresh_until.parquet"
    if not f.exists():  # fresh at time t: t < first trade + 7 d and at most 3 markets entered strictly before t
        a = ROOT / "data/interim/stage1"
        db.execute(f"""copy (with k as (select wallet, min(first_ts) f, min(first_ts, 4) f4 from '{a}/wm_A.parquet' group by 1)
            select wallet, f, least(f + interval 7 day, case when len(f4) >= 4 then f4[4] + interval 1 microsecond else timestamptz '2100-01-01' end) fresh_until from k) to '{f}.tmp' (format parquet)""")
        Path(f"{f}.tmp").rename(f); log.info("fresh_until done")
    db.execute(f"create temp table fr as select * from '{f}'")
    for d in sorted((ROOT / "data/raw/vgregoire/trades").glob("year=*/month=*")):
        n = f"{d.parent.name[5:]}_{d.name[6:]}.parquet"; g, h = O / "min" / n, O / "legs" / n
        if g.exists() and h.exists(): continue
        db.execute(f"""create or replace temp table t as with r as (select market_id, ev, "timestamp" ts, quantity * (case when prediction_id = token1 then price else 1 - price end) u,
              case when prediction_id = token1 then price else 1 - price end py, case when (prediction_id = token1) = taker_bought then 1 else -1 end s, taker_address tk, maker_address mk
              from read_parquet('{d}/*/*.parquet') join mk using (market_id))
            select r.*, coalesce(r.ts < a.fresh_until, false) ft, coalesce(r.ts < b.fresh_until, false) fm from r left join fr a on a.wallet = r.tk left join fr b on b.wallet = r.mk""")
        db.execute(f"""copy (select market_id, date_trunc('minute', ts) mi, sum(u) vol, sum(u) / nullif(sum(u / nullif(py, 0)), 0) vw, count(*)::int n,
              sum(s * u * (ft::int - fm::int)) fnet, sum(u * (ft::int + fm::int)) fgross, sum(s * u) ofi, sum(case when ft then 0 else s * u end) ofi_old from t group by 1, 2) to '{g}.tmp' (format parquet)""")
        db.execute(f"""copy (select market_id, ts, tk wallet, s, u, py, true taker, ft fresh from t where ev union all select market_id, ts, mk, -s, u, py, false, fm from t where ev) to '{h}.tmp' (format parquet)""")
        Path(f"{g}.tmp").rename(g); Path(f"{h}.tmp").rename(h)
    log.info("flows done: %s", db.sql(f"select count(*), count(distinct market_id) from '{O}/min/*.parquet'").fetchall())


if __name__ == "__main__": main()
