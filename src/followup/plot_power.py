"""README figure: power of the group test (e-value, H0 = max, alpha 5%) vs number of planted informed wallets (stage 1, decision #66)."""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
d = pd.read_csv(ROOT / "reports/tables/group_exact_u3_power.csv"); d = d[(d.h0 == "max") & (d.pi == 1.0)]
INK, INK2, GRID = "#191919", "#666666", "#e4e4e4"; plt.rcParams["font.family"] = "DejaVu Sans"
TEXT = {
    "": {"spread": "bets in different events", "one": "all bets in one event", "x": "Number of simulated informed wallets added",
         "title": "The test sees a mass signal, not a single case", "sub": "How often the group test detects the added “insiders” (simulation, 200 runs per point)"},
    "_ru": {"spread": "ставки в разных событиях", "one": "все ставки в одном событии", "x": "Сколько искусственных информированных кошельков добавлено",
            "title": "Тест видит массовый сигнал, но не одиночный случай", "sub": "Как часто групповой тест замечает добавленных «инсайдеров» (симуляция, 200 повторов на точку)"}}
for suffix, T in TEXT.items():
    fig, ax = plt.subplots(figsize=(7.6, 4.3), facecolor="white")
    for pl, col, name, dy in (("spread", "#257de0", T["spread"], -0.075), ("one_event", "#f47230", T["one"], 0.085)):
        x = d[d.placement == pl].sort_values("n_orca"); n, k = x.reps.values, x["power_e_0.05"].values; z = 1.96
        c = (k + z*z/(2*n)) / (1 + z*z/n); h = z*np.sqrt(k*(1-k)/n + z*z/(4*n*n)) / (1 + z*z/n)  # Wilson interval
        ax.fill_between(x.n_orca, c - h, c + h, color=col, alpha=0.15, lw=0)
        ax.plot(x.n_orca, k, color=col, lw=2, marker="o", ms=8, mec="white", mew=1.5, clip_on=False, zorder=3)
        ax.text(*((50, k[-1] + dy) if pl == "one_event" else (49, 0.68)), name, ha="right", va="center", color=INK, fontsize=10)
        for a, b in zip(x.n_orca, k):
            if pl == "spread" and a in (10, 20): ax.annotate(f"{b:.0%}", (a, b), (9, -14), textcoords="offset points", color=INK, fontsize=10)
    ax.set(xlim=(3, 51), ylim=(0, 1.02), xticks=[5, 10, 20, 50], yticks=[0, .25, .5, .75, 1]); ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel(T["x"], color=INK2); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.tick_params(colors=INK2, length=0); [s.set_visible(False) for s in ax.spines.values()]
    fig.text(0.02, 0.955, T["title"], fontsize=13, weight="bold", color=INK, va="center")
    fig.text(0.02, 0.895, T["sub"], fontsize=9.5, color=INK2, va="center")
    fig.subplots_adjust(left=0.08, right=0.97, top=0.84, bottom=0.14); fig.savefig(ROOT / f"reports/figures/group_test_power{suffix}.png", dpi=160)
