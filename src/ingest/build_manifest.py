"""Шаг 10: data/manifest.csv для всех скачанных/сгенерированных файлов."""
import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/manifest.csv"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def info(path, source, url):
    p = ROOT / path
    return [path, source, url,
            datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(),
            p.stat().st_size, sha256(p)]


def main():
    rows = []
    # статьи
    with open(ROOT / "literature/index.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["local_file"]:
                rows.append(info(f"literature/{r['local_file']}", "paper", r["url"]))
    # HF
    rows.append(info("data/raw/sii/markets.parquet", "huggingface",
                     "SII-WANGZJ/Polymarket_data::markets.parquet"))
    # vgregoire: только запрошенные подмножества
    for p in sorted((ROOT / "data/raw/vgregoire").rglob("*.parquet")):
        rel = p.relative_to(ROOT).as_posix()
        rows.append(info(rel, "huggingface",
                         f"vgregoire/polymarket-users::{p.relative_to(ROOT / 'data/raw/vgregoire').as_posix()}"))
    # Gamma страницы
    for p in sorted((ROOT / "data/raw/gamma").glob("*.json")):
        name, offset = p.stem.rsplit("_", 1)
        if name.startswith("markets_closed"):
            url = f"https://gamma-api.polymarket.com/markets?closed=true&limit=100&offset={offset}"
        elif name.startswith("markets_active"):
            url = f"https://gamma-api.polymarket.com/markets?active=true&limit=100&offset={offset}"
        else:
            url = f"https://gamma-api.polymarket.com/events?limit=100&offset={offset}"
        rows.append(info(p.relative_to(ROOT).as_posix(), "gamma-api", url))
    # Kalshi страницы
    for p in sorted((ROOT / "data/raw/kalshi").glob("*.json")):
        rows.append(info(p.relative_to(ROOT).as_posix(), "kalshi-api",
                         "https://api.elections.kalshi.com/trade-api/v2/historical/markets"))
    rows.append(info("docs/kalshi_cutoff.json", "kalshi-api",
                     "https://api.elections.kalshi.com/trade-api/v2/historical/cutoff"))
    # локальные каркасы и производные parquet
    for rel in ["data/raw/events.csv", "data/raw/weak_labels.csv"]:
        rows.append(info(rel, "local/manual", ""))
    for p in sorted((ROOT / "data/interim").glob("*.parquet")):
        rows.append(info(p.relative_to(ROOT).as_posix(), "derived", ""))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "source", "url_or_repo_id", "downloaded_at", "size_bytes", "sha256"])
        w.writerows(rows)
    print(f"manifest rows={len(rows)} -> {OUT}")


if __name__ == "__main__":
    main()
