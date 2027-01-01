"""List earliest matching articles per story from the bulk files. Usage: step_01e_news_match.py <n_rows> [round] [ids...]
time = publication time if GDELT saw the article within 90 min of it (guards against local times stored as UTC), else time seen (15-min grid)."""
import os, re, sys
from pathlib import Path
F = float(os.environ.get("FROM", 5))
import duckdb, pandas as pd
import news_queries as NQ
ROOT = Path(__file__).resolve().parents[2]; N = int(sys.argv[1]); R = sys.argv[2] if len(sys.argv) > 2 else "1"; only = set(sys.argv[3:]); D = ROOT / "data/interim/stage2/news"
E = pd.read_parquet(ROOT / "data/processed/stage2_events_jump.parquet"); E = E[E.set == "B"].assign(k=lambda d: d.market_id.astype(str)).set_index("k")
db = duckdb.connect(); db.execute("set threads=4; set memory_limit='4GB'")
def terms(q):
    q = re.sub(r"\(([^)]*)\)", lambda m: "«" + "|".join(x.strip().strip('"') for x in m.group(1).split(" OR ")) + "»", q); out = []
    for t in re.findall(r"«[^»]*»|\"[^\"]*\"|\S+", q):
        t = t.strip('«»"'); out.append("|".join(re.sub(r"[ '\-]+", "[-_ '’]*", re.escape(a).replace("\\ ", " ").replace("\\-", "-")) for a in t.lower().split("|")))
    return out
for ids, q in getattr(NQ, f"Q{R}").items():
    if not q or (only and not only & set(ids.split())): continue
    t = min(E.t0_jump[i] for i in ids.split()); g = t.floor("15min"); fs = []
    for i in range(-96, 5):
        s = (g + pd.Timedelta(minutes=15 * i)).strftime("%Y%m%d%H%M%S"); fs += [str(p) for p in (D / "gkg" / f"{s}.parquet", D / "men" / f"{s}.parquet") if p.exists()]
    print(f"\n## {ids} | jump {t:%y-%m-%d %H:%M} | {E.question[ids.split()[0]][:80]} | {q}")
    if not fs: print("no files"); continue
    w = " and ".join(f"regexp_matches(s, '{x.replace(chr(39), chr(39) * 2)}')" for x in terms(q))
    x = db.execute(f"select url, title, pub, seen from (select *, lower(title || ' ' || regexp_replace(url, '^https?://[^/]*', '')) s from read_parquet({fs})) where {w}").df()
    if x.empty: print("no match"); continue
    sn = pd.to_datetime(x.seen, format="%Y%m%d%H%M%S", utc=True); pb = pd.to_datetime(x["pub"].where(x["pub"].str.len() == 14), format="%Y%m%d%H%M%S", utc=True, errors="coerce")
    ok = pb.notna() & (sn >= pb) & (sn - pb <= pd.Timedelta(minutes=90)); x["t"] = pb.where(ok, sn); x["k"] = ok.map({True: "p", False: "s"})
    x = x.sort_values("t").drop_duplicates("url"); x["ti"] = x.title.where(x.title != "", x.url.str.rstrip("/").str.split("/").str[-1]).str.slice(0, 95); x = x.drop_duplicates("ti")
    near = x[x.t >= t - pd.Timedelta(hours=F)].head(N); far = x[x.t < t - pd.Timedelta(hours=F)]
    print(f"{len(x)} hits, {len(far)} before -{F:g}h"); far = far.iloc[:: max(1, len(far) // 3)].head(int(os.environ.get("FAR", 3)))
    for r in pd.concat([far, near]).itertuples(): print(f"{(r.t - t).total_seconds() / 60:+.0f}{r.k} {r.ti} [{r.url.split('/')[2].removeprefix('www.')}]")
