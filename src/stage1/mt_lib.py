"""Multiple-testing procedures for step 5: BH, Storey, Tarone-BH (Gilbert 2005), discrete BH step-up (Doehler et al. 2018).

DBH-SU (Doehler, Durand & Roquain 2018, EJS):
  tau_m = max{t in A : (1/m) sum_i F_i(t) / (1 - F_i(t)) <= q}
  reject the k smallest p-values, k = max{k : p_(k) <= tau_m and (1/m) sum_i F_i(p_(k)) / (1 - F_i(tau_m)) <= q k / m}
F_i = null CDF of the i-th p-value. Wallet version: exact F_i on a log grid for enumerable wallets (F evaluated at the
next grid point >= t, an upper bound), the bound F_i(t) <= t for the rest; tau_m restricted to grid points and the
denominators taken at the next grid point above it -> every approximation errs on the conservative side.
"""
from __future__ import annotations
import numpy as np


def bh(p: np.ndarray, q: float) -> np.ndarray:
    p = np.asarray(p, float); n = p.size
    rej = np.zeros(n, bool)
    if n == 0: return rej
    o = np.argsort(p, kind="stable"); ok = np.flatnonzero(p[o] <= q * np.arange(1, n + 1) / n)
    if ok.size: rej[o[:ok[-1] + 1]] = True
    return rej


def storey_pi0(p: np.ndarray, lam: float = 0.5) -> float:
    return float(min(1.0, (np.asarray(p) > lam).mean() / (1 - lam))) if len(p) else np.nan


def storey_q(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, float); n = p.size
    if n == 0: return p
    pi0 = storey_pi0(p); o = np.argsort(p)
    q = pi0 * n * p[o] / np.arange(1, n + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n); out[o] = np.minimum(q, 1); return out


def tarone_bh(p: np.ndarray, pmin: np.ndarray, q: float):
    """Gilbert (2005): K = min{k: #{pmin <= q/k} <= k}; BH at level q on the testable set {pmin <= q/K}, m = its size.
    Returns (rejections, testable mask)."""
    p = np.asarray(p, float); pmin = np.asarray(pmin, float); n = p.size
    rej = np.zeros(n, bool)
    if n == 0: return rej, rej.copy()
    s = np.sort(pmin)
    M = lambda k: np.searchsorted(s, q / k, side="right")  # non-increasing in k, M(k) - k strictly decreasing
    lo, hi = 1, n
    while lo < hi:
        mid = (lo + hi) // 2
        if M(mid) <= mid: hi = mid
        else: lo = mid + 1
    k = lo
    test = pmin <= q / k
    r = bh(p[test], q); rej[np.flatnonzero(test)[r]] = True
    return rej, test


def dbh_su_grid(p: np.ndarray, exact_idx: np.ndarray, Fgrid: np.ndarray, grid: np.ndarray, q: float) -> np.ndarray:
    """DBH-SU for wallet tests. exact_idx: positions (into p) of tests with an exact null CDF Fgrid[k, :] on `grid`
    (F at grid points, non-decreasing); all other tests use F(t) <= t."""
    p = np.asarray(p, float); m = p.size
    rej = np.zeros(m, bool)
    if m == 0: return rej
    n_cont = m - len(exact_idx)
    F = Fgrid.astype(np.float64)
    # tau_m on the grid: largest grid point with (1/m) sum F/(1-F) <= q
    xi_full = (F / np.clip(1 - F, 1e-12, None)).sum(0) + n_cont * grid / (1 - grid)
    ok = np.flatnonzero(xi_full / m <= q)
    if ok.size == 0: return rej
    j = ok[-1]; tau = grid[j]; j_up = min(j + 1, grid.size - 1)
    c = 1.0 / np.clip(1 - F[:, j_up], 1e-12, None)           # denominators at the next grid point (upper bound of F(tau))
    N = (F * c[:, None]).sum(0)                                # sum_i c_i F_i(g)
    Csum = c.sum(); cont_c = 1.0 / (1 - grid[j_up])
    o = np.argsort(p, kind="stable"); ps = p[o]
    cand = np.flatnonzero(ps <= tau)
    if cand.size == 0: return rej
    t = ps[cand]
    gi = np.searchsorted(grid, t, side="left")                 # next grid point >= t
    num_exact = np.where(gi < grid.size, N[np.minimum(gi, grid.size - 1)], Csum)
    below = t < grid[0]
    num_exact = np.where(below, np.minimum(N[0], t * Csum), num_exact)
    xi = (num_exact + n_cont * t * cont_c) / m
    good = cand[xi <= q * (cand + 1) / m]
    if good.size: rej[o[:good[-1] + 1]] = True
    return rej


def dbh_su_pairs(p_obs: np.ndarray, p_null: np.ndarray, q: float) -> np.ndarray:
    """DBH-SU for pair tests with two-point null law: p-value = p_null w.p. p_null, else 1 (F_i(t) = p_null 1{t >= p_null})."""
    p_obs = np.asarray(p_obs, float); a = np.asarray(p_null, float); m = p_obs.size
    rej = np.zeros(m, bool)
    if m == 0: return rej
    srt = np.sort(a); w = srt / (1 - srt); cw = np.cumsum(w)
    # tau_m over the support A = {a_i}: largest a with (1/m) sum_{a_i <= t} a_i/(1-a_i) <= q
    xi_full = cw / m
    ok = np.flatnonzero(xi_full <= q)
    if ok.size == 0: return rej
    tau = srt[ok[-1]]
    # sum_i F_i(t)/(1 - F_i(tau)): tests with a_i <= tau get a_i/(1-a_i) once t >= a_i; tests with a_i > tau never count for t <= tau
    num = np.cumsum(np.where(srt <= tau, srt / (1 - srt), 0.0))
    o = np.argsort(p_obs, kind="stable"); ps = p_obs[o]
    cand = np.flatnonzero(ps <= tau)
    if cand.size == 0: return rej
    idx = np.searchsorted(srt, ps[cand], side="right") - 1
    xi = np.where(idx >= 0, num[np.maximum(idx, 0)], 0.0) / m
    good = cand[xi <= q * (cand + 1) / m]
    if good.size: rej[o[:good[-1] + 1]] = True
    return rej
