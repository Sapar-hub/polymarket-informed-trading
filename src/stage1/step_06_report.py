"""Stage 1, step 6: tables appendix for reports/stage1_summary.md (the summary itself is written by hand from these tables).
Output: reports/stage1_tables_appendix.md"""
from __future__ import annotations
import pandas as pd
from common import ROOT, cfg

c = cfg(); TAB = ROOT / c["paths"]["tables"]; REP = ROOT / "reports"


def md(df: pd.DataFrame, fl=3) -> str:
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_float_dtype(df[col]): df[col] = df[col].map(lambda v: "" if pd.isna(v) else f"{v:,.0f}" if (abs(v) >= 1e4 or float(v).is_integer()) else f"{v:.{fl}g}")
    cols = [str(c_) for c_ in df.columns]
    rows = [[str(v).replace("|", "/") for v in r] for r in df.astype(object).where(df.notna(), "").values]
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(r) + " |" for r in rows])


S = []
def sec(title, df, note=""):
    S.append(f"## {title}\n\n{note}\n\n{md(df)}\n")

fc = pd.read_csv(TAB / "findings_counts.csv") if (TAB / "findings_counts.csv").exists() else None
wt = pd.read_csv(TAB / "wallet_tests.csv")
x = wt[(wt.test == "acat") & wt.procedure.isin(["BH", "DBH", "Bonferroni"]) & wt.q.isin([0.05])]
sec("A1. Находки кошельков (ACAT, q = 0,05)", x.pivot_table(index=["family", "mm", "procedure"], columns="h0", values="discoveries").reset_index())
sec("A2. Нулевые прогоны v2", pd.read_csv(TAB / "null_simulation_v2.csv").head(40))
sec("A3. Мощность v2 (синтетика)", pd.read_csv(TAB / "synthetic_power_v2.csv").head(60))
sec("A4. Декомпозиция: число находок по подмножествам ставок (main, H0 = max)", pd.read_csv(TAB / "decomp_counts.csv"))
sec("A5. Декомпозиция по категориям (DBH 5%)", pd.read_csv(TAB / "decomp_by_category.csv").rename(columns={"Unnamed: 0": "category"}))
sec("A6. Профили классов (описательно)", pd.read_csv(TAB / "class_profiles.csv"))
sec("A7. crypto_short: время входа и цена", pd.read_csv(TAB / "decomp_cshort_timing.csv"))
g = pd.read_csv(TAB / "group_test.csv")
sec("A8. Групповой тест (№58, первая ставка в событии)", g[["group", "h0", "split", "n_bets", "n_events", "stake", "wins", "exp_wins", "S_rel", "p_stake", "p_count", "p_acat"]])
gm = pd.read_csv(TAB / "group_test_minq.csv")
sec("A9. Групповой тест, версия №57 (некорректна, для приложения)", gm[gm.split == "all"][["group", "h0", "n_bets", "n_events", "wins", "exp_wins", "S_rel", "p_stake", "p_count"]])
sec("A10. Мощность группового теста", pd.concat([pd.read_csv(TAB / "group_test_power_small.csv"), pd.read_csv(TAB / "group_test_power.csv")]))
if (TAB / "group_test_null_5000.csv").exists():
    n = pd.read_csv(TAB / "group_test_null_5000.csv")
    sec("A11. Нулевой прогон группового теста, 5000 повторов", pd.DataFrame(
        [{"p": col, **{f"P(p<={a})": (n[col] <= a).mean() for a in (0.01, 0.05, 0.1, 0.2, 0.5)}, "mean": n[col].mean()} for col in ("p_stake", "p_count", "p_acat")]))
sec("A12. Позитивный контроль", pd.read_csv(TAB / "pc_summary.csv"))
for case in ("iran_strike_2026_02_28", "maduro_2026_01_03"):
    t = pd.read_csv(TAB / f"pc_{case}_top20.csv")
    sec(f"A13. {case}: топ-20 ставок YES за 72 ч до t0 по PnL", t[["addr_hash", "question", "entry_p", "stake", "pnl_entry", "wallet_age_days", "n_prior_markets",
                                                                     "taker_first", "h_before_t0", "g_status"]])
