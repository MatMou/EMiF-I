"""Computes every number in the Week 9 problem set solutions from week09_data.xlsx (writes ../solution_numbers.tex)."""
import numpy as np
import pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "week09_data.xlsx"
N = {}

def put(name, value, fmt="{:.2f}"):
    assert name.isalpha(), name
    N[name] = value if isinstance(value, str) else fmt.format(value)

# Part A by hand: a constructed example with two firms and three years
lev = np.array([0.34, 0.32, 0.30, 0.62, 0.60, 0.58]); size = np.array([4.0, 4.2, 4.4, 7.0, 7.2, 7.4]); firm = np.array([0, 0, 0, 1, 1, 1])
put("aPool", np.polyfit(size, lev, 1)[0], "{:.3f}")
ld = lev - np.array([lev[firm == f].mean() for f in firm]); sd = size - np.array([size[firm == f].mean() for f in firm])
put("aFe", ld @ sd / (sd @ sd), "{:.3f}"); put("aLevMeanA", lev[:3].mean(), "{:.2f}"); put("aLevMeanB", lev[3:].mean(), "{:.2f}")
put("aSizeMeanA", size[:3].mean(), "{:.1f}"); put("aSizeMeanB", size[3:].mean(), "{:.1f}")
put("aSxy", ld @ sd, "{:.3f}"); put("aSxx", sd @ sd, "{:.2f}")
put("aNickell", -(1 + 0.8) / (6 - 1), "{:.2f}"); put("aNickellRho", 0.8 - (1 + 0.8) / 5, "{:.2f}")
put("aAvge", 0.5 * (1 - 0.4), "{:.2f}"); put("aAtt", (0.10 - 0.02) / 0.10, "{:.2f}")

# Data as in the notebook
raw = pd.read_excel(DATA, sheet_name="Panel", header=2)
d = raw[(raw.assets >= 10) & (raw.public_float > 0)].copy()
d["lev"] = d.liabilities / d.assets; d["prof"] = d.op_income / d.assets; d["tang"] = d.ppe / d.assets
d["size"] = np.log(d.assets); d["mb"] = (d.liabilities + d.public_float) / d.assets
d = d[(d.lev >= 0) & (d.lev <= 1.5) & (d.mb > 0) & (d.mb <= 20)].copy()
for c in ["lev", "prof", "tang", "mb"]:
    lo, hi = d[c].quantile([0.01, 0.99]); d[c] = d[c].clip(lo, hi)
d["ind"] = d.sic // 100; d = d.sort_values(["cik", "fy"]).reset_index(drop=True)
XS = ["prof", "tang", "size", "mb"]

def demean(A, groups, tol=1e-12):
    A = np.array(A, float, copy=True); codes = [pd.factorize(g)[0] for g in groups]; cnts = [np.bincount(c) for c in codes]
    for _ in range(2000):
        A0 = A.copy()
        for c, n in zip(codes, cnts):
            for j in range(A.shape[1]):
                A[:, j] -= (np.bincount(c, A[:, j]) / n)[c]
        if len(codes) == 1 or np.abs(A - A0).max() < tol:
            return A
    return A

def singletons(df, fes):
    while True:
        bad = np.zeros(len(df), bool)
        for f in fes:
            bad |= df.groupby(f)[f].transform("size").to_numpy() == 1
        if not bad.any():
            return df
        df = df[~bad]

def cl_se(X, e, g):
    g = pd.factorize(g)[0]; G = g.max() + 1; n, k = X.shape; U = np.zeros((G, k)); np.add.at(U, g, X * e[:, None]); A = np.linalg.inv(X.T @ X)
    return np.sqrt(np.diag(A @ (U.T @ U) @ A) * G / (G - 1) * (n - 1) / (n - k))

# Part B: FE_Lab
lab = pd.read_excel(DATA, sheet_name="FE_Lab", header=11).iloc[:, :7]; lab.columns = ["cik", "fy", "assets", "liabilities", "ppe", "op_income", "public_float"]
lab["lev"] = lab.liabilities / lab.assets; lab["prof"] = lab.op_income / lab.assets; lab["tang"] = lab.ppe / lab.assets
lab["size"] = np.log(lab.assets); lab["mb"] = (lab.liabilities + lab.public_float) / lab.assets
Z = demean(lab[["lev"] + XS].to_numpy(), [lab.cik.to_numpy()]); y, X = Z[:, 0], Z[:, 1:]
b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; n, k = X.shape
se_linest = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (e @ e) / (n - k))
se_df = se_linest * np.sqrt((n - k) / (n - k - 40)); se_cl = cl_se(X, e, lab.cik.to_numpy())
put("bProf", b[0], "{:.4f}"); put("bSeLinest", se_linest[0], "{:.4f}"); put("bSeDf", se_df[0], "{:.4f}"); put("bSeCl", se_cl[0], "{:.4f}")
put("bDfFactor", np.sqrt((n - k) / (n - k - 40)), "{:.3f}")
Xp = np.column_stack([np.ones(n), lab[XS].to_numpy()]); bp = np.linalg.lstsq(Xp, lab.lev.to_numpy(), rcond=None)[0]; put("bProfPool", bp[1], "{:.4f}")
Z2 = demean(lab[["lev"] + XS].to_numpy(), [lab.cik.to_numpy(), lab.fy.to_numpy()]); b2 = np.linalg.lstsq(Z2[:, 1:], Z2[:, 0], rcond=None)[0]; put("bProfTwo", b2[0], "{:.4f}")

