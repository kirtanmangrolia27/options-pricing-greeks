# Options – study guide

**Black-Scholes inputs:** spot, strike, time, rate, volatility (and dividends). Only volatility isn't observable, which is why traders quote options in **implied vol**.

**Greeks (what each means for a trader)**
- *Delta:* change in option price per $1 in the stock; also the hedge ratio. ATM call ≈ 0.5–0.64.
- *Gamma:* change in delta per $1. Highest ATM near expiry. Long gamma profits from big moves.
- *Vega:* change per 1 vol point. Highest ATM, long-dated.
- *Theta:* time decay per day. Long options pay theta to own gamma.
- *Rho:* sensitivity to rates. Matters most for long-dated options.

**Put-call parity:** C − P = S·e^(−qT) − K·e^(−rT). Checked to machine precision in this project.

**Why three pricing methods?** BSM is closed-form but European-only. Binomial trees handle early exercise (American). Monte Carlo handles path-dependent payoffs (Asians, barriers) and many underlyings; variance reduction (antithetic, control variates) makes it converge faster.

**American options:** an American call on a non-dividend stock is never exercised early (equals the European, tested). An American put can be, because receiving K now earns interest, so it's worth more (+0.52 here).

**Volatility smile/skew:** BSM assumes one vol for every strike. The market doesn't. Equity index puts trade at higher IV (crash protection demand, fat left tail). Short-dated skew is steeper.

**Delta hedging:** a delta-hedged option's P&L ≈ ½·Γ·S²·(realized var − implied var)·dt summed over time. Sell vol at 20% and realized comes in at 25%, you lose. That's the core of a vol trading desk. Hedging error shrinks with ~1/√(rebalances), but every rebalance costs money in practice.

**Likely questions**
- *What happens to a call's value if vol rises?* It goes up (vega > 0), same for puts.
- *Delta of a deep ITM call?* ≈ 1. Deep OTM ≈ 0.
- *Why is gamma the same for a call and put?* Parity: C − P is linear in S, so second derivatives match.
- *How do you get implied vol?* Invert BSM numerically (Newton on vega here).

**Limitations:** flat rates and a fixed dividend yield for SPY, mid prices (not executable), no transaction costs in the hedge, GBM dynamics.
