"""Numba kernels for the stage-1 wallet tests (step 5).

Data layout (one call = many wallets): bets sorted by wallet, then event group.
  gstart[G+1]  bet offsets of (wallet, event) groups;   wstart[W+1]  group offsets of wallets.
  p[i]   probability under H0 that bet i wins (p_cal or raw p of the bet's own token)
  tok[i] 1 = bet on token index 0 (Yes), 2 = on the complement;   excl[g] = 1 -> negRisk exclusive group.

Null model of one (wallet, event) group with k bets -> discrete variable with k+1 atoms:
  * exclusive (negRisk, sum of Yes-probabilities q <= 1): atom m = "market of bet m wins" (prob q_m), atom k = "none of them";
    bet wins if (tok=1 and its market won) or (tok=2 and its market lost). Exact, because negRisk outcomes are mutually exclusive.
  * comonotone (everything else): one U ~ U(0,1), bet i wins iff U < p_i. Maximal dependence in convex order,
    hence conservative for the upper tail; with k = 1 it is just Bernoulli(p).
Every bet keeps its marginal P(win) = p_i, so E[S] = 0 for S = sum w_i (y_i - p_i).
Groups are independent; the wallet statistic is their sum.
p-values P(S* >= s_obs):
  count weight: exact DP over the number of wins (n <= nmax_exact), else saddlepoint (r*) with lattice correction;
  stake weight: exact enumeration if prod(k_g + 1) <= enum_max; else, up to dp_max_groups groups, a conservative lattice DP
  (atom values rounded up to a fine grid -> upper bound of the p-value); larger wallets: saddlepoint (r* form), with the
  heaviest groups enumerated exactly when one group dominates the variance (hybrid).
"""
from __future__ import annotations
import math
import numpy as np
from numba import njit, prange

SQRT2 = math.sqrt(2.0)


