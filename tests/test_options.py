import numpy as np
from options.pricing import bsm, greeks, binomial, monte_carlo, implied_vol
from options.hedging import delta_hedge_pnl

A = (100.0, 100.0, 1.0, 0.05, 0.20)


def test_bsm_reference_value_and_parity():
    c, p = bsm(*A, "call"), bsm(*A, "put")
    assert abs(c - 10.450584) < 1e-5
    assert abs(c - p - (100 - 100 * np.exp(-0.05))) < 1e-10


def test_binomial_converges_to_bsm():
    assert abs(binomial(*A, "call", steps=2000) - bsm(*A, "call")) < 2e-3


def test_american_call_no_dividend_equals_european():
    assert abs(binomial(*A, "call", american=True) - binomial(*A, "call")) < 1e-10


def test_american_put_worth_more():
    assert binomial(*A, "put", american=True) > binomial(*A, "put")


def test_monte_carlo_within_error():
    for seed in range(3):
        mc, se = monte_carlo(*A, "call", seed=seed)
        assert abs(mc - bsm(*A, "call")) < 4 * se


def test_greeks_match_finite_differences():
    S, K, T, r, s = A
    g, h = greeks(*A, "call"), 1e-3
    assert abs(g["delta"] - (bsm(S + h, K, T, r, s) - bsm(S - h, K, T, r, s)) / (2 * h)) < 1e-6
    assert abs(g["gamma"] - (bsm(S + h, K, T, r, s) - 2 * bsm(S, K, T, r, s) + bsm(S - h, K, T, r, s)) / h ** 2) < 1e-4
    assert abs(g["vega"] - (bsm(S, K, T, r, s + h) - bsm(S, K, T, r, s - h)) / (2 * h) / 100) < 1e-6


def test_implied_vol_round_trip():
    for kind in ["call", "put"]:
        for s in [0.08, 0.2, 0.6]:
            px = bsm(100, 110, 0.5, 0.03, s, kind)
            assert abs(implied_vol(px, 100, 110, 0.5, 0.03, kind) - s) < 1e-6


def test_hedging_error_shrinks_with_frequency():
    assert delta_hedge_pnl(rebalances=252).std() < delta_hedge_pnl(rebalances=13).std() / 3