# Part C: firm + year FE with three clusterings
dd = singletons(d, ["cik", "fy"]); Z = demean(dd[["lev"] + XS].to_numpy(), [dd.cik.to_numpy(), dd.fy.to_numpy()])
y, X = Z[:, 0], Z[:, 1:]; b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
s_f = cl_se(X, e, dd.cik.to_numpy()); s_y = cl_se(X, e, dd.fy.to_numpy()); s_fy = cl_se(X, e, (dd.cik.astype(str) + "_" + dd.fy.astype(str)).to_numpy())
s_two = np.sqrt(np.maximum(s_f ** 2 + s_y ** 2 - s_fy ** 2, 0))
for j, kv in enumerate(["Prof", "Tang", "Size", "Mb"]):
    put(f"c{kv}", b[j], "{:.3f}"); put(f"c{kv}Firm", s_f[j], "{:.4f}"); put(f"c{kv}Year", s_y[j], "{:.4f}"); put(f"c{kv}Two", s_two[j], "{:.4f}")
    put(f"c{kv}TFirm", b[j] / s_f[j], "{:.1f}"); put(f"c{kv}TTwo", b[j] / s_two[j], "{:.1f}")
put("cYears", dd.fy.nunique(), "{:d}")

# Part D: industry adjustment (two-digit SIC) versus industry fixed effects
di = singletons(d, ["ind"]).copy()
di["lev_adj"] = di.lev - di.groupby("ind").lev.transform("mean")
Xa = np.column_stack([np.ones(len(di)), di[XS].to_numpy()]); b_avge = np.linalg.lstsq(Xa, di.lev_adj.to_numpy(), rcond=None)[0][1:]
Zi = demean(di[["lev"] + XS].to_numpy(), [di.ind.to_numpy()]); b_fe = np.linalg.lstsq(Zi[:, 1:], Zi[:, 0], rcond=None)[0]
Xb = np.column_stack([np.ones(len(di)), Zi[:, 1:]]); b_both = np.linalg.lstsq(Xb, Zi[:, 0], rcond=None)[0][1:]
assert np.allclose(b_both, b_fe)
for j, kv in enumerate(["Prof", "Tang", "Size", "Mb"]):
    put(f"dAvge{kv}", b_avge[j], "{:.3f}"); put(f"dFe{kv}", b_fe[j], "{:.3f}")
    x = di[XS[j]].to_numpy(); put(f"dShare{kv}", 1 - demean(x[:, None], [di.ind.to_numpy()]).var() / x.var(), "{:.2f}")

# Part E: speed of adjustment by period
d2 = d.copy()
for kk in (1, 2):
    L = d2[["cik", "fy", "lev"] + XS].copy(); L["fy"] = L.fy + kk
    d2 = d2.merge(L.rename(columns={c: f"{c}_l{kk}" for c in ["lev"] + XS}), on=["cik", "fy"], how="left")
def fe_rho(df):
    df = df.dropna(subset=["lev_l1"] + [f"{x}_l1" for x in XS]); df = singletons(df, ["cik", "fy"])
    Z = demean(df[["lev", "lev_l1"] + [f"{x}_l1" for x in XS]].to_numpy(), [df.cik.to_numpy(), df.fy.to_numpy()])
    return np.linalg.lstsq(Z[:, 1:], Z[:, 0], rcond=None)[0][0], df.groupby("cik").size().mean()
def ah_rho(df):
    t = df.copy()
    for c in XS:
        t[f"d_{c}"] = t[f"{c}_l1"] - t[f"{c}_l2"]
    t["dy"] = t.lev - t.lev_l1; t["dy1"] = t.lev_l1 - t.lev_l2; t = t.dropna(subset=["dy", "dy1", "lev_l2"] + [f"d_{c}" for c in XS])
    W = np.column_stack([np.ones(len(t)), t[[f"d_{c}" for c in XS]].to_numpy(), pd.get_dummies(t.fy, drop_first=True).to_numpy(float)])
    X = np.column_stack([t.dy1.to_numpy(), W]); Zi_ = np.column_stack([t.lev_l2.to_numpy(), W])
    return np.linalg.solve(Zi_.T @ X, Zi_.T @ t.dy.to_numpy())[0]
for sel, kp in [(d2.fy <= 2017, "Early"), (d2.fy >= 2018, "Late")]:
    r_fe, Tbar = fe_rho(d2[sel]); r_ah = ah_rho(d2[sel])
    put(f"e{kp}Fe", r_fe, "{:.3f}"); put(f"e{kp}Ah", r_ah, "{:.3f}"); put(f"e{kp}T", Tbar, "{:.1f}"); put(f"e{kp}Nick", -(1 + r_ah) / (Tbar - 1), "{:.2f}")
    put(f"e{kp}SoaFe", 1 - r_fe); put(f"e{kp}SoaAh", 1 - r_ah)

lines = ["% Generated by solve.py from week09_data.xlsx. Do not edit by hand."] + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(N.items())]
(HERE.parent / "solution_numbers.tex").write_text("\n".join(lines) + "\n")
for k, v in sorted(N.items()):
    print(f"{k:14s} {v}")
