"""Follow-up, post-hoc check: the stage 1 step 5 wallet test on the Axiom control wallet, and how many wins at 0.14 would pass BH 0.05."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.argv = [sys.argv[0], "none"]; sys.path.insert(0, str(ROOT / "src/stage1"))
import numpy as np, pandas as pd
import step_05_tests as S

CONTROL = "8446132089"; PRICE = 0.14; HS = S.HS_REAL
d = S.db.sql(f"""select p.wallet, hash(p.wallet) wid, p.market_id, p.event_id, coalesce(p.neg_risk, 0)::int8 nr, p.entry_token::int8 tok,
    least(greatest(p.entry_p, {S.EPS}), {1 - S.EPS}) p_raw, least(greatest(p.p_cal_entry, {S.EPS}), {1 - S.EPS}) p_cal,
    p.entry_y::int8 y, p.entry_usdc stake, coalesce(p.is_mm_like, false) mm
  from '{S.PROC}/positions_A_v3add/*.parquet' p where sha256(lower(wallet))[1:10] = '{CONTROL}' order by p.event_id, p.market_id""").df()
d["fam"] = "main"
r = S.wallet_tests(d, d.y.values, "control", hs=HS, with_ind=False)[0].iloc[0]
A = pd.concat([pd.read_parquet(S.S5 / f"real/wallets_{b}.parquet", columns=["fam"] + [f"p_acat_{h}" for h in HS]) for b in range(S.NB)]); A = A[A.fam == "main"]
cut, rows = {}, []
for h in HS:
    p = A[f"p_acat_{h}"].values; k = int(S.MT.bh(p, 0.05).sum()); cut[h] = k * 0.05 / len(p)
    rows.append({"check": "control", "h0": h, "p": r[f"p_acat_{h}"], "min_attainable_p": r[f"pmin_acat_{h}"], "bh_cutoff": cut[h], "n_tests": len(p), "n_rejected": k, "passes": r[f"p_acat_{h}"] <= cut[h]})
# p_cal at 0.14: the control's three bets share one calibrator cell, so logit(p_cal) is linear in logit(p_raw)
lg = lambda p: np.log(p / (1 - p)); b, a = np.polyfit(lg(d.p_raw), lg(d.p_cal), 1); pc = 1 / (1 + np.exp(-(a + b * lg(PRICE))))


def synthetic(w: int, l: int):
    """w wins and l losses at PRICE, equal stakes, each bet in its own event."""
    n = w + l
    x = pd.DataFrame(dict(wid=np.uint64(1), event_id=[f"{i:04d}" for i in range(n)], nr=np.int8(0), tok=np.int8(1), p_raw=PRICE, p_cal=pc, stake=1000.0, mm=False, fam="main"))
    return S.wallet_tests(x, np.r_[np.ones(w), np.zeros(l)].astype(np.int8), "synthetic", hs=HS, with_ind=False)[0].iloc[0]


for l in (0, 1, 2, 5, 10, 20):
    for h in HS:
        w = next(w for w in range(3, 60) if synthetic(w, l)[f"p_acat_{h}"] <= cut[h])
        rows.append({"check": "min_wins_at_0.14", "h0": h, "losses": l, "min_wins": w, "p": synthetic(w, l)[f"p_acat_{h}"], "bh_cutoff": cut[h], "passes": True})
t = pd.DataFrame(rows); t.to_csv(S.TAB / "followup_control_test.csv", index=False); print(t.to_string())
