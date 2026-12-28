"""Computes every number in the Week 3 problem set solutions from week03_data.xlsx (writes ../solution_numbers.tex)."""
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats

# Covariance estimators for OLS, written out so that each formula is visible. Plain functions, no classes.
def ols(y, X):
    """OLS coefficients, residuals and (X'X)^{-1}."""
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ (X.T @ y)
    return b, y - X @ b, XtX_inv

def vcov_iid(X, u, XtX_inv):
    n, k = X.shape
    return (u @ u / (n - k)) * XtX_inv

def vcov_white(X, u, XtX_inv, hc="HC1"):
    """Heteroskedasticity-consistent sandwich (White, 1980). HC1 adds the factor n/(n-k)."""
    n, k = X.shape
    meat = (X * u[:, None] ** 2).T @ X
    v = XtX_inv @ meat @ XtX_inv
    return v * n / (n - k) if hc == "HC1" else v

def cluster_meat(X, u, groups):
    """Sum over clusters g of (sum_{i in g} x_i u_i)(sum_{i in g} x_i u_i)'."""
    codes, g = np.unique(groups, return_inverse=True)
    S = np.zeros((len(codes), X.shape[1]))
    np.add.at(S, g, X * u[:, None])
    return S.T @ S, len(codes)

def vcov_cluster(X, u, XtX_inv, groups, small_sample=True):
    """One-way cluster-robust sandwich with the usual G/(G-1) * (n-1)/(n-k) correction."""
    n, k = X.shape
    meat, G = cluster_meat(X, u, groups)
    v = XtX_inv @ meat @ XtX_inv
    return v * (G / (G - 1)) * ((n - 1) / (n - k)) if small_sample else v

def vcov_twoway(X, u, XtX_inv, g1, g2):
    """Two-way clustering (Cameron, Gelbach and Miller, 2011; Thompson, 2011): V1 + V2 - V12,
    where V12 clusters on the intersection of g1 and g2. Each term uses its own small-sample factor."""
    inter = np.unique(np.column_stack([pd.factorize(g1)[0], pd.factorize(g2)[0]]), axis=0, return_inverse=True)[1].ravel()
    return (vcov_cluster(X, u, XtX_inv, g1) + vcov_cluster(X, u, XtX_inv, g2)
            - vcov_cluster(X, u, XtX_inv, inter))

def vcov_hac(X, u, XtX_inv, lags):
    """Newey-West (1987) with Bartlett weights 1 - l/(lags+1), for time-ordered observations."""
    n, k = X.shape
    xu = X * u[:, None]
    meat = xu.T @ xu
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1)
        g = xu[l:].T @ xu[:-l]
        meat += w * (g + g.T)
    return XtX_inv @ meat @ XtX_inv * n / (n - k)

def se(v):
    return np.sqrt(np.diag(v))

def all_ses(y, X, firm=None, time=None, lags=None):
    """Coefficients and a dictionary of standard errors under each assumption."""
    b, u, XtX_inv = ols(y, X)
    out = {"iid": se(vcov_iid(X, u, XtX_inv)), "White": se(vcov_white(X, u, XtX_inv))}
    if firm is not None:
        out["Cluster firm"] = se(vcov_cluster(X, u, XtX_inv, firm))
    if time is not None:
        out["Cluster time"] = se(vcov_cluster(X, u, XtX_inv, time))
    if firm is not None and time is not None:
        out["Two-way"] = se(vcov_twoway(X, u, XtX_inv, firm, time))
    if lags is not None:
        out[f"Newey-West ({lags})"] = se(vcov_hac(X, u, XtX_inv, lags))
    return b, out

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "week03_data.xlsx"
S = pd.read_excel(DATA, sheet_name=None, header=1)
N = {}

def put(name, value, fmt="{:.2f}"):
    assert name.isalpha(), name
    N[name] = value if isinstance(value, str) else fmt.format(value)

def within_corr(v, g):
    v = v - v.mean(); s = pd.Series(v).groupby(g).agg(["sum", "count"]); ss = pd.Series(v * v).groupby(g).sum()
    return ((s["sum"] ** 2 - ss).sum() / (s["count"] * (s["count"] - 1)).sum()) / (v @ v / len(v))

