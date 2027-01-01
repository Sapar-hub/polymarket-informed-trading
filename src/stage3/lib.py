"""Stage 3 shared helpers."""
from __future__ import annotations
import numpy as np, pandas as pd

def add_pcal(b: pd.DataFrame, tab, cfg: dict, eps=1e-3) -> pd.DataFrame:
    """stage-1 walk-forward calibrator (category x horizon -> category -> global); needs hr, close_ts, category, tok, p."""
    pt = pd.read_csv(tab / "calibrator_params.csv"); b["month"] = b.hr.dt.tz_convert("UTC").dt.strftime("%Y-%m")
    hrs = (b.close_ts - b.hr).dt.total_seconds() / 3600; b["hz"] = np.digitize(hrs, cfg["calibration"]["horizons_hours"])
    c3 = b[["month", "category", "hz"]].merge(pt, on=["month", "category", "hz"], how="left")
    c2 = b[["month", "category"]].merge(pt[pt.hz == -1], on=["month", "category"], how="left")
    c1 = b[["month"]].merge(pt[pt.category == "__global__"], on="month", how="left")
    A = c3.a.fillna(c2.a).fillna(c1.a).values; B = c3.b.fillna(c2.b).fillna(c1.b).values
    p1 = np.clip(np.where(b.tok == 1, b.p, 1 - b.p), eps, 1 - eps); q = 1 / (1 + np.exp(-(A + B * np.log(p1 / (1 - p1)))))
    b["p_cal"] = np.where(np.isnan(A), b.p, np.where(b.tok == 1, q, 1 - q)); return b

def thresholds(cfg: dict) -> tuple[float, float]:
    """<= 0.35 and >= $2500, inclusive: a 1e-9 tolerance keeps bets exactly on a threshold in, whatever the float summation order."""
    k = cfg["positions"]; return k["longshot_p"] * (1 + 1e-9), k["longshot_usdc"] * (1 - 1e-9)
