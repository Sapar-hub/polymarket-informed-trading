"""Шаг 9: описание схем всех parquet через DuckDB -> docs/schemas.md."""
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/schemas.md"
TIME_RE = re.compile(r"(?i)(ts|time|date|block|created|updated|resolved|start|end)")


def q(s):
    return '"' + s.replace('"', '""') + '"'


def main():
    con = duckdb.connect()
    files = sorted(list((ROOT / "data/raw").rglob("*.parquet")) +
                   list((ROOT / "data/interim").rglob("*.parquet")))
    lines = ["# Схемы parquet-файлов (шаг 9)", "",
             "Пути относительные от корня проекта. Null-счётчики — на выборке до 1 000 000 строк.", ""]
    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        p = str(f)
        n = con.sql(f"SELECT count(*) FROM read_parquet('{p}')").fetchall()[0][0]
        desc = con.sql(f"DESCRIBE SELECT * FROM read_parquet('{p}')").fetchall()
        cols = [d[0] for d in desc]
        lines += [f"## `{rel}`", "", f"- размер: {f.stat().st_size} байт", f"- строк: {n}", "",
                  "| колонка | тип |", "|---|---|"]
        for name, typ, *_ in desc:
            lines.append(f"| `{name}` | {typ} |")
        lines += ["", "### min/max для колонок времени/блоков", "", "| колонка | min | max |", "|---|---|---|"]
        tcols = [c for c in cols if TIME_RE.search(c)][:25]
        if tcols:
            exprs = ", ".join(f"min({q(c)}), max({q(c)})" for c in tcols)
            try:
                vals = con.sql(f"SELECT {exprs} FROM read_parquet('{p}')").fetchall()[0]
                for i, c in enumerate(tcols):
                    lines.append(f"| `{c}` | {str(vals[2*i])[:80]} | {str(vals[2*i+1])[:80]} |")
            except Exception as e:
                lines.append(f"| ERROR | {str(e)[:120]} | |")
        lines += ["", "### 5 строк примера", "", "```"]
        sample = con.sql(f"SELECT * FROM read_parquet('{p}') LIMIT 5").fetchall()
        for r in sample:
            lines.append(str([str(v)[:80] for v in r]))
        lines += ["```", "", "### null-счётчики (до 1 млн строк)", "", "| колонка | null |", "|---|---:|"]
        try:
            exprs = ", ".join(
                f"SUM(CASE WHEN {q(c)} IS NULL THEN 1 ELSE 0 END) AS {q(c)}" for c in cols)
            vals = con.sql(
                f"SELECT {exprs} FROM (SELECT * FROM read_parquet('{p}') LIMIT 1000000)").fetchall()[0]
            for c, v in zip(cols, vals):
                lines.append(f"| `{c}` | {v} |")
        except Exception as e:
            lines.append(f"| ERROR | {str(e)[:120]} |")
        lines += [""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"files={len(files)} -> {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
