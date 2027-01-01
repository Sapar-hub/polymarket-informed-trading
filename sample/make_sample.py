"""Generate the synthetic sample (sample/trades.csv, sample/markets.csv). Nothing here comes from real trades or real wallets.

Trades have the layout of the raw data: one row = one fill, both counterparties, price of the row's token.
Planted: 5 "informed" wallets (12 events each, always on the winning side), 1 "one_big_win" wallet (a single winning longshot).
Everybody else trades at random, so their wins follow the prices.
"""
from pathlib import Path
import numpy as np, pandas as pd

OUT = Path(__file__).resolve().parent; rng = np.random.default_rng(20270102)
N_MARKETS, N_NOISE, N_INFORMED, N_MAKERS, HALF_SPREAD = 300, 300, 5, 6, 0.01

m = pd.DataFrame({"market_id": [f"m{i:03d}" for i in range(N_MARKETS)], "event_id": [f"e{i:03d}" for i in range(N_MARKETS)]})
m["mid"] = rng.uniform(0.08, 0.92, N_MARKETS).round(2)
m["y_yes"] = (rng.random(N_MARKETS) < m.mid).astype(int)  # outcomes follow the prices
rows = []


def trade(taker: str, i: int, yes: bool, buys: bool, usd: float):
    mid = m.mid[i] if yes else 1 - m.mid[i]
    price = round(mid + (HALF_SPREAD if buys else -HALF_SPREAD), 4)
    rows.append((m.market_id[i], "YES" if yes else "NO", price, round(usd / price, 2), f"maker_{rng.integers(N_MAKERS)}", taker, buys))


for w in range(N_NOISE):
    for i in rng.choice(N_MARKETS, rng.integers(3, 31), replace=False):
        trade(f"noise_{w:03d}", i, bool(rng.random() < 0.5), bool(rng.random() < 0.7), float(rng.lognormal(4, 1)))
win_price = np.where(m.y_yes == 1, m.mid, 1 - m.mid)
for w in range(N_INFORMED):
    for i in rng.choice(np.flatnonzero(win_price <= 0.5), 12, replace=False):
        trade(f"informed_{w}", i, bool(m.y_yes[i]), True, 500.0)
i = int(np.flatnonzero(win_price <= 0.15)[0])
trade("one_big_win", i, bool(m.y_yes[i]), True, 60000.0)
for i in rng.choice(N_MARKETS, 2, replace=False):  # two small side bets, so the wallet has the 3 bets the test requires
    trade("one_big_win", int(i), True, True, 50.0)

t = pd.DataFrame(rows, columns=["market_id", "token", "price", "quantity", "maker", "taker", "taker_bought"]).sample(frac=1, random_state=1)
t.insert(0, "ts", pd.date_range("2030-01-01", periods=len(t), freq="1min"))
t.to_csv(OUT / "trades.csv", index=False); m.drop(columns="mid").to_csv(OUT / "markets.csv", index=False); print(len(t), "trades")
