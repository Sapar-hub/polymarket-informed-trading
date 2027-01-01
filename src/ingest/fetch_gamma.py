"""Шаг 5: загрузка метаданных Polymarket Gamma API (resume по страницам).

Gamma API игнорирует limit>100 и возвращает максимум 100 записей,
поэтому шаг пагинации = 100, а не 500 из задания. Это зафиксировано в STATUS.md.
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/gamma"
INTERIM = ROOT / "data/interim"
PROXIES = {
    "https": os.environ.get("HTTPS_PROXY"),
    "http": os.environ.get("HTTP_PROXY"),
}
STREAMS = {
    "markets_closed": ("https://gamma-api.polymarket.com/markets", {"closed": "true"}),
    "markets_active": ("https://gamma-api.polymarket.com/markets", {"active": "true"}),
    "events": ("https://gamma-api.polymarket.com/events", {}),
}
LIMIT = 100
MAX_PAGES = 5000
PAUSE = 0.3


def fetch(url, params):
    last = None
    for attempt in range(2):
        try:
            r = requests.get(url, params=params, timeout=60, proxies=PROXIES)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # одна повторная попытка
            last = e
            time.sleep(1)
    raise RuntimeError(f"GET failed: {url} {params}: {last}")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    INTERIM.mkdir(parents=True, exist_ok=True)
    for name, (url, base) in STREAMS.items():
        for page in range(MAX_PAGES):
            offset = page * LIMIT
            path = RAW / f"{name}_{offset}.json"
            if path.exists() and path.stat().st_size > 0:
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if data:
                        print(f"[skip] {name} offset={offset}", flush=True)
                        continue
                except Exception:
                    pass  # битой файл перезапишем
            params = {**base, "limit": LIMIT, "offset": offset}
            try:
                data = fetch(url, params)
            except RuntimeError as e:
                # Gamma жёстко ограничивает offset: >2000 отдаёт 422 (markets) / 406 (events).
                (ROOT / f"logs/gamma_{name}_stop.txt").write_text(str(e), encoding="utf-8")
                print(f"[stop] {name} offset={offset}: {e}", flush=True)
                break
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            print(f"[get] {name} offset={offset} n={len(data)}", flush=True)
            if not data:
                break
            time.sleep(PAUSE)
        else:
            print(f"[warn] {name}: достигнут MAX_PAGES={MAX_PAGES}", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    sys.exit(main())
