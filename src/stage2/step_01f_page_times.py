"""Publication times from page metadata (datePublished / article:published_time) for hand-picked source pages (decision #71). Cached in data/interim/stage2/news/page_times.csv.
Tweets: time from the snowflake id. Input: logs/match/urls.txt, lines '<market id>\\t<url>'."""
import re, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; C = ROOT / "data/interim/stage2/news/page_times.csv"
L = [l.rstrip("\n").split("\t") for l in open(ROOT / "logs/match/urls.txt") if "\t" in l]
old = pd.read_csv(C, dtype=str) if C.exists() else pd.DataFrame(columns=["mid", "url", "published", "alt"])
P = [r'"datePublished"\s*:\s*"([^"]+)"', r'article:published_time"[^>]*content="([^"]+)"', r'content="([^"]+)"[^>]*article:published_time"', r'itemprop="datePublished"[^>]*(?:content|datetime)="([^"]+)"', r'<time[^>]*datetime="([^"]+)"', r'"(?:publishedAt|published_at|pubDate|firstPublished)"\s*:\s*"([^"]+)"', r'(\d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d{2} [AP]M E[DS]T)']


def one(x):
    m, u = x; t = re.search(r"/(?:status|thread)/(\d{18,19})", u)
    if t: return m, u, str(pd.Timestamp((int(t.group(1)) >> 22) + 1288834974657, unit="ms", tz="UTC")), "tweet id"
    try: s = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/140.0", "Accept-Language": "en"}), timeout=20).read(3_000_000).decode("utf8", "replace")
    except Exception as e: return m, u, "", f"ERR {str(e)[:50]}"
    h = [g for p in P for g in re.findall(p, s)[:2]]; return m, u, h[0] if h else "", " | ".join(dict.fromkeys(h[1:5]))


todo = [x for x in L if x[1] not in set(old.url)]
with ThreadPoolExecutor(16) as ex: r = pd.DataFrame(list(ex.map(one, todo)), columns=old.columns)
pd.concat([old, r]).to_csv(C, index=False); print(r.to_string(max_colwidth=75) if len(r) else "nothing new")
