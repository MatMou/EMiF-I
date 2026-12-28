"""Computes every number in the Week 7 problem set solutions from week07_data.xlsx (writes ../solution_numbers.tex)."""
import numpy as np
import pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "week07_data.xlsx"
N = {}

def put(name, value, fmt="{:.2f}"):
    assert name.isalpha(), name
    N[name] = value if isinstance(value, str) else fmt.format(value)

def nw_se_mean(x, L=6):
    x = np.asarray(x, float); e = x - x.mean(); T = len(x); v = e @ e / T
    for l in range(1, L + 1):
        v += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / T
    return np.sqrt(v / T)

# Part A by hand
m_, s_, T_ = 0.40, 4.9, 760
put("aT", m_ / (s_ / np.sqrt(T_))); put("aSr", m_ / s_ * np.sqrt(12)); put("aSe", s_ / np.sqrt(T_), "{:.3f}")
mb, sb = 0.18, 4.0
Tneed = (2 * sb / mb) ** 2; put("aTneed", Tneed, "{:,.0f}"); put("aYears", Tneed / 12, "{:.0f}")
g = np.array([0.8, -1.5, 2.1, 0.4, -0.3, 1.1])
put("aGmean", g.mean(), "{:.3f}"); put("aGsd", g.std(ddof=1), "{:.3f}"); put("aGt", g.mean() / (g.std(ddof=1) / np.sqrt(len(g))))
x = np.array([-1.2, -0.4, 0.3, 1.3]); r = np.array([0.5, 1.0, 0.9, 1.6])
xd = x - x.mean(); w = xd / (xd @ xd)
put("aXbar", x.mean(), "{:.0f}"); put("aSxx", xd @ xd, "{:.2f}")
for i, k in enumerate(["One", "Two", "Three", "Four"]):
    put(f"aW{k}", w[i], "{:.3f}")
put("aGam", w @ r, "{:.3f}"); put("aExpo", w @ x, "{:.0f}")
b_ = np.polyfit(x, r, 1)[0]; assert abs(b_ - w @ r) < 1e-12
lam, sf = 0.6, 4.5
c = (lam / sf) ** 2; put("aC", c, "{:.4f}"); put("aInfl", np.sqrt(1 + c), "{:.4f}")
put("aSr", m_ / s_ * np.sqrt(12))

# Part B: Deciles and Firms sheets
dec = pd.read_excel(DATA, sheet_name="Deciles", header=2); ym = dec.yyyymm.to_numpy()
for (a, b), kp in [((192701, 196306), "Early"), ((200001, 202610), "Late")]:
    k = (ym >= a) & (ym <= b)
    for gname, kg in [("BM VW", "BmVw"), ("BM EW", "BmEw"), ("Mom VW", "MomVw")]:
        hl = (dec[f"{gname} D10"] - dec[f"{gname} D1"]).to_numpy()[k]
        put(f"b{kg}{kp}", hl.mean()); put(f"b{kg}{kp}T", hl.mean() / (hl.std(ddof=1) / np.sqrt(k.sum())))
    put(f"bN{kp}", int(k.sum()), "{:d}")
fi = pd.read_excel(DATA, sheet_name="Firms", header=2); k = fi.yyyymm >= 200001
for d_ in (1, 5, 10):
    put(f"bFirms{['', 'One', '', '', '', 'Five', '', '', '', '', 'Ten'][d_]}", fi.loc[k, f"BM firms D{d_}"].mean(), "{:,.0f}")
    put(f"bSize{['', 'One', '', '', '', 'Five', '', '', '', '', 'Ten'][d_]}", fi.loc[k, f"BM size D{d_}"].mean(), "{:,.0f}")

