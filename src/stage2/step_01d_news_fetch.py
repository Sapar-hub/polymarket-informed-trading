"""GDELT 2.0 bulk 15-minute files around t0_jump of the B-jump events (decision #71). No search terms leave the machine.
gkg (all articles: url, title, publication time) for -2 h .. +1 h; mentions (urls of event-coded articles) for -24 h .. -2 h. Resumable; zips are not kept.
Usage: step_01d_news_fetch.py gkg|men   -> data/interim/stage2/news/{gkg,men}/<YYYYMMDDHHMMSS>.parquet"""
import io, re, sys, time, zipfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; K = sys.argv[1]; OUT = ROOT / "data/interim/stage2/news" / K; OUT.mkdir(parents=True, exist_ok=True)
E = pd.read_parquet(ROOT / "data/processed/stage2_events_jump.parquet"); y = E[(E.set == "B") & (E.cls == "core") & (E.n6 >= 20)]
o = pd.read_csv(ROOT / "reports/tables/stage2_anchor_check_B.csv"); y = y[~y.market_id.astype(str).isin(o.market_id.astype(str))]
lo, hi = (-8, 5) if K == "gkg" else (-96, -8); S = set()
for t in y.t0_jump.dt.floor("15min"): S |= {t + pd.Timedelta(minutes=15 * i) for i in range(lo, hi)}
S = sorted(s.strftime("%Y%m%d%H%M%S") for s in S); todo = [s for s in S if not (OUT / f"{s}.parquet").exists()]
print(K, len(S), "files, todo", len(todo), flush=True); done = [0, 0]; t0 = time.time()
RT = re.compile(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>"); RP = re.compile(r"<PAGE_PRECISEPUBTIMESTAMP>(\d+)<")


def one(s):
    u = f"https://data.gdeltproject.org/gdeltv2/{s}.{'gkg.csv' if K == 'gkg' else 'mentions.CSV'}.zip"
    for tr in range(3):
        try: b = urllib.request.urlopen(u, timeout=90).read(); break
        except Exception as e:
            if "404" in str(e): b = b""; break
            err = e; time.sleep(3 * (tr + 1))
    else: print(s, err, flush=True); return
    if not b: r = []
    else:
        z = zipfile.ZipFile(io.BytesIO(b)); L = z.read(z.namelist()[0]).decode("utf8", "replace").split("\n"); r = []
        for l in L:
            f = l.split("\t")
            if K == "gkg" and len(f) > 25:
                m, p = RT.search(f[-1]), RP.search(f[-1]); r.append((f[4], m.group(1) if m else "", p.group(1) if p else ""))
            elif K == "men" and len(f) > 5: r.append((f[5], "", ""))
    pd.DataFrame(r, columns=["url", "title", "pub"]).drop_duplicates("url").assign(seen=s).to_parquet(OUT / f"{s}.parquet", index=False, compression="zstd")
    done[0] += 1; done[1] += len(b)
    if done[0] % 50 == 0: print(done[0], f"{done[1] / 1e9:.2f} GB, {done[1] / 1e6 / (time.time() - t0):.1f} MB/s", flush=True)


with ThreadPoolExecutor(12 if K == "gkg" else 6) as ex: list(ex.map(one, todo))
print("finished", done, flush=True)