KEYS = [("iid", "Iid"), ("White", "White"), ("Cluster firm", "Fcl"), ("Cluster time", "Tcl"), ("Two-way", "Two")]

# Q1 by hand
put("qOneFa", 1 + 19 * 0.6 * 0.4); put("qOneSa", np.sqrt(1 + 19 * 0.6 * 0.4))
put("qOneFb", 1 + 249 * 1 * 0.05); put("qOneSb", np.sqrt(1 + 249 * 0.05))

# Q2 SE_Practice
pr = S["SE_Practice"]
X = np.column_stack([np.ones(len(pr)), pr.x]); y = pr.y.to_numpy()
b, s = all_ses(y, X, firm=pr.firm.to_numpy(), time=pr.year.to_numpy())
put("qTwoB", b[1], "{:.4f}"); put("qTwoA", b[0], "{:.4f}")
for k, kk in KEYS:
    put(f"qTwoSE{kk}", s[k][1], "{:.4f}"); put(f"qTwoR{kk}", s[k][1] / s["iid"][1])
_, u, _ = ols(y, X)
put("qTwoRhoUf", within_corr(u, pr.firm.to_numpy())); put("qTwoRhoXf", within_corr(pr.x.to_numpy(), pr.firm.to_numpy()))
put("qTwoRhoUt", within_corr(u, pr.year.to_numpy())); put("qTwoRhoXt", within_corr(pr.x.to_numpy(), pr.year.to_numpy()))
put("qTwoPredF", np.sqrt(1 + 7 * within_corr(u, pr.firm.to_numpy()) * within_corr(pr.x.to_numpy(), pr.firm.to_numpy())))
put("qTwoPredT", np.sqrt(1 + 29 * within_corr(u, pr.year.to_numpy()) * within_corr(pr.x.to_numpy(), pr.year.to_numpy())))
put("qTwoN", len(pr), "{:d}")

# Q3 SEC, ROA, 2015-2024
sec = S["SEC_Firm_Panel"]
sec = sec[sec.sic.notna() & ~sec.sic.between(6000, 6999) & ~sec.sic.between(4900, 4999) & (sec.assets >= 10) & sec.fy.between(2015, 2024)].copy()
sec["lev"] = sec.liabilities / sec.assets; sec["roa"] = sec.net_income / sec.assets; sec["size"] = np.log(sec.assets); sec["tang"] = sec.ppe / sec.assets
sec = sec.dropna(subset=["lev", "roa", "size", "tang"]); sec = sec[sec.lev.between(0, 1.5)]
for c in ["roa", "tang", "lev"]:
    lo = sec.groupby("fy")[c].transform(lambda v: v.quantile(0.01)); hi = sec.groupby("fy")[c].transform(lambda v: v.quantile(0.99))
    sec[c] = sec[c].clip(lo, hi)
X = np.column_stack([np.ones(len(sec)), sec[["roa", "size", "tang"]].to_numpy()]); y = sec.lev.to_numpy()
b, s = all_ses(y, X, firm=sec.cik.to_numpy(), time=sec.fy.to_numpy())
put("qThreeN", len(sec), "{:,d}"); put("qThreeFirms", sec.cik.nunique(), "{:,d}")
for i, nm in [(1, "Roa"), (2, "Size"), (3, "Tang")]:
    put(f"qThreeB{nm}", b[i], "{:.4f}")
    for k, kk in KEYS:
        put(f"qThreeSE{nm}{kk}", s[k][i], "{:.4f}"); put(f"qThreeT{nm}{kk}", b[i] / s[k][i], "{:.1f}")
_, u, _ = ols(y, X); f_ids = sec.cik.to_numpy()
others = np.delete(X, 1, axis=1); xr = X[:, 1] - others @ np.linalg.lstsq(others, X[:, 1], rcond=None)[0]
ng = pd.Series(f_ids).value_counts().to_numpy(); meff = (ng ** 2).sum() / len(f_ids)
ru, rx = within_corr(u, f_ids), within_corr(xr, f_ids)
put("qThreeRhoU", ru); put("qThreeRhoX", rx); put("qThreeMeff", meff, "{:.1f}")
put("qThreePred", np.sqrt(1 + (meff - 1) * ru * rx)); put("qThreeAct", s["Cluster firm"][1] / s["iid"][1])