# Part C: FM on the 25 size-B/M portfolios
w = pd.read_excel(DATA, sheet_name="SBM25", header=2); ymp = w.yyyymm.to_numpy()
R = w.iloc[:, 1:26].to_numpy(float); X = np.log(w.iloc[:, 26:51].to_numpy(float)); ME = np.log(w.iloc[:, 51:76].to_numpy(float))
gam = np.array([np.polyfit(X[t], R[t], 1)[0] for t in range(len(R))])
for (a, b), kp in [((196307, 199912), "Early"), ((200001, 202610), "Late"), ((196307, 202610), "All")]:
    k = (ymp >= a) & (ymp <= b); gg = gam[k]
    put(f"c{kp}", gg.mean(), "{:.3f}"); put(f"c{kp}T", gg.mean() / (gg.std(ddof=1) / np.sqrt(k.sum()))); put(f"c{kp}N", int(k.sum()), "{:d}")
put("cNwT", gam.mean() / nw_se_mean(gam)); put("cRho", np.corrcoef(gam[1:], gam[:-1])[0, 1])
dx = np.mean(X.reshape(-1, 5, 5)[:, 0, 4] - X.reshape(-1, 5, 5)[:, 0, 0]); put("cDx", dx); put("cImplied", gam.mean() * dx)
put("cActual", (R.reshape(-1, 5, 5)[:, 0, 4] - R.reshape(-1, 5, 5)[:, 0, 0]).mean())

# Part D: bivariate
Rm = pd.read_excel(DATA, sheet_name="SMOM25", header=2).iloc[:, 1:26].to_numpy(float)
for A, kk in [(R, "Bm"), (Rm, "Mom")]:
    G = A.reshape(-1, 5, 5); hl = G[:, :, 4] - G[:, :, 0]; avg = hl.mean(1)
    put(f"d{kk}Avg", avg.mean()); put(f"d{kk}AvgT", avg.mean() / nw_se_mean(avg))
    for i, sz in enumerate(["Small", "Two", "Three", "Four", "Big"]):
        put(f"d{kk}{sz}", hl[:, i].mean())

# Part E: two-pass on the 25 size-B/M portfolios only
fac = pd.read_excel(DATA, sheet_name="Factors", header=2).set_index("yyyymm").reindex(ymp)
RX = R - fac["RF"].to_numpy()[:, None]
def two_pass(RX, Fm):
    T, Nn = RX.shape
    Z = np.column_stack([np.ones(T), Fm]); beta = np.linalg.lstsq(Z, RX, rcond=None)[0][1:].T
    Xc = np.column_stack([np.ones(Nn), beta]); P = np.linalg.solve(Xc.T @ Xc, Xc.T); lt = RX @ P.T
    lam = lt.mean(0); V = np.cov(lt.T, ddof=1) / T; Sf = np.atleast_2d(np.cov(Fm.T, ddof=1)); c = lam[1:] @ np.linalg.solve(Sf, lam[1:])
    Vs = (1 + c) * V; Vs[1:, 1:] -= c * Sf / T
    mr = RX.mean(0); pred = Xc @ lam
    return lam, lam / np.sqrt(np.diag(Vs)), 1 - ((mr - pred) ** 2).sum() / ((mr - mr.mean()) ** 2).sum()
for cols, kk in [(["Mkt-RF"], "Capm"), (["Mkt-RF", "SMB", "HML"], "Ff")]:
    lam, t, r2 = two_pass(RX, fac[cols].to_numpy())
    put(f"e{kk}Zero", lam[0]); put(f"e{kk}ZeroT", t[0]); put(f"e{kk}Mkt", lam[1]); put(f"e{kk}MktT", t[1]); put(f"e{kk}Rsq", r2)
    if kk == "Ff":
        put("eFfHml", lam[3]); put("eFfHmlT", t[3]); put("eFfSmb", lam[2]); put("eFfSmbT", t[2])
put("eHmlMean", fac["HML"].mean()); put("eSmbMean", fac["SMB"].mean())

lines = ["% Generated by solve.py from week07_data.xlsx. Do not edit by hand."] + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(N.items())]
(HERE.parent / "solution_numbers.tex").write_text("\n".join(lines) + "\n")
for k, v in sorted(N.items()):
    print(f"{k:14s} {v}")