@njit(cache=True)
def _phi(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


@njit(cache=True)
def _Q(x):  # upper normal tail
    return 0.5 * math.erfc(x / SQRT2)


@njit(cache=True)
def exclusive_flags(gstart, p, tok, nr):
    G = gstart.size - 1
    ex = np.zeros(G, np.int8)
    for g in range(G):
        a, b = gstart[g], gstart[g + 1]
        if b - a < 2 or nr[a] == 0:
            continue
        sq = 0.0
        for i in range(a, b):
            sq += p[i] if tok[i] == 1 else 1.0 - p[i]
        if sq <= 1.0:
            ex[g] = 1
    return ex


@njit(cache=True)
def build_atoms(gstart, p, w, tok, excl):
    """atoms of every group: astart[g] = gstart[g] + g; returns prob, weighted value, number of wins."""
    G = gstart.size - 1
    n_at = gstart[G] + G
    aprob = np.zeros(n_at); aval = np.zeros(n_at); awin = np.zeros(n_at, np.int64)
    for g in range(G):
        a, b = gstart[g], gstart[g + 1]; k = b - a; o = a + g
        mean = 0.0
        for i in range(a, b):
            mean += w[i] * p[i]
        if excl[g] == 1:
            sq = 0.0
            for m in range(k):
                q = p[a + m] if tok[a + m] == 1 else 1.0 - p[a + m]
                sq += q
                aprob[o + m] = q
            aprob[o + k] = max(0.0, 1.0 - sq)
            for m in range(k + 1):  # m == k -> none of the bet markets wins
                v = 0.0; nw = 0
                for i in range(k):
                    won = (tok[a + i] == 1 and i == m) or (tok[a + i] == 2 and i != m)
                    if won:
                        v += w[a + i]; nw += 1
                aval[o + m] = v - mean; awin[o + m] = nw
        else:
            idx = np.argsort(p[a:b])
            prev = 0.0
            # atom j: U in [p_(j), p_(j+1)) -> bets with rank >= j win
            suffix = 0.0
            sw = np.zeros(k + 1)
            for j in range(k - 1, -1, -1):
                suffix += w[a + idx[j]]; sw[j] = suffix
            for j in range(k + 1):
                hi = p[a + idx[j]] if j < k else 1.0
                aprob[o + j] = max(0.0, hi - prev); prev = hi
                aval[o + j] = sw[j] - mean; awin[o + j] = k - j
    return aprob, aval, awin


@njit(cache=True)
def _group_stats(o, na, aprob, aval, t):
    m = -1e300
    for j in range(na):
        if aprob[o + j] > 0.0:
            x = t * aval[o + j]
            if x > m:
                m = x
    z = 0.0; e1 = 0.0; e2 = 0.0
    for j in range(na):
        pr = aprob[o + j]
        if pr > 0.0:
            e = pr * math.exp(t * aval[o + j] - m)
            z += e; e1 += e * aval[o + j]; e2 += e * aval[o + j] * aval[o + j]
    E = e1 / z
    return m + math.log(z), E, e2 / z - E * E


@njit(cache=True)
def saddle_tail_list(gl, gstart, aprob, aval, s, lattice):
    """P(S >= s) for the sum over groups gl (saddlepoint, r* form); returns (p, mean, var, pmax)."""
    mu = 0.0; var = 0.0; vmax = 0.0; pmax = 1.0
    for gi in range(gl.size):
        g = gl[gi]
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
        lk, E, V = _group_stats(o, na, aprob, aval, 0.0)
        mu += E; var += V
        mx = -1e300
        for j in range(na):
            if aprob[o + j] > 0.0 and aval[o + j] > mx:
                mx = aval[o + j]
        pm = 0.0
        for j in range(na):
            if aprob[o + j] > 0.0 and aval[o + j] >= mx - 1e-12 * (abs(mx) + 1.0):
                pm += aprob[o + j]
        vmax += mx; pmax *= pm
    scale = abs(vmax) + math.sqrt(var) + 1.0
    tol = 1e-9 * scale
    if var <= 1e-300:
        return (1.0 if s <= mu + tol else 0.0), mu, var, pmax
    if s >= vmax - tol:
        return pmax, mu, var, pmax
    sd = math.sqrt(var)
    if s <= mu + 1e-6 * sd:
        z = (s - mu - (0.5 if lattice else 0.0)) / sd
        return _Q(z), mu, var, pmax
    # Newton with bracketing for K'(t) = s, t > 0
    lo = 0.0; hi = 1e300; t = (s - mu) / var
    K = 0.0; K1 = 0.0; K2 = 0.0
    for it in range(200):
        K = 0.0; K1 = 0.0; K2 = 0.0
        for gi in range(gl.size):
            g = gl[gi]
            o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
            lk, E, V = _group_stats(o, na, aprob, aval, t)
            K += lk; K1 += E; K2 += V
        f = K1 - s
        if abs(f) < 1e-11 * scale:
            break
        if f > 0.0:
            hi = t
        else:
            lo = t
        tn = t - f / K2 if K2 > 0.0 else -1.0
        if not (tn > lo and tn < hi):
            tn = 0.5 * (lo + hi) if hi < 1e299 else 2.0 * t + 1e-12
        t = tn
    wv = 2.0 * (t * s - K)
    if wv <= 0.0 or K2 <= 0.0:
        z = (s - mu) / sd
        return _Q(z), mu, var, pmax
    wv = math.sqrt(wv)
    u = (1.0 - math.exp(-t)) * math.sqrt(K2) if lattice else t * math.sqrt(K2)
    if wv < 1e-3 or u <= 0.0:
        z = (s - mu) / sd
        return _Q(z), mu, var, pmax
    # Barndorff-Nielsen r*: same order as Lugannani-Rice but always a probability
    pv = _Q(wv + math.log(u / wv) / wv)
    if pv < pmax:
        pv = pmax
    return min(1.0, pv), mu, var, pmax


@njit(cache=True)
def saddle_tail(g0, g1, gstart, aprob, aval, s, lattice):
    return saddle_tail_list(np.arange(g0, g1), gstart, aprob, aval, s, lattice)


@njit(cache=True)
def hybrid_tail(g0, g1, gstart, aprob, aval, s, top_combos, dom_share):
    """Stake tail when a few heavy groups dominate: enumerate the heavy groups exactly, saddlepoint for the rest."""
    ng = g1 - g0
    var = np.zeros(ng); tot = 0.0
    for gi in range(ng):
        g = g0 + gi; o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
        var[gi] = _group_stats(o, na, aprob, aval, 0.0)[2]; tot += var[gi]
    if tot <= 0.0:
        return saddle_tail(g0, g1, gstart, aprob, aval, s, False)[0]
    order = np.argsort(-var)
    combos = 1; ntop = 0
    for r in range(ng):
        gi = order[r]; na = gstart[g0 + gi + 1] - gstart[g0 + gi] + 1
        if var[gi] / tot < dom_share or combos * na > top_combos:
            break
        combos *= na; ntop += 1
    if ntop == 0:
        return saddle_tail(g0, g1, gstart, aprob, aval, s, False)[0]
    vals = np.zeros(combos); prs = np.zeros(combos); vals[0] = 0.0; prs[0] = 1.0; sz = 1
    for r in range(ntop):
        g = g0 + order[r]; o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
        nv = np.zeros(combos); npr = np.zeros(combos); c = 0
        for x in range(sz):
            for j in range(na):
                if aprob[o + j] > 0.0:
                    nv[c] = vals[x] + aval[o + j]; npr[c] = prs[x] * aprob[o + j]; c += 1
        vals = nv; prs = npr; sz = c
    rest = np.empty(ng - ntop, np.int64)
    for r in range(ntop, ng):
        rest[r - ntop] = g0 + order[r]
    acc = 0.0
    for x in range(sz):
        if rest.size == 0:
            if vals[x] >= s - 1e-9 * (abs(s) + 1.0):
                acc += prs[x]
        else:
            acc += prs[x] * saddle_tail_list(rest, gstart, aprob, aval, s - vals[x], False)[0]
    return min(1.0, acc)


@njit(cache=True)
def count_exact(g0, g1, gstart, aprob, awin, w_obs):
    n = gstart[g1] - gstart[g0]
    pmf = np.zeros(n + 1); new = np.zeros(n + 1); pmf[0] = 1.0; top = 0
    for g in range(g0, g1):
        o = gstart[g] + g; k = gstart[g + 1] - gstart[g]
        for x in range(top + k + 1):
            new[x] = 0.0
        for x in range(top + 1):
            px = pmf[x]
            if px == 0.0:
                continue
            for j in range(k + 1):
                pr = aprob[o + j]
                if pr > 0.0:
                    new[x + awin[o + j]] += px * pr
        tmp = pmf; pmf = new; new = tmp; top += k
    acc = 0.0
    for x in range(w_obs, n + 1):
        acc += pmf[x]
    return min(1.0, acc)


@njit(cache=True)
def stake_exact(g0, g1, gstart, aprob, aval, s, enum_max):
    vals = np.zeros(enum_max); prs = np.zeros(enum_max); vals[0] = 0.0; prs[0] = 1.0; sz = 1
    vabs = 0.0
    for g in range(g0, g1):
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
        nv = np.zeros(enum_max); npr = np.zeros(enum_max); c = 0
        for x in range(sz):
            for j in range(na):
                pr = aprob[o + j]
                if pr > 0.0:
                    nv[c] = vals[x] + aval[o + j]; npr[c] = prs[x] * pr; c += 1
                    if abs(aval[o + j]) > vabs:
                        vabs = abs(aval[o + j])
        vals = nv; prs = npr; sz = c
    tol = 1e-9 * (vabs * (g1 - g0) + 1.0)
    acc = 0.0
    for x in range(sz):
        if vals[x] >= s - tol:
            acc += prs[x]
    return min(1.0, acc)


@njit(cache=True)
def stake_lattice(g0, g1, gstart, aprob, aval, s, sd, max_bins, sd_frac):
    """Upper bound of P(S >= s): every atom value rounded UP to a grid of step delta (S' >= S pointwise),
    then the exact distribution of the lattice sum by convolution. delta <= sd_frac * sd / sqrt(n_groups)
    unless the grid would exceed max_bins (then delta grows, the bound only gets more conservative)."""
    ng = g1 - g0
    base = 0.0; span = 0.0
    for g in range(g0, g1):
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
        mn = 1e300; mx = -1e300
        for j in range(na):
            if aprob[o + j] > 0.0:
                if aval[o + j] < mn: mn = aval[o + j]
                if aval[o + j] > mx: mx = aval[o + j]
        base += mn; span += mx - mn
    if span <= 0.0:
        return 1.0 if s <= base + 1e-12 else 0.0
    delta = sd_frac * sd / math.sqrt(ng) if sd > 0 else span
    if span / delta > max_bins - ng - 1:
        delta = span / (max_bins - ng - 1)
    size = int(span / delta) + ng + 2
    pmf = np.zeros(size); new = np.zeros(size); pmf[0] = 1.0; top = 0
    for g in range(g0, g1):
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
        mn = 1e300
        for j in range(na):
            if aprob[o + j] > 0.0 and aval[o + j] < mn: mn = aval[o + j]
        kmax = 0
        for j in range(na):
            if aprob[o + j] > 0.0:
                kj = int(math.ceil((aval[o + j] - mn) / delta - 1e-12))
                if kj > kmax: kmax = kj
        for x in range(top + kmax + 1):
            new[x] = 0.0
        for j in range(na):
            pr = aprob[o + j]
            if pr <= 0.0:
                continue
            kj = int(math.ceil((aval[o + j] - mn) / delta - 1e-12))
            for x in range(top + 1):
                new[x + kj] += pmf[x] * pr
        tmp = pmf; pmf = new; new = tmp; top += kmax
    kstar = int(math.ceil((s - base) / delta - 1e-9))
    if kstar < 0:
        kstar = 0
    acc = 0.0
    for x in range(kstar, top + 1):
        acc += pmf[x]
    return min(1.0, acc)


@njit(parallel=True, cache=True)
def wallet_pvalues(wstart, gstart, aprob, aval_s, aval_n, awin, s_obs, n_obs, wins_obs, nmax_exact, enum_max, hyb_combos, hyb_share,
                   dp_max_groups, dp_max_bins, dp_sd_frac):
    """per wallet: p_count, p_stake (event model), z_count, z_stake, stake method (1 exact, 3 lattice DP, 2 hybrid, 0 saddle)."""
    W = wstart.size - 1
    p_n = np.ones(W); p_s = np.ones(W); z_n = np.zeros(W); z_s = np.zeros(W); meth = np.zeros(W, np.int8)
    for wi in prange(W):
        g0, g1 = wstart[wi], wstart[wi + 1]
        n = gstart[g1] - gstart[g0]
        mun = 0.0; varn = 0.0; mus = 0.0; vars_ = 0.0; vmaxg = 0.0; combos = 1.0
        for g in range(g0, g1):
            o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
            _, E, V = _group_stats(o, na, aprob, aval_n, 0.0); mun += E; varn += V
            _, E, V = _group_stats(o, na, aprob, aval_s, 0.0); mus += E; vars_ += V
            if V > vmaxg:
                vmaxg = V
            if combos <= enum_max:
                combos *= na
        z_n[wi] = (n_obs[wi] - mun) / math.sqrt(varn) if varn > 0 else 0.0
        z_s[wi] = (s_obs[wi] - mus) / math.sqrt(vars_) if vars_ > 0 else 0.0
        if n <= nmax_exact:
            p_n[wi] = count_exact(g0, g1, gstart, aprob, awin, wins_obs[wi])
        else:
            p_n[wi] = saddle_tail(g0, g1, gstart, aprob, aval_n, n_obs[wi], True)[0]
        if combos <= enum_max:
            p_s[wi] = stake_exact(g0, g1, gstart, aprob, aval_s, s_obs[wi], enum_max); meth[wi] = 1
        elif g1 - g0 <= dp_max_groups:
            p_s[wi] = stake_lattice(g0, g1, gstart, aprob, aval_s, s_obs[wi], math.sqrt(vars_), dp_max_bins, dp_sd_frac); meth[wi] = 3
        else:
            ps = saddle_tail(g0, g1, gstart, aprob, aval_s, s_obs[wi], False)[0]
            if ps < 0.2 and vars_ > 0 and vmaxg / vars_ >= hyb_share:
                ps = hybrid_tail(g0, g1, gstart, aprob, aval_s, s_obs[wi], hyb_combos, 0.05); meth[wi] = 2
            p_s[wi] = ps
    return p_n, p_s, z_n, z_s, meth


@njit(parallel=True, cache=True)
def wallet_saddle_only(wstart, gstart, aprob, aval, target, lattice, hybrid):
    W = wstart.size - 1
    out = np.ones(W)
    for wi in prange(W):
        if hybrid:
            out[wi] = hybrid_tail(wstart[wi], wstart[wi + 1], gstart, aprob, aval, target[wi], 256, 0.05)
        else:
            out[wi] = saddle_tail(wstart[wi], wstart[wi + 1], gstart, aprob, aval, target[wi], lattice)[0]
    return out


@njit(cache=True)
def mc_tail(g0, g1, gstart, aprob, aval, s, nsim, seed):
    """Monte Carlo P(S >= s) under the group model (validation only)."""
    np.random.seed(seed)
    vabs = 0.0
    for g in range(g0, g1):
        o = gstart[g] + g
        for j in range(gstart[g + 1] - gstart[g] + 1):
            if abs(aval[o + j]) > vabs:
                vabs = abs(aval[o + j])
    tol = 1e-9 * (vabs * (g1 - g0) + 1.0)
    hit = 0
    for r in range(nsim):
        tot = 0.0
        for g in range(g0, g1):
            o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
            u = np.random.random(); c = 0.0; j = 0
            while j < na - 1:
                c += aprob[o + j]
                if u < c:
                    break
                j += 1
            tot += aval[o + j]
        if tot >= s - tol:
            hit += 1
    return (1.0 + hit) / (1.0 + nsim)


@njit(cache=True)
def draw_outcomes(gstart, p, tok, excl, como, seed):
    """Simulated y under H0 with exact marginals P(win_i) = p_i.
    excl[g] = 1: one winner among the bet markets or none (negRisk law, needs sum q <= 1);
    como[g] = 1: comonotone (one U for the group); otherwise independent Bernoulli(p_i)."""
    np.random.seed(seed)
    G = gstart.size - 1
    y = np.zeros(gstart[G], np.int8)
    for g in range(G):
        a, b = gstart[g], gstart[g + 1]
        if excl[g] == 1:
            u = np.random.random(); c = 0.0; win = b - a
            for m in range(b - a):
                c += p[a + m] if tok[a + m] == 1 else 1.0 - p[a + m]
                if u < c:
                    win = m
                    break
            for i in range(b - a):
                y[a + i] = 1 if ((tok[a + i] == 1 and i == win) or (tok[a + i] == 2 and i != win)) else 0
        elif como[g] == 1:
            u = np.random.random()
            for i in range(a, b):
                y[i] = 1 if u < p[i] else 0
        else:
            for i in range(a, b):
                y[i] = 1 if np.random.random() < p[i] else 0
    return y


# ------------------------------------------------------------------ ACAT, minimal attainable p, exact null CDF of ACAT
@njit(cache=True)
def _cauchy_term(p):
    if p < 1e-300:
        p = 1e-300
    if p > 1.0 - 1e-12:
        p = 1.0 - 1e-12
    if p < 1e-15:
        return 1.0 / (p * math.pi)
    return math.tan((0.5 - p) * math.pi)


@njit(cache=True)
def acat2(p1, p2):
    """Cauchy combination (Liu & Xie 2020) of two p-values, equal weights."""
    t = 0.5 * _cauchy_term(p1) + 0.5 * _cauchy_term(p2)
    if t > 1e15:
        return 1.0 / (t * math.pi)
    return 0.5 - math.atan(t) / math.pi


@njit(parallel=True, cache=True)
def acat_vec(p1, p2):
    out = np.empty(p1.size)
    for i in prange(p1.size):
        out[i] = acat2(p1[i], p2[i])
    return out


@njit(parallel=True, cache=True)
def wallet_minp(wstart, gstart, aprob, aval_s, awin):
    """smallest attainable P(S >= s) for stake and count: product over groups of the mass of the top atom."""
    W = wstart.size - 1
    ms = np.ones(W); mn = np.ones(W)
    for wi in prange(W):
        a = 1.0; b = 1.0
        for g in range(wstart[wi], wstart[wi + 1]):
            o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
            mx = -1e300; mw = -1
            for j in range(na):
                if aprob[o + j] > 0.0:
                    if aval_s[o + j] > mx: mx = aval_s[o + j]
                    if awin[o + j] > mw: mw = awin[o + j]
            ps = 0.0; pw = 0.0
            for j in range(na):
                if aprob[o + j] > 0.0:
                    if aval_s[o + j] >= mx - 1e-12 * (abs(mx) + 1.0): ps += aprob[o + j]
                    if awin[o + j] == mw: pw += aprob[o + j]
            a *= ps; b *= pw
        ms[wi] = a; mn[wi] = b
    return ms, mn


@njit(cache=True)
def _acat_cdf_one(g0, g1, gstart, aprob, aval_s, awin, enum_max, grid, Frow):
    """exact null law of ACAT(p_stake, p_count) for one wallet by enumerating all outcomes;
    writes F(grid) into Frow and returns the smallest attainable ACAT p."""
    vals = np.zeros(enum_max); prs = np.zeros(enum_max); wins = np.zeros(enum_max, np.int64)
    prs[0] = 1.0; sz = 1; vabs = 0.0
    for g in range(g0, g1):
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
        nv = np.zeros(enum_max); npr = np.zeros(enum_max); nw = np.zeros(enum_max, np.int64); c = 0
        for x in range(sz):
            for j in range(na):
                pr = aprob[o + j]
                if pr > 0.0:
                    nv[c] = vals[x] + aval_s[o + j]; npr[c] = prs[x] * pr; nw[c] = wins[x] + awin[o + j]; c += 1
                    if abs(aval_s[o + j]) > vabs: vabs = abs(aval_s[o + j])
        vals = nv; prs = npr; wins = nw; sz = c
    tol = 1e-9 * (vabs * (g1 - g0) + 1.0)
    # stake p per outcome: P(S >= s) with the same tolerance as stake_exact
    order = np.argsort(-vals[:sz])
    ps = np.zeros(sz)
    i = 0; cum = 0.0
    while i < sz:
        j = i; blk = 0.0
        # block of outcomes within tol of the block head (ties)
        while j < sz and vals[order[j]] >= vals[order[i]] - tol:
            blk += prs[order[j]]; j += 1
        cum += blk
        for k in range(i, j):
            ps[order[k]] = cum
        i = j
    # count p per outcome
    n = 0
    for x in range(sz):
        if wins[x] > n: n = wins[x]
    pmf = np.zeros(n + 2)
    for x in range(sz):
        pmf[wins[x]] += prs[x]
    tail = np.zeros(n + 2)
    acc = 0.0
    for k in range(n, -1, -1):
        acc += pmf[k]; tail[k] = acc
    av = np.zeros(sz)
    for x in range(sz):
        av[x] = acat2(min(1.0, ps[x]), min(1.0, tail[wins[x]]))
    o2 = np.argsort(av)
    cum = 0.0; gi = 0; G = grid.size
    for k in range(sz):
        v = av[o2[k]]
        while gi < G and grid[gi] < v:
            Frow[gi] = cum; gi += 1
        cum += prs[o2[k]]
    while gi < G:
        Frow[gi] = cum; gi += 1
    return av[o2[0]]


@njit(parallel=True, cache=True)
def acat_cdf_grid(wstart, gstart, aprob, aval_s, awin, widx, enum_max, grid):
    """F_i(grid) of the ACAT p-value for the wallets widx (all must be enumerable); float32 matrix + exact min p."""
    F = np.zeros((widx.size, grid.size), np.float32); pmin = np.ones(widx.size)
    for k in prange(widx.size):
        wi = widx[k]
        row = np.zeros(grid.size)
        pmin[k] = _acat_cdf_one(wstart[wi], wstart[wi + 1], gstart, aprob, aval_s, awin, enum_max, grid, row)
        for j in range(grid.size):
            F[k, j] = row[j]
    return F, pmin
