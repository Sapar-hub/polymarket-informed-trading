"""Stage 3, step 2 (decision #80): choose the BUY variant by the bet count only, then reproduce ACDC's Orca numbers.
Outputs: data/interim/stage3/bets.parquet, reports/tables/orca_{buy_variant,reproduction,definition_grid}.csv"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
import numpy as np, pandas as pd
from common import ROOT, cfg, con, logger
from lib import add_pcal, thresholds
c = cfg(); db = con(c); log = logger("stage3_step02"); D = ROOT / "data/interim/stage3"; TAB = ROOT / c["paths"]["tables"]
PL, US = thresholds(c)
b = db.sql(f"""with h as (select wallet, market_id, hr, sum(dq) over (partition by wallet, market_id order by hr rows between unbounded preceding and 1 preceding) net
    from '{D}/hist/*.parquet'),
  x as (select k.*, coalesce(h.net, 0) net from '{D}/cand/*.parquet' k left join h using(wallet, market_id, hr))
  select x.*, m.event_id, m.question, m.category, m.y1, m.close_ts, m.neg_risk, t.topic9, t.u1, t.u2, v.y_v3
  from x join '{ROOT}/data/interim/stage1/markets_all.parquet' m using(market_id) join '{D}/market_topics.parquet' t using(market_id)
  left join '{ROOT}/data/processed/markets_universe_v3.parquet' v using(market_id)""").df()
closing = np.where(b.tok == 1, -b.net, b.net) > 0.01 * b.s_sh  # the wallet already held the token it sold
sets = {"lit": (b.b_sh, b.b_usd), "canon": (b.b_sh + b.s_sh, b.b_usd + b.s_usd),
        "open": (b.b_sh + np.where(closing, 0, b.s_sh), b.b_usd + np.where(closing, 0, b.s_usd))}
parts = []
for k, (sh, usd) in sets.items():
    x = b.assign(var=k, sh=sh, usd=usd); parts.append(x[(x.usd >= US) & (x.usd <= PL * x.sh)])
b = pd.concat(parts, ignore_index=True); b["p"] = b.usd / b.sh
b["y_tok1"] = b.y_v3.where(b.u2, b.y1); b["win"] = np.where(b.tok == 1, b.y_tok1, 1 - b.y_tok1)
b["mil"] = b.category.eq("military_geopolitics")
b = add_pcal(b, TAB, c)
b.to_parquet(D / "bets.parquet", index=False)

# --- variant choice: bet count on markets closed by 15.03.2026 only
u1 = b[b.u1]; cut = u1[u1.close_ts <= pd.Timestamp("2026-03-15 23:59:59", tz="UTC")]
bv = cut.groupby("var").size().rename("n_bets").reset_index(); bv["acdc_first_report"] = 66425; bv["ratio"] = bv.n_bets / 66425
main = bv.loc[np.log(bv.ratio).abs().idxmin(), "var"]; bv["chosen"] = bv["var"] == main
bv.to_csv(TAB / "orca_buy_variant.csv", index=False); log.info("variant:\n%s", bv.to_string()); (D / "main_variant.txt").write_text(main)

wm = pd.read_parquet(D / "wallet_markets.parquet")
def breadth(u, topic, scope, bets):
    s = wm[wm[u]] if scope == "all_trades" else bets.merge(wm[["wallet", "market_id", "topic7"]], on=["wallet", "market_id"])
    g = s.groupby("wallet"); return g.market_id.nunique(), g[topic].nunique()
def orcas(bets, nm, nt, mink=1):
    g = bets.groupby("wallet").win.agg(["size", "mean"])
    return g[(g["size"] >= mink) & (g["mean"] >= 0.75) & (nm.reindex(g.index) <= 100) & (nt.reindex(g.index) <= 2)]
rows = []
for u in ("u1", "u2"):
    for var in ("lit", "open", "canon"):
        x = b[b[u] & (b["var"] == var)]; mx = x[x.mil]
        for topic in ("topic9", "topic7"):
            for scope in ("all_trades", "longshots"):
                nm, nt = breadth(u, topic, scope, x)
                for mk in (1, 2, 3):
                    o, om = orcas(x, nm, nt, mk), orcas(mx, nm, nt, mk); omb = mx[mx.wallet.isin(om.index)]
                    rows.append({"universe": u, "var": var, "topics": topic, "scope": scope, "min_longshots": mk, "n_bets": len(x), "n_wallets": x.wallet.nunique(),
                                 "win_rate": x.win.mean(), "mean_p": x.p.mean(), "mean_p_cal": x.p_cal.mean(), "n_orca": len(o), "mil_bets": len(mx), "mil_wallets": mx.wallet.nunique(),
                                 "mil_win_wallets": mx[mx.win == 1].wallet.nunique(), "mil_win_rate": mx.win.mean(), "mil_orca": len(om),
                                 "mil_orca_win_rate": omb.win.mean(), "mil_orca_usd": omb.usd.sum(), "orca_usd_per_bet": x[x.wallet.isin(o.index)].usd.mean()})
g = pd.DataFrame(rows); g.to_csv(TAB / "orca_definition_grid.csv", index=False)
r = g[(g["var"] == main) & (g.topics == "topic9") & (g.scope == "all_trades") & (g.min_longshots == 1)].set_index("universe").T
r["acdc"] = r.index.map({"n_bets": 78496, "n_wallets": 12355, "win_rate": .131, "mean_p": .25, "n_orca": 556, "mil_wallets": 1432, "mil_win_wallets": 560,
                         "mil_win_rate": .52, "mil_orca": 152, "mil_orca_win_rate": .972, "mil_orca_usd": 2e6, "orca_usd_per_bet": 7000})
r["u1_ratio"] = pd.to_numeric(r.u1, errors="coerce") / pd.to_numeric(r.acdc, errors="coerce")
r.to_csv(TAB / "orca_reproduction.csv"); log.info("reproduction (main):\n%s", r.to_string())
log.info("grid:\n%s", g[["universe", "var", "topics", "scope", "min_longshots", "n_bets", "win_rate", "n_orca", "mil_orca"]].to_string())
