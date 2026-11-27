# Options Pricing, Greeks, Implied Volatility and Delta Hedging

Option pricing built from scratch with NumPy and SciPy: Black-Scholes-Merton with all five Greeks, a binomial tree for American options, Monte Carlo with variance reduction, an implied-volatility solver applied to the live SPY option chain, and a delta-hedging simulation.

## Why it matters
Options desks, volatility traders and risk managers price, hedge and risk-manage options every day. Three methods for the same price show how the models relate and where they differ (early exercise). The live SPY smile shows what the market actually prices: downside puts carry much higher implied vol than at-the-money options. The hedging simulation shows that a delta-hedged option book is really a bet on realized versus implied volatility.

## Key results (run on 2026-11-27)
**Textbook contract** (S = K = 100, T = 1 year, r = 5%, σ = 20%):

| | Black-Scholes | Binomial (500 steps) | Monte Carlo | MC std. error |
|---|---|---|---|---|
| European call | 10.4506 | 10.4466 | 10.4214 | 0.0125 |
| European put | 5.5735 | 5.5695 | 5.5444 | 0.0125 |
| American put | n/a | 6.0888 | n/a | |

The American put's early-exercise premium is 0.5153. Put-call parity holds exactly (error 0.0). Call Greeks: delta 0.637, gamma 0.019, vega 0.375 per vol point, theta −0.0176 per day, rho 0.532.

**Live SPY volatility surface** (spot $728.32, 3-month T-bill 4.36%, 449 liquid out-of-the-money quotes across 4 expiries):

| Expiry | Days | ATM IV | IV(90% strike) − IV(ATM) |
|---|---|---|---|
| 2026-12-18 | 21 | 21.9% | +11.1 pts |
| 2027-02-19 | 84 | 19.0% | +6.8 pts |
| 2027-04-30 | 154 | 20.0% | +5.0 pts |
| 2027-12-17 | 385 | 21.3% | +2.4 pts |

Downside puts are priced at much higher vol than ATM options (equity skew), and the skew flattens with maturity.

**Delta-hedging a short 3-month ATM call** (priced and hedged at 20% vol):
- The standard deviation of hedging P&L falls from 35.7% of premium with 4 rebalances to 4.9% with daily rebalancing (252) and 2.5% with 1,000. That is roughly a 1/√n decline.
- If realized vol is 25% instead of the 20% sold, the hedged book loses 22.1% of premium. At 15% it gains 22.2%, and at 30% it loses 44.3%. This is the gamma / volatility P&L a vol trader is really running.

![SPY implied volatility smile](output/spy_vol_smile.png)

## Methodology
- **Black-Scholes-Merton** with a continuous dividend yield. Analytic delta, gamma, vega, theta and rho.
- **Cox-Ross-Rubinstein binomial tree:** backward induction. For American options, each node takes the maximum of the continuation value and immediate exercise.
- **Monte Carlo:** terminal prices under GBM, with antithetic variates and the underlying as a control variate. Reports the standard error.
- **Implied volatility:** Newton-Raphson on vega, with a bisection fallback and checks against no-arbitrage bounds.
- **Market data:** the SPY option chain from Yahoo Finance via `yfinance`. Uses out-of-the-money quotes at mid prices, with a bid-ask spread filter. The risk-free rate is the 3-month T-bill, [FRED DGS3MO](https://fred.stlouisfed.org/series/DGS3MO).
- **Hedging simulation:** GBM paths. Short one call, hold BSM delta in the underlying, rebalance n times, and measure the terminal P&L as a percentage of premium.

## Project structure
```
run.py               pricing comparison, Greeks, live SPY surface, hedging study, outputs
options/pricing.py   BSM, Greeks, CRR tree, Monte Carlo, implied vol
options/hedging.py   delta-hedging simulation
tests/test_options.py 8 tests (parity, convergence, finite-difference Greeks, IV round trip, ...)
output/              options_results.xlsx and spy_vol_smile.png
```

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py     # writes output/options_results.xlsx and output/spy_vol_smile.png
pytest -q         # 8 tests
```

## Tech stack
Python 3.11+, NumPy, SciPy, pandas, requests (FRED), yfinance, matplotlib, openpyxl.

## Limitations and next steps
- Yahoo option quotes can be stale or wide outside market hours, so the smile is a snapshot of whatever was quoted at run time.
- The hedging simulation assumes constant volatility and no transaction costs.
- Next steps: fit an SVI or SABR surface to the smile, add Heston stochastic volatility, and add transaction costs to the hedging study.