sec("A14. Класс (c): ручной разбор", pd.read_csv(TAB / "class_c_review.csv")[["addr_hash", "top_category", "question", "category", "entry_p", "stake", "y", "h_to_close", "excess"]])
v3 = pd.read_csv(TAB / "group_test_v3.csv")
sec("A15. Групповой тест v3 (№61–62: все ставки G, кластеры по событию)", v3[["group", "h0", "cluster", "n_bets", "n_events", "n_clusters", "stake", "wins", "exp_wins", "S_rel", "t", "p_norm", "p_wcb"]])
sec("A16. v3: leave-one-event-out (топ-5 по |T_e|)", pd.read_csv(TAB / "group_test_v3_loo.csv")[["group", "h0", "rank_abs", "dropped", "question", "T_e", "S_rel", "t", "p_norm", "p_wcb"]])
sec("A17. v3: топ-15 событий G по T_e (p_max)", pd.read_csv(TAB / "group_test_v3_events.csv").head(15)[["event_id", "question", "n_bets", "n_wallets", "stake", "wins", "exp_wins", "T_max", "T_cal", "rank_T_max"]])
nv = pd.read_csv(TAB / "group_test_v3_null.csv")
sec("A18. v3: нулевая проверка (1000 повторов на закон)", pd.DataFrame([{"law": l, "p": col, **{f"P(p<={a})": (x[col] <= a).mean() for a in (0.01, 0.05, 0.1)}, "mean_S": x.S.mean()}
                                                       for l, x in nv.groupby("law") for col in ("p_norm", "p_wcb")]))
sec("A19. Времена событий: первоисточники против рыночного прокси", pd.read_csv(TAB / "event_time_vs_proxy.csv"))
for nm in ("group_test_v3_u3", "group_test_v3_power_u3", "pc_summary_u3", "pc_axiom_rank_u3", "universe_v3_yes_check", "universe_v3_calibration_slopes", "event_times_before_after"):
    if (TAB / f"{nm}.csv").exists(): sec(f"A20. {nm}", pd.read_csv(TAB / f"{nm}.csv"))
for nm, title in (("group_exact_u3", "G-exact (комонотонная связка), p_cx и e-value (№65)"), ("group_exact_u3_loo", "G-exact: leave-one-event-out"),
                  ("group_exact_u3_power", "G-exact и e-value: мощность (α = 5%)"), ("group_exact_u3_pc_ranks", "Позитивные контроли: ранг T_e и потолок по исходу")):
    if (TAB / f"{nm}.csv").exists(): sec(f"A21. {title}", pd.read_csv(TAB / f"{nm}.csv"))
if (TAB / "group_exact_u3_null.csv").exists():
    ne = pd.read_csv(TAB / "group_exact_u3_null.csv")
    sec("A21. G-exact: null_M, 1000 повторов", pd.DataFrame([{"h0": h, "p": col, **{f"P(p<={a})": (x[col] <= a).mean() for a in (0.01, 0.05, 0.1)}}
                                                           for h, x in ne.groupby("h0") for col in ("p_como", "p_hybrid", "p_cx", "p_e")]))
if (TAB / "group_exact_u3_ceiling.csv").exists():
    sec("A21. Потолок по исходу: топ-10 событий G по T_e (p_max)", pd.read_csv(TAB / "group_exact_u3_ceiling.csv").query("group == 'G' and h0 == 'max'").head(10))
(REP / "stage1_tables_appendix.md").write_text("# Этап 1 — приложение: таблицы\n\nСгенерировано `src/stage1/step_06_report.py` из `reports/tables/`.\n\n" + "\n".join(S))
print("ok", len(S))
