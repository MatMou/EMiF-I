"""Computes every number in the Week 5 problem set solutions from week05_data.xlsx (writes ../solution_numbers.tex)."""
import warnings
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats
from scipy.optimize import minimize
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "week05_data.xlsx"
exec((HERE / "garch_cell.py").read_text())     # backcast, garch_var, egarch_var, loglik, fit
N = {}

def put(name, value, fmt="{:.2f}"):
    assert name.isalpha(), name
    N[name] = value if isinstance(value, str) else fmt.format(value)

# Part A by hand
om, al, be, s2, eps = 0.02, 0.08, 0.90, 2.5, -3.0
pers = al + be; vbar = om / (1 - pers)
put("aPers", pers); put("aVbar", vbar, "{:.1f}"); put("aVolBar", np.sqrt(252 * vbar), "{:.1f}"); put("aHalf", np.log(0.5) / np.log(pers), "{:.1f}")
s2n = om + al * eps ** 2 + be * s2; put("aNext", s2n, "{:.2f}"); put("aNextVol", np.sqrt(252 * s2n), "{:.1f}")
put("aTermA", al * eps ** 2, "{:.2f}"); put("aTermB", be * s2, "{:.2f}")
h = np.arange(1, 11); path = vbar + pers ** (h - 1) * (s2n - vbar)
put("aTen", path[-1], "{:.3f}"); put("aPowNine", pers ** 9, "{:.4f}"); put("aCum", path.sum(), "{:.2f}")
put("aCumVol", np.sqrt(path.sum()), "{:.2f}"); put("aCumVolAnn", np.sqrt(252 * path.sum() / 10), "{:.1f}")
put("aSumGeo", (1 - pers ** 10) / (1 - pers), "{:.4f}")
a_g, g_g = 0.02, 0.12
put("aGjrNeg", (a_g + g_g) * 9, "{:.2f}"); put("aGjrPos", a_g * 9, "{:.2f}")

# Part B: GARCH_Lab sample (Daily_Market from 2015)
d = pd.read_excel(DATA, sheet_name="Daily_Market", header=1)
lab = d[d.date >= "2015-01-01"]["Mkt-RF"].to_numpy()
f_g = fit(lab, "garch", "normal"); put("bLLg", f_g["loglik"], "{:,.2f}"); put("bN", len(lab), "{:,d}")

def nll_arch(p):
    if p[1] <= 0 or p[2] < 0 or p[2] >= 1: return 1e10
    e = lab - p[0]; return -loglik(e, garch_var(e, p[1], p[2], 0.0))
r_ = minimize(nll_arch, [lab.mean(), 0.5 * lab.var(), 0.3], method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-8, "fatol": 1e-8})
mu_a, om_a, al_a = r_.x
put("bMuA", mu_a, "{:.4f}"); put("bOmA", om_a, "{:.3f}"); put("bAlA", al_a, "{:.3f}"); put("bLLa", -r_.fun, "{:,.2f}")
put("bLR", 2 * (f_g["loglik"] + r_.fun), "{:,.0f}"); put("bHalfA", np.log(0.5) / np.log(al_a), "{:.1f}")
put("bVolA", np.sqrt(252 * om_a / (1 - al_a)), "{:.1f}")
mu_g = f_g["params"][0]; e = lab - mu_g
put("bLLrm", loglik(e, garch_var(e, 0.0, 0.06, 0.94)), "{:,.2f}")
put("bLRrm", 2 * (f_g["loglik"] - loglik(e, garch_var(e, 0.0, 0.06, 0.94))), "{:.1f}")

# Part C: 1926-1989
early = d[d.date < "1990-01-01"]["Mkt-RF"].to_numpy(); put("cN", len(early), "{:,d}")
f_t = fit(early, "garch", "t"); f_j = fit(early, "gjr", "t")
p = f_t["params"]; pe = p[2] + p[3]
put("cGaAlpha", p[2], "{:.3f}"); put("cGaBeta", p[3], "{:.3f}"); put("cGaPers", pe, "{:.4f}"); put("cGaHalf", np.log(0.5) / np.log(pe), "{:.0f}"); put("cGaNu", p[4], "{:.1f}")
put("cGaVol", np.sqrt(252 * p[1] / (1 - pe)), "{:.1f}")
p = f_j["params"]; pj = p[2] + p[3] + 0.5 * p[4]
put("cGjAlpha", p[2], "{:.3f}"); put("cGjGamma", p[4], "{:.3f}"); put("cGjBeta", p[3], "{:.3f}"); put("cGjPers", pj, "{:.4f}"); put("cGjHalf", np.log(0.5) / np.log(pj), "{:.0f}")
put("cLLt", f_t["loglik"], "{:,.1f}"); put("cLLj", f_j["loglik"], "{:,.1f}"); put("cLR", 2 * (f_j["loglik"] - f_t["loglik"]), "{:.0f}")

