"""Price options four ways, compute Greeks, build SPY's implied-vol smile from the live option chain,
and measure delta-hedging error.   python run.py"""
import io
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import yfinance as yf

from options.pricing import bsm, greeks, binomial, monte_carlo, implied_vol
from options.hedging import delta_hedge_pnl

# ---------- 1. model comparison on a textbook contract ----------
S, K, T, r, sig = 100.0, 100.0, 1.0, 0.05, 0.20
rows = {}
for kind in ["call", "put"]:
    mc, se = monte_carlo(S, K, T, r, sig, kind)
    rows[f"European {kind}"] = {"Black-Scholes": bsm(S, K, T, r, sig, kind), "Binomial (500 steps)": binomial(S, K, T, r, sig, kind),
                                "Monte Carlo": mc, "MC std error": se}
rows["American put"] = {"Black-Scholes": np.nan, "Binomial (500 steps)": binomial(S, K, T, r, sig, "put", american=True),
                        "Monte Carlo": np.nan, "MC std error": np.nan}
comp = pd.DataFrame(rows).T
print("S=100 K=100 T=1y r=5% σ=20%\n" + comp.round(4).to_string())
print(f"Early-exercise premium on the put: {rows['American put']['Binomial (500 steps)'] - rows['European put']['Black-Scholes']:.4f}")
print(f"Put-call parity check C - P - (S - Ke^-rT) = {rows['European call']['Black-Scholes'] - rows['European put']['Black-Scholes'] - (S - K*np.exp(-r*T)):.2e}")
g = pd.DataFrame({k: greeks(S, K, T, r, sig, k) for k in ["call", "put"]})
print("\nGreeks\n" + g.round(4).to_string())

# ---------- 2. live SPY implied volatility smile ----------
txt = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO", timeout=30).text
rf = float(pd.to_numeric(pd.read_csv(io.StringIO(txt)).iloc[:, 1], errors="coerce").dropna().iloc[-1]) / 100
spy = yf.Ticker("SPY")
spot = float(spy.fast_info["last_price"]); q = 0.012
today = pd.Timestamp(datetime.now().date())
exps = [e for e in spy.options if 20 <= (pd.Timestamp(e) - today).days <= 400]
pick = [exps[0], exps[len(exps) // 3], exps[2 * len(exps) // 3], exps[-1]] if len(exps) >= 4 else exps
smile = []
for e in pick:
    ch = spy.option_chain(e)
    tau = (pd.Timestamp(e) - today).days / 365
    for kind, df in [("call", ch.calls), ("put", ch.puts)]:
        df = df[(df["bid"] > 0) & (df["ask"] > 0)]
        # use out-of-the-money options only (more liquid): puts below spot, calls above
        df = df[df["strike"] >= spot] if kind == "call" else df[df["strike"] < spot]
        for _, o in df.iterrows():
            mid = (o["bid"] + o["ask"]) / 2
            if (o["ask"] - o["bid"]) / mid > 0.25 or not 0.7 * spot < o["strike"] < 1.3 * spot:
                continue
            iv = implied_vol(mid, spot, o["strike"], tau, rf, kind, q)
            if np.isfinite(iv):
                smile.append({"expiry": e, "days": round(tau * 365), "type": kind, "strike": o["strike"],
                              "moneyness K/S": o["strike"] / spot, "mid": mid, "my IV": iv, "Yahoo IV": o["impliedVolatility"]})
sm = pd.DataFrame(smile)
print(f"\nSPY spot {spot:.2f}, 3m T-bill {rf:.2%}; {len(sm)} liquid OTM quotes across {sm['expiry'].nunique()} expiries")
atm = sm.loc[sm.groupby("expiry")["moneyness K/S"].apply(lambda m: (m - 1).abs().idxmin())]
skew = sm.groupby("expiry").apply(lambda d: np.interp(0.9, d.sort_values("moneyness K/S")["moneyness K/S"], d.sort_values("moneyness K/S")["my IV"])
                                  - np.interp(1.0, d.sort_values("moneyness K/S")["moneyness K/S"], d.sort_values("moneyness K/S")["my IV"]))
term = pd.DataFrame({"days": atm.set_index("expiry")["days"], "ATM IV": atm.set_index("expiry")["my IV"], "90%-100% skew": skew})
print("Term structure & skew\n" + term.round(4).to_string())

fig, ax = plt.subplots(figsize=(8, 4))
for e, d in sm.groupby("expiry"):
    d = d.sort_values("moneyness K/S")
    ax.plot(d["moneyness K/S"], d["my IV"] * 100, ".-", ms=3, lw=0.8, label=f"{e} ({d['days'].iloc[0]}d)")
ax.axvline(1, color="k", lw=0.5); ax.set_xlabel("Strike / spot"); ax.set_ylabel("Implied vol (%)")
ax.set_title(f"SPY implied volatility smile ({today.date()})"); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig("output/spy_vol_smile.png", dpi=150)

# ---------- 3. delta hedging ----------
hed = []
for n in [4, 13, 63, 252, 1000]:
    p = delta_hedge_pnl(rebalances=n)
    hed.append({"rebalances": n, "mean P&L % prem": p.mean(), "std P&L % prem": p.std()})
hed = pd.DataFrame(hed).set_index("rebalances")
mis = pd.DataFrame([{"realized vol": sv, "mean P&L % prem": delta_hedge_pnl(sigma_true=sv, rebalances=252).mean()}
                    for sv in [0.15, 0.20, 0.25, 0.30]]).set_index("realized vol")
print("\nShort call, delta-hedged (3m ATM, priced & hedged at 20% vol)\n" + hed.round(4).to_string())
print("\nSame hedge when realized vol differs from 20%\n" + mis.round(4).to_string())

with pd.ExcelWriter("output/options_results.xlsx", engine="openpyxl") as xw:
    comp.to_excel(xw, sheet_name="Model comparison"); g.to_excel(xw, sheet_name="Greeks")
    sm.to_excel(xw, sheet_name="SPY IV quotes", index=False); term.to_excel(xw, sheet_name="SPY term & skew")
    hed.to_excel(xw, sheet_name="Hedge frequency"); mis.to_excel(xw, sheet_name="Vol mismatch")
print("\nWrote output/options_results.xlsx and output/spy_vol_smile.png")
