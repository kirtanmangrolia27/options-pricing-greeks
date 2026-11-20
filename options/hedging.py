"""Delta-hedging simulation: sell a call, hedge with stock at a chosen frequency, measure hedging error."""
import numpy as np
from .pricing import bsm, greeks


def delta_hedge_pnl(S0=100, K=100, T=0.25, r=0.04, sigma_true=0.20, sigma_hedge=0.20, rebalances=63, paths=5000, seed=3):
    rng = np.random.default_rng(seed)
    dt = T / rebalances
    S = np.full(paths, float(S0))
    premium = bsm(S0, K, T, r, sigma_hedge)
    delta = greeks(S, K, T, r, sigma_hedge)["delta"]
    cash = premium - delta * S
    for i in range(1, rebalances + 1):
        z = rng.standard_normal(paths)
        S = S * np.exp((r - 0.5 * sigma_true ** 2) * dt + sigma_true * np.sqrt(dt) * z)
        cash *= np.exp(r * dt)
        tau = T - i * dt
        new_delta = greeks(S, K, tau, r, sigma_hedge)["delta"] if tau > 1e-12 else (S > K).astype(float)
        cash -= (new_delta - delta) * S
        delta = new_delta
    pnl = cash + delta * S - np.maximum(S - K, 0)
    return pnl / premium          # hedging P&L as a fraction of premium received
