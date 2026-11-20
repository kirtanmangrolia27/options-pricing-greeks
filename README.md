# Options Pricing, Greeks, Implied Volatility & Delta Hedging

Built from scratch with NumPy/SciPy:
- **Black-Scholes-Merton** (with dividend yield) and all five analytic Greeks
- **Cox-Ross-Rubinstein binomial tree** for European and **American** options
- **Monte Carlo** pricer with antithetic variates and a control variate, reporting standard error
- **Implied volatility** solver (Newton-Raphson on vega with bisection fallback and no-arbitrage bounds)
- **Live SPY volatility smile & term structure** from the Yahoo Finance option chain (out-of-the-money quotes, mid prices, spread filter), risk-free from the FRED 3-month T-bill
- **Delta-hedging simulation**: hedging error vs rebalance frequency and vs realized/implied vol mismatch

```bash
pip install -r requirements.txt
python run.py     # writes output/options_results.xlsx and output/spy_vol_smile.png
pytest -q         # 8 tests (parity, convergence, finite-difference Greeks, IV round trip, ...)
```

## Results (run 2026-11-19)
**Textbook contract** (S = K = 100, 1y, r = 5%, σ = 20%): BSM call 10.4506, binomial 10.4466, Monte Carlo 10.4214 (s.e. 0.0125). American put 6.0888 vs European 5.5735, so the early-exercise premium is 0.52.

**SPY (spot $715.87, 570 liquid quotes, 4 expiries):**
| Expiry | Days | ATM IV | IV(90% strike) − IV(ATM) |
|---|---|---|---|
| 2026-12-11 | 22 | 23.7% | +12.0 pts |
| 2027-01-29 | 71 | 21.6% | +7.3 pts |
| 2027-04-30 | 162 | 21.2% | +4.8 pts |
| 2027-12-17 | 393 | 21.2% | +2.6 pts |

Downside puts are priced at much higher vol than ATM (equity skew), and the skew flattens with maturity.

**Delta hedging** a short 3-month ATM call: hedging-error std falls from 36% of premium (4 rebalances) to 4.9% (daily) to 2.5% (1,000), roughly 1/√n. If realized vol is 25% instead of the 20% sold, the hedged book loses ~22% of premium; at 15% it gains ~22%. That's the gamma/vol P&L a vol trader is really running.
