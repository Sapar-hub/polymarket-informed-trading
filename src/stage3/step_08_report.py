"""Stage 3, step 8: reports/stage3_tables.md from reports/tables/orca_*.csv (tables only)."""
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; T = ROOT / "reports/tables"; R = lambda n: pd.read_csv(T / f"orca_{n}.csv")
def md(d, f=3):
    d = d.copy()
    for c in d.select_dtypes("float"): d[c] = d[c].map(lambda v: "—" if pd.isna(v) else f"{v:.0f}" if abs(v) >= 100 or v == int(v) else f"{v:.{f}f}")
    return "\n".join(["| " + " | ".join(map(str, d.columns)) + " |", "|" + "---|" * d.shape[1]] + ["| " + " | ".join("—" if pd.isna(v) else str(v) for v in r) + " |" for r in d.values.tolist()])
r = R("reproduction"); r = r.rename(columns={r.columns[0]: "показатель"}).iloc[4:].copy()
for c in r.columns[1:]: r[c] = pd.to_numeric(r[c], errors="coerce")
n, k, nu, ku = R("null"), R("null_checks"), R("null_unit"), R("null_unit_checks"); un = R("units").set_index("var").T.reset_index(names="показатель")
for c in un.columns[1:]: un[c] = pd.to_numeric(un[c].replace({"True": 1, "False": 0, True: 1, False: 0}), errors="coerce")
bm = R("military_border_markets")
o = ["# Этап 3: число Orca ACDC при случайных исходах (таблицы, без выводов об инсайде)",
     "Предрегистрации — №80 и №82, результаты — №81 и №83 в `docs/decisions.md`. U1 — рынки, разрешённые в окне данных (правило ACDC); U2 — отбор по плановой дате.",
     "## 1. Выбор варианта BUY (по числу лонгшотов, до подсчёта Orca)", md(R("buy_variant")), "## 2. Воспроизведение августовского отчёта", "Период ACDC до 05.05.2026, у нас до 29.03.2026: прямого сравнения нет.", md(r),
     "## 3. Проверка законов: сумма выигрышей", "`mean_wins` должно быть близко к `sum_p`. У J, J1 и I оно выше, у M совпадает.", md(k, 1)]
for l in ("J", "M"):
    for h in ("raw", "cal"): o += [f"## 4. Orca: реальность и случайные исходы, закон {l}, H0 = {h}", md(n[(n.law == l) & (n.h0 == h)].drop(columns=["law", "h0"]))]
o += ["## 5. Законы J1 и I, итоги", md(n[n.law.isin(["J1", "I"]) & (n.longshots == "all")]), "## 6. Военные рынки: win rate лонгшотов", md(R("military_winrate")),
      "# Сверка с апрельским отчётом ACDC (№82), рынки с закрытием до 15.03.2026",
      "`c_hour` — единица этапа 3: только буквальные BUY, календарный час, мейкер и тейкер. Варианты a, c и e из №82 — это одна и та же единица. `canon` и `open` справочно. Orca в выборе варианта не участвовали.",
      "## 7. Единицы ставки", md(un), "## 8. По категориям", "`win_rate_named` — рынки не Yes/No (команды, Up/Down, Over/Under). `wins_yes_no_over_all` — выигрыши только в рынках Yes/No, делённые на все лонгшоты: описательная арифметика, не доказательство.", md(R("units_category")),
      "## 9. Военные: топ-10 событий по числу лонгшотов", md(R("military_top10")), "## 10. Военные: граница категории", "A — слова удар/атака/война/войска и т. п.; B — ceasefire/peace; C — остальная наша военная; D — не наша военная, но Politics и слова группы A. У ACDC 51,8% и $9,3 млн.", md(R("military_border_sets")),
      f"### Пограничные рынки (не меньше 10 лонгшотов; все {len(bm)} — в `tables/orca_military_border_markets.csv`)", md(bm[bm.n >= 10]),
      "## 11. Случайные исходы для выбранной единицы", md(nu[nu.law.isin(["J", "M"])].drop(columns="unit")), "### Проверка законов", md(ku, 1)]
(ROOT / "reports/stage3_tables.md").write_text("\n\n".join(o) + "\n")