# Q4 industries: lagged one-month own return, 1990-01 to 2026-10
ind = S["Ind49_Returns"].rename(columns={"date": "month"}); ff = S["FF_Factors"].rename(columns={"date": "month"})
rl = ind.melt(id_vars="month", var_name="ind", value_name="r").merge(ff[["month", "RF"]], on="month").sort_values(["ind", "month"])
rl["xr"] = rl.r - rl.RF; rl["lag"] = rl.groupby("ind").r.shift(1)
z = rl[(rl.month >= "1990-01")].dropna(subset=["xr", "lag"])
X = np.column_stack([np.ones(len(z)), z.lag]); y = z.xr.to_numpy()
b, s = all_ses(y, X, firm=z.ind.to_numpy(), time=z.month.to_numpy())
put("qFourN", len(z), "{:,d}"); put("qFourB", b[1], "{:.4f}"); put("qFourMonths", z.month.nunique(), "{:d}")
for k, kk in KEYS:
    put(f"qFourSE{kk}", s[k][1], "{:.4f}"); put(f"qFourT{kk}", b[1] / s[k][1])
_, u, _ = ols(y, X)
put("qFourRhoUt", within_corr(u, z.month.to_numpy())); put("qFourRhoXt", within_corr(z.lag.to_numpy() - z.lag.mean(), z.month.to_numpy()))

# Q5 SMB on market, 1990-01 to 2026-10
f = ff[(ff.month >= "1990-01")].reset_index(drop=True)
X = np.column_stack([np.ones(len(f)), f["Mkt-RF"]]); y = f.SMB.to_numpy()
b, u, XtX_inv = ols(y, X)
put("qFiveT", len(f), "{:d}"); put("qFiveAlpha", b[0], "{:.3f}"); put("qFiveBeta", b[1], "{:.3f}")
put("qFiveSEiid", se(vcov_iid(X, u, XtX_inv))[0], "{:.3f}"); put("qFiveSEwhite", se(vcov_white(X, u, XtX_inv))[0], "{:.3f}")
for L, kk in [(3, "Three"), (6, "Six"), (12, "Twelve")]:
    put(f"qFiveSEnw{kk}", se(vcov_hac(X, u, XtX_inv, L))[0], "{:.3f}")
put("qFiveRule", int(np.floor(4 * (len(f) / 100) ** (2 / 9))), "{:d}")
put("qFiveTalpha", b[0] / se(vcov_hac(X, u, XtX_inv, 6))[0])
def overlap(r, h):
    lr = np.log1p(r / 100); c = np.concatenate([[0], np.cumsum(lr)]); return 100 * np.expm1(c[h:] - c[:-h])
s6, m6 = overlap(f.SMB.to_numpy(), 6), overlap(f["Mkt-RF"].to_numpy(), 6)
X6 = np.column_stack([np.ones(len(s6)), m6]); b6, u6, XtX6 = ols(s6, X6)
put("qFiveOvBeta", b6[1], "{:.3f}"); put("qFiveOvIid", se(vcov_iid(X6, u6, XtX6))[1], "{:.3f}")
put("qFiveOvNw", se(vcov_hac(X6, u6, XtX6, 6))[1], "{:.3f}"); put("qFiveOvRatio", se(vcov_hac(X6, u6, XtX6, 6))[1] / se(vcov_iid(X6, u6, XtX6))[1])
put("qFiveOvVar", (se(vcov_hac(X6, u6, XtX6, 6))[1] / se(vcov_iid(X6, u6, XtX6))[1]) ** 2, "{:.1f}")

# Q6 critical values
put("qSixCrit", stats.t.ppf(0.975, 11), "{:.3f}"); put("qSixP", 2 * (1 - stats.t.cdf(2.1, 11)), "{:.3f}")
put("qSixPnorm", 2 * (1 - stats.norm.cdf(2.1)), "{:.3f}")

lines = ["% Generated by solve.py from week03_data.xlsx. Do not edit by hand."] + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(N.items())]
(HERE.parent / "solution_numbers.tex").write_text("\n".join(lines) + "\n")
for k, v in sorted(N.items()):
    print(f"{k:18s} {v}")
