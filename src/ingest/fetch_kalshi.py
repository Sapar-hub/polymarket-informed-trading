"""Шаг 6: метаданные рынков Kalshi (курсорная пагинация, resume)."""
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/kalshi"
INTERIM = ROOT / "data/interim"
P = {
    "https": os.environ.get("HTTPS_PROXY"),
    "http": os.environ.get("HTTP_PROXY"),
}
BASE = "https://api.elections.kalshi.com/trade-api/v2/historical"
LIMIT = 1000
MAX_PAGES = 500


def get(url, params=None):
    last = None
    for _ in range(2):
        try:
            r = requests.get(url, params=params, timeout=90, proxies=P)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            last = e
            time.sleep(1)
    raise RuntimeError(f"GET failed {url}: {last}")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    INTERIM.mkdir(parents=True, exist_ok=True)
    cutoff = get(f"{BASE}/cutoff")
    (ROOT / "docs/kalshi_cutoff.json").write_text(
        json.dumps(cutoff, ensure_ascii=False, indent=2), encoding="utf-8")
    print("cutoff", cutoff, flush=True)

    cursor = None
    for idx in range(MAX_PAGES):
        path = RAW / f"markets_{idx:04d}.json"
        if path.exists() and path.stat().st_size > 0:
            data = json.loads(path.read_text(encoding="utf-8"))
            cursor = data.get("cursor")
            print(f"[skip] page {idx} n={len(data.get('markets', []))}", flush=True)
            if not data.get("markets"):
                break
            continue
        params = {"limit": LIMIT}
        if cursor:
            params["cursor"] = cursor
        data = get(f"{BASE}/markets", params)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        n = len(data.get("markets", []))
        cursor = data.get("cursor")
        print(f"[get] page {idx} n={n} cursor={str(cursor)[:30]}", flush=True)
        if not n:
            break
        time.sleep(0.3)
    else:
        print(f"[warn] MAX_PAGES={MAX_PAGES} reached", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    sys.exit(main())
