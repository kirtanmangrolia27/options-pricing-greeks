"""European & American option pricing: Black-Scholes-Merton (with Greeks), CRR binomial tree,
Monte Carlo (antithetic + control variate), and implied volatility."""
import numpy as np
from scipy.stats import norm


def _d1d2(S, K, T, r, q, sigma):
    d1 = (np.log(S / K) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    return d1, d1 - sigma * np.sqrt(T)


def bsm(S, K, T, r, sigma, kind="call", q=0.0):
    d1, d2 = _d1d2(S, K, T, r, q, sigma)
    if kind == "call":
        return S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)


def greeks(S, K, T, r, sigma, kind="call", q=0.0):
    """Analytic Greeks. Vega per 1 vol point (0.01), theta per calendar day, rho per 1% rate move."""
    d1, d2 = _d1d2(S, K, T, r, q, sigma)
    pdf, sq = norm.pdf(d1), np.sqrt(T)
    disc_q, disc_r = np.exp(-q * T), np.exp(-r * T)
    gamma = disc_q * pdf / (S * sigma * sq)
    vega = S * disc_q * pdf * sq / 100
    if kind == "call":
        delta = disc_q * norm.cdf(d1)
        theta = (-S * disc_q * pdf * sigma / (2 * sq) - r * K * disc_r * norm.cdf(d2) + q * S * disc_q * norm.cdf(d1)) / 365
        rho = K * T * disc_r * norm.cdf(d2) / 100
    else:
        delta = -disc_q * norm.cdf(-d1)
        theta = (-S * disc_q * pdf * sigma / (2 * sq) + r * K * disc_r * norm.cdf(-d2) - q * S * disc_q * norm.cdf(-d1)) / 365
        rho = -K * T * disc_r * norm.cdf(-d2) / 100
    return {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta, "rho": rho}


def binomial(S, K, T, r, sigma, kind="call", american=False, steps=500, q=0.0):
    """Cox-Ross-Rubinstein tree; American exercise checked at every node."""
    dt = T / steps
    u = np.exp(sigma * np.sqrt(dt)); d = 1 / u
    p = (np.exp((r - q) * dt) - d) / (u - d)
    disc = np.exp(-r * dt)
    ST = S * u ** np.arange(steps, -1, -1) * d ** np.arange(0, steps + 1)
    V = np.maximum(ST - K, 0) if kind == "call" else np.maximum(K - ST, 0)
    for i in range(steps - 1, -1, -1):
        V = disc * (p * V[:-1] + (1 - p) * V[1:])
        if american:
            Si = S * u ** np.arange(i, -1, -1) * d ** np.arange(0, i + 1)
            V = np.maximum(V, Si - K if kind == "call" else K - Si)
    return float(V[0])


def monte_carlo(S, K, T, r, sigma, kind="call", n=200_000, q=0.0, seed=1):
    """Risk-neutral GBM terminal prices with antithetic variates and the stock price as a control variate.
    Returns (price, standard error)."""
    rng = np.random.default_rng(seed)
    z = rng.standard_normal(n // 2); z = np.r_[z, -z]
    ST = S * np.exp((r - q - 0.5 * sigma ** 2) * T + sigma * np.sqrt(T) * z)
    pay = np.exp(-r * T) * (np.maximum(ST - K, 0) if kind == "call" else np.maximum(K - ST, 0))
    ctrl = np.exp(-r * T) * ST
    ctrl_mean = S * np.exp(-q * T)                  # known expectation of the control
    b = np.cov(pay, ctrl)[0, 1] / np.var(ctrl)
    adj = pay - b * (ctrl - ctrl_mean)
    return float(adj.mean()), float(adj.std(ddof=1) / np.sqrt(n))


def implied_vol(price, S, K, T, r, kind="call", q=0.0, tol=1e-8):
    """Newton-Raphson on vega with a bisection fallback; NaN if the price breaks no-arbitrage bounds."""
    intrinsic = max(S * np.exp(-q * T) - K * np.exp(-r * T), 0) if kind == "call" else max(K * np.exp(-r * T) - S * np.exp(-q * T), 0)
    if price <= intrinsic + 1e-10 or price >= (S if kind == "call" else K):
        return np.nan
    sig = 0.25
    for _ in range(50):
        diff = bsm(S, K, T, r, sig, kind, q) - price
        if abs(diff) < tol:
            return sig
        v = greeks(S, K, T, r, sig, kind, q)["vega"] * 100
        if v < 1e-8:
            break
        sig_new = sig - diff / v
        if not 1e-4 < sig_new < 5:
            break
        sig = sig_new
    lo, hi = 1e-4, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if bsm(S, K, T, r, mid, kind, q) > price:
            hi = mid
        else:
            lo = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2