# Part D: VIX against realised variance, non-overlapping 21-day windows, 1990-2009
v = pd.read_excel(DATA, sheet_name="VIX", header=1)
m = d.merge(v, on="date", how="left"); m = m[m.date >= "1990-01-01"].reset_index(drop=True)
def windows(start, end):
    idx = np.flatnonzero((m.date >= start) & (m.date <= end)).tolist()
    rows = []
    for s in range(idx[0] + 1, idx[-1] - 20, 21):          # forecast made on day s-1, window s..s+20
        vix_ = m.VIX.iloc[s - 1]
        if np.isnan(vix_):
            vix_ = m.VIX.iloc[:s].dropna().iloc[-1]
        rows.append((vix_ ** 2 / 252 * 21, (m["Mkt-RF"].iloc[s:s + 21] ** 2).sum()))
    return np.array(rows)
W = windows("1990-01-01", "2009-12-31"); f_, rv = W[:, 0], W[:, 1]
X = np.column_stack([np.ones(len(f_)), f_]); b = np.linalg.lstsq(X, rv, rcond=None)[0]; res = rv - X @ b
put("dN", len(f_), "{:d}"); put("dMzA", b[0], "{:.2f}"); put("dMzB", b[1], "{:.2f}")
put("dMzR", 1 - res @ res / ((rv - rv.mean()) @ (rv - rv.mean())), "{:.2f}")
put("dMeanF", f_.mean(), "{:.1f}"); put("dMeanRv", rv.mean(), "{:.1f}"); put("dRatio", f_.mean() / rv.mean(), "{:.2f}")
put("dMedRatio", np.median(f_ / rv), "{:.2f}")
put("dShareOver", 100 * np.mean(f_ > rv), "{:.0f}")
q = rv / f_ - np.log(rv / f_) - 1; put("dQlike", q.mean(), "{:.3f}")
fs = f_ / (f_.mean() / rv.mean()); qs = rv / fs - np.log(rv / fs) - 1; put("dQlikeS", qs.mean(), "{:.3f}")

# Part E by hand: Kupiec and Christoffersen
T, Nv = 1000, 18; pi = Nv / T
l0 = (T - Nv) * np.log(0.99) + Nv * np.log(0.01); l1 = (T - Nv) * np.log(1 - pi) + Nv * np.log(pi)
put("eLzero", l0, "{:.2f}"); put("eLone", l1, "{:.2f}"); put("eLRuc", -2 * (l0 - l1), "{:.2f}"); put("ePuc", 1 - stats.chi2.cdf(-2 * (l0 - l1), 1), "{:.3f}")
n00, n01, n10, n11 = 967, 14, 14, 4
p01, p11 = n01 / (n00 + n01), n11 / (n10 + n11); p_ = (n01 + n11) / (n00 + n01 + n10 + n11)
la = (n00 + n10) * np.log(1 - p_) + (n01 + n11) * np.log(p_)
lb = n00 * np.log(1 - p01) + n01 * np.log(p01) + n10 * np.log(1 - p11) + n11 * np.log(p11)
put("ePzo", p01, "{:.4f}"); put("ePoo", p11, "{:.3f}"); put("ePbar", p_, "{:.4f}")
put("eLa", la, "{:.2f}"); put("eLb", lb, "{:.2f}"); put("eLRind", -2 * (la - lb), "{:.2f}"); put("ePind", 1 - stats.chi2.cdf(-2 * (la - lb), 1), "{:.4f}")

lines = ["% Generated by solve.py from week05_data.xlsx. Do not edit by hand."] + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(N.items())]
(HERE.parent / "solution_numbers.tex").write_text("\n".join(lines) + "\n")
for k, v in sorted(N.items()):
    print(f"{k:16s} {v}")
